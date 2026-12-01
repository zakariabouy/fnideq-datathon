"""Attention portée aux villes : consultations mensuelles de Wikipédia (D46 ; tâche 25, descriptif).

Vues d'une ville = somme de ses articles en français, arabe, anglais et espagnol.
Indice base 100 = moyenne de 2016 à 2018 ; moyenne glissante sur 3 mois.

Entrée  : data/raw/wikipedia/wikipedia_vues_mensuelles.csv (src.collect.wikipedia)
Sorties : reports/tables/wikipedia_indice.csv, reports/figures/23_attention_wikipedia.png.
Usage   : python -m src.viz.attention_wikipedia
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.config import FIGURES_DIR, TABLES_DIR, WIKIPEDIA_CSV

COMPARAISON = ["Larache", "Assilah", "Al Hoceima", "Essaouira", "El Jadida"]
SUIVIES = {"Fnideq": "#2a78d6", "M'diq": "#eb6834", "Martil": "#1f9e74", "Tétouan": "#8a5cf6"}
EVENEMENTS = [("2019-10", "Fin des porteurs"), ("2020-03", "Fermeture"), ("2021-05", "Mai 2021"),
              ("2022-05", "Réouverture")]
FIGURE = FIGURES_DIR / "23_attention_wikipedia.png"
GRIS, TEXTE, TEXTE_2 = "#52514e", "#0b0b0b", "#52514e"


def indice() -> pd.DataFrame:
    d = pd.read_csv(WIKIPEDIA_CSV)
    v = d.groupby(["ville", "mois"])["vues"].sum().unstack("ville")
    v.index = pd.PeriodIndex(v.index, freq="M")
    base = v[(v.index.year >= 2016) & (v.index.year <= 2018)].mean()
    i = 100 * v / base
    i["Moyenne des 5 villes de comparaison"] = i[COMPARAISON].mean(axis=1)
    return i


def main() -> None:
    i = indice()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    sortie = i.round(2).copy()
    sortie.index = sortie.index.astype(str)
    sortie.rename_axis("mois").reset_index().to_csv(TABLES_DIR / "wikipedia_indice.csv", index=False,
                                                    encoding="utf-8", lineterminator="\n")
    lisse = i.rolling(3, min_periods=3).mean()
    x = lisse.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.08, right=0.79, top=0.76, bottom=0.12)
    ax.plot(x, lisse["Moyenne des 5 villes de comparaison"], color=GRIS, lw=1.8, ls=(0, (4, 2)),
            label="Moyenne de 5 villes\ndu littoral (comparaison)")
    for ville, couleur in SUIVIES.items():
        ax.plot(x, lisse[ville], color=couleur, lw=2 if ville == "Fnideq" else 1.3, label=ville)
    ax.axhline(100, color=TEXTE_2, lw=0.6)
    for k, (mois, texte) in enumerate(EVENEMENTS):
        t = pd.Period(mois, "M").to_timestamp()
        ax.axvline(t, color=TEXTE_2, lw=0.7, ls=(0, (3, 3)))
        # Hauteurs alternées : les deux premiers événements ne sont qu'à 5 mois d'écart.
        ax.text(t, 1.01 + 0.05 * (k % 2), " " + texte, transform=ax.get_xaxis_transform(), fontsize=7,
                color=TEXTE_2, va="bottom")
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.set_ylabel("Consultations, base 100 = 2016-2018\n(moyenne glissante sur 3 mois)", color=TEXTE_2, fontsize=9)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    fig.text(0.08, 0.93, "L'attention portée aux villes : consultations des articles de Wikipédia",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.08, 0.865, "Articles en français, arabe, anglais et espagnol, additionnés. "
             "L'attention n'est pas l'activité : une crise fait lire un article.", fontsize=8.5, color=TEXTE_2)
    fig.text(0.08, 0.02, "Source : Wikimedia, API des consultations (vues des utilisateurs, tous accès) ; "
             "calculs de l'équipe (D46).", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)
    annuel = i.groupby(i.index.year).mean().round(0)
    print(annuel[list(SUIVIES) + ["Moyenne des 5 villes de comparaison"]].to_string())
    print("\nMois le plus consulté de Fnideq :", i["Fnideq"].idxmax(), round(i["Fnideq"].max()))


if __name__ == "__main__":
    main()
