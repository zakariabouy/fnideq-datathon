"""Indices Sentinel-2 (NDBI, sol nu) trimestriels sur les zones d'activités et leurs abords (D45 ; tâche 13).

Source : COPERNICUS/S2_SR_HARMONIZED (niveau 2A), 2017-04 -> 2026-10. Pixels gardés
d'après la classification de scène SCL : 4 (végétation), 5 (sol nu), 6 (eau), 7 (non
classé), 11 (neige) ; nuages et ombres retirés. Résolution 20 m.

- NDBI = (B11 − B8) / (B11 + B8)
- BSI  = [(B11 + B4) − (B8 + B2)] / [(B11 + B4) + (B8 + B2)]

Pour chaque trimestre : médiane par pixel des images valides, puis moyenne sur le polygone,
avec la part du polygone qui a au moins un pixel valide (part_valide).

Polygones : data/processed/anneaux_zones.geojson (D21).
Sortie    : data/raw/sentinel2/s2_indices_zones.csv.
Usage     : python -m src.collect.s2_indices_gee --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os
import time

import ee
import pandas as pd

from src.config import ANNEAUX_GEOJSON, S2_INDICES_CSV, S2_SR

SCL_GARDEES = [4, 5, 6, 7, 11]


def polygones() -> ee.FeatureCollection:
    feats = []
    for f in json.loads(ANNEAUX_GEOJSON.read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        feats.append(ee.Feature(ee.Geometry(f["geometry"]), {"id": p["gid_4"], "nom": p["commune"],
                                                             "statut": p["statut"], "validee": p["validee"]}))
    return ee.FeatureCollection(feats)


def indices(img: ee.Image) -> ee.Image:
    scl = img.select("SCL")
    garde = scl.remap(SCL_GARDEES, [1] * len(SCL_GARDEES), 0).eq(1)
    r = img.select(["B2", "B4", "B8", "B11"]).divide(10000)
    ndbi = r.normalizedDifference(["B11", "B8"]).rename("ndbi")
    bsi = r.expression("((b11 + b4) - (b8 + b2)) / ((b11 + b4) + (b8 + b2))",
                       {"b11": r.select("B11"), "b4": r.select("B4"), "b8": r.select("B8"),
                        "b2": r.select("B2")}).rename("bsi")
    return ndbi.addBands(bsi).updateMask(garde)


def trimestre(debut: str, fc: ee.FeatureCollection) -> list[dict]:
    d = ee.Date(debut)
    col = ee.ImageCollection(S2_SR).filterBounds(fc.geometry()).filterDate(d, d.advance(3, "month")).map(indices)
    med = col.median()
    image = med.addBands(med.select("ndbi").mask().rename("part_valide"))
    stats = image.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=20, tileScale=2)
    return [dict(f["properties"], trimestre=str(pd.Period(debut, "Q")), n_images=col.size().getInfo())
            for f in stats.map(lambda f: ee.Feature(None, f.toDictionary())).getInfo()["features"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    ee.data.setDeadline(300_000)
    fc = polygones()
    lignes = []
    for t in pd.period_range("2017Q2", "2026Q3", freq="Q"):
        for essai in range(1, 6):
            try:
                lot = trimestre(t.start_time.strftime("%Y-%m-%d"), fc)
                break
            except (ee.EEException, OSError) as erreur:
                if essai == 5:
                    raise
                print(f"  {t} : reprise {essai} après : {erreur}")
                time.sleep(15 * essai)
        lignes.extend(lot)
        print(f"{t} : {lot[0]['n_images']} images")
    df = pd.DataFrame(lignes)
    df = df[["id", "nom", "statut", "validee", "trimestre", "n_images", "ndbi", "bsi", "part_valide"]]
    S2_INDICES_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.sort_values(["id", "trimestre"]).to_csv(S2_INDICES_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes -> {S2_INDICES_CSV}")


if __name__ == "__main__":
    main()
