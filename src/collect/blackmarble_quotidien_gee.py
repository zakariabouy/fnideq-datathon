"""Black Marble quotidien (VNP46A2) : radiance nuit par nuit, autour de la rupture de 2019 (D24).

Rôle : dater la rupture de la lumière de Fnideq au jour près (docs/DECISIONS.md,
D24). Les nuits de 2017-2018 et 2018-2019 servent de référence à la même date.

Source : NASA/VIIRS/002/VNP46A2 dans Earth Engine (500 m, une image par nuit).
- bande DNB_BRDF_Corrected_NTL (corrigée de la lune), et non la bande comblée,
  qui recopie le passé et peut masquer une rupture ;
- pixel valide : Mandatory_Quality_Flag à 0 ou 1, et bits 6-7 de QF_Cloud_Mask
  à 0 ou 1 (« confident clear » ou « probably clear »).

Communes : Fnideq, M'diq et Martil (communes.geojson) et les 20 donneuses de D15
(communes_elargi.geojson).

Sortie : data/raw/blackmarble/blackmarble_quotidien.csv, une ligne par commune et
par nuit : commune, statut, date, rad_moy (radiance moyenne des pixels valides),
part_valide (part des pixels de la commune valides cette nuit-là).
Cache : data/raw/blackmarble/_quotidien/, un mois par fichier (gitignoré).

Usage (depuis la racine du repo) :
    python -m src.collect.blackmarble_quotidien_gee --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os
import time

import ee
import pandas as pd

from src.config import BM_QUOTIDIEN, BM_QUOTIDIEN_CSV, COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON

TRAITEES = ["Fnideq", "M'diq", "Martil"]
FENETRES = [("2017-07-20", "2018-03-21"), ("2018-07-20", "2019-03-21"), ("2019-07-20", "2020-03-21")]
DOSSIER_CACHE = BM_QUOTIDIEN_CSV.parent / "_quotidien"
COLONNES = ["commune", "statut", "date", "rad_moy", "part_valide"]


def communes_ee() -> ee.FeatureCollection:
    features = []
    for chemin, garder in ((COMMUNES_GEOJSON, lambda p: p["commune"] in TRAITEES),
                           (COMMUNES_ELARGI_GEOJSON, lambda p: True)):
        for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]:
            if garder(f["properties"]):
                features.append(ee.Feature(ee.Geometry(f["geometry"]),
                                           {"commune": f["properties"]["commune"],
                                            "statut": f["properties"]["statut"]}))
    return ee.FeatureCollection(features)


def par_nuit(communes: ee.FeatureCollection):
    def calcul(img):
        rad = img.select("DNB_BRDF_Corrected_NTL")
        qualite = img.select("Mandatory_Quality_Flag")
        nuage = img.select("QF_Cloud_Mask").rightShift(6).bitwiseAnd(3)
        valide = qualite.lte(1).And(nuage.lte(1))
        couches = ee.Image.cat([rad.updateMask(valide).rename("rad_moy"),
                                valide.unmask(0).rename("part_valide")])
        stats = couches.reduceRegions(collection=communes, reducer=ee.Reducer.mean(),
                                      crs=rad.projection(), tileScale=2)
        date = img.date().format("YYYY-MM-dd")
        return stats.map(lambda f: ee.Feature(None, f.toDictionary()).set("date", date))
    return calcul


def extraire_mois(debut: pd.Timestamp, fin: pd.Timestamp, communes: ee.FeatureCollection,
                  essais: int = 4) -> pd.DataFrame:
    collection = ee.ImageCollection(BM_QUOTIDIEN).filterDate(debut.strftime("%Y-%m-%d"),
                                                             fin.strftime("%Y-%m-%d"))
    for essai in range(1, essais + 1):
        try:
            fc = ee.FeatureCollection(collection.map(par_nuit(communes))).flatten()
            lignes = [f["properties"] for f in fc.getInfo()["features"]]
            return pd.DataFrame(lignes).reindex(columns=COLONNES)
        except ee.EEException as erreur:
            if essai == essais:
                raise
            print(f"{debut:%Y-%m} : erreur Earth Engine ({erreur}), nouvel essai dans {15 * essai} s")
            time.sleep(15 * essai)
    return pd.DataFrame(columns=COLONNES)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    communes = communes_ee()
    print(f"{communes.size().getInfo()} communes")

    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    morceaux = []
    for debut_f, fin_f in FENETRES:
        bornes = list(pd.date_range(debut_f, fin_f, freq="MS"))
        bornes = [pd.Timestamp(debut_f)] + [b for b in bornes if b > pd.Timestamp(debut_f)] + [pd.Timestamp(fin_f)]
        for debut, fin in zip(bornes[:-1], bornes[1:]):
            cache = DOSSIER_CACHE / f"{debut:%Y-%m-%d}_{fin:%Y-%m-%d}.csv"
            if not cache.exists():
                extraire_mois(debut, fin, communes).to_csv(cache, index=False, encoding="utf-8",
                                                           lineterminator="\n")
            morceau = pd.read_csv(cache)
            print(f"{debut:%Y-%m-%d} -> {fin:%Y-%m-%d} : {morceau['date'].nunique()} nuits, "
                  f"{(morceau['part_valide'] >= 0.5).mean():.0%} des commune-nuits valides à 50 %")
            morceaux.append(morceau)

    df = pd.concat(morceaux, ignore_index=True).drop_duplicates(["commune", "date"])
    df = df.sort_values(["commune", "date"]).reset_index(drop=True)
    df["rad_moy"] = df["rad_moy"].round(4)
    df["part_valide"] = df["part_valide"].round(4)
    BM_QUOTIDIEN_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(BM_QUOTIDIEN_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"\n{len(df)} lignes, {df['commune'].nunique()} communes, {df['date'].nunique()} nuits  ->  "
          f"{BM_QUOTIDIEN_CSV}")


if __name__ == "__main__":
    main()
