"""Lumières nocturnes NASA Black Marble mensuelles (VNP46A3) par commune.

Rôle : test de robustesse de l'indicateur VIIRS NOAA (src.collect.viirs_gee).
Black Marble part du même capteur, mais avec un traitement indépendant :
correction de la lune, de l'atmosphère, de l'angle de visée et de la neige.
Voir docs/DECISIONS.md, D14.

Entrée  : data/processed/communes.geojson (produit par src.collect.boundaries)
Sorties :
- data/raw/blackmarble/blackmarble_mensuel_communes.csv : une ligne par commune
  et par mois. Versionné dans Git, à déclarer dans data/MANIFEST.md.
- data/raw/blackmarble/rasters/AAAA-MM.tif : raster du mois découpé sur les
  communes, 3 bandes (radiance, qualité, nombre de nuits). Non versionné : à
  copier dans le bucket du projet. Sert aux tests au pixel (halo de Sebta, mer).
- data/raw/blackmarble/_mois/AAAA-MM.csv : résultats mois par mois (cache).
  Une relance reprend là où elle s'est arrêtée.

Source : NASA VNP46A3, collection 2 (archiveSet 5200), variable
NearNadir_Composite_Snow_Free. Composite mensuel, 15 secondes d'arc (environ
460 m), comme NOAA. Les tuiles HDF5 (60 à 80 Mo chacune, 3 tuiles par mois,
environ 30 Go au total) sont téléchargées puis effacées à chaque mois.

Variables calculées, pour chaque commune et chaque mois :
- sol_bm         : somme des radiances (nW/cm²/sr) sur la commune, sans masque.
                   Chaque pixel est pondéré par la part de sa surface dans la
                   commune, comme dans viirs_gee.py.
- n_pix_total    : nombre de pixels de la commune (pondéré par cette part).
- n_pix_valides  : pixels avec une radiance valide (qualité différente de 255).
- part_qualite_faible : part des pixels valides de qualité 1, c'est-à-dire
                   calculés avec 3 nuits ou moins.
- part_comblee   : part des pixels valides de qualité 2, comblés par la NASA à
                   partir de l'historique. Un mois très comblé « recopie » le
                   passé et masque les ruptures : à filtrer.
- nuits_moy      : nombre moyen de nuits utilisées dans le composite.

Prérequis :
1. Compte NASA Earthdata (https://urs.earthdata.nasa.gov) avec le champ
   « Affiliation » rempli, puis un jeton (« Generate Token »).
2. Le jeton dans le fichier .env à la racine du repo (gitignoré), sur une ligne
   BLACKMARBLE_TOKEN=..., ou dans la variable d'environnement du même nom.
   Jamais dans Git, jamais dans le code.
3. L'environnement dédié vbm/, car blackmarblepy exige pandas < 3 alors que le
   projet est en pandas 3 (voir requirements-blackmarble.txt).

Usage (depuis la racine du repo) :
    vbm/bin/python -m src.collect.blackmarble --debut 2019-10 --fin 2019-10   # test sur un mois
    vbm/bin/python -m src.collect.blackmarble                                  # tout
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

import geopandas as gpd
import httpx
import numpy as np
import pandas as pd
import xarray as xr
from blackmarble import TILES, BlackMarble, Product
from exactextract import exact_extract

from src.config import COMMUNES_GEOJSON, DATA_RAW, DATE_DEBUT, DATE_FIN, ROOT

PRODUIT = Product.VNP46A3
COLLECTION = "5200"
VAR_RADIANCE = "NearNadir_Composite_Snow_Free"
VAR_QUALITE = f"{VAR_RADIANCE}_Quality"
VAR_NUITS = f"{VAR_RADIANCE}_Num"

DOSSIER = DATA_RAW / "blackmarble"
SORTIE_CSV = DOSSIER / "blackmarble_mensuel_communes.csv"
DOSSIER_MOIS = DOSSIER / "_mois"
DOSSIER_RASTERS = DOSSIER / "rasters"

MARGE_M = 1000  # marge de découpage, en mètres (environ 2 pixels)

API_LAADS = "https://ladsweb.modaps.eosdis.nasa.gov/api/v2/content/details"
COLONNES_ID = ["gid_4", "commune", "statut"]


def jeton_depuis_env_fichier() -> str | None:
    """Lit BLACKMARBLE_TOKEN dans le fichier .env à la racine du repo (gitignoré), s'il existe."""
    fichier = ROOT / ".env"
    if not fichier.exists():
        return None
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        cle, _, valeur = ligne.partition("=")
        if cle.strip() == "BLACKMARBLE_TOKEN":
            return valeur.strip().strip('"').strip("'") or None
    return None


def tuiles_necessaires(communes: gpd.GeoDataFrame) -> set[str]:
    """Tuiles Black Marble (grille de 10°) qui touchent au moins une commune."""
    jointure = gpd.sjoin(avec_marge(communes), TILES[["TileID", "geometry"]], predicate="intersects")
    return set(jointure["TileID"])


def tuiles_disponibles(mois: pd.Timestamp, communes: gpd.GeoDataFrame) -> set[str]:
    """Tuiles publiées par la NASA pour ce mois (catalogue LAADS, sans jeton)."""
    o, s, e, n = communes.total_bounds.round(2)
    params = {
        "products": PRODUIT.value,
        "archiveSet": COLLECTION,
        "temporalRanges": f"{mois:%Y-%m-%d}..{mois:%Y-%m-%d}",
        "regions": f"[BBOX]W{o} N{n} E{e} S{s}",
    }
    reponse = httpx.get(API_LAADS, params=params, timeout=60)
    # Le catalogue répond 404 quand aucun fichier n'est publié pour ce mois (mois
    # récents) : le mois est alors noté absent, sans relances inutiles.
    if reponse.status_code == 404:
        return set()
    reponse.raise_for_status()
    return {f["name"].split(".")[2] for f in reponse.json().get("content", [])}


def avec_marge(communes: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Communes élargies de MARGE_M mètres, pour le découpage des rasters.

    blackmarblepy découpe le raster en ne gardant que les pixels dont le centre
    est dans une commune. Sans marge, les pixels de bord partiellement inclus
    seraient perdus avant le calcul pondéré d'exactextract.
    """
    return communes.to_crs(32630).buffer(MARGE_M).to_crs(4326).to_frame("geometry")


def rasters_du_mois(bm: BlackMarble, communes: gpd.GeoDataFrame, mois: pd.Timestamp) -> xr.Dataset:
    """Radiance, qualité et nombre de nuits du mois, découpés sur les communes (avec marge).

    Les trois appels réutilisent les mêmes fichiers HDF5 (téléchargés une fois).
    Chaque résultat est chargé en mémoire tout de suite, car blackmarblepy
    réécrit le même GeoTIFF intermédiaire à chaque variable.
    """
    couches = {}
    for nom, variable in [("radiance", VAR_RADIANCE), ("qualite", VAR_QUALITE), ("nuits", VAR_NUITS)]:
        ds = bm.raster(avec_marge(communes), product_id=PRODUIT, date_range=[mois.date()], variable=variable)
        couches[nom] = ds[variable].squeeze(drop=True).load()
    return xr.Dataset(couches)


def statistiques(ds: xr.Dataset, communes: gpd.GeoDataFrame) -> pd.DataFrame:
    """Sommes et parts par commune, pixels pondérés par leur part dans la commune."""
    valide = ds["radiance"].notnull()
    q = ds["qualite"].where(valide)
    couches = {
        "sol_bm": ds["radiance"],
        "n_pix_total": xr.ones_like(ds["radiance"]),
        "n_pix_valides": valide.astype("float32"),
        "faible": (q == 1).astype("float32").where(valide),
        "comblee": (q == 2).astype("float32").where(valide),
        "nuits": ds["nuits"].where(valide),
    }
    # « sum » pondère chaque pixel par sa part de surface dans la commune ;
    # « mean » est la moyenne pondérée de la même façon (NaN ignorés).
    ops = {"sol_bm": "sum", "n_pix_total": "sum", "n_pix_valides": "sum",
           "faible": "mean", "comblee": "mean", "nuits": "mean"}
    res = communes[COLONNES_ID].reset_index(drop=True).copy()
    for nom, da in couches.items():
        stats = exact_extract(rast=da.rio.write_crs("EPSG:4326"), vec=communes, ops=[ops[nom]], output="pandas")
        res[nom] = stats.iloc[:, 0].to_numpy()
    return res.rename(columns={"faible": "part_qualite_faible", "comblee": "part_comblee",
                               "nuits": "nuits_moy"})


def traiter_mois(mois: pd.Timestamp, communes: gpd.GeoDataFrame, token: str) -> pd.DataFrame:
    with tempfile.TemporaryDirectory(prefix="blackmarble_") as tmp:
        bm = BlackMarble(token=token, check_all_tiles_exist=True,
                         drop_values_by_quality_flag=[255], output_directory=Path(tmp),
                         collection=COLLECTION)
        ds = rasters_du_mois(bm, communes, mois)
    # Raster du mois conservé (petit, compressé) pour les tests au pixel.
    DOSSIER_RASTERS.mkdir(parents=True, exist_ok=True)
    ds.to_array("bande").astype("float32").rio.write_crs("EPSG:4326").rio.to_raster(
        DOSSIER_RASTERS / f"{mois:%Y-%m}.tif", compress="DEFLATE", tiled=True)
    res = statistiques(ds, communes)
    res.insert(3, "mois", f"{mois:%Y-%m}")
    return res


def avec_relances(fonction, mois: pd.Timestamp, *args, essais: int = 5):
    """Le serveur LAADS renvoie parfois une erreur passagère (404, 5xx, connexion
    coupée, délai) : on réessaie avec une attente croissante avant d'abandonner."""
    for essai in range(1, essais + 1):
        try:
            return fonction(mois, *args)
        except httpx.HTTPError as erreur:
            if essai == essais:
                raise
            attente = 30 * essai
            print(f"{mois:%Y-%m} : erreur réseau NASA ({erreur.__class__.__name__}), "
                  f"nouvel essai dans {attente} s")
            time.sleep(attente)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--debut", default=DATE_DEBUT[:7], help="premier mois, AAAA-MM")
    parser.add_argument("--fin", default=None, help="dernier mois, AAAA-MM (défaut : dernier publié)")
    args = parser.parse_args()

    token = os.environ.get("BLACKMARBLE_TOKEN") or jeton_depuis_env_fichier()
    if not token:
        sys.exit("Variable BLACKMARBLE_TOKEN absente : voir les prérequis en tête du script.")

    communes = gpd.read_file(COMMUNES_GEOJSON)[COLONNES_ID + ["geometry"]]
    besoin = tuiles_necessaires(communes)
    fin = args.fin or pd.Timestamp(DATE_FIN).strftime("%Y-%m")
    mois_liste = pd.date_range(f"{args.debut}-01", f"{fin}-01", freq="MS")
    print(f"Tuiles nécessaires : {sorted(besoin)} ; {len(mois_liste)} mois demandés")

    DOSSIER_MOIS.mkdir(parents=True, exist_ok=True)
    absents = []
    for mois in mois_liste:
        cache = DOSSIER_MOIS / f"{mois:%Y-%m}.csv"
        if cache.exists():
            continue
        manquantes = besoin - avec_relances(tuiles_disponibles, mois, communes)
        if manquantes:
            absents.append(f"{mois:%Y-%m}")
            print(f"{mois:%Y-%m} : tuiles absentes {sorted(manquantes)}, mois ignoré")
            continue
        res = avec_relances(traiter_mois, mois, communes, token)
        res.to_csv(cache, index=False, encoding="utf-8", lineterminator="\n")
        print(f"{mois:%Y-%m} : ok ({res['sol_bm'].notna().sum()} communes)")

    fichiers = sorted(DOSSIER_MOIS.glob("*.csv"))
    if not fichiers:
        sys.exit("Aucun mois traité.")
    df = pd.concat([pd.read_csv(f, dtype={"gid_4": str}) for f in fichiers], ignore_index=True)
    df = df.sort_values(["commune", "mois"]).reset_index(drop=True)
    df.to_csv(SORTIE_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"\n{len(df)} lignes, {df['commune'].nunique()} communes, "
          f"{df['mois'].min()} -> {df['mois'].max()}  ->  {SORTIE_CSV}")
    if absents:
        print(f"Mois sans données NASA : {absents}")


if __name__ == "__main__":
    main()
