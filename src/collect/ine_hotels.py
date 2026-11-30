"""Hôtellerie mensuelle par province espagnole, Ceuta et Melilla (INE, EOH, table 2074 ; D48).

API JSON de l'INE (servicios.ine.es/wstempus), sans téléchargement de fichier. Chaque série
porte ses métadonnées : niveau géographique (provinces, communautés et villes autonomes,
total national), mesure (voyageurs, nuitées) et résidence des voyageurs.

Sortie : data/raw/ine/ine_hotels_mensuel.csv, une ligne par unité, mesure, résidence et mois.
Usage  : python -m src.collect.ine_hotels
"""
from __future__ import annotations

import pandas as pd
import requests

from src.config import INE_HOTELS_CSV

API = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/2074"


def main() -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche ; donnees publiques)"
    r = session.get(API, params={"date": "20140101:20261231", "tip": "AM"}, timeout=300)
    r.raise_for_status()
    lignes = []
    for serie in r.json():
        meta = {m["T3_Variable"]: m["Nombre"] for m in serie["MetaData"]}
        if "Provincias" in meta:
            niveau, unite = "province", meta["Provincias"]
        elif "Comunidades y Ciudades Autónomas" in meta:
            niveau, unite = "communaute", meta["Comunidades y Ciudades Autónomas"]
        else:
            niveau, unite = "national", "Nacional"
        mesure = {"Viajero": "viajeros", "Pernoctaciones": "pernoctaciones"}.get(
            meta.get("Concepto turístico"), meta.get("Concepto turístico"))
        residence = meta.get("RESIDENCIA/ORIGEN")
        for d in serie["Data"]:
            if d["Valor"] is None:
                continue
            lignes.append({"code_serie": serie["COD"], "niveau": niveau, "unite": unite, "mesure": mesure,
                           "residence": residence, "mois": d["Fecha"][:7], "type_donnee": d.get("T3_TipoDato"),
                           "valeur": d["Valor"]})
    df = pd.DataFrame(lignes).sort_values(["niveau", "unite", "mesure", "residence", "mois"])
    INE_HOTELS_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(INE_HOTELS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(df.groupby("niveau")["unite"].nunique().to_dict(), df["mois"].min(), "->", df["mois"].max())
    print(sorted(df["unite"].unique())[:80])
    print(df[["mesure", "residence"]].drop_duplicates().to_string(index=False))
    print(f"{len(df)} lignes -> {INE_HOTELS_CSV}")


if __name__ == "__main__":
    main()
