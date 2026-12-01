"""NO₂ troposphérique mensuel par commune, Sentinel-5P TROPOMI, via Google Earth Engine (D42).

Entrées : data/processed/communes.geojson (traitées, donneuses de D4…) et
          data/processed/communes_elargi.geojson (donneuses de D15) ; enclaves.geojson
          (Ceuta et Melilla, retirées des zones de 5 km).
Sortie  : data/raw/no2/no2_mensuel_communes.csv, une ligne par commune, géométrie et mois.

Source : COPERNICUS/S5P/OFFL/L3_NO2, bande tropospheric_NO2_column_number_density
(mol/m²), grille de 0,01° (environ 1,1 km). Chaque image est un passage du satellite ;
les pixels de mauvaise qualité sont déjà retirés dans Earth Engine.

Pour chaque mois : image moyenne des passages du mois (no2) et nombre de passages
valides par pixel (jours), puis moyenne sur la géométrie :
- geometrie = « commune »  : contour GADM de la commune (mesure principale) ;
- geometrie = « zone_5km » : contour élargi de 5 km, sans Ceuta ni Melilla (variante a).

Usage (depuis la racine du repo) :
    python -m src.collect.no2_gee --project fnideq-datathon --fin 2026-10
"""
from __future__ import annotations

import argparse
import json
import os
import time

import ee
import pandas as pd

from src.config import (
    COMMUNES_ELARGI_GEOJSON,
    COMMUNES_GEOJSON,
    ENCLAVES_GEOJSON,
    NO2_CSV,
    S5P_NO2,
)

BANDE = "tropospheric_NO2_column_number_density"
ECHELLE = 1113.2
TAMPON_M = 5000


def communes() -> list[dict]:
    """Traitées, donneuses de D4 et de D15 (sans doublon), avec leurs drapeaux."""
    vues = {}
    base = json.loads(COMMUNES_GEOJSON.read_text(encoding="utf-8"))["features"]
    elargi = json.loads(COMMUNES_ELARGI_GEOJSON.read_text(encoding="utf-8"))["features"]
    for f in base:
        p = f["properties"]
        if p["statut"] in ("traitee", "donneuse"):
            vues[p["gid_4"]] = {"gid_4": p["gid_4"], "commune": p["commune"], "statut": p["statut"],
                                "donneuse_d4": p["statut"] == "donneuse", "donneuse_d15": False,
                                "geometry": f["geometry"]}
    for f in elargi:
        p = f["properties"]
        ligne = vues.setdefault(p["gid_4"], {"gid_4": p["gid_4"], "commune": p["commune"],
                                             "statut": p["statut"], "donneuse_d4": False,
                                             "geometry": f["geometry"]})
        ligne["donneuse_d15"] = True
    return list(vues.values())


def collection(lignes: list[dict]) -> ee.FeatureCollection:
    enclaves = json.loads(ENCLAVES_GEOJSON.read_text(encoding="utf-8"))["features"]
    hors = ee.Geometry.MultiPolygon([]) if not enclaves else ee.FeatureCollection(
        [ee.Feature(ee.Geometry(f["geometry"])) for f in enclaves]).geometry()
    feats = []
    for l in lignes:
        props = {k: v for k, v in l.items() if k != "geometry"}
        geo = ee.Geometry(l["geometry"])
        feats.append(ee.Feature(geo, dict(props, geometrie="commune")))
        zone = geo.buffer(TAMPON_M, 100).difference(hors, 100)
        feats.append(ee.Feature(zone, dict(props, geometrie="zone_5km")))
    return ee.FeatureCollection(feats)


def extraire_annee(annee: int, fc: ee.FeatureCollection, fin: str) -> list[dict]:
    debut = max(f"{annee}-01-01", "2018-07-01")
    borne = min(f"{annee + 1}-01-01", fin)
    mois = pd.period_range(debut[:7], pd.Period(borne[:7], "M") - 1, freq="M")
    s5p = ee.ImageCollection(S5P_NO2).select(BANDE)

    def par_mois(debut_mois):
        d = ee.Date(debut_mois)
        col = s5p.filterDate(d, d.advance(1, "month"))
        img = col.mean().rename("no2").addBands(col.count().rename("jours"))
        stats = img.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=ECHELLE,
                                  crs="EPSG:4326", tileScale=2)
        return stats.map(lambda f: ee.Feature(None, f.toDictionary()).set("mois", d.format("YYYY-MM")))

    dates = ee.List([m.start_time.strftime("%Y-%m-%d") for m in mois])
    resultat = ee.FeatureCollection(dates.map(par_mois)).flatten()
    return [f["properties"] for f in resultat.getInfo()["features"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    parser.add_argument("--fin", metavar="AAAA-MM", required=True, help="dernier mois complet à extraire")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    ee.data.setDeadline(300_000)
    fin = (pd.Period(args.fin, "M") + 1).start_time.strftime("%Y-%m-%d")
    lignes_communes = communes()
    fc = collection(lignes_communes)
    print(f"{len(lignes_communes)} communes")

    lignes = []
    for annee in range(2018, int(fin[:4]) + 1):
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
        lignes.extend(lot)
        print(f"{annee} : {len(lot)} lignes")

    df = pd.DataFrame(lignes).rename(columns={"no2": "no2_mol_m2", "jours": "jours_moy"})
    df = df[["gid_4", "commune", "statut", "donneuse_d4", "donneuse_d15", "geometrie", "mois",
             "no2_mol_m2", "jours_moy"]].sort_values(["geometrie", "commune", "mois"])
    NO2_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(NO2_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes, {df['mois'].min()} -> {df['mois'].max()} -> {NO2_CSV}")


if __name__ == "__main__":
    main()
