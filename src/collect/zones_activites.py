"""Contours des zones d'activités de Fnideq -> data/processed/zones_activites.geojson.

Rôle : délimiter les deux zones créées pour remplacer la contrebande, afin de les
suivre au pixel près avec des capteurs à 10 m (Dynamic World, Sentinel-1). Une
zone de 10 à 15 ha fait moins d'un pixel de lumière nocturne (environ 21 ha) :
les lumières ne peuvent pas la mesurer seule. Voir docs/DECISIONS.md, D10.

Deux zones, deux méthodes :
1. ZAEF (zone d'activités économiques de Fnideq, ouverte en 2022) : polygone
   OpenStreetMap, way 1136596375, téléchargé par l'API OSM. Licence ODbL :
   citer « © contributeurs OpenStreetMap ».
2. Zone industrielle de Haidara (travaux lancés fin 2021) : absente d'OSM, où
   seul le village de Haïdra est cartographié (nœud 9118269280). Le contour est
   DÉTECTÉ avec Dynamic World : pixels devenus bâtis ou terrassés entre
   2020-01/2021-06 et 2025, à moins de 3 km du village, dans la commune de
   Fnideq. On garde la plus grande tache, puis son enveloppe convexe : le centre
   du site était déjà terrassé en 2020 et serait sinon exclu.
   À CONFIRMER à l'œil (image satellite récente) avant toute analyse.

Entrée  : data/processed/communes.geojson (produit par src.collect.boundaries)
Sortie  : data/processed/zones_activites.geojson (une ligne par zone)

Usage (depuis la racine du repo) :
    python -m src.collect.zones_activites --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request

import ee
import geopandas as gpd
from shapely.geometry import Polygon, shape

from src.config import COMMUNES_GEOJSON, DATA_PROCESSED

SORTIE = DATA_PROCESSED / "zones_activites.geojson"

ZAEF_OSM_WAY = 1136596375
URL_OSM = f"https://api.openstreetmap.org/api/0.6/way/{ZAEF_OSM_WAY}/full.json"

HAIDRA_LONLAT = (-5.3768, 35.8096)  # nœud OSM 9118269280, village de Haïdra
RAYON_RECHERCHE_M = 3000
AVANT = ("2020-01-01", "2021-07-01")  # avant le lancement des travaux (fin 2021)
APRES = ("2025-01-01", "2026-01-01")
SEUIL_APRES = 0.5  # probabilité bâti + sol nu, période après
SEUIL_AVANT = 0.3  # même probabilité, période avant
SURFACE_MIN_HA = 1


def zaef_osm() -> Polygon:
    """Polygone de la ZAEF depuis l'API OpenStreetMap."""
    requete = urllib.request.Request(URL_OSM, headers={"User-Agent": "fnideq-datathon"})
    with urllib.request.urlopen(requete, timeout=60) as reponse:
        elements = json.load(reponse)["elements"]
    noeuds = {e["id"]: (e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    way = next(e for e in elements if e["type"] == "way")
    return Polygon([noeuds[n] for n in way["nodes"]])


def haidara_detectee(fnideq: dict) -> Polygon:
    """Plus grande tache devenue bâtie ou terrassée près de Haïdra (Dynamic World)."""
    haidra = ee.Geometry.Point(list(HAIDRA_LONLAT))
    zone = haidra.buffer(RAYON_RECHERCHE_M).intersection(ee.Geometry(fnideq), 1)
    dw = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(zone)

    def amenage(debut: str, fin: str) -> ee.Image:
        periode = dw.filterDate(debut, fin)
        return periode.select("built").mean().add(periode.select("bare").mean())

    nouveau = amenage(*APRES).gte(SEUIL_APRES).And(amenage(*AVANT).lt(SEUIL_AVANT)).selfMask()
    taches = nouveau.reduceToVectors(geometry=zone, scale=10, geometryType="polygon",
                                     eightConnected=True, maxPixels=1e9)
    taches = taches.map(lambda f: f.set("ha", f.geometry().area(1).divide(1e4)))
    plus_grande = taches.filter(ee.Filter.gte("ha", SURFACE_MIN_HA)).sort("ha", False).first()
    return shape(plus_grande.geometry().convexHull(1).getInfo())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)

    communes = gpd.read_file(COMMUNES_GEOJSON)
    fnideq = communes.loc[communes["commune"] == "Fnideq", "geometry"].iloc[0].__geo_interface__

    zones = gpd.GeoDataFrame(
        {
            "zone": ["ZAEF", "Haidara"],
            "nom": ["Zone d'activités économiques de Fnideq", "Zone industrielle de Haidara"],
            "source": [f"OpenStreetMap, way {ZAEF_OSM_WAY} (ODbL)",
                       "Détection Dynamic World (bâti + sol nu, 2020-21 -> 2025), enveloppe convexe"],
            "validee": [True, False],
        },
        geometry=[zaef_osm(), haidara_detectee(fnideq)],
        crs="EPSG:4326",
    )
    zones["surface_ha"] = zones.to_crs(32630).area.div(1e4).round(1)
    zones["commune"] = [communes.loc[communes.intersects(g), "commune"].tolist() for g in zones.geometry]
    zones["commune"] = zones["commune"].str.join(", ")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    zones.to_file(SORTIE, driver="GeoJSON")
    print(zones.drop(columns="geometry").to_string(index=False))
    print(f"\n-> {SORTIE}")


if __name__ == "__main__":
    main()
