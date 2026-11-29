"""Contours de Ceuta (Sebta) et de Melilla, depuis geoBoundaries dans Earth Engine (D31).

Source : geoBoundaries v6.0.0, niveau ADM1 (`WM/geoLab/geoBoundaries/600/ADM1`),
licence CC BY 4.0 (citer « geoBoundaries, William & Mary geoLab »).
Sortie : data/processed/enclaves.geojson, deux polygones, avec les mêmes champs que
communes.geojson (gid_4, commune, statut) pour réutiliser src.collect.viirs_gee.

Usage (depuis la racine du repo) :
    python -m src.collect.enclaves --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os

import ee

from src.config import ENCLAVES_GEOJSON

COLLECTION = "WM/geoLab/geoBoundaries/600/ADM1"
NOMS = {"Ciudad Autónoma de Ceuta": "Ceuta", "Ciudad Autónoma de Melilla": "Melilla"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    fc = (ee.FeatureCollection(COLLECTION).filter(ee.Filter.eq("shapeGroup", "ESP"))
          .filter(ee.Filter.inList("shapeName", list(NOMS))))
    features = []
    for f in sorted(fc.getInfo()["features"], key=lambda f: f["properties"]["shapeName"]):
        p = f["properties"]
        features.append({"type": "Feature", "geometry": f["geometry"],
                         "properties": {"gid_4": p["shapeID"], "commune": NOMS[p["shapeName"]],
                                        "statut": "enclave", "nom_geoboundaries": p["shapeName"],
                                        "source": "geoBoundaries v6.0.0 ADM1 (CC BY 4.0)"}})
    if len(features) != len(NOMS):
        raise ValueError(f"{len(features)} polygones trouvés au lieu de {len(NOMS)}")
    ENCLAVES_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    with open(ENCLAVES_GEOJSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f, ensure_ascii=False)
    print(f"{len(features)} polygones ({', '.join(NOMS.values())})  ->  {ENCLAVES_GEOJSON}")


if __name__ == "__main__":
    main()
