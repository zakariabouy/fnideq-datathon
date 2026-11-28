"""Cartes des écarts : par commune (trois mesures) et pixel par pixel (D25).

Entrées : reports/tables/sc_phases_{elargi,bam_depots,kalman}.csv et sc_placebos_*.csv
          (contrôles synthétiques de D15, D16 et D19, relus sans recalcul)
          data/raw/viirs/viirs_pixels_traitees.csv (D21), data/processed/indice_mensuel_elargi.csv (D15)
          data/processed/communes.geojson, zones_activites.geojson
Sorties : reports/figures/13_carte_ecarts_communes.png
          reports/figures/14_carte_ecarts_pixels.png
          reports/tables/carte_ecarts_communes.csv

Carte 1 : écart à la synthétique pendant la phase 4 (depuis mai 2022), en % de la
synthétique, et rang au test unilatéral, pour Fnideq, M'diq et Martil.
Carte 2 : pour chaque pixel éclairé des quatre communes traitées, indice de D7,
ln(moyenne 2022-05..2026-09 ÷ moyenne 2014-01..2019-09), moins la médiane de la même
quantité chez les 20 donneuses de D15 (indice par commune). Descriptif : où la
lumière a le plus baissé, pas un effet causal par pixel.

Usage (depuis la racine du repo) :
    python -m src.viz.cartes_ecarts
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from shapely.geometry import LineString, box

from src.causal.controle_synthetique import BLEU, GRIS, TEXTE, TEXTE_2, ecrire, fr
from src.causal.halo import FRONTIERE_APPROX
from src.config import (
    COMMUNES_GEOJSON,
    FIGURES_DIR,
    INDICE_ELARGI_CSV,
    TABLES_DIR,
    VIIRS_PIXELS_CSV,
    ZONES_GEOJSON,
)

PHASE = "4. Réouverture + zone d'activités"
MESURES = {  # suffixe des tables -> titre du panneau
    "elargi": "Lumières nocturnes\n(contrôle synthétique, 20 donneuses, D15)",
    "bam_depots": "Dépôts bancaires\n(contrôle synthétique, 15 donneuses, D16)",
    "kalman": "Activité fusionnée lumières + dépôts\n(filtre de Kalman, 15 donneuses, D19)",
}
TRAITEES = ["Fnideq", "M'diq", "Martil"]
GRISES = ["Alliyene", "Tétouan Al Azhar", "Tétouan Sidi Al Mandri"]
AVANT = ("2014-01", "2019-09")
APRES = ("2022-05", "2026-09")
BASE = ("2014-01", "2018-12")
PIXEL_DEG = 15 / 3600
ORANGE = "#eb6834"
NEUTRE = "#e4e3df"
FOND = "#fcfcfb"
CMAP = LinearSegmentedColormap.from_list("ecart", [ORANGE, NEUTRE, BLEU])
FIGURE_COMMUNES = FIGURES_DIR / "13_carte_ecarts_communes.png"
FIGURE_PIXELS = FIGURES_DIR / "14_carte_ecarts_pixels.png"


def ecarts_communes() -> pd.DataFrame:
    lignes = []
    for suffixe in MESURES:
        phases = pd.read_csv(TABLES_DIR / f"sc_phases_{suffixe}.csv")
        placebos = pd.read_csv(TABLES_DIR / f"sc_placebos_{suffixe}.csv")
        n_unites = int((placebos["type"] == "placebo").sum()) + 1
        for commune in TRAITEES:
            ecart = phases.loc[(phases["commune"] == commune) & (phases["phase"] == PHASE), "ecart_pct"].iloc[0]
            t = placebos[(placebos["commune"] == commune) & (placebos["type"] == "traitee")].iloc[0]
            lignes.append({"mesure": suffixe, "commune": commune, "ecart_phase4_pct": ecart,
                           "rang_unilateral": int(t["rang_unilateral"]), "n_unites": n_unites,
                           "p_unilateral": t["p_unilateral"]})
    return pd.DataFrame(lignes)


def ecarts_pixels() -> gpd.GeoDataFrame:
    """Écart de chaque pixel à l'évolution médiane des donneuses (log)."""
    df = pd.read_csv(VIIRS_PIXELS_CSV)
    df["rad"] = df["avg_rad"].clip(lower=0).where(df["cf_cvg"] > 0)
    df["mois_cal"] = df["mois"].str[5:7]
    base = (df[df["mois"].between(*BASE)].groupby(["lon", "lat", "mois_cal"])["rad"].mean()
            .rename("reference").reset_index())
    df = df.merge(base, on=["lon", "lat", "mois_cal"], how="left")
    with np.errstate(divide="ignore", invalid="ignore"):
        df["indice"] = (df["rad"] / df["reference"]).replace([np.inf, -np.inf], np.nan)
    avant = df[df["mois"].between(*AVANT)].groupby(["commune", "lon", "lat"])["indice"].mean()
    apres = df[df["mois"].between(*APRES)].groupby(["commune", "lon", "lat"])["indice"].mean()
    with np.errstate(divide="ignore", invalid="ignore"):
        variation = np.log(apres / avant).replace([np.inf, -np.inf], np.nan).rename("variation")

    donneuses = pd.read_csv(INDICE_ELARGI_CSV)
    donneuses = donneuses[donneuses["statut"] == "donneuse_elargie"]
    d_avant = donneuses[donneuses["mois"].between(*AVANT)].groupby("commune")["indice"].mean()
    d_apres = donneuses[donneuses["mois"].between(*APRES)].groupby("commune")["indice"].mean()
    mediane = float(np.log(d_apres / d_avant).median())
    print(f"{len(d_avant)} donneuses ; évolution médiane de leur lumière : {fr(100 * (np.exp(mediane) - 1), 1, True)} %")

    pixels = variation.reset_index()
    pixels["ecart"] = pixels["variation"] - mediane
    pixels["ecart_pct"] = 100 * (np.exp(pixels["ecart"]) - 1)
    return gpd.GeoDataFrame(pixels, crs=4326, geometry=[
        box(x - PIXEL_DEG / 2, y - PIXEL_DEG / 2, x + PIXEL_DEG / 2, y + PIXEL_DEG / 2)
        for x, y in zip(pixels["lon"], pixels["lat"])])


def etiquette(ax, geometrie, texte: str, taille: float = 7.5, gras: bool = False) -> None:
    p = geometrie.representative_point()
    ax.annotate(texte, (p.x, p.y), ha="center", va="center", fontsize=taille, color=TEXTE,
                fontweight="bold" if gras else "normal")


def tracer_communes(ecarts: pd.DataFrame) -> None:
    communes = gpd.read_file(COMMUNES_GEOJSON)
    zone = communes[communes["commune"].isin(TRAITEES + GRISES)]
    norme = TwoSlopeNorm(0, -60, 60)
    fig, axes = plt.subplots(1, 3, figsize=(12, 6.4), dpi=200)
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.82, bottom=0.14, wspace=0.02)
    for ax, (suffixe, titre) in zip(axes, MESURES.items()):
        ax.set_facecolor(FOND)
        e = ecarts[ecarts["mesure"] == suffixe].set_index("commune")
        grises = zone[zone["commune"].isin(GRISES)]
        grises.plot(ax=ax, color="#f0efec", edgecolor="#c9c8c3", linewidth=0.6, hatch="///")
        traitees = zone[zone["commune"].isin(TRAITEES)].copy()
        traitees["v"] = traitees["commune"].map(e["ecart_phase4_pct"])
        traitees.plot(ax=ax, column="v", cmap=CMAP, norm=norme, edgecolor=FOND, linewidth=1.2)
        for _, c in traitees.iterrows():
            r = e.loc[c["commune"]]
            rang = "1ʳᵉ" if r["rang_unilateral"] == 1 else f"{int(r['rang_unilateral'])}ᵉ"
            # Étiquette en mer, à droite de la commune, reliée par un trait.
            p = c.geometry.representative_point()
            ax.annotate(f"{c['commune']}  {fr(r['ecart_phase4_pct'], 0, True)} %\n{rang} sur {int(r['n_unites'])}",
                        (p.x, p.y), xytext=(c.geometry.bounds[2] + 0.03, p.y), ha="left", va="center",
                        fontsize=8, color=TEXTE, arrowprops={"arrowstyle": "-", "color": TEXTE_2, "lw": 0.6})
        etiquette(ax, zone[zone["commune"] == "Alliyene"].geometry.iloc[0], "Alliyene\nnon estimée", 6.5)
        tet = zone[zone["commune"].str.startswith("Tétouan")].union_all()
        etiquette(ax, tet, "Tétouan\n(voisine, exclue)", 6.5)
        ax.annotate("Sebta", (-5.33, 35.893), fontsize=7, color=TEXTE_2, style="italic", ha="center")
        xmin, ymin, xmax, ymax = zone.total_bounds
        ax.set_xlim(xmin - 0.01, xmax + 0.13)
        ax.set_ylim(ymin - 0.01, ymax + 0.025)
        ax.set_axis_off()
        ax.set_title(titre, fontsize=8.5, color=TEXTE, loc="center")
    barre = fig.colorbar(plt.cm.ScalarMappable(norm=norme, cmap=CMAP), ax=axes, orientation="horizontal",
                         fraction=0.035, pad=0.03, aspect=50)
    barre.set_label("Écart à la commune synthétique depuis mai 2022 (% de la synthétique)", fontsize=8,
                    color=TEXTE_2)
    barre.ax.tick_params(labelsize=7.5, colors=TEXTE_2, length=0)
    barre.outline.set_visible(False)
    fig.text(0.01, 0.955, "Six ans après : l'écart de chaque commune à sa trajectoire sans le choc",
             fontsize=12.5, fontweight="bold", color=TEXTE)
    fig.text(0.01, 0.92, "Phase 4 (réouverture de la frontière et zones d'activités, depuis mai 2022). "
             "Rang : place de la commune parmi elle-même et les placebos (1 = la plus forte baisse).",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.01, 0.01, "Sources : NOAA VIIRS, Bank Al-Maghrib ; limites communales GADM 4.1 ; "
             "calculs de l'équipe (pysyncon, statsmodels).", fontsize=7, color=TEXTE_2)
    FIGURE_COMMUNES.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE_COMMUNES, facecolor=fig.get_facecolor())
    plt.close(fig)


def tracer_pixels(pixels: gpd.GeoDataFrame) -> None:
    communes = gpd.read_file(COMMUNES_GEOJSON)
    traitees = communes[communes["statut"] == "traitee"]
    borne = 75
    norme = TwoSlopeNorm(0, -borne, borne)
    fig, ax = plt.subplots(figsize=(7.2, 9.4), dpi=200)
    fig.patch.set_facecolor(FOND)
    ax.set_facecolor(FOND)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.12)
    pixels.plot(ax=ax, column=pixels["ecart_pct"].clip(-borne, borne), cmap=CMAP, norm=norme,
                edgecolor=FOND, linewidth=0.25)
    traitees.boundary.plot(ax=ax, color=TEXTE_2, lw=0.7)
    for _, c in traitees.iterrows():
        etiquette(ax, c.geometry, c["commune"], 8, gras=True)
    gpd.read_file(ZONES_GEOJSON).boundary.plot(ax=ax, color=TEXTE, lw=1)
    gpd.GeoSeries([LineString(FRONTIERE_APPROX)], crs=4326).plot(ax=ax, color=TEXTE, lw=2, ls=":")
    ax.annotate("Sebta", (-5.33, 35.893), fontsize=8, color=TEXTE_2, style="italic", ha="center")
    ax.set_axis_off()
    barre = fig.colorbar(plt.cm.ScalarMappable(norm=norme, cmap=CMAP), ax=ax, orientation="horizontal",
                         fraction=0.03, pad=0.02, aspect=40)
    barre.set_label(f"Écart à l'évolution médiane des 20 donneuses (%, borné à ±{borne})", fontsize=8,
                    color=TEXTE_2)
    barre.ax.tick_params(labelsize=7.5, colors=TEXTE_2, length=0)
    barre.outline.set_visible(False)
    fig.text(0.03, 0.955, "Où la lumière a-t-elle le plus baissé ?", fontsize=12.5, fontweight="bold", color=TEXTE)
    fig.text(0.03, 0.925, "Chaque carré : un pixel VIIRS éclairé (environ 17 ha). Lumière de mai 2022 à "
             "septembre 2026\nface à 2014-2019, corrigée de la saisonnalité, moins l'évolution médiane "
             "des donneuses.", fontsize=8, color=TEXTE_2, va="top")
    fig.text(0.03, 0.015, "Contours noirs : ZAEF et Haidara (Haidara à confirmer). Pointillé : frontière "
             "(GADM). Descriptif, sans test.\nSources : NOAA VIIRS ; GADM 4.1 ; ZAEF © contributeurs "
             "OpenStreetMap ; calculs de l'équipe.", fontsize=6.5, color=TEXTE_2)
    FIGURE_PIXELS.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE_PIXELS, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    ecarts = ecarts_communes()
    pixels = ecarts_pixels()
    resume_pixels = (pixels.groupby("commune")["ecart_pct"].agg(["median", "count"])
                     .rename(columns={"median": "ecart_pixels_median_pct", "count": "n_pixels"}).reset_index())
    tableau = pd.concat([ecarts, resume_pixels.assign(mesure="pixels_lumiere")], ignore_index=True)
    tableau = tableau[["mesure", "commune", "ecart_phase4_pct", "rang_unilateral", "n_unites", "p_unilateral",
                       "ecart_pixels_median_pct", "n_pixels"]]
    for col in ("rang_unilateral", "n_unites", "n_pixels"):
        tableau[col] = tableau[col].astype("Int64")
    for col in ("ecart_phase4_pct", "ecart_pixels_median_pct"):
        tableau[col] = tableau[col].round(2)
    tableau["p_unilateral"] = tableau["p_unilateral"].round(4)
    ecrire(tableau, "carte_ecarts_communes.csv")
    tracer_communes(ecarts)
    tracer_pixels(pixels)
    print(tableau.to_string(index=False))
    print(f"\nFigures : {FIGURE_COMMUNES}, {FIGURE_PIXELS}")


if __name__ == "__main__":
    main()
