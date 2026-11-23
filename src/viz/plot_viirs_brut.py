"""Première courbe : lumières nocturnes des communes traitées vs donneuses.

Figure descriptive pour la mi-parcours, PAS le résultat causal : la série n'est
pas encore validée contre le RGPH, et la STL viendra dans src/clean.

Calcul :
1. Variable sol_masque (somme des radiances sur les pixels éclairés).
2. Mois écarté si plus de 50 % des pixels éclairés n'ont aucune observation
   (interpolé pour la courbe si le trou fait au plus 2 mois).
3. Indice corrigé de la saisonnalité : chaque mois est divisé par la moyenne du
   MÊME mois calendaire sur 2014-2018 de la commune (x 100). Un novembre est
   comparé aux novembres d'avant le choc, un août aux mois d'août.
4. Moyenne mobile centrée sur 3 mois pour réduire le bruit. Une fenêtre courte
   ne décale une rupture que d'un mois au plus ; une fenêtre de 12 mois
   l'avançait visuellement d'environ 6 mois (voir DECISIONS.md, D7).
5. Donneuses résumées par leur médiane et leur intervalle interquartile.

Usage (depuis la racine du repo) :
    python -m src.viz.plot_viirs_brut
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from src.config import (
    DATE_FERMETURE_FRONTIERE,
    DATE_FIN_CONTREBANDE,
    DATE_REOUVERTURE,
    DATE_ZAE,
    FIGURES_DIR,
    VIIRS_CSV,
)

SEUIL_SANS_OBS = 0.5
BASE = ("2014-01", "2018-12")
FENETRE_LISSAGE = 3  # mois
TRAITEES = ["Fnideq", "M'diq", "Martil"]
# Palette catégorielle validée (daltonisme) : bleu, orange, aqua.
COULEURS = {"Fnideq": "#2a78d6", "M'diq": "#eb6834", "Martil": "#1baf7a"}
GRIS = "#8a8984"
TEXTE = "#0b0b0b"
TEXTE_2 = "#52514e"

PHASES = {
    "1. Avant (2014-01 à fin contrebande)": ("2014-01", DATE_FIN_CONTREBANDE),
    "2. Fin contrebande, frontière ouverte": (DATE_FIN_CONTREBANDE, DATE_FERMETURE_FRONTIERE),
    "3. Frontière fermée": (DATE_FERMETURE_FRONTIERE, DATE_REOUVERTURE),
    "4. Réouverture + zone d'activités": (DATE_REOUVERTURE, "2100-01"),
}


def indices(chemin: Path) -> tuple[pd.DataFrame, list[str]]:
    """Indice corrigé de la saisonnalité : 100 = moyenne du même mois sur 2014-2018."""
    df = pd.read_csv(chemin)
    df.loc[df["part_sans_obs"] > SEUIL_SANS_OBS, "sol_masque"] = float("nan")
    df["mois"] = pd.to_datetime(df["mois"])
    large = df.pivot(index="mois", columns="commune", values="sol_masque").sort_index()
    base = large.loc[BASE[0]:BASE[1]]
    profil = base.groupby(base.index.month).mean()  # 12 lignes : janvier ... décembre
    reference = profil.reindex(large.index.month)
    reference.index = large.index
    donneuses = sorted(df.loc[df["statut"] == "donneuse", "commune"].unique())
    return 100 * large / reference, donneuses


def resume_phases(indice: pd.DataFrame, donneuses: list[str]) -> pd.DataFrame:
    """Indice moyen (corrigé de la saisonnalité, non lissé) par phase : traitées + médiane des donneuses."""
    tableau = indice[TRAITEES].copy()
    tableau["Médiane donneuses"] = indice[donneuses].median(axis=1)
    lignes = {}
    for nom, (debut, fin) in PHASES.items():
        masque = (tableau.index >= debut) & (tableau.index < fin)
        lignes[nom] = tableau[masque].mean()
    return pd.DataFrame(lignes).T.round(1)


def etiquettes_sans_chevauchement(y: dict[str, float], ecart: float) -> dict[str, float]:
    """Écarte verticalement les étiquettes de fin de courbe d'au moins `ecart`."""
    ordre = sorted(y, key=y.get)
    pos = {}
    for nom in ordre:
        pos[nom] = y[nom]
        precedents = [pos[n] for n in pos if n != nom]
        if precedents and pos[nom] - max(precedents) < ecart:
            pos[nom] = max(precedents) + ecart
    return pos


def tracer(indice: pd.DataFrame, donneuses: list[str], sortie: Path) -> None:
    # Un ou deux mois isolés écartés (pas d'observation) sont interpolés pour ne pas
    # couper la courbe. Fenêtre centrée complète uniquement (pas de demi-fenêtre
    # au premier et au dernier mois).
    bouche = indice.interpolate(limit=2, limit_area="inside")
    lisse = bouche.rolling(FENETRE_LISSAGE, center=True, min_periods=FENETRE_LISSAGE).mean()
    don = lisse[donneuses]
    q25, med, q75 = don.quantile(0.25, axis=1), don.median(axis=1), don.quantile(0.75, axis=1)

    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.08, right=0.9, top=0.8, bottom=0.17)

    # Contexte : frontière fermée (bande grise), étiquetée en son centre.
    debut_f, fin_f = pd.Timestamp(DATE_FERMETURE_FRONTIERE), pd.Timestamp(DATE_REOUVERTURE)
    ax.axvspan(debut_f, fin_f, color="#f0efec", zorder=0)
    ax.text(debut_f + (fin_f - debut_f) / 2, 1.01, "Frontière\nfermée",
            transform=ax.get_xaxis_transform(), ha="center", va="bottom",
            fontsize=7.5, color=TEXTE_2)
    for date, libelle, alignement in [
        (DATE_FIN_CONTREBANDE, "Fin de la\ncontrebande", "right"),
        (DATE_ZAE, "Zone d'activités\n+ réouverture", "left"),
    ]:
        ax.axvline(pd.Timestamp(date), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)), zorder=1)
        ax.text(pd.Timestamp(date), 1.01, libelle, transform=ax.get_xaxis_transform(),
                ha=alignement, va="bottom", fontsize=7.5, color=TEXTE_2)

    ax.fill_between(med.index, q25, q75, color=GRIS, alpha=0.22, lw=0, zorder=2,
                    label=f"Donneuses ({len(donneuses)}) : écart interquartile")
    ax.plot(med.index, med, color=GRIS, lw=2, zorder=3, label="Donneuses : médiane")
    fins = {}
    for commune in TRAITEES:
        ax.plot(lisse.index, lisse[commune], color=COULEURS[commune], lw=2, zorder=4,
                label=commune)
        serie = lisse[commune].dropna()
        if not serie.empty:
            fins[commune] = (serie.index[-1], serie.iloc[-1])

    # Étiquettes directes en bout de courbe, écartées pour ne pas se chevaucher.
    bas, haut = ax.get_ylim()
    pos = etiquettes_sans_chevauchement({c: v[1] for c, v in fins.items()},
                                        ecart=0.045 * (haut - bas))
    for commune, (x, y) in fins.items():
        ax.annotate(commune, (x, y), xytext=(x + pd.Timedelta(days=60), pos[commune]),
                    textcoords="data", va="center", fontsize=8.5, color=TEXTE,
                    annotation_clip=False)

    # L'axe s'arrête à la fin de la dernière année de données (pas de graduation vide).
    ax.set_xlim(right=pd.Timestamp(f"{indice.index.max().year}-12-31"))
    ax.axhline(100, color=TEXTE_2, lw=0.6, zorder=1)
    ax.set_ylabel("Indice (100 = même mois, moyenne 2014-2018)", color=TEXTE_2, fontsize=9)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color("#c9c8c3")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), fontsize=8, frameon=False,
              ncol=5, handlelength=1.6, columnspacing=1.4)

    fig.text(0.08, 0.955, "Lumières nocturnes : communes de M'diq-Fnideq et communes "
             "côtières comparables", fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.08, 0.915, "Chaque mois comparé au même mois de 2014-2018 (saisonnalité retirée), "
             f"lissé sur {FENETRE_LISSAGE} mois. Figure descriptive, pas un effet causal.",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.08, 0.02, "Source : NOAA VIIRS DNB mensuel (VCMSLCFG) via Google Earth Engine ; "
             "limites communales GADM 4.1 ; calculs de l'équipe.", fontsize=7, color=TEXTE_2)

    sortie.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sortie, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Courbe VIIRS brute traitées vs donneuses")
    parser.add_argument("--entree", type=Path, default=VIIRS_CSV)
    parser.add_argument("--sortie", type=Path,
                        default=FIGURES_DIR / "01_viirs_brut_traitees_vs_donneuses.png")
    args = parser.parse_args()

    indice, donneuses = indices(args.entree)
    tracer(indice, donneuses, args.sortie)
    print(resume_phases(indice, donneuses).to_string())
    print(f"\nFigure : {args.sortie}")


if __name__ == "__main__":
    main()
