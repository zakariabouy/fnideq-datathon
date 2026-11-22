"""Limites communales : GADM 4.1 niveau 4 -> data/processed/communes.geojson.

Pourquoi GADM : geoBoundaries et HDX COD-AB (source HCP) s'arrêtent aux provinces
(niveau 2). GADM 4.1 descend aux communes (1 515 entités). Ses noms ont des
caractères abîmés et le découpage régional est l'ancien (16 régions) : on fait
donc la jointure sur l'identifiant stable GID_4 et on prend les noms propres
dans config/communes.csv.

Licence GADM : usage académique, redistribution interdite. Le fichier brut et
le GeoJSON produit sont gitignorés ; ce script les régénère.

Usage (depuis la racine du repo) :
    python -m src.collect.boundaries
"""
from __future__ import annotations

import json
import sys
import urllib.request
import zipfile

import geopandas as gpd
import pandas as pd

from src.config import COMMUNES_CSV, COMMUNES_GEOJSON, GADM_URL, GADM_ZIP


def telecharger_gadm() -> None:
    """Télécharge l'archive GADM si elle n'est pas déjà là."""
    if GADM_ZIP.exists():
        return
    GADM_ZIP.parent.mkdir(parents=True, exist_ok=True)
    print(f"Téléchargement de {GADM_URL} ...")
    urllib.request.urlretrieve(GADM_URL, GADM_ZIP)


def charger_gadm() -> gpd.GeoDataFrame:
    with zipfile.ZipFile(GADM_ZIP) as z:
        geojson = json.load(z.open("gadm41_MAR_4.json"))
    return gpd.GeoDataFrame.from_features(geojson["features"], crs="EPSG:4326")


def main() -> None:
    telecharger_gadm()
    gadm = charger_gadm()
    selection = pd.read_csv(COMMUNES_CSV, dtype=str)

    manquantes = set(selection["gid_4"]) - set(gadm["GID_4"])
    if manquantes:
        sys.exit(f"GID_4 absents de GADM : {sorted(manquantes)}")

    communes = gadm[["GID_4", "NAME_4", "geometry"]].merge(
        selection, left_on="GID_4", right_on="gid_4", how="inner"
    )
    # Contrôle : le nom GADM doit correspondre à celui attendu dans la config.
    ecarts = communes[communes["NAME_4"] != communes["nom_gadm"]]
    if not ecarts.empty:
        sys.exit(f"Noms GADM inattendus :\n{ecarts[['gid_4', 'NAME_4', 'nom_gadm']]}")

    communes = communes.drop(columns=["GID_4", "NAME_4"])
    # Surface en km² (projection UTM 30N, adaptée au nord du Maroc).
    communes["surface_km2"] = communes.to_crs(32630).area.div(1e6).round(2)

    COMMUNES_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    communes.to_file(COMMUNES_GEOJSON, driver="GeoJSON")
    print(communes[["commune", "statut", "type_commune", "surface_km2"]].to_string(index=False))
    print(f"\n{len(communes)} communes écrites dans {COMMUNES_GEOJSON}")


if __name__ == "__main__":
    main()
