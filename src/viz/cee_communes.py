"""Établissements économiques de 2023 (CEE) : Fnideq, M'diq et Martil face aux 20 donneuses de D15 (D63, descriptif).

Règle : docs/DECISIONS.md, D63 (commit ae254ba). Une photo de 2023, après le choc ; rang de Fnideq parmi
les 23 communes, sans p-valeur.

- M1 : établissements à but lucratif pour 1 000 habitants (population légale 2024) ;
- M2 : emplois permanents de ces établissements pour 1 000 habitants ;
- M3 : part des établissements à but lucratif créés en 2020 ou après ;
- M4 : part du commerce parmi ces établissements.

Entrées  : data/raw/hcp/reponse_2026-12-01/cee2023_emploi_commune.xlsx ; population 2024 de
           data/processed/hcp_communes.csv et hcp_communes_elargi.csv (D9, D23).
Sortie   : reports/tables/cee_communes.csv
Usage    : python -m src.viz.cee_communes
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import openpyxl
import pandas as pd

from src.config import HCP_CSV, HCP_ELARGI_CSV, HCP_REPONSE_DIR, TABLES_DIR

TRAITEES = ["Fnideq", "M'diq", "Martil"]
# Colonnes de la feuille CEE (0 = première).
C = {"nom": 6, "etab": 11, "emplois": 12, "commerce": 15, "crees_2020": 28}
COLS_DATES = list(range(22, 29))  # classes de date de création, avant 1956 à 2020 et +


def cle(nom: str) -> str:
    nom = re.sub(r"^(Municipalit[ée]|Commune|Arrondissement)\s*:\s*", "", str(nom)).strip()
    nom = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", nom)


def main() -> None:
    ws = openpyxl.load_workbook(HCP_REPONSE_DIR / "cee2023_emploi_commune.xlsx", read_only=True, data_only=True)["CEE"]
    lignes = []
    for r in ws.iter_rows(min_row=8, values_only=True):
        if r[C["nom"]] and isinstance(r[C["etab"]], (int, float)):
            lignes.append({"nom_cee": r[C["nom"]], "etablissements": r[C["etab"]], "emplois": r[C["emplois"]],
                           "commerce": r[C["commerce"]], "crees_2020_et_plus": r[C["crees_2020"]],
                           "etab_dates_renseignees": sum(r[i] or 0 for i in COLS_DATES)})
    cee = pd.DataFrame(lignes)
    cee["cle"] = cee["nom_cee"].map(cle)
    hcp = pd.concat([pd.read_csv(HCP_CSV), pd.read_csv(HCP_ELARGI_CSV)])
    unites = hcp[hcp["commune"].isin(TRAITEES) | (hcp["statut"] == "donneuse_elargie")].drop_duplicates("commune")
    unites = unites[["commune", "nom_hcp", "population_2024"]].copy()
    unites["cle"] = unites["nom_hcp"].map(cle)
    # Une commune peut apparaître deux fois au CEE (municipalité et commune rurale homonyme) : on garde la
    # municipalité, puis la ligne au plus grand nombre d'établissements.
    cee["municipalite"] = cee["nom_cee"].str.startswith("Municipalit")
    cee = cee.sort_values(["municipalite", "etablissements"], ascending=False).drop_duplicates("cle")
    d = unites.merge(cee, on="cle", how="left")
    manquantes = d.loc[d["etablissements"].isna(), "commune"].tolist()
    if manquantes:
        raise SystemExit(f"Communes introuvables au CEE : {manquantes}")
    d["statut"] = np.where(d["commune"].isin(TRAITEES), "traitee", "donneuse_d15")
    d["m1_etab_pour_1000_hab"] = 1000 * d["etablissements"] / d["population_2024"]
    d["m2_emplois_pour_1000_hab"] = 1000 * d["emplois"] / d["population_2024"]
    d["m3_part_creees_2020_pct"] = 100 * d["crees_2020_et_plus"] / d["etab_dates_renseignees"]
    d["m4_part_commerce_pct"] = 100 * d["commerce"] / d["etablissements"]
    for m in ["m1_etab_pour_1000_hab", "m2_emplois_pour_1000_hab", "m3_part_creees_2020_pct", "m4_part_commerce_pct"]:
        d[f"rang_{m[:2]}"] = d[m].rank(ascending=False, method="min").astype(int)
    d = d.drop(columns=["cle", "municipalite"]).sort_values(["statut", "commune"], ascending=[False, True])
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    d.round(3).to_csv(TABLES_DIR / "cee_communes.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 220)
    cols = ["commune", "nom_cee", "population_2024", "etablissements", "m1_etab_pour_1000_hab", "rang_m1",
            "m2_emplois_pour_1000_hab", "rang_m2", "m3_part_creees_2020_pct", "rang_m3", "m4_part_commerce_pct", "rang_m4"]
    print(d[cols].round(1).to_string(index=False))
    don = d[d["statut"] == "donneuse_d15"]
    print("Médianes des donneuses :", don[["m1_etab_pour_1000_hab", "m2_emplois_pour_1000_hab",
                                           "m3_part_creees_2020_pct", "m4_part_commerce_pct"]].median().round(1).to_dict())


if __name__ == "__main__":
    main()
