"""Part de bâti annuelle par commune et par zone, carte Esri 10 m (2017-2025), via Earth Engine (D44).

Source : Esri, Impact Observatory et Microsoft, « 10m Annual Land Use Land Cover »,
catalogue communautaire d'Earth Engine (ESRI_LULC ci-dessous). Une image par tuile
UTM et par année ; classe 7 = bâti.

Polygones :
- communes.geojson (traitées, donneuses de D4…) et communes_elargi.geojson (donneuses de D15) ;
- anneaux_zones.geojson (ZAEF, Haidara, anneaux de 0-1 et 1-2 km, reste de Fnideq ; D21).

Sortie : data/raw/esri/esri_bati_annuel.csv, une ligne par polygone et par année :
part_bati (part des pixels de 10 m classés bâti), part_nuages (classe 10), n_pixels.

Usage (depuis la racine du repo) :
    python -m src.collect.esri_lulc_gee --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os
import time

import ee
import pandas as pd

from src.config import (
    ANNEAUX_GEOJSON,
    COMMUNES_ELARGI_GEOJSON,
    COMMUNES_GEOJSON,
    ESRI_BATI_CSV,
    ESRI_LULC,
)

ANNEES = range(2017, 2026)
BATI, NUAGES = 7, 10


def polygones() -> ee.FeatureCollection:
    feats, vus = [], set()
    for chemin, jeu in [(COMMUNES_GEOJSON, "base"), (COMMUNES_ELARGI_GEOJSON, "d15")]:
        for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]:
            p = f["properties"]
            if p["gid_4"] in vus:
                continue
            vus.add(p["gid_4"])
            feats.append(ee.Feature(ee.Geometry(f["geometry"]),
                                    {"id": p["gid_4"], "nom": p["commune"], "statut": p["statut"], "type": "commune"}))
    for f in json.loads(ANNEAUX_GEOJSON.read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        feats.append(ee.Feature(ee.Geometry(f["geometry"]),
                                {"id": p["gid_4"], "nom": p["commune"], "statut": p["statut"], "type": "zone"}))
    return ee.FeatureCollection(feats)


def extraire_annee(annee: int, fc: ee.FeatureCollection) -> list[dict]:
    carte = (ee.ImageCollection(ESRI_LULC).filterDate(f"{annee}-01-01", f"{annee + 1}-01-01")
             .filterBounds(fc.geometry()).mosaic())
    image = ee.Image.cat([carte.eq(BATI).rename("part_bati"), carte.eq(NUAGES).rename("part_nuages")])
    # Moyenne (part des pixels) et nombre de pixels, sur les mêmes bandes.
    stats = image.reduceRegions(collection=fc, reducer=ee.Reducer.mean().combine(
        ee.Reducer.count(), sharedInputs=True), scale=10, tileScale=4)
    return [dict(f["properties"], annee=annee) for f in
            stats.map(lambda f: ee.Feature(None, f.toDictionary())).getInfo()["features"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    ee.data.setDeadline(600_000)
    fc = polygones()
    lignes = []
    for annee in ANNEES:
        for essai in range(1, 6):
            try:
                lot = extraire_annee(annee, fc)
                break
            except (ee.EEException, OSError) as erreur:
                if essai == 5:
                    raise
                print(f"  {annee} : reprise {essai} après : {erreur}")
                time.sleep(20 * essai)
        lignes.extend(lot)
        print(f"{annee} : {len(lot)} polygones")
    df = pd.DataFrame(lignes).rename(columns={"part_bati_mean": "part_bati", "part_nuages_mean": "part_nuages",
                                              "part_bati_count": "n_pixels"})
    df = df[["id", "nom", "statut", "type", "annee", "part_bati", "part_nuages", "n_pixels"]]
    df = df.sort_values(["type", "nom", "annee"])
    ESRI_BATI_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ESRI_BATI_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes -> {ESRI_BATI_CSV}")


if __name__ == "__main__":
    main()
