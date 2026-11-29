"""Filtre de Kalman : un indice d'activité latent par commune, qui fusionne lumières et dépôts (D19).

Entrées : data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv (lumières NOAA, D7),
          data/processed/indice_bam.csv (dépôts, D16)
Sorties : data/processed/indice_kalman.csv : une ligne par commune et par mois
          reports/tables/kalman_parametres.csv : paramètres estimés, commune par commune
          reports/tables/kalman_led.csv : test de la piste LED
          reports/figures/06_kalman_fnideq_mdiq.png

Le modèle (docs/DECISIONS.md, D19), le même pour chaque commune, en points de log
(y = 100 × ln(indice ÷ 100)) :
    activité              a(t) = a(t-1) + bruit
    composante lumière    s(t) = s(t-1) + bruit
    dépôts (un stock)     d(t) = ρ d(t-1) + (1 − ρ) λ a(t-1) + bruit
    mesure lumière        y1(t) = a(t) + s(t) + bruit
    mesure dépôts         y2(t) = d(t) + bruit
Cinq variances, ρ (entre 0 et 1) et λ, **communs à toutes les communes** et estimés
par maximum de la somme des vraisemblances des donneuses, qui n'ont pas subi le choc :
toutes les donneuses pour les traitées, les 14 autres pour chaque donneuse. Trois points
de départ ; on garde la meilleure vraisemblance. Avec des paramètres propres à chaque
commune, une commune pourrait « détacher » ses dépôts de son activité, et la séparation
activité / composante lumière ne serait plus identifiable (constaté sur données simulées,
voir D19). Les mois sans dépôts restent vides : le filtre les traite sans interpolation.

Usages :
1. indice d'activité filtré, a(t|t), qui n'utilise que le passé : base 100 = 100 × exp(a ÷ 100) ;
2. contrôle synthétique sur cet indice : python -m src.causal.controle_synthetique --indicateur kalman ;
3. test de la piste LED : variation de s lissé (s(t|T)) entre l'avant (2014-01 → 2019-09) et la
   réouverture (2022-05 → 2026-06), rang des traitées parmi les donneuses.

Avec --jeu elargi (D34) : les 37 donneuses bancaires de tout le pays (D27), avec leurs
lumières (indice_mensuel_bam.csv) et leurs dépôts (indice_bam_elargi.csv). Une donneuse dont la
lumière n'est pas complète est retirée (critère fixé d'avance). Sans Tétouan. Sorties suffixées
« _elargi » ; contrôle synthétique : --indicateur kalman_elargi.

Usage (depuis la racine du repo) :
    python -m src.indicator.kalman
    python -m src.indicator.kalman --jeu elargi
"""
from __future__ import annotations

import argparse
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize

from src.config import (
    FIGURES_DIR,
    INDICE_BAM_CSV,
    INDICE_BAM_ELARGI_CSV,
    INDICE_CSV,
    INDICE_ELARGI_CSV,
    INDICE_KALMAN_CSV,
    INDICE_KALMAN_ELARGI_CSV,
    INDICE_LUMIERE_BAM_CSV,
    TABLES_DIR,
)
from src.indicator.indice import indice_large

TRAITEES = ["Fnideq", "M'diq", "Martil"]
TETOUAN = ["Tétouan Al Azhar", "Tétouan Sidi Al Mandri"]  # deux unités GADM, une localité BAM
MOIS = pd.period_range("2014-01", "2026-09", freq="M")
AVANT = ("2014-01", "2019-09")
REOUVERTURE = ("2022-05", "2026-06")
FIGURE = FIGURES_DIR / "06_kalman_fnideq_mdiq.png"
PARAMETRES = ["var_activite", "var_lumiere", "var_depots_etat", "var_mesure_lumiere",
              "var_mesure_depots", "rho", "lambda"]

BLEU, ORANGE, GRIS, TEXTE, TEXTE_2 = "#2a78d6", "#eb6834", "#8a8984", "#0b0b0b", "#52514e"


# --- Le modèle espace-état -------------------------------------------------------

class ModeleActivite(sm.tsa.statespace.MLEModel):
    """États : activité a, composante propre à la lumière s, dépôts d."""

    def __init__(self, endog: np.ndarray) -> None:
        super().__init__(endog, k_states=3, k_posdef=3)
        # Départ connu : l'activité part de la première lumière observée, les dépôts du
        # premier dépôt observé, la composante lumière de 0 (écart-type initial de 5 points
        # de log, 1 pour la composante). Un départ « diffus » créait un pic artificiel sur les
        # premiers mois de l'activité filtrée (constaté sur données simulées).
        premier_depot = endog[~np.isnan(endog[:, 1]), 1][0]
        self.ssm.initialize_known(np.array([endog[0, 0], 0.0, premier_depot]),
                                  np.diag([25.0, 1.0, 25.0]))
        self["design"] = np.array([[1.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
        self["selection"] = np.eye(3)
        self["transition"] = np.eye(3)

    @property
    def param_names(self) -> list[str]:
        return PARAMETRES

    def transform_params(self, u: np.ndarray) -> np.ndarray:
        v = np.array(u, dtype=float)
        v[:5] = np.exp(u[:5])
        v[5] = 1 / (1 + np.exp(-u[5]))
        return v

    def untransform_params(self, c: np.ndarray) -> np.ndarray:
        u = np.array(c, dtype=float)
        u[:5] = np.log(c[:5])
        u[5] = np.log(c[5] / (1 - c[5]))
        return u

    def update(self, params, **kwargs):
        params = super().update(params, **kwargs)
        va, vs, vd, v1, v2, rho, lam = params
        self["transition", 2, 0] = (1 - rho) * lam
        self["transition", 2, 2] = rho
        self["state_cov"] = np.diag([va, vs, vd])
        self["obs_cov"] = np.diag([v1, v2])
        return params


def ajuster_commun(series_y: list[np.ndarray]) -> tuple[np.ndarray, float, bool]:
    """Paramètres communs à plusieurs communes : maximum de la somme des log-vraisemblances.

    Trois points de départ ; on garde la meilleure vraisemblance. Renvoie les paramètres
    (contraints), la log-vraisemblance totale et l'indicateur de convergence.
    """
    modeles = [ModeleActivite(y) for y in series_y]
    v1 = float(np.nanmean([np.nanvar(np.diff(y[:, 0])) for y in series_y]))
    v2 = float(np.nanmean([np.nanvar(np.diff(y[:, 1])) for y in series_y]))
    departs = [
        [0.3 * v1, 0.1 * v1, 0.1 * v2, 0.5 * v1, 0.5 * v2, 0.8, 1.0],
        [0.1 * v1, 0.3 * v1, 0.3 * v2, 0.5 * v1, 0.3 * v2, 0.5, 0.5],
        [0.5 * v1, 0.05 * v1, 0.05 * v2, 0.3 * v1, 0.5 * v2, 0.95, 1.5],
    ]

    def objectif(u: np.ndarray) -> float:
        params = modeles[0].transform_params(u)
        total = sum(m.loglike(params) for m in modeles)
        return -total if np.isfinite(total) else 1e12

    meilleur = None
    for depart in departs:
        u0 = modeles[0].untransform_params(np.array(depart, dtype=float))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = minimize(objectif, u0, method="L-BFGS-B", options={"maxiter": 3000})
        if meilleur is None or res.fun < meilleur.fun:
            meilleur = res
    return modeles[0].transform_params(meilleur.x), -float(meilleur.fun), bool(meilleur.success)


def appliquer(y: np.ndarray, params: np.ndarray):
    """Filtre et lisse une commune avec des paramètres donnés."""
    return ModeleActivite(y).smooth(params)


# --- Données ---------------------------------------------------------------------

def series(jeu: str = "base") -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    """Pour chaque commune : (y lumière, y dépôts) mensuels, et son statut.

    jeu « base » (D19) : les 15 donneuses de D16, plus Tétouan pour la description.
    jeu « elargi » (D34) : les 37 donneuses de D27, sans Tétouan ; une donneuse dont la
    lumière est incomplète est retirée (critère fixé d'avance).
    """
    base = pd.read_csv(INDICE_CSV)
    if jeu == "elargi":
        bam = pd.read_csv(INDICE_BAM_ELARGI_CSV)
        lumiere_donneuses = pd.read_csv(INDICE_LUMIERE_BAM_CSV)
    else:
        bam = pd.read_csv(INDICE_BAM_CSV)
        lumiere_donneuses = pd.read_csv(INDICE_ELARGI_CSV)
    donneuses = sorted(bam.loc[bam["statut"] == "donneuse", "commune"].unique())

    morceaux = [base[base["commune"].isin(TRAITEES)][["commune", "mois", "indice"]],
                lumiere_donneuses[lumiere_donneuses["commune"].isin(donneuses)][["commune", "mois", "indice"]]]
    statuts = {c: "traitee" for c in TRAITEES}
    if jeu == "base":
        # Lumière de Tétouan : somme des deux unités GADM, puis indice de D7.
        tet = base[base["commune"].isin(TETOUAN)].groupby("mois", as_index=False)["sol_masque"].sum()
        tet = tet.assign(commune="Tétouan", mois=pd.to_datetime(tet["mois"]))
        tet_indice = indice_large(tet)["Tétouan"].rename("indice").reset_index()
        tet_indice["mois"] = tet_indice["mois"].dt.strftime("%Y-%m")
        morceaux.insert(1, tet_indice.assign(commune="Tétouan"))
        statuts |= {"Tétouan": "voisine"}
    lumiere = pd.concat(morceaux)
    statuts |= {c: "donneuse" for c in donneuses}

    sortie = {}
    for commune in statuts:
        l = lumiere[lumiere["commune"] == commune].set_index("mois")["indice"]
        d = bam[bam["commune"] == commune].set_index("mois")["indice_depots"]
        cadre = pd.DataFrame(index=MOIS.astype(str))
        cadre["y_lumiere"] = 100 * np.log(l.reindex(cadre.index) / 100)
        cadre["y_depots"] = 100 * np.log(d.reindex(cadre.index) / 100)
        if cadre["y_lumiere"].isna().any():
            if jeu == "elargi" and statuts[commune] == "donneuse":
                print(f"Critère de D34 : {commune} retirée, lumière incomplète "
                      f"({int(cadre['y_lumiere'].isna().sum())} mois vides)")
                continue
            raise ValueError(f"{commune} : lumière incomplète")
        sortie[commune] = cadre
    statuts = {c: s for c, s in statuts.items() if c in sortie}
    return sortie, statuts


# --- Analyse -------------------------------------------------------------------------

def moyenne(serie: pd.Series, periode: tuple[str, str]) -> float:
    return float(serie.loc[periode[0]:periode[1]].mean())


def analyser(donnees: dict[str, pd.DataFrame], statuts: dict[str, str]):
    y = {c: cadre[["y_lumiere", "y_depots"]].to_numpy() for c, cadre in donnees.items()}
    donneuses = [c for c, s in statuts.items() if s == "donneuse"]

    # Paramètres communs, estimés sur des communes non touchées, jamais sur la commune
    # elle-même : toutes les donneuses pour les traitées et Tétouan, les 14 autres pour
    # chaque donneuse (même traitement pour tous, ce qui garde les placebos comparables).
    estimations = {"toutes les donneuses": ajuster_commun([y[d] for d in donneuses])}
    for d in donneuses:
        estimations[f"sans {d}"] = ajuster_commun([y[c] for c in donneuses if c != d])
    parametres = [{"estimation": nom, **dict(zip(PARAMETRES, p)), "log_vraisemblance": llf,
                   "converge": ok} for nom, (p, llf, ok) in estimations.items()]

    lignes = []
    for commune, cadre in donnees.items():
        cle = f"sans {commune}" if statuts[commune] == "donneuse" else "toutes les donneuses"
        res = appliquer(y[commune], estimations[cle][0])
        filtre, lisse = res.filtered_state, res.smoothed_state
        ecart_type_s = np.sqrt(res.smoothed_state_cov[1, 1, :])
        lignes.append(cadre.assign(
            commune=commune, statut=statuts[commune],
            activite_filtree=filtre[0], activite_lissee=lisse[0],
            composante_lumiere=lisse[1], ecart_type_composante=ecart_type_s,
            indice_activite=100 * np.exp(filtre[0] / 100),
        ).rename_axis("mois").reset_index())
    tout = pd.concat(lignes, ignore_index=True)
    param = pd.DataFrame(parametres)

    # Test LED : variation de s (lissé) et de a (lissé) entre l'avant et la réouverture.
    led = []
    for commune, g in tout.groupby("commune"):
        g = g.set_index("mois")
        led.append({"commune": commune, "statut": statuts[commune],
                    "delta_composante_lumiere": moyenne(g["composante_lumiere"], REOUVERTURE)
                    - moyenne(g["composante_lumiere"], AVANT),
                    "delta_activite": moyenne(g["activite_lissee"], REOUVERTURE)
                    - moyenne(g["activite_lissee"], AVANT)})
    led = pd.DataFrame(led)
    donneuses = led[led["statut"] == "donneuse"]
    n = len(donneuses) + 1
    for col, rang in (("delta_composante_lumiere", "rang_composante"), ("delta_activite", "rang_activite")):
        led[rang] = [1 + int((donneuses[col] <= v).sum()) if s == "traitee" else None
                     for v, s in zip(led[col], led["statut"])]
        led[rang] = led[rang].astype("Int64")
    led["n_unites"] = n
    return tout, param, led


# --- Figure ------------------------------------------------------------------------

def tracer(tout: pd.DataFrame, figure=FIGURE) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.6), dpi=200, sharex=True)
    fig.patch.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.12, hspace=0.3, wspace=0.18)
    x_de = lambda g: pd.PeriodIndex(g["mois"], freq="M").to_timestamp()
    donneuses = tout[tout["statut"] == "donneuse"]
    for ligne, commune in enumerate(["Fnideq", "M'diq"]):
        g = tout[tout["commune"] == commune]
        x = x_de(g)
        gauche, droite = axes[ligne]
        for ax in (gauche, droite):
            ax.set_facecolor("#fcfcfb")
            ax.axvline(pd.Timestamp("2019-10-01"), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)))
            ax.axhline(0, color=TEXTE_2, lw=0.6)
            ax.grid(axis="y", color="#e4e3df", lw=0.6)
            for cote in ("top", "right"):
                ax.spines[cote].set_visible(False)
            ax.tick_params(colors=TEXTE_2, labelsize=8)
        gauche.plot(x, g["y_lumiere"], color=GRIS, lw=0.8, label="Lumière observée")
        gauche.plot(x, g["y_depots"], color=ORANGE, lw=1.2, label="Dépôts observés")
        gauche.plot(x, g["activite_filtree"], color=BLEU, lw=2, label="Activité filtrée (Kalman)")
        gauche.set_title(f"{commune} : mesures et activité estimée", loc="left", fontsize=9.5, color=TEXTE)
        gauche.set_ylabel("Écart au niveau 2014-2018\n(points de log ≈ %)", color=TEXTE_2, fontsize=8)
        for c, d in donneuses.groupby("commune"):
            droite.plot(x_de(d), d["composante_lumiere"], color=GRIS, lw=0.7, alpha=0.5,
                        label="Donneuses" if c == donneuses["commune"].iloc[0] else None)
        droite.fill_between(x, g["composante_lumiere"] - 2 * g["ecart_type_composante"],
                            g["composante_lumiere"] + 2 * g["ecart_type_composante"],
                            color=BLEU, alpha=0.15, lw=0)
        droite.plot(x, g["composante_lumiere"], color=BLEU, lw=2, label=commune)
        droite.set_title(f"{commune} : composante propre à la lumière (lissée, ± 2 écarts-types)",
                         loc="left", fontsize=9.5, color=TEXTE)
    for ax in axes[-1]:
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    poignees = axes[0][0].get_legend_handles_labels()[0] + axes[0][1].get_legend_handles_labels()[0][:1]
    libelles = axes[0][0].get_legend_handles_labels()[1] + ["Donneuses (composante lumière)"]
    fig.legend(poignees, libelles, loc="lower center", ncol=4, fontsize=8, frameon=False,
               bbox_to_anchor=(0.5, 0.03))
    fig.text(0.07, 0.95, "Filtre de Kalman : l'activité commune aux lumières et aux dépôts",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.07, 0.915, "À droite, ce que la lumière fait en plus de l'activité (passage aux LED, "
             "halo, capteur…). Ligne pointillée : octobre 2019.", fontsize=8.5, color=TEXTE_2)
    fig.text(0.07, 0.005, "Sources : NOAA VIIRS, Bank Al-Maghrib ; calculs de l'équipe (statsmodels, "
             "modèle espace-état de D19).", fontsize=7, color=TEXTE_2)
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, facecolor=fig.get_facecolor())
    plt.close(fig)


# --- Programme principal --------------------------------------------------------------

def ecrire(df: pd.DataFrame, chemin) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False, encoding="utf-8", lineterminator="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--jeu", choices=["base", "elargi"], default="base",
                        help="base : 15 donneuses de D16 (D19) ; elargi : 37 donneuses de D27 (D34)")
    jeu = parser.parse_args().jeu
    suffixe = "_elargi" if jeu == "elargi" else ""
    sortie_indice = INDICE_KALMAN_ELARGI_CSV if jeu == "elargi" else INDICE_KALMAN_CSV
    figure = FIGURES_DIR / f"06_kalman_fnideq_mdiq{suffixe}.png"

    donnees, statuts = series(jeu)
    print(f"{len(statuts)} communes, dont {sum(s == 'donneuse' for s in statuts.values())} donneuses")
    tout, param, led = analyser(donnees, statuts)
    colonnes = ["commune", "statut", "mois", "y_lumiere", "y_depots", "activite_filtree",
                "activite_lissee", "composante_lumiere", "ecart_type_composante", "indice_activite"]
    tout = tout[colonnes].sort_values(["commune", "mois"])
    for df in (tout, param, led):
        for col in df.select_dtypes("float").columns:
            df[col] = df[col].round(4)
    ecrire(tout, sortie_indice)
    ecrire(param, TABLES_DIR / f"kalman_parametres{suffixe}.csv")
    ecrire(led, TABLES_DIR / f"kalman_led{suffixe}.csv")
    tracer(tout, figure)

    print(f"{len(tout)} lignes, {tout['commune'].nunique()} communes  ->  {sortie_indice}")
    print("\nParamètres estimés (variances en points de log au carré) :")
    print(param.round(3).to_string(index=False))
    print("\nTest de la piste LED (variation entre l'avant et la réouverture, points de log ≈ %) :")
    print(led.sort_values("delta_composante_lumiere").round(1).to_string(index=False))
    print(f"\nFigure : {figure}")


if __name__ == "__main__":
    main()
