"""Lumières nocturnes VIIRS par région du Maroc, 2014-2024, via Google Earth Engine (D40).

Sert à estimer notre propre élasticité du PIB à la lumière sur les comptes
régionaux du HCP (docs/DECISIONS.md, D40 ; tâche 31, partie 2).

Régions : geoBoundaries ADM1 (WM/geoLab/geoBoundaries/600/ADM1), Maroc, sauf
Laâyoune-Sakia El Hamra, dont le contour (7 771 km²) ne contient pas la ville de
Laâyoune (D40). Dakhla-Oued Ed-Dahab est absente de geoBoundaries. Restent 10 régions.

Mesures, mêmes définitions que src.collect.viirs_gee (D2) :
- sol_masque : somme des radiances positives sur les pixels éclairés au moins une
  année de 2014 à 2024 (composites annuels « masqués » NOAA VNL V2.1 et V2.2) ;
- sol_brut   : somme des radiances, sans filtre ;
- part_sans_obs : part des pixels éclairés sans observation dans le mois ;
- sol_vnl    : somme de average_masked (radiance positive) du composite annuel
  NOAA VNL de l'année (variante f de D40).

Sorties :
- data/raw/viirs/viirs_mensuel_regions.csv : une ligne par région et par mois ;
- data/raw/viirs/viirs_annuel_regions.csv  : une ligne par région et par année,
  avec la moyenne des mois retenus (part_sans_obs <= 0,5, règle de D2) et sol_vnl.

Usage (depuis la racine du repo) :
    python -m src.collect.viirs_regions_gee --project MON-PROJET-GCP
"""
from __future__ import annotations

import argparse
import os
import time

import ee
import pandas as pd

from src.collect.viirs_gee import image_mensuelle, masque_eclaire
from src.indicator.indice import SEUIL_SANS_OBS
from src.config import (
    GEOBOUNDARIES_ADM1,
    REGIONS_EXCLUES,
    VIIRS_ANNUAL,
    VIIRS_MONTHLY,
    VIIRS_REGIONS_ANNUEL_CSV,
    VIIRS_REGIONS_MENSUEL_CSV,
)

ANNEES = range(2014, 2025)


def regions_ee() -> ee.FeatureCollection:
    fc = ee.FeatureCollection(GEOBOUNDARIES_ADM1).filter(ee.Filter.eq("shapeGroup", "MAR"))
    fc = fc.filter(ee.Filter.inList("shapeName", REGIONS_EXCLUES).Not())
    return fc.map(lambda f: f.select(["shapeName", "shapeID"]).set(
        "aire_km2", f.geometry().area(1000).divide(1e6)))


def avec_reprises(fonction, *args, essais: int = 5):
    for essai in range(1, essais + 1):
        try:
            return fonction(*args)
        except (ee.EEException, OSError) as erreur:
            if essai == essais:
                raise
            print(f"  reprise {essai} après : {erreur}")
            time.sleep(10 * essai)


def extraire_mois(annee: int, regions: ee.FeatureCollection, eclaire: ee.Image) -> list[dict]:
    mensuel = ee.ImageCollection(VIIRS_MONTHLY).filterDate(f"{annee}-01-01", f"{annee + 1}-01-01")
    reducteur = ee.Reducer.sum().combine(ee.Reducer.mean(), sharedInputs=True)

    def par_mois(img):
        stats = image_mensuelle(img, eclaire).reduceRegions(
            collection=regions, reducer=reducteur,
            crs=img.select("avg_rad").projection(), tileScale=4)
        mois = img.date().format("YYYY-MM")
        return stats.map(lambda f: ee.Feature(None, f.toDictionary()).set("mois", mois))

    fc = ee.FeatureCollection(mensuel.map(par_mois)).flatten()
    return [f["properties"] for f in fc.getInfo()["features"]]


def extraire_vnl(annee: int, regions: ee.FeatureCollection) -> list[dict]:
    annuels = ee.ImageCollection(VIIRS_ANNUAL[0])
    for coll in VIIRS_ANNUAL[1:]:
        annuels = annuels.merge(ee.ImageCollection(coll))
    img = annuels.filterDate(f"{annee}-01-01", f"{annee + 1}-01-01").first()
    vnl = img.select("average_masked").max(0).rename("sol_vnl")
    stats = vnl.reduceRegions(collection=regions, reducer=ee.Reducer.sum(),
                              crs=img.select("average_masked").projection(), tileScale=4)
    return [dict(f["properties"], annee=annee) for f in
            stats.map(lambda f: ee.Feature(None, f.toDictionary())).getInfo()["features"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine.")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    ee.data.setDeadline(300_000)
    regions = regions_ee()
    eclaire = masque_eclaire()

    mois, vnl = [], []
    for annee in ANNEES:
        lignes = avec_reprises(extraire_mois, annee, regions, eclaire)
        mois.extend(lignes)
        vnl.extend(avec_reprises(extraire_vnl, annee, regions))
        print(f"{annee} : {len(lignes)} lignes mensuelles")

    m = pd.DataFrame(mois).rename(columns={
        "shapeName": "region", "shapeID": "id_region", "sol_brut_sum": "sol_brut",
        "sol_masque_sum": "sol_masque", "cf_cvg_mean": "cf_cvg_moy",
        "sans_obs_mean": "part_sans_obs", "pix_eclaires_sum": "n_pix_eclaires",
        "pix_total_sum": "n_pix_total"})
    m = m[["region", "id_region", "aire_km2", "mois", "sol_brut", "sol_masque", "cf_cvg_moy",
           "part_sans_obs", "n_pix_eclaires", "n_pix_total"]].sort_values(["region", "mois"])
    m["part_sans_obs"] = m["part_sans_obs"].fillna(0.0)

    retenus = m[m["part_sans_obs"] <= SEUIL_SANS_OBS].copy()
    retenus["annee"] = retenus["mois"].str[:4].astype(int)
    a = (retenus.groupby(["region", "annee"])
         .agg(sol_masque=("sol_masque", "mean"), sol_brut=("sol_brut", "mean"),
              n_mois=("mois", "size"))
         .reset_index())
    v = pd.DataFrame(vnl).rename(columns={"shapeName": "region", "sum": "sol_vnl"})
    a = a.merge(v[["region", "annee", "sol_vnl"]], on=["region", "annee"], how="left")

    for sortie, df in [(VIIRS_REGIONS_MENSUEL_CSV, m), (VIIRS_REGIONS_ANNUEL_CSV, a)]:
        sortie.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
        print(f"{len(df)} lignes -> {sortie}")
    print(a.groupby("region")["n_mois"].agg(["min", "max"]))


if __name__ == "__main__":
    main()
