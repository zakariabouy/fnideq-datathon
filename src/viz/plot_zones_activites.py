"""Figure : les deux zones d'activités de Fnideq vues par Sentinel-2, été 2020 et été 2025.

Montre le contour de chaque zone (data/processed/zones_activites.geojson) sur une
image Sentinel-2 en couleurs naturelles, avant et après leur aménagement. Sert à
contrôler à l'œil les contours, en particulier celui de Haidara, détecté
automatiquement (docs/DECISIONS.md, D13).

Entrée  : data/processed/zones_activites.geojson (produit par src.collect.zones_activites)
Sortie  : reports/figures/04_zones_activites_2020_2025.png

Images : Copernicus Sentinel-2 niveau 2A (COPERNICUS/S2_SR_HARMONIZED), médiane
des scènes de mai à septembre avec moins de 10 % de nuages, via Google Earth
Engine. Les vignettes sont calculées par Earth Engine puis téléchargées.

Usage (depuis la racine du repo) :
    python -m src.viz.plot_zones_activites --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import io
import os
import urllib.request

import ee
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

from src.config import DATA_PROCESSED, FIGURES_DIR

ZONES = DATA_PROCESSED / "zones_activites.geojson"
SORTIE = FIGURES_DIR / "04_zones_activites_2020_2025.png"
ETES = {"2020": ("2020-05-01", "2020-10-01"), "2025": ("2025-05-01", "2025-10-01")}
RAYON_VUE_M = 900
SEUIL_NUAGES = 10
TEXTE_2 = "#52514e"


def vignette(geometrie: dict, debut: str, fin: str) -> object:
    """Image Sentinel-2 (couleurs naturelles) centrée sur la zone, contour en rouge."""
    zone = ee.Geometry(geometrie)
    vue = zone.centroid(1).buffer(RAYON_VUE_M).bounds()
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(vue)
          .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", SEUIL_NUAGES)).filterDate(debut, fin))
    rgb = s2.median().visualize(bands=["B4", "B3", "B2"], min=0, max=2500, gamma=1.2)
    contour = ee.Image().byte().paint(ee.FeatureCollection([ee.Feature(zone)]), 1, 2).visualize(palette=["ff2d2d"])
    url = ee.ImageCollection([rgb, contour]).mosaic().getThumbURL(
        {"region": vue, "dimensions": 500, "format": "png"})
    with urllib.request.urlopen(url, timeout=120) as reponse:
        return mpimg.imread(io.BytesIO(reponse.read()), format="png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)

    zones = gpd.read_file(ZONES)
    fig, axes = plt.subplots(len(zones), len(ETES), figsize=(9, 4.8 * len(zones)), dpi=150)
    for ligne, (_, z) in zip(axes, zones.iterrows()):
        statut = "" if z["validee"] else ", contour à confirmer"
        for ax, (annee, (debut, fin)) in zip(ligne, ETES.items()):
            ax.imshow(vignette(z.geometry.__geo_interface__, debut, fin))
            ax.set_axis_off()
            ax.set_title(f"{z['zone']} ({z['surface_ha']} ha{statut}), été {annee}", fontsize=10)

    fig.suptitle("Zones d'activités de Fnideq vues par Sentinel-2 (contour en rouge)",
                 fontsize=12, fontweight="bold")
    fig.text(0.5, 0.015,
             "Sources : Copernicus Sentinel-2 (médiane mai-sept., < 10 % de nuages) via Google Earth Engine ; "
             "ZAEF : © contributeurs OpenStreetMap ;\nHaidara : contour détecté avec Dynamic World (D13).",
             ha="center", fontsize=7.5, color=TEXTE_2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SORTIE)
    plt.close(fig)
    print(f"Figure : {SORTIE}")


if __name__ == "__main__":
    main()
