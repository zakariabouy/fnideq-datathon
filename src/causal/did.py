"""Différence-de-différences et étude d'événement : lumières et dépôts bancaires (D17).

Entrées : data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv (lumières,
          traitées et 20 donneuses de D15), data/processed/indice_bam.csv (dépôts,
          15 donneuses de D16)
Sorties : reports/tables/did_effets.csv, did_placebos.csv, did_evenements.csv
          reports/figures/05_did_etude_evenement_fnideq.png

Méthode (docs/DECISIONS.md, D17), au pas trimestriel :
- Pour une commune traitée face à toutes les donneuses :
  ln(indice) = effet commune + effet trimestre + β × (traitée × après 2019T4) + erreur.
  Effet en % : 100 × (e^β − 1). Variante : un β par phase de D8.
- Écarts-types groupés par commune, à titre indicatif seulement : avec une seule
  commune traitée, ils sous-estiment l'incertitude (Conley et Taber, 2011).
- Test retenu, par permutation : chaque donneuse est traitée à tort, face aux autres
  donneuses. p unilatéral = (1 + nombre de placebos dont le β est au moins aussi
  négatif) ÷ nombre d'unités.
- Étude d'événement : écart ln(traitée) − moyenne des ln(donneuses), trimestre par
  trimestre, moins sa valeur en 2019T3. Sur un panel cylindré, c'est exactement le
  coefficient de la régression à effets fixes avec une indicatrice par trimestre.
- Tendance d'avant : pente de cet écart avant 2019T4, en % par an, comparée à
  celle des placebos (rang de sa valeur absolue).

Usage (depuis la racine du repo) :
    python -m src.causal.did
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from src.causal.controle_synthetique import (
    BLEU,
    DEBUT,
    GRIS,
    TEXTE,
    TEXTE_2,
    TRAITEES,
    charger_elargi,
    charger_trimestriel,
    contexte,
    ecrire,
    fr,
    milieu_trimestre,
    phase,
)
from src.config import FIGURES_DIR, INDICE_BAM_CSV

REFERENCE = DEBUT - 1  # 2019T3, dernier trimestre avant le choc
PHASES_APRES = ["2. Fin contrebande, frontière ouverte", "3. Frontière fermée",
                "4. Réouverture + zone d'activités"]
LIBELLES = {"viirs": "Lumières nocturnes (VIIRS, 20 donneuses de D15)",
            "bam_depots": "Dépôts bancaires (Bank Al-Maghrib, 15 donneuses de D16)"}
FIGURE = FIGURES_DIR / "05_did_etude_evenement_fnideq.png"


# --- Données -------------------------------------------------------------------

def charger(indicateur: str) -> tuple[pd.DataFrame, list[str]]:
    """Panel trimestriel (commune, trimestre, ln de l'indice) et liste des donneuses."""
    if indicateur == "viirs":
        trim, donneuses = charger_elargi()
    else:
        trim, donneuses = charger_trimestriel(INDICE_BAM_CSV, statut="donneuse",
                                              colonne="indice_depots")
    trim = trim[trim["commune"].isin(TRAITEES + donneuses)].copy()
    trim["y"] = np.log(trim["indice"])
    # Panel cylindré : chaque commune doit avoir les mêmes trimestres.
    n = trim.groupby("commune")["trimestre"].nunique()
    if n.nunique() != 1:
        raise ValueError(f"Panel non cylindré pour {indicateur} : {n.to_dict()}")
    return trim[["commune", "trimestre", "y"]], donneuses


def ecart(panel: pd.DataFrame, traitee: str, temoins: list[str]) -> pd.Series:
    """ln(traitée) − moyenne des ln(témoins), par trimestre."""
    large = panel.pivot(index="trimestre", columns="commune", values="y").sort_index()
    return large[traitee] - large[temoins].mean(axis=1)


# --- Estimations ---------------------------------------------------------------

def regression(panel: pd.DataFrame, traitee: str, temoins: list[str]) -> dict:
    """β (après 2019T4) et β par phase, avec écarts-types groupés par commune."""
    d = panel[panel["commune"].isin([traitee, *temoins])].copy()
    d["t"] = d["trimestre"].astype(str)
    traite = d["commune"].eq(traitee)
    d["apres"] = (traite & (d["trimestre"] >= DEBUT)).astype(float)
    phases = d["trimestre"].map(phase)
    for i, p in enumerate(PHASES_APRES, 2):
        d[f"phase{i}"] = (traite & phases.eq(p)).astype(float)
    groupes = pd.factorize(d["commune"])[0]
    sortie = {}
    for nom, formule in [("apres", "y ~ apres + C(commune) + C(t)"),
                         ("phases", "y ~ phase2 + phase3 + phase4 + C(commune) + C(t)")]:
        m = smf.ols(formule, data=d).fit(cov_type="cluster", cov_kwds={"groups": groupes})
        termes = ["apres"] if nom == "apres" else ["phase2", "phase3", "phase4"]
        for terme in termes:
            bas, haut = m.conf_int().loc[terme]
            sortie[terme] = (m.params[terme], bas, haut)
    return sortie


def beta_rapide(gap: pd.Series) -> float:
    """β de la DiD sur un panel cylindré : moyenne de l'écart après − moyenne avant."""
    return float(gap[gap.index >= DEBUT].mean() - gap[gap.index < DEBUT].mean())


def pente_avant(gap: pd.Series) -> float:
    """Pente de l'écart avant le choc, en % par an (approximation log)."""
    avant = gap[gap.index < DEBUT]
    annees = np.array([t.year + (t.quarter - 1) / 4 for t in avant.index])
    return float(100 * np.polyfit(annees, avant.to_numpy(), 1)[0])


def pct(beta: float) -> float:
    return 100 * (np.exp(beta) - 1)


def analyser(indicateur: str, panel: pd.DataFrame | None = None,
             donneuses: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """DiD, placebos et étude d'événement. Un panel déjà construit (commune, trimestre,
    y = ln de l'indice) peut être passé directement : c'est ce que fait src.causal.bati (D21)."""
    if panel is None:
        panel, donneuses = charger(indicateur)
    n_unites = len(donneuses) + 1
    effets, placebos, evenements = [], [], []

    # Placebos : chaque donneuse traitée à tort, face aux autres donneuses.
    for d in donneuses:
        autres = [c for c in donneuses if c != d]
        gap = ecart(panel, d, autres)
        placebos.append({"indicateur": indicateur, "commune": d, "beta_log": beta_rapide(gap),
                         "effet_pct": pct(beta_rapide(gap)), "pente_avant_pct_an": pente_avant(gap)})
        evenements.append((gap - gap.loc[REFERENCE]).rename(d).to_frame().assign(type="placebo"))
    plac = pd.DataFrame(placebos)

    for traitee in TRAITEES:
        gap = ecart(panel, traitee, donneuses)
        reg = regression(panel, traitee, donneuses)
        beta = reg["apres"][0]
        if abs(beta - beta_rapide(gap)) > 1e-8:
            raise AssertionError(f"β de la régression ≠ calcul direct pour {traitee}")
        rang = 1 + int((plac["beta_log"] <= beta).sum())
        pente = pente_avant(gap)
        rang_pente = 1 + int((plac["pente_avant_pct_an"].abs() >= abs(pente)).sum())
        for terme, (b, bas, haut) in reg.items():
            effets.append({
                "indicateur": indicateur, "commune": traitee,
                "specification": "apres" if terme == "apres" else PHASES_APRES[int(terme[-1]) - 2],
                "beta_log": b, "effet_pct": pct(b),
                "ic95_bas_pct_indicatif": pct(bas), "ic95_haut_pct_indicatif": pct(haut),
                "rang_permutation": rang if terme == "apres" else None,
                "n_unites": n_unites,
                "p_permutation": rang / n_unites if terme == "apres" else None,
                "pente_avant_pct_an": pente if terme == "apres" else None,
                "rang_pente_avant": rang_pente if terme == "apres" else None,
            })
        evenements.append((gap - gap.loc[REFERENCE]).rename(traitee).to_frame().assign(type="traitee"))

    ev = []
    for e in evenements:
        commune = e.columns[0]
        ev.append(pd.DataFrame({"indicateur": indicateur, "commune": commune, "type": e["type"],
                                "trimestre": e.index.astype(str), "coef_log": e[commune].to_numpy(),
                                "coef_pct": pct(e[commune].to_numpy())}))
    return pd.DataFrame(effets), plac, pd.concat(ev, ignore_index=True)


# --- Figure --------------------------------------------------------------------

def tracer(evenements: pd.DataFrame, effets: pd.DataFrame, libelles: dict[str, str] = LIBELLES,
           figure=FIGURE, sources: str = "NOAA VIIRS, Bank Al-Maghrib") -> None:
    fig, axes = plt.subplots(2, 1, figsize=(10, 8.4), dpi=200, sharex=True)
    fig.patch.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.09, right=0.86, top=0.87, bottom=0.11, hspace=0.32)
    for ax, indicateur in zip(axes, libelles):
        ax.set_facecolor("#fcfcfb")
        contexte(ax)
        ev = evenements[evenements["indicateur"] == indicateur]
        for i, (commune, e) in enumerate(ev[ev["type"] == "placebo"].groupby("commune")):
            x = milieu_trimestre(pd.PeriodIndex(e["trimestre"], freq="Q"))
            ax.plot(x, e["coef_pct"], color=GRIS, lw=0.9, alpha=0.55, zorder=2,
                    label="Placebos : chaque donneuse traitée à tort" if i == 0 else None)
        fn = ev[ev["commune"] == "Fnideq"]
        x = milieu_trimestre(pd.PeriodIndex(fn["trimestre"], freq="Q"))
        ax.plot(x, fn["coef_pct"], color=BLEU, lw=2, marker="o", ms=2.5, zorder=4, label="Fnideq")
        ax.axhline(0, color=TEXTE_2, lw=0.6, zorder=1)
        ligne = effets[(effets["indicateur"] == indicateur) & (effets["commune"] == "Fnideq")
                       & (effets["specification"] == "apres")].iloc[0]
        ax.set_title(f"{libelles[indicateur]} : effet moyen {fr(ligne['effet_pct'], 0, True)} %, "
                     f"rang {int(ligne['rang_permutation'])} sur {int(ligne['n_unites'])} "
                     f"(p = {fr(ligne['p_permutation'], 3)})",
                     loc="left", fontsize=9, color=TEXTE)
        ax.set_ylabel("Écart à la moyenne des donneuses,\nrelatif à 2019T3 (%)", color=TEXTE_2, fontsize=8.5)
    axes[-1].xaxis.set_major_locator(mdates.YearLocator())
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    # L'axe s'arrête à la fin de la dernière année de données (pas de graduation vide).
    derniere = pd.PeriodIndex(evenements["trimestre"], freq="Q").max().year
    axes[-1].set_xlim(right=pd.Timestamp(f"{derniere}-12-31"))
    poignees, libelles = axes[0].get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.47, 0.035), ncol=2,
               fontsize=8, frameon=False)
    fig.text(0.09, 0.955, "Étude d'événement : Fnideq face à la moyenne des donneuses",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.09, 0.925, "Chaque point : écart en log entre Fnideq et la moyenne des donneuses, "
             "moins sa valeur au trimestre avant le choc (2019T3).", fontsize=8.5, color=TEXTE_2)
    fig.text(0.09, 0.01, f"Indices trimestriels corrigés de la saisonnalité. Sources : {sources} ; "
             "calculs de l'équipe (statsmodels).", fontsize=7, color=TEXTE_2)
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, facecolor=fig.get_facecolor())
    plt.close(fig)


# --- Programme principal -------------------------------------------------------

def main() -> None:
    resultats = [analyser(indicateur) for indicateur in LIBELLES]
    effets = pd.concat([r[0] for r in resultats], ignore_index=True)
    placebos = pd.concat([r[1] for r in resultats], ignore_index=True)
    evenements = pd.concat([r[2] for r in resultats], ignore_index=True)
    for df in (effets, placebos, evenements):
        for col in df.select_dtypes("float").columns:
            df[col] = df[col].round(4)
    for col in ("rang_permutation", "n_unites", "rang_pente_avant"):
        effets[col] = effets[col].astype("Int64")
    ecrire(effets, "did_effets.csv")
    ecrire(placebos, "did_placebos.csv")
    ecrire(evenements, "did_evenements.csv")
    tracer(evenements, effets)

    print("\nEffet moyen après 2019T4 (β en %, IC à 95 % indicatif, test par permutation) :")
    apres = effets[effets["specification"] == "apres"]
    print(apres[["indicateur", "commune", "effet_pct", "ic95_bas_pct_indicatif",
                 "ic95_haut_pct_indicatif", "rang_permutation", "n_unites", "p_permutation",
                 "pente_avant_pct_an", "rang_pente_avant"]].round(2).to_string(index=False))
    print("\nEffet par phase (%) :")
    par_phase = effets[effets["specification"] != "apres"]
    print(par_phase.pivot_table(index=["indicateur", "specification"], columns="commune",
                                values="effet_pct").round(1).to_string())
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
