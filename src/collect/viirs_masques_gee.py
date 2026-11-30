"""Lumières VIIRS mensuelles avec trois masques (D2, bâti, population), via Earth Engine (D43).

Étape 1, --etape masques : calcule une fois et enregistre dans le projet Earth Engine,
en passant par une grille intermédiaire de 100 m (BATI_100M_ASSET), sur la grille
native VIIRS (MASQUES_ASSET) :
- bati_frac : part maximale, sur 2017-2024, de la surface du pixel classée « bâti » (classe 7)
  par la carte annuelle d'Esri (amendement de D43 : Dynamic World dépassait la mémoire d'Earth Engine) ;
- population : maximum de GHS-POP (JRC/GHSL/P2023A/GHS_POP) en 2015 et en 2020,
  somme des cellules de 100 m dans le pixel VIIRS.
La zone couvre toutes les communes utilisées, élargies de 1 km.

Étape 2, --etape extraction : pour chaque commune et chaque mois de 2014-01 au mois
--fin, somme des radiances positives (avg_rad, NOAA VCMSLCFG) sur :
- sol_d2   : les pixels éclairés au moins une année de 2014 à 2024 (D2) ;
- sol_bati : les pixels avec bati_frac >= 0,10 ;
- sol_pop  : les pixels avec population >= 50.
Communes : communes.geojson, donneuses de D15 (communes_elargi.geojson) et donneuses
bancaires de D27 (communes_bam_elargi.geojson).
Sortie : data/raw/viirs/viirs_masques_communes.csv.

Usage (depuis la racine du repo) :
    python -m src.collect.viirs_masques_gee --project fnideq-datathon --etape masques
    python -m src.collect.viirs_masques_gee --project fnideq-datathon --etape extraction --fin 2026-09
"""
from __future__ import annotations

import argparse
import json
import os
import time

import ee
import pandas as pd

from src.collect.viirs_gee import masque_eclaire
from src.config import (
    COMMUNES_BAM_GEOJSON,
    COMMUNES_ELARGI_GEOJSON,
    COMMUNES_GEOJSON,
    ESRI_LULC,
    VIIRS_MASQUES_CSV,
    VIIRS_MONTHLY,
)

MASQUES_ASSET = "projects/fnideq-datathon/assets/masques_viirs_d43"
BATI_100M_ASSET = "projects/fnideq-datathon/assets/bati_esri_100m_d43"
ANNEES_BATI = range(2017, 2025)
CLASSE_BATI_ESRI = 7
SEUIL_BATI = 0.10
SEUIL_POP = 50


def communes() -> list[dict]:
    vues = {}
    for chemin, jeu in [(COMMUNES_GEOJSON, "base"), (COMMUNES_ELARGI_GEOJSON, "d15"),
                        (COMMUNES_BAM_GEOJSON, "d27")]:
        for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]:
            p = f["properties"]
            ligne = vues.setdefault(p["gid_4"], {"gid_4": p["gid_4"], "commune": p["commune"],
                                                 "statut": p["statut"], "jeux": [], "geometry": f["geometry"]})
            ligne["jeux"].append(jeu)
    return list(vues.values())


def collection(lignes: list[dict]) -> ee.FeatureCollection:
    return ee.FeatureCollection([
        ee.Feature(ee.Geometry(l["geometry"]),
                   {"gid_4": l["gid_4"], "commune": l["commune"], "statut": l["statut"], "jeux": "+".join(l["jeux"])})
        for l in lignes])


def projection_viirs() -> ee.Projection:
    return ee.Image(ee.ImageCollection(VIIRS_MONTHLY).first()).select("avg_rad").projection()


def bati_100m(zone: ee.Geometry) -> ee.Image:
    """Étape 1a : part de bâti de chaque année (une bande par année) sur une grille de 100 m, carte Esri
    (amendement de D43 : le mode annuel de Dynamic World dépassait la mémoire d'Earth Engine)."""
    bandes = []
    for annee in ANNEES_BATI:
        carte = (ee.ImageCollection(ESRI_LULC).filterDate(f"{annee}-01-01", f"{annee + 1}-01-01")
                 .filterBounds(zone).mosaic())
        bandes.append(carte.eq(CLASSE_BATI_ESRI).unmask(0)
                      .setDefaultProjection(ee.Projection("EPSG:4326").atScale(10))
                      .reduceResolution(ee.Reducer.mean(), maxPixels=1024)
                      .rename(f"b{annee}"))
    return ee.Image.cat(bandes).clip(zone).toFloat()


def image_masques(zone: ee.Geometry) -> ee.Image:
    """Étape 1b : sur la grille VIIRS, part de bâti maximale sur les années et population."""
    b100 = ee.Image(BATI_100M_ASSET)
    par_annee = [b100.select(f"b{annee}").rename("bati_frac").reduceResolution(ee.Reducer.mean(), maxPixels=1024)
                 for annee in ANNEES_BATI]
    bati_frac = ee.ImageCollection(par_annee).max().rename("bati_frac")
    pop = ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP").filter(
        ee.Filter.inList("system:index", ["2015", "2020"])).select("population_count")
    population = (pop.max().setDefaultProjection(ee.Image(pop.first()).projection())
                  .reduceResolution(ee.Reducer.sum().unweighted(), maxPixels=1024)
                  .rename("population"))
    return bati_frac.addBands(population).clip(zone).toFloat()


def attendre(tache) -> None:
    tache.start()
    while True:
        etat = tache.status()
        if etat["state"] in ("COMPLETED", "FAILED", "CANCELLED"):
            print(etat)
            if etat["state"] != "COMPLETED":
                raise RuntimeError(etat.get("error_message"))
            return
        print(f"  {etat['description']} : {etat['state']}…")
        time.sleep(30)


def exporter_masques(lignes: list[dict]) -> None:
    """En deux exports : une seule chaîne 10 m -> grille VIIRS dépasse la taille de reprojection
    qu'Earth Engine accepte (« Reprojection output too large »), même par petits blocs."""
    zone = collection(lignes).geometry().buffer(1000, 100)
    try:
        ee.data.getAsset(BATI_100M_ASSET)
        print(f"{BATI_100M_ASSET} existe déjà")
    except ee.EEException:
        attendre(ee.batch.Export.image.toAsset(
            image=bati_100m(zone), description="bati_esri_100m_d43", assetId=BATI_100M_ASSET, region=zone,
            crs="EPSG:4326", scale=100, maxPixels=int(1e10)))
    proj = projection_viirs().getInfo()
    attendre(ee.batch.Export.image.toAsset(
        image=image_masques(zone), description="masques_viirs_d43", assetId=MASQUES_ASSET,
        region=zone, crs=proj["crs"], crsTransform=proj["transform"], maxPixels=int(1e10), shardSize=64))


def extraire_annee(annee: int, fc: ee.FeatureCollection, fin: str) -> list[dict]:
    masques = ee.Image(MASQUES_ASSET)
    eclaire = masque_eclaire().selfMask()
    bati = masques.select("bati_frac").gte(SEUIL_BATI).selfMask()
    pop = masques.select("population").gte(SEUIL_POP).selfMask()
    mensuel = ee.ImageCollection(VIIRS_MONTHLY).filterDate(f"{annee}-01-01", min(f"{annee + 1}-01-01", fin))

    def par_mois(img):
        rad = img.select("avg_rad").max(0)
        image = ee.Image.cat([
            rad.updateMask(eclaire).rename("sol_d2"), rad.updateMask(bati).rename("sol_bati"),
            rad.updateMask(pop).rename("sol_pop"), eclaire.rename("n_pix_d2"),
            bati.rename("n_pix_bati"), pop.rename("n_pix_pop")])
        stats = image.reduceRegions(collection=fc, reducer=ee.Reducer.sum(),
                                    crs=img.select("avg_rad").projection(), tileScale=2)
        mois = img.date().format("YYYY-MM")
        return stats.map(lambda f: ee.Feature(None, f.toDictionary()).set("mois", mois))

    resultat = ee.FeatureCollection(mensuel.map(par_mois)).flatten()
    return [f["properties"] for f in resultat.getInfo()["features"]]


def extraire(lignes: list[dict], fin_mois: str) -> None:
    fin = (pd.Period(fin_mois, "M") + 1).start_time.strftime("%Y-%m-%d")
    fc = collection(lignes)
    sortie = []
    for annee in range(2014, int(fin[:4]) + 1):
        if f"{annee}-01-01" >= fin:
            break
        for essai in range(1, 6):
            try:
                lot = extraire_annee(annee, fc, fin)
                break
            except (ee.EEException, OSError) as erreur:
                if essai == 5:
                    raise
                print(f"  {annee} : reprise {essai} après : {erreur}")
                time.sleep(15 * essai)
        sortie.extend(lot)
        print(f"{annee} : {len(lot)} lignes")
    df = pd.DataFrame(sortie)
    df = df[["gid_4", "commune", "statut", "jeux", "mois", "sol_d2", "sol_bati", "sol_pop",
             "n_pix_d2", "n_pix_bati", "n_pix_pop"]].sort_values(["commune", "mois"])
    VIIRS_MASQUES_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(VIIRS_MASQUES_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes, {df['gid_4'].nunique()} communes -> {VIIRS_MASQUES_CSV}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    parser.add_argument("--etape", choices=["masques", "extraction"], required=True)
    parser.add_argument("--fin", metavar="AAAA-MM", default="2026-09")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    ee.data.setDeadline(300_000)
    lignes = communes()
    print(f"{len(lignes)} communes")
    if args.etape == "masques":
        exporter_masques(lignes)
    else:
        extraire(lignes, args.fin)


if __name__ == "__main__":
    main()
