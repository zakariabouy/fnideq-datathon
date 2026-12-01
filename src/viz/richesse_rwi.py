"""Richesse relative de Meta par commune, une photo vers 2021 (D55 ; tâche 25, descriptif).

Moyenne de l'indice (rwi) des mailles dont le centre est dans le contour GADM de chaque commune :
Fnideq, M'diq, Martil et les 20 donneuses de D15. Contrôle : Spearman avec la pauvreté
multidimensionnelle 2024 du HCP (D23).

Entrées : data/raw/meta/morocco_relative_wealth_index.csv, communes.geojson, communes_elargi.geojson,
          hcp_communes.csv, hcp_communes_elargi.csv.
Sortie  : reports/tables/rwi_communes.csv
Usage   : python -m src.viz.richesse_rwi
"""
from __future__ import annotations

import geopandas as gpd
import pandas as pd
from scipy.stats import spearmanr

from src.config import (COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, HCP_CSV, HCP_ELARGI_CSV, META_RWI_CSV,
                        TABLES_DIR)

TRAITEES = ["Fnideq", "M'diq", "Martil"]


def main() -> None:
    rwi = pd.read_csv(META_RWI_CSV)
    points = gpd.GeoDataFrame(rwi, geometry=gpd.points_from_xy(rwi["longitude"], rwi["latitude"]), crs="EPSG:4326")
    base = gpd.read_file(COMMUNES_GEOJSON)
    base = base[base["commune"].isin(TRAITEES)][["gid_4", "commune", "geometry"]]
    elargi = gpd.read_file(COMMUNES_ELARGI_GEOJSON)[["gid_4", "commune", "geometry"]]
    communes = pd.concat([base, elargi], ignore_index=True)
    jointure = gpd.sjoin(points, communes, predicate="within")
    tab = jointure.groupby(["gid_4", "commune"]).agg(rwi_moyen=("rwi", "mean"), erreur_moyenne=("error", "mean"),
                                                     n_mailles=("rwi", "size")).reset_index()
    tab = communes[["gid_4", "commune"]].merge(tab, on=["gid_4", "commune"], how="left")
    tab["statut"] = tab["commune"].map(lambda c: "traitee" if c in TRAITEES else "donneuse_d15")
    tab["rang_du_plus_riche"] = tab["rwi_moyen"].rank(ascending=False, method="min")
    hcp = pd.concat([pd.read_csv(HCP_CSV), pd.read_csv(HCP_ELARGI_CSV)]).drop_duplicates("gid_4")
    tab = tab.merge(hcp[["gid_4", "taux_pauvrete_2024"]], on="gid_4", how="left")
    d = tab.dropna(subset=["rwi_moyen", "taux_pauvrete_2024"])
    rho, p = spearmanr(d["rwi_moyen"], d["taux_pauvrete_2024"])
    tab = tab.sort_values("rwi_moyen", ascending=False)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.round(4).to_csv(TABLES_DIR / "rwi_communes.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))
    print(f"\nSpearman indice / pauvreté 2024 (HCP) : {rho:.2f} (p = {p:.3f}, n = {len(d)})")
    print("Médiane des donneuses :", round(tab.loc[tab["statut"] == "donneuse_d15", "rwi_moyen"].median(), 3))


if __name__ == "__main__":
    main()
