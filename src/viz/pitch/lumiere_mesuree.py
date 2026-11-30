"""Lumière VIIRS mesurée, pixel par pixel, sur toute l'emprise de la maquette de nuit (D41).

La maquette « lumière et indicateurs » couvre la préfecture de M'diq-Fnideq et Ceuta. Pour que
chaque bâtiment y brille selon une mesure, et jamais selon une valeur inventée, il faut la
radiance de tous les pixels de cette emprise, Ceuta et Belyounech compris.

Même source et même masque que l'indicateur :
- collection NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG (D1), grille native, sans rééchantillonnage ;
- seuls les pixels « éclairés » au moins une année de 2014 à 2024 sont gardés (masque de D2) ;
- fonctions reprises de src.collect.viirs_pixels_gee (extraction) et src.collect.viirs_gee (masque).

Chaque pixel est rattaché à la zone qui contient son centre : Ceuta (contour Overture ES-CE),
sinon la commune GADM du dépôt (data/processed/communes.geojson), sinon « autre ».

Sortie : data/raw/viirs/viirs_pixels_maquette.csv : zone, lon, lat, mois, avg_rad, cf_cvg
Cache  : data/raw/pitch/_pixels_maquette/ (une année par fichier, gitignoré)

Usage : python -m src.viz.pitch.lumiere_mesuree --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import os

import ee
import geopandas as gpd
import pandas as pd

from src.collect.viirs_gee import masque_eclaire
from src.collect.viirs_pixels_gee import extraire_periode
from src.config import COMMUNES_GEOJSON, DATA_RAW, DATE_DEBUT
from src.viz.pitch import ville

SORTIE_CSV = DATA_RAW / "viirs" / "viirs_pixels_maquette.csv"
CACHE = DATA_RAW / "pitch" / "_pixels_maquette"
FIN = "2026-09"          # même dernier mois que D21


def zones(pixels: pd.DataFrame) -> pd.Series:
    pts = gpd.GeoSeries(gpd.points_from_xy(pixels.longitude, pixels.latitude), crs=4326)
    ceuta, _ = ville.ceuta_et_maroc()
    communes = gpd.read_file(COMMUNES_GEOJSON).to_crs(4326)[["commune", "geometry"]]
    j = gpd.sjoin(gpd.GeoDataFrame(geometry=pts), communes, predicate="within", how="left")
    j = j[~j.index.duplicated()]
    z = j["commune"].fillna("autre").values
    return pd.Series(["Ceuta" if c else v for c, v in zip(pts.within(ceuta), z)], index=pixels.index)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    args = parser.parse_args()
    ville.configurer("prefecture")
    ee.Initialize(project=args.project)
    region = ee.Geometry.Rectangle(list(ville.BBOX), proj="EPSG:4326", geodesic=False)
    eclaire = masque_eclaire()
    fin_excl = (pd.Period(FIN, freq="M") + 1).start_time.strftime("%Y-%m-%d")
    CACHE.mkdir(parents=True, exist_ok=True)
    morceaux = []
    for annee in range(int(DATE_DEBUT[:4]), int(FIN[:4]) + 1):
        debut, fin = max(f"{annee}-01-01", DATE_DEBUT), min(f"{annee + 1}-01-01", fin_excl)
        cache = CACHE / f"{debut[:7]}.csv"
        if not cache.exists():
            extraire_periode(debut, fin, region, eclaire).to_csv(cache, index=False)
        large = pd.read_csv(cache)
        large = large[large["eclaire"] == 1]
        morceaux.append(large)
        print(f"{annee} : {len(large)} pixels éclairés")
    # toutes les années ont les mêmes pixels : on joint sur la position
    base = morceaux[0][["longitude", "latitude"]].copy()
    base["zone"] = zones(base).values
    long = []
    for m in morceaux:
        cols = [c for c in m.columns if c.startswith(("avg_rad_", "cf_cvg_"))]
        l = m[["longitude", "latitude", *cols]].melt(id_vars=["longitude", "latitude"])
        l["mois"] = l["variable"].str[-7:]
        l["variable"] = l["variable"].str[:-8]
        long.append(l)
    df = pd.concat(long).pivot_table(index=["longitude", "latitude", "mois"], columns="variable",
                                     values="value").reset_index()
    df = df.merge(base, on=["longitude", "latitude"]).rename(columns={"longitude": "lon", "latitude": "lat"})
    df["lon"], df["lat"], df["avg_rad"] = df.lon.round(6), df.lat.round(6), df.avg_rad.round(4)
    df = df[["zone", "lon", "lat", "mois", "avg_rad", "cf_cvg"]].sort_values(["zone", "lat", "lon", "mois"])
    n = df.groupby(["lon", "lat"]).mois.nunique()
    if n.nunique() != 1:
        raise ValueError(f"pixels incomplets : {n.value_counts().to_dict()}")
    df.to_csv(SORTIE_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes, {len(n)} pixels, {df.mois.min()} -> {df.mois.max()} -> {SORTIE_CSV}")
    print(df[["zone", "lon", "lat"]].drop_duplicates().zone.value_counts().to_string())


if __name__ == "__main__":
    main()
