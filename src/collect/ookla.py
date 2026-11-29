"""Présence mesurée par Ookla : appareils et tests Speedtest mobiles, par commune et par trimestre (D37).

Source : Ookla Open Data, « Speedtest by Ookla Global Fixed and Mobile Network Performance
Maps », tuiles mobiles (zoom 16, environ 600 m), un fichier Parquet par trimestre
(https://ookla-open-data.s3.amazonaws.com), licence CC BY-NC-SA 4.0.

Étapes, pour chaque trimestre de 2019T1 à --fin :
1. télécharger le fichier (150 à 185 Mo) dans un dossier temporaire HORS du projet (--cache ;
   le projet est dans OneDrive, qui synchroniserait 5 Go), noter son adresse, sa taille et son
   empreinte SHA-256, puis l'effacer après extraction ;
2. garder les tuiles du rectangle qui contient nos communes, et les rattacher à la commune GADM
   qui contient leur centre ; cache par trimestre dans data/raw/ookla/_tuiles/ (gitignoré) ;
3. sommer, par commune : tuiles, tests, appareils, et le débit descendant moyen pondéré par les tests.

Sorties : data/raw/ookla/ookla_fichiers.csv, data/raw/ookla/ookla_trimestriel_communes.csv

Usage (depuis la racine du repo) :
    python -m src.collect.ookla --fin 2026Q3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import time
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.config import COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, OOKLA_CSV, OOKLA_DIR, OOKLA_FICHIERS_CSV

URL = ("https://ookla-open-data.s3.amazonaws.com/parquet/performance/type=mobile/year={a}/"
       "quarter={q}/{a}-{m:02d}-01_performance_mobile_tiles.parquet")
ZOOM = 16
ZOOM_PREFIXE = 7
DOSSIER_TUILES = OOKLA_DIR / "_tuiles"
AGENT = {"User-Agent": "fnideq-datathon (recherche universitaire)"}


def tuile(lon: float, lat: float, z: int) -> tuple[int, int]:
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    lat_r = np.radians(lat)
    y = int((1 - np.log(np.tan(lat_r) + 1 / np.cos(lat_r)) / np.pi) / 2 * n)
    return x, y


def quadkey(x: int, y: int, z: int) -> str:
    return "".join(str(((x >> (z - 1 - i)) & 1) + 2 * ((y >> (z - 1 - i)) & 1)) for i in range(z))


def prefixes(bornes) -> list[str]:
    """Quadkeys de zoom ZOOM_PREFIXE qui couvrent le rectangle (ouest, sud, est, nord)."""
    o, s, e, n = bornes
    x0, y0 = tuile(o, n, ZOOM_PREFIXE)
    x1, y1 = tuile(e, s, ZOOM_PREFIXE)
    return [quadkey(x, y, ZOOM_PREFIXE) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]


def centres(quadkeys: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """Centre (lon, lat) de tuiles de zoom 16 à partir de leur quadkey."""
    chiffres = np.array([list(q) for q in quadkeys], dtype=np.int64)
    poids = 2 ** np.arange(ZOOM - 1, -1, -1)
    x = ((chiffres & 1) * poids).sum(axis=1)
    y = (((chiffres >> 1) & 1) * poids).sum(axis=1)
    n = 2 ** ZOOM
    lon = (x + 0.5) / n * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (y + 0.5) / n))))
    return lon, lat


def communes() -> gpd.GeoDataFrame:
    """Traitées et donneuses de D4 (communes.geojson), donneuses de D15 (communes_elargi.geojson)."""
    base = gpd.read_file(COMMUNES_GEOJSON)[["gid_4", "commune", "statut", "geometry"]]
    elargi = gpd.read_file(COMMUNES_ELARGI_GEOJSON)[["gid_4", "commune", "geometry"]]
    d15 = set(elargi["gid_4"])
    tout = pd.concat([base, elargi[~elargi["gid_4"].isin(base["gid_4"])].assign(statut="donneuse_elargie")],
                     ignore_index=True)
    tout["donneuse_d15"] = tout["gid_4"].isin(d15)
    return gpd.GeoDataFrame(tout, crs="EPSG:4326")


def telecharger(url: str, chemin: Path, essais: int = 4) -> None:
    for essai in range(1, essais + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300) as r, \
                    open(chemin, "wb") as f:
                while bloc := r.read(1 << 20):
                    f.write(bloc)
            return
        except OSError:
            if essai == essais:
                raise
            time.sleep(30 * essai)


def tuiles_trimestre(trimestre: pd.Period, zones: gpd.GeoDataFrame, cache: Path) -> tuple[pd.DataFrame, dict]:
    sortie = DOSSIER_TUILES / f"{trimestre}.csv"
    fichier = json.loads((DOSSIER_TUILES / f"{trimestre}.json").read_text()) if sortie.exists() else None
    if fichier is not None:
        return pd.read_csv(sortie, dtype={"quadkey": str, "gid_4": str}), fichier
    a, q = trimestre.year, trimestre.quarter
    url = URL.format(a=a, q=q, m=3 * q - 2)
    chemin = cache / Path(url).name
    if not chemin.exists():
        telecharger(url, chemin)
    contenu_sha = hashlib.sha256()
    with open(chemin, "rb") as f:
        while bloc := f.read(1 << 20):
            contenu_sha.update(bloc)
    fichier = {"trimestre": str(trimestre), "url": url, "taille_octets": chemin.stat().st_size,
               "sha256": contenu_sha.hexdigest()}

    table = pq.read_table(chemin, columns=["quadkey", "tests", "devices", "avg_d_kbps"])
    masque = None
    for p in prefixes(zones.total_bounds):
        m = pc.starts_with(table["quadkey"], p)
        masque = m if masque is None else pc.or_(masque, m)
    df = table.filter(masque).to_pandas()
    lon, lat = centres(df["quadkey"])
    points = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326")
    jointes = gpd.sjoin(points, zones[["gid_4", "geometry"]], predicate="within")
    jointes = pd.DataFrame(jointes.drop(columns=["geometry", "index_right"]))
    DOSSIER_TUILES.mkdir(parents=True, exist_ok=True)
    jointes.to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
    (DOSSIER_TUILES / f"{trimestre}.json").write_text(json.dumps(fichier))
    chemin.unlink()  # 150 à 185 Mo : le fichier est effacé une fois extrait
    return jointes, fichier


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--fin", required=True, help="dernier trimestre, ex. 2026Q3")
    parser.add_argument("--cache", default=str(Path(tempfile.gettempdir()) / "fnideq_ookla"),
                        help="dossier temporaire des fichiers Parquet, hors du projet")
    args = parser.parse_args()
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    zones = communes()

    fichiers, morceaux = [], []
    for trimestre in pd.period_range("2019Q1", args.fin, freq="Q"):
        tuiles, fichier = tuiles_trimestre(trimestre, zones, cache)
        fichiers.append(fichier)
        tuiles["d_pondere"] = tuiles["avg_d_kbps"] * tuiles["tests"]
        agg = tuiles.groupby("gid_4", as_index=False).agg(
            n_tuiles=("quadkey", "count"), tests=("tests", "sum"), devices=("devices", "sum"),
            d_pondere=("d_pondere", "sum"))
        agg["avg_d_kbps"] = (agg["d_pondere"] / agg["tests"]).round(0)
        morceaux.append(agg.drop(columns="d_pondere").assign(trimestre=str(trimestre)))
        print(f"{trimestre} : {len(tuiles)} tuiles dans nos communes, {int(agg['devices'].sum())} appareils")

    ids = pd.DataFrame(zones.drop(columns="geometry"))
    grille = ids.merge(pd.DataFrame({"trimestre": [str(t) for t in pd.period_range("2019Q1", args.fin, freq="Q")]}),
                       how="cross")
    df = grille.merge(pd.concat(morceaux, ignore_index=True), on=["gid_4", "trimestre"], how="left")
    for col in ("n_tuiles", "tests", "devices"):
        df[col] = df[col].fillna(0).astype(int)
    df = df[["gid_4", "commune", "statut", "donneuse_d15", "trimestre", "n_tuiles", "tests", "devices",
             "avg_d_kbps"]].sort_values(["commune", "trimestre"])
    df.to_csv(OOKLA_CSV, index=False, encoding="utf-8", lineterminator="\n")
    pd.DataFrame(fichiers).to_csv(OOKLA_FICHIERS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"\n{len(df)} lignes, {df['commune'].nunique()} communes  ->  {OOKLA_CSV}")


if __name__ == "__main__":
    main()
