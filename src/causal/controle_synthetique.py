"""Contrôle synthétique : Fnideq, M'diq et Martil face à leur « jumelle » synthétique.

Entrée  : data/processed/indice_mensuel.csv (src.indicator.indice)
Sorties : reports/tables/sc_poids.csv, sc_trajectoires.csv, sc_phases.csv,
          sc_placebos.csv, sc_placebos_ecarts.csv
          reports/figures/02_controle_synthetique_fnideq.png

Méthode (docs/DECISIONS.md, D8) :
- Pas trimestriel : moyenne de l'indice mensuel corrigé de la saisonnalité sur
  chaque trimestre complet, pour réduire le bruit.
- Début du traitement : 2019T4 (fin de la contrebande en octobre 2019).
  Avant : 2014T1-2019T3 (23 trimestres). Après : 2019T4-2026T3 (28 trimestres).
- Donneuses : les 15 communes de statut « donneuse » (config/communes.csv), ou
  les donneuses élargies de D15 avec --donneuses elargies.
- Prédicteurs : indice moyen sur toute la période avant, et sur chaque année
  avant (2014 à 2018, puis 2019 jusqu'au T3). pysyncon choisit les poids des
  prédicteurs (V) et des donneuses (W) qui minimisent l'erreur sur les
  trimestres d'avant (Abadie, Diamond et Hainmueller, 2010).
- Placebos dans l'espace : chaque donneuse est traitée « à tort », avec les 14
  autres comme donneuses. Statistique : ratio RMSPE après / avant.
  p-valeur = (1 + nombre de placebos dont le ratio est au moins celui de la
  commune traitée) / 16. Minimum possible : 1/16 = 0,0625.
- Test unilatéral (H1 prédit une baisse) : même principe, avec pour statistique
  l'écart moyen après le choc divisé par le RMSPE avant (D11). Le ratio RMSPE
  compte aussi les hausses ; celui-ci ne retient que les baisses nettes.
- Placebo dans le temps : faux traitement en 2017T4, ajusté sur 2014T1-2017T3
  et observé jusqu'en 2019T3, avant le vrai choc. L'écart doit rester faible.
- Phases : un trimestre est rangé dans la phase de son mois du milieu.

Usage (depuis la racine du repo) :
    python -m src.causal.controle_synthetique
    python -m src.causal.controle_synthetique --exclure "Oued Laou"   # robustesse
    python -m src.causal.controle_synthetique --donneuses elargies    # règle de D15
    python -m src.causal.controle_synthetique --indicateur bam_depots   # D16
    python -m src.causal.controle_synthetique --indicateur bam_credits  # D16
    python -m src.causal.controle_synthetique --indicateur blackmarble  # D18
    python -m src.causal.controle_synthetique --indicateur kalman       # D19
    python -m src.causal.controle_synthetique --indicateur kalman_elargi  # D34, 37 donneuses de D27
    python -m src.causal.controle_synthetique --indicateur bm_gee_brut  # D33, sans masque
    python -m src.causal.controle_synthetique --indicateur bm_gee       # D33, masque de D2
    python -m src.causal.controle_synthetique --indicateur bm_gee_elargi  # D33, donneuses de D15

Avec --exclure, les donneuses citées sont retirées et les sorties prennent le
suffixe « _sans_<nom> ». Durée : environ 5 minutes (19 ajustements).

Avec --donneuses elargies, les donneuses sont celles de la règle de D15
(data/processed/indice_mensuel_elargi.csv, critère 5 appliqué ici) ; les
communes traitées restent celles du fichier de base. Sorties suffixées « _elargi ».

Avec --indicateur bam_depots ou bam_credits, l'indice vient de Bank Al-Maghrib
(data/processed/indice_bam.csv, D16) et les donneuses sont celles de la règle de
D16 (statut « donneuse » dans ce fichier). Sorties suffixées « _bam_depots » ou
« _bam_credits ». Les trimestres absents (2015, 2020T4) sont simplement sautés.
"""
from __future__ import annotations

import argparse
import unicodedata
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pysyncon import Dataprep, Synth

from src.config import (
    DATE_FERMETURE_FRONTIERE,
    DATE_FIN_CONTREBANDE,
    DATE_REOUVERTURE,
    DATE_ZAE,
    FIGURES_DIR,
    INDICE_BAM_CSV,
    INDICE_BAM_ELARGI_CSV,
    INDICE_BM_CSV,
    INDICE_BM_GEE_BRUT_CSV,
    INDICE_BM_GEE_CSV,
    INDICE_BM_GEE_ELARGI_CSV,
    INDICE_POP_CSV,
    INDICE_POP_ELARGI_CSV,
    INDICE_CSV,
    INDICE_ELARGI_CSV,
    INDICE_KALMAN_CSV,
    INDICE_KALMAN_ELARGI_CSV,
    TABLES_DIR,
)

TRAITEES = ["Fnideq", "M'diq", "Martil"]
STATUT_ELARGI = "donneuse_elargie"  # src.collect.donneuses_elargies
# Indicateur -> (fichier, colonne de l'indice) et textes de la figure.
INDICATEURS = {
    "viirs": (INDICE_CSV, "indice"),
    "bam_depots": (INDICE_BAM_CSV, "indice_depots"),   # D16
    "bam_credits": (INDICE_BAM_CSV, "indice_credits"),  # D16
    "bam_depots_elargi": (INDICE_BAM_ELARGI_CSV, "indice_depots"),  # D27 : donneuses de tout le pays
    "blackmarble": (INDICE_BM_CSV, "indice"),           # D18 : 15 donneuses de D4
    "kalman": (INDICE_KALMAN_CSV, "indice_activite"),   # D19 : 15 donneuses de D16
    "kalman_elargi": (INDICE_KALMAN_ELARGI_CSV, "indice_activite"),  # D34 : 37 donneuses de D27
    # D33 : Black Marble refait dans Earth Engine, sans masque, avec le masque de D2,
    # puis avec le masque et les donneuses de D15 (traitées : INDICE_BM_GEE_CSV).
    "bm_gee_brut": (INDICE_BM_GEE_BRUT_CSV, "indice"),
    "bm_gee": (INDICE_BM_GEE_CSV, "indice"),
    "bm_gee_elargi": (INDICE_BM_GEE_ELARGI_CSV, "indice"),
    "pop_elargi": (INDICE_POP_ELARGI_CSV, "indice"),  # D43 : masque de population, donneuses de D15
}
SOURCE_BM_GEE = ("Indice trimestriel corrigé de la saisonnalité. Source : NASA Black Marble VNP46A2 "
                 "quotidien, composite mensuel (Earth Engine), GADM 4.1 ; calculs de l'équipe (pysyncon).")
SOURCE_BAM = ("Indice trimestriel corrigé de la saisonnalité, en dirhams courants ; 2015 et novembre 2020 "
              "absents. Source : Bank Al-Maghrib ; calculs de l'équipe (pysyncon).")
TEXTES = {
    "viirs": {"titre": "Contrôle synthétique : Fnideq face à sa « jumelle » sans le choc",
              "axe": "Indice (100 = 2014-2018)",
              "source": "Indice trimestriel corrigé de la saisonnalité. Source : NOAA VIIRS "
                        "(VCMSLCFG), GADM 4.1 ; calculs de l'équipe (pysyncon)."},
    "bam_depots": {"titre": "Dépôts bancaires : Fnideq face à sa « jumelle » sans le choc",
                   "axe": "Indice des dépôts\n(100 = 2014, 2016-2018)", "source": SOURCE_BAM},
    "bam_credits": {"titre": "Crédits bancaires : Fnideq face à sa « jumelle » sans le choc",
                    "axe": "Indice des crédits\n(100 = 2014, 2016-2018)", "source": SOURCE_BAM},
    "bam_depots_elargi": {"titre": "Dépôts bancaires, donneuses de tout le pays : Fnideq face à sa « jumelle »",
                          "axe": "Indice des dépôts\n(100 = 2014, 2016-2018)", "source": SOURCE_BAM},
    "blackmarble": {"titre": "Black Marble (NASA) : Fnideq face à sa « jumelle » sans le choc",
                    "axe": "Indice (100 = 2014-2018)",
                    "source": "Indice trimestriel corrigé de la saisonnalité. Source : NASA Black Marble "
                              "VNP46A3, GADM 4.1 ; calculs de l'équipe (pysyncon)."},
    "bm_gee_brut": {"titre": "Black Marble sans masque : Fnideq face à sa « jumelle » sans le choc",
                    "axe": "Indice (100 = 2014-2018)", "source": SOURCE_BM_GEE},
    "bm_gee": {"titre": "Black Marble masqué : Fnideq face à sa « jumelle » sans le choc",
               "axe": "Indice (100 = 2014-2018)", "source": SOURCE_BM_GEE},
    "bm_gee_elargi": {"titre": "Black Marble masqué, donneuses de D15 : Fnideq face à sa « jumelle »",
                      "axe": "Indice (100 = 2014-2018)", "source": SOURCE_BM_GEE},
    "pop_elargi": {"titre": "Lumière sous le masque de population, donneuses de D15 : Fnideq face à sa « jumelle »",
                   "axe": "Indice (100 = 2014-2018)",
                   "source": "Indice trimestriel corrigé de la saisonnalité. Source : NOAA VIIRS (VCMSLCFG), pixels d'au moins 50 habitants (JRC GHS-POP 2015 ou 2020), GADM 4.1 ; calculs de l'équipe (pysyncon, D43)."},
    "kalman_elargi": {"titre": "Activité filtrée (Kalman), donneuses de tout le pays : Fnideq face à sa « jumelle »",
                      "axe": "Indice d'activité filtré\n(100 = niveau 2014-2018)",
                      "source": "Indice trimestriel de l'activité filtrée (lumières NOAA et dépôts Bank "
                                "Al-Maghrib, modèle de D19, donneuses de D27) ; calculs de l'équipe (statsmodels, pysyncon)."},
    "kalman": {"titre": "Activité filtrée (Kalman) : Fnideq face à sa « jumelle » sans le choc",
               "axe": "Indice d'activité filtré\n(100 = niveau 2014-2018)",
               "source": "Indice trimestriel de l'activité filtrée (lumières NOAA et dépôts Bank "
                         "Al-Maghrib, modèle de D19) ; calculs de l'équipe (statsmodels, pysyncon)."},
}
DEBUT = pd.Period(DATE_FIN_CONTREBANDE, freq="Q")  # 2019Q4
FAUX_DEBUT = pd.Period("2017Q4", freq="Q")

# Mêmes couleurs que la figure 01.
BLEU = "#2a78d6"
GRIS = "#8a8984"
TEXTE = "#0b0b0b"
TEXTE_2 = "#52514e"


# --- Données -----------------------------------------------------------------

def charger_trimestriel(chemin: Path = INDICE_CSV, statut: str = "donneuse",
                        colonne: str = "indice", mois_exclus: frozenset[int] = frozenset()
                        ) -> tuple[pd.DataFrame, list[str]]:
    """Indice trimestriel par commune (trimestres complets seulement) et donneuses.

    `mois_exclus` (D28) : mois calendaires retirés avant la moyenne trimestrielle. Un
    trimestre doit alors avoir tous ses mois restants ; s'il n'en reste aucun, il disparaît.
    """
    df = pd.read_csv(chemin)
    dates = pd.to_datetime(df["mois"])
    df = df[~dates.dt.month.isin(mois_exclus)].copy()
    df["trimestre"] = pd.to_datetime(df["mois"]).dt.to_period("Q")
    trim = df.groupby(["commune", "statut", "trimestre"], as_index=False).agg(
        indice=(colonne, "mean"), n_mois=(colonne, "count")
    )
    requis = trim["trimestre"].map(
        lambda t: sum(m not in mois_exclus for m in range(3 * t.quarter - 2, 3 * t.quarter + 1)))
    trim = trim[trim["n_mois"] == requis].drop(columns="n_mois").reset_index(drop=True)
    donneuses = sorted(trim.loc[trim["statut"] == statut, "commune"].unique())
    return trim, donneuses


def charger_elargi(mois_exclus: frozenset[int] = frozenset(), chemin_base: Path = INDICE_CSV,
                   chemin_elargi: Path = INDICE_ELARGI_CSV) -> tuple[pd.DataFrame, list[str]]:
    """Communes traitées (fichier de base) + donneuses élargies de D15.

    Applique le critère 5 de D15 : une donneuse n'est gardée que si sa série est
    complète (aucun mois vide), donc si elle a tous les trimestres des traitées.
    Compare aussi, au passage, les lumières des donneuses extraites deux fois
    (base et élargi) : elles doivent être identiques.
    Par défaut, les lumières NOAA ; Black Marble masqué pour D33.
    """
    base, _ = charger_trimestriel(chemin_base, mois_exclus=mois_exclus)
    traitees = base[base["commune"].isin(TRAITEES)]
    elargi, candidates = charger_trimestriel(chemin_elargi, statut=STATUT_ELARGI, mois_exclus=mois_exclus)
    n_trimestres = traitees["trimestre"].nunique()
    completes = elargi[elargi["trimestre"].isin(traitees["trimestre"].unique())]
    n_par_commune = completes.groupby("commune")["trimestre"].nunique()
    donneuses = sorted(n_par_commune.index[n_par_commune == n_trimestres])
    for nom in sorted(set(candidates) - set(donneuses)):
        print(f"Critère 5 (D15) : {nom} retirée, série incomplète "
              f"({n_par_commune.get(nom, 0)} trimestres sur {n_trimestres})")

    mensuel_base = pd.read_csv(chemin_base)[["gid_4", "mois", "sol_masque"]]
    mensuel_elargi = pd.read_csv(chemin_elargi)[["gid_4", "mois", "sol_masque"]]
    communs = mensuel_base.merge(mensuel_elargi, on=["gid_4", "mois"], suffixes=("_base", "_elargi"))
    if len(communs):
        ecart = (communs["sol_masque_base"] - communs["sol_masque_elargi"]).abs().max()
        print(f"Contrôle : {communs['gid_4'].nunique()} communes extraites deux fois, "
              f"écart maximal de sol_masque = {ecart:.6g} (attendu : 0)")

    trim = pd.concat([traitees, completes[completes["commune"].isin(donneuses)]],
                     ignore_index=True)
    return trim, donneuses


def suffixe(exclues: list[str]) -> str:
    """« _sans_oued-laou » pour --exclure "Oued Laou" ; vide sinon."""
    if not exclues:
        return ""
    noms = []
    for nom in exclues:
        sans_accent = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
        noms.append("".join(c if c.isalnum() else "-" for c in sans_accent.lower()))
    return "_sans_" + "_".join(noms)


def fr(valeur: float, decimales: int = 1, signe: bool = False) -> str:
    """Nombre à la française : virgule décimale, vrai signe moins."""
    texte = f"{valeur:+.{decimales}f}" if signe else f"{valeur:.{decimales}f}"
    return texte.replace("-", "−").replace(".", ",")


def phase(trimestre: pd.Period) -> str:
    """Phase du trimestre, d'après son mois du milieu."""
    milieu = trimestre.asfreq("M", how="start") + 1
    if milieu < pd.Period(DATE_FIN_CONTREBANDE, freq="M"):
        return "1. Avant"
    if milieu < pd.Period(DATE_FERMETURE_FRONTIERE, freq="M"):
        return "2. Fin contrebande, frontière ouverte"
    if milieu < pd.Period(DATE_REOUVERTURE, freq="M"):
        return "3. Frontière fermée"
    return "4. Réouverture + zone d'activités"


# --- Contrôle synthétique ----------------------------------------------------

def ajuster(trim: pd.DataFrame, traitee: str, donneuses: list[str], debut: pd.Period,
            fin: pd.Period | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Ajuste un contrôle synthétique. Renvoie les poids et la trajectoire.

    `fin` coupe les données (utile pour le placebo dans le temps).
    """
    donnees = trim if fin is None else trim[trim["trimestre"] <= fin]
    trimestres = sorted(donnees["trimestre"].unique())
    avant = [t for t in trimestres if t < debut]
    speciaux = [
        ("indice", [t for t in avant if t.year == annee], "mean")
        for annee in sorted({t.year for t in avant})
    ]
    dp = Dataprep(
        foo=donnees,
        predictors=["indice"],
        predictors_op="mean",
        dependent="indice",
        unit_variable="commune",
        time_variable="trimestre",
        treatment_identifier=traitee,
        controls_identifier=list(donneuses),
        time_predictors_prior=avant,
        time_optimize_ssr=avant,
        special_predictors=speciaux,
    )
    sc = Synth()
    sc.fit(dataprep=dp, optim_method="Nelder-Mead", optim_initial="equal")

    Z0, Z1 = dp.make_outcome_mats(time_period=trimestres)
    synthetique = pd.Series(Z0.to_numpy() @ sc.W, index=Z0.index)
    poids = pd.Series(sc.W, index=list(donneuses), name="poids")
    trajectoire = pd.DataFrame(
        {"observe": Z1, "synthetique": synthetique, "ecart": Z1 - synthetique}
    )
    return poids, trajectoire


def rmspe(ecart: pd.Series, debut: pd.Period) -> tuple[float, float, float]:
    """RMSPE avant, après, et leur ratio (après / avant)."""
    avant = ecart[ecart.index < debut]
    apres = ecart[ecart.index >= debut]
    pre = float(np.sqrt((avant**2).mean()))
    post = float(np.sqrt((apres**2).mean()))
    return pre, post, post / pre


def ecart_moyen(ecart: pd.Series, debut: pd.Period) -> float:
    """Écart moyen (observé − synthétique) à partir du début du traitement."""
    return float(ecart[ecart.index >= debut].mean())


# --- Figure ------------------------------------------------------------------

def milieu_trimestre(index: pd.PeriodIndex) -> pd.DatetimeIndex:
    return index.to_timestamp(how="start") + pd.Timedelta(days=45)


def contexte(ax) -> None:
    """Bande « frontière fermée » et lignes des événements."""
    debut_f, fin_f = pd.Timestamp(DATE_FERMETURE_FRONTIERE), pd.Timestamp(DATE_REOUVERTURE)
    ax.axvspan(debut_f, fin_f, color="#f0efec", zorder=0)
    for date in (DATE_FIN_CONTREBANDE, DATE_ZAE):
        ax.axvline(pd.Timestamp(date), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)), zorder=1)
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color("#c9c8c3")


def tracer(traj: pd.DataFrame, placebos: dict[str, pd.Series], resume: dict, figure,
           textes: dict = TEXTES["viirs"]) -> None:
    fig, (haut, bas) = plt.subplots(2, 1, figsize=(10, 8.4), dpi=200, sharex=True,
                                    gridspec_kw={"height_ratios": [1.15, 1]})
    fig.patch.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.08, right=0.86, top=0.86, bottom=0.11, hspace=0.18)
    x = milieu_trimestre(traj.index)

    # Haut : Fnideq observée et synthétique.
    haut.set_facecolor("#fcfcfb")
    contexte(haut)
    haut.plot(x, traj["synthetique"], color=GRIS, lw=2, ls=(0, (4, 2)), zorder=3,
              label="Fnideq synthétique (sans le choc)")
    haut.plot(x, traj["observe"], color=BLEU, lw=2, zorder=4, label="Fnideq observée")
    for col, nom in (("observe", "Observée"), ("synthetique", "Synthétique")):
        haut.annotate(nom, (x[-1], traj[col].iloc[-1]),
                      xytext=(x[-1] + pd.Timedelta(days=60), traj[col].iloc[-1]),
                      textcoords="data", va="center", fontsize=8.5, color=TEXTE,
                      annotation_clip=False)
    haut.axhline(100, color=TEXTE_2, lw=0.6, zorder=1)
    haut.set_ylabel(textes["axe"], color=TEXTE_2, fontsize=9)
    for date, libelle, alignement in [
        (DATE_FIN_CONTREBANDE, "Fin de la\ncontrebande", "right"),
        (DATE_ZAE, "Zone d'activités\n(février 2022)", "left"),
    ]:
        haut.text(pd.Timestamp(date), 1.01, libelle, transform=haut.get_xaxis_transform(),
                  ha=alignement, va="bottom", fontsize=7.5, color=TEXTE_2)
    milieu_f = pd.Timestamp(DATE_FERMETURE_FRONTIERE) + (
        pd.Timestamp(DATE_REOUVERTURE) - pd.Timestamp(DATE_FERMETURE_FRONTIERE)) / 2
    haut.text(milieu_f, 1.01, "Frontière\nfermée", transform=haut.get_xaxis_transform(),
              ha="center", va="bottom", fontsize=7.5, color=TEXTE_2)

    # Bas : écart de Fnideq face aux écarts des placebos.
    bas.set_facecolor("#fcfcfb")
    contexte(bas)
    for i, ecart in enumerate(placebos.values()):
        bas.plot(milieu_trimestre(ecart.index), ecart, color=GRIS, lw=0.9, alpha=0.55,
                 zorder=2, label=f"Placebos : les {len(placebos)} donneuses" if i == 0 else None)
    bas.plot(x, traj["ecart"], color=BLEU, lw=2, zorder=4)
    bas.annotate("Fnideq", (x[-1], traj["ecart"].iloc[-1]),
                 xytext=(x[-1] + pd.Timedelta(days=60), traj["ecart"].iloc[-1]),
                 textcoords="data", va="center", fontsize=8.5, color=TEXTE,
                 annotation_clip=False)
    bas.axhline(0, color=TEXTE_2, lw=0.6, zorder=1)
    bas.set_ylabel("Écart observé − synthétique\n(points d'indice)", color=TEXTE_2, fontsize=9)
    bas.xaxis.set_major_locator(mdates.YearLocator())
    bas.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    # L'axe s'arrête à la fin de la dernière année de données (pas de graduation vide).
    bas.set_xlim(right=pd.Timestamp(f"{traj.index.max().year}-12-31"))

    poignees = haut.get_legend_handles_labels()[0] + bas.get_legend_handles_labels()[0]
    libelles = haut.get_legend_handles_labels()[1] + bas.get_legend_handles_labels()[1]
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.47, 0.035),
               ncol=3, fontsize=8, frameon=False, handlelength=1.8, columnspacing=1.4)

    fig.text(0.08, 0.955, textes["titre"], fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.08, 0.92,
             f"Écart moyen depuis 2019T4 : {fr(resume['ecart'], 1, True)} points "
             f"({fr(resume['ecart_pct'], 0, True)} %). Rang sur {resume['n']} : "
             f"{resume['rang']} au test bilatéral (p = {fr(resume['p'], 3)}), "
             f"{resume['rang_u']} au test unilatéral (p = {fr(resume['p_u'], 3)}).",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.08, 0.01, textes["source"], fontsize=7, color=TEXTE_2)
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, facecolor=fig.get_facecolor())
    plt.close(fig)


# --- Programme principal -----------------------------------------------------

def ecrire(df: pd.DataFrame, nom: str) -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLES_DIR / nom, index=False, encoding="utf-8", lineterminator="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Contrôle synthétique et placebos")
    parser.add_argument("--exclure", nargs="*", default=[],
                        help="donneuses à retirer (test de robustesse)")
    parser.add_argument("--donneuses", choices=["base", "elargies"], default="base",
                        help="base : les 15 donneuses de D4 ; elargies : la règle de D15")
    parser.add_argument("--indicateur", choices=INDICATEURS, default="viirs",
                        help="viirs : lumières nocturnes ; bam_depots / bam_credits : "
                             "Bank Al-Maghrib, avec les donneuses de la règle de D16")
    parser.add_argument("--sans-mois", nargs="*", type=int, default=[], metavar="MOIS",
                        help="mois calendaires retirés avant la moyenne trimestrielle (D28), ex. 6 ou 6 7 8 9")
    parser.add_argument("--fin", metavar="AAAAQn", help="dernier trimestre gardé (D28), ex. 2026Q2")
    args = parser.parse_args()
    mois_exclus = frozenset(args.sans_mois)
    if not mois_exclus <= set(range(1, 13)):
        parser.error("--sans-mois attend des mois de 1 à 12")

    if args.indicateur != "viirs" and args.donneuses == "elargies":
        parser.error("avec Bank Al-Maghrib (D16), Black Marble (D18, D33) ou Kalman (D19), les "
                     "donneuses sont fixées par la décision : ne pas ajouter --donneuses")
    if args.indicateur == "viirs":
        trim, donneuses = (charger_elargi(mois_exclus) if args.donneuses == "elargies"
                           else charger_trimestriel(mois_exclus=mois_exclus))
    elif args.indicateur == "bm_gee_elargi":
        trim, donneuses = charger_elargi(mois_exclus, INDICE_BM_GEE_CSV, INDICE_BM_GEE_ELARGI_CSV)
    elif args.indicateur == "pop_elargi":
        trim, donneuses = charger_elargi(mois_exclus, INDICE_POP_CSV, INDICE_POP_ELARGI_CSV)
    else:
        chemin, colonne = INDICATEURS[args.indicateur]
        trim, donneuses = charger_trimestriel(chemin, statut="donneuse", colonne=colonne,
                                              mois_exclus=mois_exclus)
    if args.fin:
        trim = trim[trim["trimestre"] <= pd.Period(args.fin, freq="Q")].reset_index(drop=True)
    inconnues = [n for n in args.exclure if n not in donneuses]
    if inconnues:
        parser.error(f"pas des donneuses : {inconnues}. Donneuses : {donneuses}")
    donneuses = [d for d in donneuses if d not in args.exclure]
    fin_nom = ("_elargi" if args.donneuses == "elargies" else "") + suffixe(args.exclure)
    if args.indicateur != "viirs":
        fin_nom = f"_{args.indicateur}" + fin_nom
    textes = dict(TEXTES[args.indicateur])
    if mois_exclus:
        fin_nom += "_sans-mois-" + "-".join(str(m) for m in sorted(mois_exclus))
        textes["titre"] += f" (sans les mois {', '.join(str(m) for m in sorted(mois_exclus))})"
    if args.fin:
        fin_nom += f"_fin-{args.fin.replace('Q', 'T')}"
        textes["titre"] += f" (jusqu'en {args.fin.replace('Q', 'T')})"
    figure = FIGURES_DIR / f"02_controle_synthetique_fnideq{fin_nom}.png"
    print(f"{trim['commune'].nunique()} communes, {trim['trimestre'].nunique()} trimestres, "
          f"{len(donneuses)} donneuses, début du traitement : {DEBUT}\n")

    # 1. Communes traitées.
    poids, trajectoires, ratios = [], [], {}
    for traitee in TRAITEES:
        w, traj = ajuster(trim, traitee, donneuses, DEBUT)
        poids.append(w.rename_axis("donneuse").reset_index().assign(traitee=traitee))
        trajectoires.append(traj.rename_axis("trimestre").reset_index().assign(commune=traitee))
        ratios[traitee] = rmspe(traj["ecart"], DEBUT) + (ecart_moyen(traj["ecart"], DEBUT),)
        print(f"{traitee} : ajusté (RMSPE avant = {ratios[traitee][0]:.2f} points)")

    # 2. Placebos dans l'espace.
    placebos, lignes = {}, []
    for i, d in enumerate(donneuses, 1):
        autres = [c for c in donneuses if c != d]
        _, traj = ajuster(trim, d, autres, DEBUT)
        placebos[d] = traj["ecart"]
        pre, post, ratio = rmspe(traj["ecart"], DEBUT)
        moyen = ecart_moyen(traj["ecart"], DEBUT)
        lignes.append({"commune": d, "type": "placebo", "rmspe_avant": pre,
                       "rmspe_apres": post, "ratio": ratio, "ecart_moyen_apres": moyen,
                       "ecart_standardise": moyen / pre})
        print(f"  placebo {i:2d}/{len(donneuses)} : {d}")
    ratios_placebos = np.array([l["ratio"] for l in lignes])
    standardises_placebos = np.array([l["ecart_standardise"] for l in lignes])
    n_unites = len(donneuses) + 1
    for traitee, (pre, post, ratio, moyen) in ratios.items():
        # Test bilatéral : ratio RMSPE après/avant, grand = écart inhabituel (hausse ou baisse).
        rang = 1 + int((ratios_placebos >= ratio).sum())
        # Test unilatéral (H1 prédit une baisse) : écart moyen après ÷ RMSPE avant,
        # très négatif = baisse nette après un bon ajustement.
        standardise = moyen / pre
        rang_u = 1 + int((standardises_placebos <= standardise).sum())
        lignes.append({"commune": traitee, "type": "traitee", "rmspe_avant": pre,
                       "rmspe_apres": post, "ratio": ratio, "rang": rang,
                       "p_valeur": rang / n_unites, "ecart_moyen_apres": moyen,
                       "ecart_standardise": standardise, "rang_unilateral": rang_u,
                       "p_unilateral": rang_u / n_unites})

    # 3. Placebo dans le temps (Fnideq, faux traitement en 2017T4).
    _, faux = ajuster(trim, "Fnideq", donneuses, FAUX_DEBUT, fin=DEBUT - 1)
    pre, post, ratio = rmspe(faux["ecart"], FAUX_DEBUT)
    moyen = ecart_moyen(faux["ecart"], FAUX_DEBUT)
    lignes.append({"commune": "Fnideq", "type": f"placebo_temps_{FAUX_DEBUT}",
                   "rmspe_avant": pre, "rmspe_apres": post, "ratio": ratio,
                   "ecart_moyen_apres": moyen, "ecart_standardise": moyen / pre})

    # 4. Écart moyen par phase.
    traj_tout = pd.concat(trajectoires, ignore_index=True)
    traj_tout["phase"] = traj_tout["trimestre"].map(phase)
    phases = traj_tout.groupby(["commune", "phase"], as_index=False)[
        ["observe", "synthetique", "ecart"]].mean()
    phases["ecart_pct"] = 100 * phases["ecart"] / phases["synthetique"]

    # 5. Sorties.
    poids_df = pd.concat(poids, ignore_index=True)[["traitee", "donneuse", "poids"]]
    traj_tout["trimestre"] = traj_tout["trimestre"].astype(str)
    placebos_df = pd.DataFrame(lignes)
    ecrire(poids_df.round(4), f"sc_poids{fin_nom}.csv")
    ecrire(traj_tout[["commune", "trimestre", "phase", "observe", "synthetique", "ecart"]].round(4),
           f"sc_trajectoires{fin_nom}.csv")
    ecrire(phases.round(2), f"sc_phases{fin_nom}.csv")
    ecrire(placebos_df.round(4), f"sc_placebos{fin_nom}.csv")
    ecarts_placebos = pd.DataFrame(placebos)
    ecarts_placebos.index = ecarts_placebos.index.astype(str)
    ecrire(ecarts_placebos.rename_axis("trimestre").round(4).reset_index(),
           f"sc_placebos_ecarts{fin_nom}.csv")

    fn = traj_tout[(traj_tout["commune"] == "Fnideq")].set_index(
        pd.PeriodIndex(traj_tout.loc[traj_tout["commune"] == "Fnideq", "trimestre"], freq="Q"))
    apres = fn[fn.index >= DEBUT]
    ligne_fn = placebos_df[(placebos_df["commune"] == "Fnideq") & (placebos_df["type"] == "traitee")].iloc[0]
    resume = {"ecart": apres["ecart"].mean(),
              "ecart_pct": 100 * apres["ecart"].mean() / apres["synthetique"].mean(),
              "ratio": ligne_fn["ratio"], "rang": int(ligne_fn["rang"]), "p": ligne_fn["p_valeur"],
              "rang_u": int(ligne_fn["rang_unilateral"]), "p_u": ligne_fn["p_unilateral"],
              "n": n_unites}
    tracer(fn[["observe", "synthetique", "ecart"]], placebos, resume, figure, textes)

    # 6. Résumé console.
    print("\nPoids des donneuses (> 1 %) :")
    print(poids_df[poids_df["poids"] > 0.01].pivot(index="donneuse", columns="traitee",
                                                     values="poids").fillna(0).round(3).to_string())
    print("\nÉcart moyen par phase (points d'indice, et % de la synthétique) :")
    print(phases.pivot(index="phase", columns="commune", values="ecart").round(1).to_string())
    print(phases.pivot(index="phase", columns="commune", values="ecart_pct").round(1).to_string())
    print("\nInférence (bilatéral : ratio RMSPE ; unilatéral : écart moyen ÷ RMSPE avant) :")
    colonnes = ["commune", "type", "rmspe_avant", "ratio", "rang", "p_valeur",
                "ecart_standardise", "rang_unilateral", "p_unilateral"]
    print(placebos_df.loc[placebos_df["type"] != "placebo", colonnes].round(3)
          .to_string(index=False))
    print(f"\nFigure : {figure}\nTables : {TABLES_DIR}")


if __name__ == "__main__":
    main()
