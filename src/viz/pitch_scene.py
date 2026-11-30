"""Données de la scène 3D du pitch (présentation dans le navigateur, presentation/).

Prépare, à partir des données du dépôt, tout ce que la page three.js affiche :
- les colonnes de lumière : un point par pixel VIIRS éclairé (D2, D21) de Fnideq,
  M'diq, Martil et Alliyene, avec sa radiance moyenne sur 12 mois glissants, mois
  par mois (le lissage retire la saisonnalité, qui ferait clignoter la scène) ;
- les contours des communes traitées et de Ceuta ;
- les contours des zones d'activités (D13) ;
- la trajectoire de Fnideq et de sa jumelle synthétique (D15, spécification élargie) ;
- le relief (Copernicus DEM GLO-30) et une image Sentinel-2 du littoral, via Earth Engine.

Sorties : presentation/donnees/scene.json, relief.png, sol.png

Usage (depuis la racine du repo) :
    python -m src.viz.pitch_scene --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request

import ee
import geopandas as gpd
import numpy as np
import pandas as pd

from src.config import DATA_PROCESSED, DATA_RAW, ROOT, TABLES_DIR

SORTIE = ROOT / "presentation" / "donnees"
PIXELS = DATA_RAW / "viirs" / "viirs_pixels_traitees.csv"
TRAJECTOIRES = TABLES_DIR / "sc_trajectoires_elargi.csv"
COMMUNES_SCENE = ["Fnideq", "M'diq", "Martil", "Alliyene"]
MARGE_DEG = 0.03
TAILLE_IMAGE = 1024
RELIEF_MAX_M = 900


def emprise(pixels: pd.DataFrame, ceuta) -> tuple[float, float, float, float]:
    ouest = min(pixels.lon.min(), ceuta.bounds[0]) - MARGE_DEG
    est = max(pixels.lon.max(), ceuta.bounds[2]) + MARGE_DEG
    sud = pixels.lat.min() - MARGE_DEG
    nord = max(pixels.lat.max(), ceuta.bounds[3]) + MARGE_DEG
    return ouest, sud, est, nord


def colonnes(pixels: pd.DataFrame) -> dict:
    """Radiance lissée sur 12 mois, un tableau de mois par pixel."""
    p = pixels.copy()
    p["avg_rad"] = p["avg_rad"].clip(lower=0)
    large = p.pivot_table(index="mois", columns=["commune", "lon", "lat"], values="avg_rad").sort_index()
    large = large.interpolate(limit_direction="both")
    lisse = large.rolling(12, min_periods=12).mean().dropna(how="all")
    mois = list(lisse.index)
    points = []
    for (commune, lon, lat), serie in lisse.items():
        points.append({"c": commune, "lon": round(lon, 6), "lat": round(lat, 6),
                       "v": [round(float(x), 2) for x in serie.values]})
    return {"mois": mois, "pixels": points}


def contours(gdf: gpd.GeoDataFrame, nom: str) -> list:
    out = []
    for _, ligne in gdf.iterrows():
        geom = ligne.geometry.simplify(0.0005)
        polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
        out.append({"nom": ligne[nom],
                    "anneaux": [[[round(x, 5), round(y, 5)] for x, y in p.exterior.coords] for p in polys]})
    return out


def telecharger(image, region, chemin) -> None:
    url = image.getThumbURL({"region": region, "dimensions": TAILLE_IMAGE, "format": "png"})
    with urllib.request.urlopen(url, timeout=300) as r:
        chemin.write_bytes(r.read())


def images(ouest, sud, est, nord) -> None:
    region = ee.Geometry.Rectangle([ouest, sud, est, nord], proj="EPSG:4326", geodesic=False)
    dem = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(region).select("DEM").mosaic()
    relief = dem.max(0).visualize(min=0, max=RELIEF_MAX_M, palette=["000000", "ffffff"])
    telecharger(relief, region, SORTIE / "relief.png")
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
          .filterDate("2023-05-01", "2023-10-01").filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 10)).median())
    sol = s2.visualize(bands=["B4", "B3", "B2"], min=0, max=3000, gamma=1.3)
    telecharger(sol, region, SORTIE / "sol.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    parser.add_argument("--sans-images", action="store_true", help="ne retélécharge pas relief et sol")
    args = parser.parse_args()
    SORTIE.mkdir(parents=True, exist_ok=True)

    pixels = pd.read_csv(PIXELS)
    pixels = pixels[pixels.commune.isin(COMMUNES_SCENE)]
    communes = gpd.read_file(DATA_PROCESSED / "communes.geojson")
    communes = communes[communes.commune.isin(COMMUNES_SCENE)]
    enclaves = gpd.read_file(DATA_PROCESSED / "enclaves.geojson")
    ceuta = enclaves[enclaves.commune == "Ceuta"]
    zones = gpd.read_file(DATA_PROCESSED / "zones_activites.geojson")
    ouest, sud, est, nord = emprise(pixels, ceuta.geometry.iloc[0])

    traj = pd.read_csv(TRAJECTOIRES)
    traj = traj[traj.commune == "Fnideq"]

    scene = {
        "emprise": [ouest, sud, est, nord],
        "lumiere": colonnes(pixels),
        "communes": contours(communes, "commune"),
        "ceuta": contours(ceuta, "commune"),
        "zones": contours(zones, "zone"),
        "jumelle": {"trimestre": traj.trimestre.tolist(),
                    "observe": traj.observe.round(2).tolist(),
                    "synthetique": traj.synthetique.round(2).tolist()},
        "sources": {
            "lumiere": "NOAA VIIRS DNB VCMSLCFG, pixels éclairés (D2, D21), moyenne glissante sur 12 mois",
            "jumelle": "reports/tables/sc_trajectoires_elargi.csv (D15)",
            "relief": "Copernicus DEM GLO-30 via Google Earth Engine",
            "sol": "Copernicus Sentinel-2 L2A, médiane mai-sept. 2023",
        },
    }
    (SORTIE / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"scene.json : {len(scene['lumiere']['pixels'])} pixels, {len(scene['lumiere']['mois'])} mois")

    if not args.sans_images:
        if not args.project:
            parser.error("indique --project (Earth Engine) ou --sans-images")
        ee.Initialize(project=args.project)
        images(ouest, sud, est, nord)
        print("relief.png et sol.png téléchargés")


if __name__ == "__main__":
    main()
