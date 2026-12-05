"""Centre de chaque commune, pour la carte des villes de comparaison du tableau de bord (D71).

Les contours communaux (GADM 4.1) ne sont pas versionnés (licence). Ce script n'en
garde qu'un point par commune : le centre de gravité du contour, arrondi à 0,01 degré
(environ 1 km). C'est un repère pour placer la ville sur une carte, pas une géométrie.

Entrées : data/processed/communes.geojson et communes_elargi.geojson (non versionnés,
          produits par src.collect.communes et src.collect.donneuses_elargies).
Sortie  : data/processed/communes_centroides.csv

N'utilise que la bibliothèque standard.

Usage (depuis la racine du repo) :
    python -m src.viz.centroides_communes
"""
from __future__ import annotations

import csv
import json

from src.config import COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, DATA_PROCESSED

SORTIE = DATA_PROCESSED / "communes_centroides.csv"


def anneaux_exterieurs(geometrie: dict) -> list[list[list[float]]]:
    if geometrie["type"] == "Polygon":
        return [geometrie["coordinates"][0]]
    if geometrie["type"] == "MultiPolygon":
        return [polygone[0] for polygone in geometrie["coordinates"]]
    raise ValueError(f"géométrie non prévue : {geometrie['type']}")


def centre(geometrie: dict) -> tuple[float, float]:
    """Centre de gravité des anneaux extérieurs (formule du lacet), en degrés."""
    aire = sx = sy = 0.0
    for anneau in anneaux_exterieurs(geometrie):
        for (x0, y0), (x1, y1) in zip(anneau, anneau[1:]):
            croix = x0 * y1 - x1 * y0
            aire += croix
            sx += (x0 + x1) * croix
            sy += (y0 + y1) * croix
    return sx / (3 * aire), sy / (3 * aire)


def main() -> None:
    lignes = {}
    for chemin in (COMMUNES_GEOJSON, COMMUNES_ELARGI_GEOJSON):
        for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]:
            p = f["properties"]
            lon, lat = centre(f["geometry"])
            # Une commune présente dans les deux fichiers garde son statut du premier (config/communes.csv).
            lignes.setdefault(p["gid_4"], {"gid_4": p["gid_4"], "commune": p["commune"], "statut": p["statut"],
                                           "lon": f"{lon:.2f}", "lat": f"{lat:.2f}"})
    tri = sorted(lignes.values(), key=lambda l: l["commune"])
    with SORTIE.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["gid_4", "commune", "statut", "lon", "lat"], lineterminator="\n")
        w.writeheader()
        w.writerows(tri)
    print(f"{len(tri)} communes -> {SORTIE}")


if __name__ == "__main__":
    main()
