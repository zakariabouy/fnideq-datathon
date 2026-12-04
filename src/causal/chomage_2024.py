"""Chômage et emploi de 2024 : Fnideq, M'diq et Martil face aux 20 villes côtières de D15 (D64, H4).

Règle fixée avant de voir les données : docs/DECISIONS.md, D64 (commit 80049d4).

- mesure principale : taux de chômage des 15 ans et plus (%) ; secondaire : taux d'emploi
  = actifs occupés ÷ population de 15 ans et plus (%) ;
- rang de chaque traitée face aux 20 donneuses, dans le sens du choc ; p = rang ÷ 21.

Entrées  : data/raw/hcp/rgph2024_indicateurs_royaume.xlsx (feuille Population) ; codes 2024 des communes
           dans data/processed/hcp_communes.csv et hcp_communes_elargi.csv.
Sortie   : reports/tables/chomage_2024_communes.csv
Usage    : python -m src.causal.chomage_2024
"""
from __future__ import annotations

import numpy as np
import openpyxl
import pandas as pd

from src.config import HCP_CSV, HCP_ELARGI_CSV, RGPH2024_ROYAUME_XLSX, TABLES_DIR

TRAITEES = ["Fnideq", "M'diq", "Martil"]
# Colonnes de la feuille Population (0 = première) : ensemble des deux sexes.
C = {"code": 0, "nom": 1, "pop_legale": 2, "pop_15": 22, "taux_activite": 56, "chomage": 57, "occupes": 58}


def main() -> None:
    ws = openpyxl.load_workbook(RGPH2024_ROYAUME_XLSX, read_only=True, data_only=True)["Population"]
    lignes = [{k: r[i] for k, i in C.items()} for r in ws.iter_rows(values_only=True)
              if isinstance(r[C["code"]], (int, float)) and str(r[C["nom"]]).startswith("Commune ")]
    rgph = pd.DataFrame(lignes)
    rgph["code"] = rgph["code"].astype(int)
    hcp = pd.concat([pd.read_csv(HCP_CSV), pd.read_csv(HCP_ELARGI_CSV)])
    unites = hcp[hcp["commune"].isin(TRAITEES) | (hcp["statut"] == "donneuse_elargie")].drop_duplicates("commune")
    unites = unites[["commune", "code_hcp_2024"]].assign(code=lambda d: d["code_hcp_2024"].astype(int))
    d = unites.merge(rgph, on="code", how="left")
    manquantes = d.loc[d["chomage"].isna(), "commune"].tolist()
    if manquantes:
        raise SystemExit(f"Communes introuvables dans le RGPH 2024 national : {manquantes}")
    d["taux_emploi"] = 100 * d["occupes"] / d["pop_15"]
    d["statut"] = np.where(d["commune"].isin(TRAITEES), "traitee", "donneuse_d15")
    don = d[d["statut"] == "donneuse_d15"]
    for mesure, sens in [("chomage", 1), ("taux_emploi", -1)]:
        rangs, ps = [], []
        for _, r in d.iterrows():
            autres = don[don["commune"] != r["commune"]][mesure]
            rang = 1 + int((sens * autres > sens * r[mesure]).sum())
            rangs.append(rang)
            ps.append(rang / (len(autres) + 1))
        d[f"rang_{mesure}"] = rangs
        d[f"p_{mesure}"] = ps
    d = d.drop(columns=["code_hcp_2024"]).sort_values("chomage", ascending=False)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    d.round(4).to_csv(TABLES_DIR / "chomage_2024_communes.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 220)
    print(d[["commune", "nom", "statut", "pop_legale", "chomage", "rang_chomage", "p_chomage", "taux_emploi",
             "rang_taux_emploi", "p_taux_emploi"]].round(3).to_string(index=False))
    print("Médianes des donneuses :", don[["chomage", "taux_emploi"]].median().round(1).to_dict())


if __name__ == "__main__":
    main()
