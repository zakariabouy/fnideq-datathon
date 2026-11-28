"""Lumières nocturnes VIIRS pixel par pixel dans les quatre communes traitées (D21, analyse C).

Rôle : une zone d'activités (11 à 13 ha) est plus petite qu'un pixel VIIRS
(environ 375 × 463 m, 17 ha). Pour voir si la lumière a augmenté autour d'elle,
il faut la lumière de chaque pixel, et pas seulement la somme par commune
(src.collect.viirs_gee). Voir docs/DECISIONS.md, D21.

Communes : Fnideq, M'diq, Martil et Alliyene (statut « traitee » de
communes.geojson). Les pixels de M'diq, Martil et Alliyene servent de fausses
zones (placebos dans l'espace) : ils subissent les mêmes chocs régionaux.

Entrée  : data/processed/communes.geojson (src.collect.boundaries)
Sortie  : data/raw/viirs/viirs_pixels_traitees.csv, une ligne par pixel et par mois :
          commune, lon, lat (centre du pixel), mois, avg_rad, cf_cvg.
          Seuls les pixels « éclairés » du masque de D2 sont gardés.
Cache   : data/raw/viirs/_pixels/, une année par fichier (gitignoré).

Calcul :
- même collection que l'indicateur (NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG, D1),
  dans sa grille native : aucun rééchantillonnage ;
- un pixel appartient à la commune qui contient son centre ; si deux contours GADM
  se chevauchent à cet endroit, à celle qui couvre la plus grande part du pixel ;
- avg_rad est gardé brut (négatifs compris) : la mise à 0 se fait dans l'analyse
  (src.causal.proximite).

Prérequis : un projet Google Cloud enregistré pour Earth Engine, puis
    earthengine authenticate
Usage (depuis la racine du repo) :
    python -m src.collect.viirs_pixels_gee --project fnideq-datathon
    python -m src.collect.viirs_pixels_gee --project fnideq-datathon --fin 2026-09
"""
from __future__ import annotations

import argparse
import os
import re

import ee
import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from src.collect.viirs_gee import masque_eclaire
from src.config import COMMUNES_GEOJSON, DATA_RAW, DATE_DEBUT, VIIRS_MONTHLY, VIIRS_PIXELS_CSV

FIN_D21 = "2026-09"  # dernier mois fixé par D21, comme pour les lumières de D15
DOSSIER_CACHE = DATA_RAW / "viirs" / "_pixels"
PIXEL_DEG = 15 / 3600  # taille d'un pixel VIIRS
MARGE_DEG = 0.01  # marge autour des communes pour la demande à Earth Engine
# Nom des bandes après toBands() : « AAAAMMJJ_avg_rad » (identifiant de l'image + bande).
BANDE = re.compile(r"^(\d{4})(\d{2})\d{2}_(avg_rad|cf_cvg)$")


def communes_traitees() -> gpd.GeoDataFrame:
    communes = gpd.read_file(COMMUNES_GEOJSON)
    return communes.loc[communes["statut"] == "traitee", ["commune", "geometry"]].reset_index(drop=True)


def extraire_periode(debut: str, fin: str, region: ee.Geometry, eclaire: ee.Image) -> pd.DataFrame:
    """Tous les pixels du rectangle, un mois par colonne (avg_rad_AAAA-MM, cf_cvg_AAAA-MM)."""
    collection = ee.ImageCollection(VIIRS_MONTHLY).filterDate(debut, fin).select(["avg_rad", "cf_cvg"])
    projection = collection.first().select("avg_rad").projection()
    pile = collection.toBands().addBands(eclaire).addBands(ee.Image.pixelLonLat())
    # Grille native VIIRS : pixelLonLat donne le centre de chaque pixel.
    echantillon = pile.sample(region=region, projection=projection, dropNulls=False,
                              tileScale=4, geometries=False)
    df = pd.DataFrame([f["properties"] for f in echantillon.getInfo()["features"]])
    renommer = {}
    for col in df.columns:
        m = BANDE.match(col)
        if m:
            renommer[col] = f"{m.group(3)}_{m.group(1)}-{m.group(2)}"
        elif col not in ("eclaire", "longitude", "latitude"):
            raise ValueError(f"Bande inattendue : {col}")
    return df.rename(columns=renommer)


def en_long(large: pd.DataFrame, communes: gpd.GeoDataFrame) -> pd.DataFrame:
    """Une ligne par pixel et par mois, pixels éclairés dont le centre est dans une commune."""
    pixels = gpd.GeoDataFrame(large, geometry=gpd.points_from_xy(large["longitude"], large["latitude"]),
                              crs=4326)
    pixels = gpd.sjoin(pixels, communes, predicate="within", how="inner").drop(columns="index_right")
    pixels = pixels[pixels["eclaire"] == 1]
    valeurs = [c for c in pixels.columns if c.startswith(("avg_rad_", "cf_cvg_"))]
    long = pixels[["commune", "longitude", "latitude", *valeurs]].melt(
        id_vars=["commune", "longitude", "latitude"], var_name="variable", value_name="valeur")
    long["mois"] = long["variable"].str[-7:]
    long["variable"] = long["variable"].str[:-8]
    # pivot (et non pivot_table) : garde exactement les pixels présents, valeurs vides comprises,
    # sans fabriquer toutes les combinaisons commune × longitude × latitude.
    df = long.pivot(index=["commune", "longitude", "latitude", "mois"], columns="variable",
                    values="valeur").reset_index()
    df.columns.name = None
    return df.rename(columns={"longitude": "lon", "latitude": "lat"})


def resoudre_chevauchements(df: pd.DataFrame, communes: gpd.GeoDataFrame) -> pd.DataFrame:
    """Les contours GADM de communes voisines se chevauchent par endroits (quelques hectares).
    Un pixel dont le centre tombe dans un chevauchement va à la commune qui couvre la plus
    grande part de sa surface."""
    pixels = df[["commune", "lon", "lat"]].drop_duplicates()
    doubles = pixels[pixels.duplicated(["lon", "lat"], keep=False)]
    if doubles.empty:
        return df
    communes_utm = communes.set_index("commune").to_crs(32630).geometry
    garder = []
    for (lon, lat), groupe in doubles.groupby(["lon", "lat"]):
        carre = gpd.GeoSeries([box(lon - PIXEL_DEG / 2, lat - PIXEL_DEG / 2, lon + PIXEL_DEG / 2,
                                   lat + PIXEL_DEG / 2)], crs=4326).to_crs(32630).iloc[0]
        parts = {c: carre.intersection(communes_utm[c]).area for c in groupe["commune"]}
        choix = max(parts, key=parts.get)
        print(f"Pixel ({lon:.4f}, {lat:.4f}) dans {' et '.join(parts)} : rattaché à {choix}")
        garder.append((lon, lat, choix))
    a_retirer = doubles.merge(pd.DataFrame(garder, columns=["lon", "lat", "choix"]), on=["lon", "lat"])
    a_retirer = a_retirer[a_retirer["commune"] != a_retirer["choix"]][["commune", "lon", "lat"]]
    cle = df.set_index(["commune", "lon", "lat"]).index
    return df[~cle.isin(a_retirer.set_index(["commune", "lon", "lat"]).index)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    parser.add_argument("--fin", metavar="AAAA-MM", default=FIN_D21,
                        help=f"dernier mois à extraire (défaut : {FIN_D21}, fixé par D21)")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    date_fin = (pd.Period(args.fin, freq="M") + 1).start_time.strftime("%Y-%m-%d")  # borne exclusive

    ee.Initialize(project=args.project)
    communes = communes_traitees()
    ouest, sud, est, nord = communes.total_bounds
    region = ee.Geometry.Rectangle([ouest - MARGE_DEG, sud - MARGE_DEG, est + MARGE_DEG, nord + MARGE_DEG])
    eclaire = masque_eclaire()

    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    morceaux = []
    for annee in range(int(DATE_DEBUT[:4]), int(date_fin[:4]) + 1):
        debut, fin = max(f"{annee}-01-01", DATE_DEBUT), min(f"{annee + 1}-01-01", date_fin)
        if debut >= fin:
            break
        cache = DOSSIER_CACHE / f"{debut[:7]}_{fin[:7]}.csv"
        if not cache.exists():
            large = extraire_periode(debut, fin, region, eclaire)
            en_long(large, communes).to_csv(cache, index=False, encoding="utf-8", lineterminator="\n")
        morceau = pd.read_csv(cache)
        print(f"{annee} : {morceau['mois'].nunique()} mois, "
              f"{morceau.groupby(['lon', 'lat']).ngroups} pixels éclairés")
        morceaux.append(morceau)

    df = resoudre_chevauchements(pd.concat(morceaux, ignore_index=True), communes)
    df["lon"] = df["lon"].round(6)
    df["lat"] = df["lat"].round(6)
    df["avg_rad"] = df["avg_rad"].round(4)
    df = df[["commune", "lon", "lat", "mois", "avg_rad", "cf_cvg"]]
    df = df.sort_values(["commune", "lat", "lon", "mois"]).reset_index(drop=True)
    # Contrôles : chaque pixel est dans une seule commune et a tous les mois, une fois chacun.
    communes_par_pixel = df.groupby(["lon", "lat"])["commune"].nunique()
    if communes_par_pixel.max() > 1:
        raise ValueError(f"{(communes_par_pixel > 1).sum()} pixels rattachés à plusieurs communes")
    n = df.groupby(["lon", "lat"])["mois"].agg(["nunique", "size"])
    if n["nunique"].nunique() != 1 or (n["nunique"] != n["size"]).any():
        raise ValueError(f"Pixels incomplets ou en double : {n['nunique'].value_counts().to_dict()}")
    VIIRS_PIXELS_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(VIIRS_PIXELS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"\n{len(df)} lignes, {len(n)} pixels, {df['mois'].min()} -> {df['mois'].max()}  ->  "
          f"{VIIRS_PIXELS_CSV}")
    print(df[["commune", "lon", "lat"]].drop_duplicates()["commune"].value_counts()
          .rename("pixels").to_string())


if __name__ == "__main__":
    main()
