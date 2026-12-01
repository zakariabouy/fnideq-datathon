"""Historique d'OpenStreetMap : Fnideq, M'diq et Martil face aux 20 donneuses de D15 (D52, descriptif).

Règle : docs/DECISIONS.md, D52 et son amendement du 30/11/2026. Une description, sans test : le nombre
d'objets cartographiés dépend d'abord des contributeurs (campagnes, imports), pas de l'économie.

- par commune : nombre d'objets au 1er janvier 2019 et au 1er juillet 2026, et sa croissance ;
- courbe des trois traitées face à la médiane des donneuses, en indice (base 100 = 1er janvier 2019).
  Les communes à moins de 10 objets en 2019 n'entrent pas dans la médiane (indice sans base stable).

Entrée  : data/raw/osm/osm_historique_communes.csv (src.collect.osm_historique)
Sorties : reports/tables/osm_historique.csv, reports/figures/25_osm_historique.png
Usage   : python -m src.viz.osm_historique
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import FIGURES_DIR, OSM_HISTORIQUE_CSV, TABLES_DIR

TRAITEES = {"Fnideq": "#2a78d6", "M'diq": "#eb6834", "Martil": "#1f9e74"}
MESURES = {"batiments": "Bâtiments", "commerces_services": "Commerces et services"}
BASE, FIN = "2019-01-01", "2026-07-01"
BASE_MIN = 10
FIGURE = FIGURES_DIR / "25_osm_historique.png"
GRIS, TEXTE, TEXTE_2 = "#52514e", "#0b0b0b", "#52514e"


def main() -> None:
    d = pd.read_csv(OSM_HISTORIQUE_CSV)
    t = d.pivot_table(index=["mesure", "commune"], columns="date", values="nombre")
    table = pd.DataFrame({"objets_2019": t[BASE], "objets_2026": t[FIN]}).reset_index()
    table["croissance_pct"] = np.where(table["objets_2019"] >= BASE_MIN,
                                       100 * (table["objets_2026"] / table["objets_2019"] - 1), np.nan)
    table["statut"] = np.where(table["commune"].isin(TRAITEES), "traitee", "donneuse_d15")
    table["rang_croissance"] = (table.groupby("mesure")["croissance_pct"]
                                .rank(ascending=False, method="min").astype("Int64"))
    table["n_classees"] = table.groupby("mesure")["croissance_pct"].transform("count")
    table = table.sort_values(["mesure", "croissance_pct"], ascending=[True, False])
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    table.round(1).to_csv(TABLES_DIR / "osm_historique.csv", index=False, encoding="utf-8", lineterminator="\n")

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    for ax, (mesure, titre) in zip(axes, MESURES.items()):
        s = t.loc[mesure]
        stable = s[s[BASE] >= BASE_MIN]
        indice = 100 * stable.div(stable[BASE], axis=0)
        x = pd.to_datetime(indice.columns)
        don = indice.drop(index=[c for c in TRAITEES if c in indice.index])
        ax.set_facecolor("#fcfcfb")
        ax.fill_between(x, don.quantile(0.25), don.quantile(0.75), color="#d9d8d4", lw=0,
                        label="Donneuses, quartiles")
        ax.plot(x, don.median(), color=GRIS, lw=1.8, ls=(0, (4, 2)), label=f"Médiane des {len(don)} donneuses")
        for c, couleur in TRAITEES.items():
            if c in indice.index:
                ax.plot(x, indice.loc[c], color=couleur, lw=2 if c == "Fnideq" else 1.3, label=c)
        ax.set_yscale("log")
        ax.axhline(100, color=TEXTE_2, lw=0.6)
        ax.axvline(pd.Timestamp("2019-10-01"), color=TEXTE_2, lw=0.7, ls=(0, (3, 3)))
        ax.set_title(titre, fontsize=10, color=TEXTE, loc="left")
        ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
        ax.grid(axis="y", color="#e4e3df", lw=0.6)
        for cote in ax.spines.values():
            cote.set_visible(False)
    axes[0].set_ylabel("Objets cartographiés, base 100 = janvier 2019\n(échelle logarithmique)",
                       color=TEXTE_2, fontsize=9)
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0.01, 0.97, "OpenStreetMap : la carte de Fnideq s'enrichit, comme ailleurs",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.01, 0.925, "Le nombre d'objets suit les campagnes de cartographie, pas l'économie : description "
             "seulement.", fontsize=8.5, color=TEXTE_2)
    fig.text(0.01, 0.01, "Source : © contributeurs d'OpenStreetMap (ODbL), historique Overpass, 1er janvier "
             "2014-2026 et 1er juillet 2026 ; calculs de l'équipe (D52).", fontsize=7, color=TEXTE_2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.9))
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    pd.set_option("display.width", 200)
    print(table[table["statut"] == "traitee"].round(1).to_string(index=False))
    med = table[table["statut"] == "donneuse_d15"].groupby("mesure")["croissance_pct"].median().round(1)
    print("Médiane de croissance des donneuses :", med.to_dict())
    print(f"-> {TABLES_DIR / 'osm_historique.csv'}\n-> {FIGURE}")


if __name__ == "__main__":
    main()
