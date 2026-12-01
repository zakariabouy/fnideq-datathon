"""Chômage et emploi du RGPH 2014 et 2024 par commune : Fnideq face aux municipalités de la région (D62, H4).

Règle écrite avant le calcul : docs/DECISIONS.md, D62 (commit ae254ba), exploratoire.

- chômage : (taux 2024 − taux 2014) − la même variation en moyenne chez les 11 municipalités de comparaison ;
- emploi : ln(actifs occupés 2024 ÷ 2014) − la moyenne de ce logarithme chez les communes de comparaison ;
- test par permutation, unilatéral dans le sens du choc ; p = rang ÷ 12.

Entrées  : data/raw/hcp/reponse_2026-12-01/rgph2014_resultats_tta.xlsx (feuille Ensemble),
           data/raw/hcp/reponse_2026-12-01/rgph2024_indicateurs_tta.xlsx (feuille Population).
Sorties  : reports/tables/emploi_rgph_communes.csv, reports/tables/emploi_rgph_ecarts.csv.
Usage    : python -m src.causal.emploi_rgph
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import openpyxl
import pandas as pd

from src.config import HCP_REPONSE_DIR, TABLES_DIR

TRAITEES = ["Fnideq", "M'diq", "Martil"]
COMPARAISON = ["Al Hoceima", "Bni Bouayach", "Imzouren", "Targuist", "Ajdir", "Chefchaouen", "Ksar El Kebir",
               "Larache", "Ouezzane", "Assilah", "Gueznaia"]
# Colonnes (0 = première) : ensemble des deux sexes.
C2014 = {"nom": 7, "actifs": 51, "chomage": 54}
C2024 = {"nom": 1, "chomage": 57, "occupes": 58}


def cle(nom: str) -> str:
    nom = re.sub(r"\(Mun\.\)|^Commune (de |d'|du )", "", str(nom)).strip()
    nom = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", nom)


def lire(fichier: str, feuille: str, colonnes: dict[str, int], filtre) -> pd.DataFrame:
    ws = openpyxl.load_workbook(HCP_REPONSE_DIR / fichier, read_only=True, data_only=True)[feuille]
    lignes = []
    for r in ws.iter_rows(values_only=True):
        nom = r[colonnes["nom"]]
        if nom and filtre(str(nom)):
            lignes.append({k: r[i] for k, i in colonnes.items()})
    d = pd.DataFrame(lignes)
    d["cle"] = d["nom"].map(cle)
    return d.drop_duplicates("cle")


def main() -> None:
    a = lire("rgph2014_resultats_tta.xlsx", "Ensemble", C2014, lambda n: "(Mun.)" in n)
    a["occupes"] = a["actifs"] * (1 - a["chomage"] / 100)
    b = lire("rgph2024_indicateurs_tta.xlsx", "Population", C2024, lambda n: n.startswith("Commune "))
    unites = {cle(u): u for u in TRAITEES + COMPARAISON}
    d = a[["cle", "chomage", "occupes"]].merge(b[["cle", "chomage", "occupes"]], on="cle", suffixes=("_2014", "_2024"))
    d = d[d["cle"].isin(unites)].copy()
    d.insert(0, "commune", d["cle"].map(unites))
    manquantes = set(unites.values()) - set(d["commune"])
    if manquantes:
        raise SystemExit(f"Communes introuvables dans l'un des fichiers : {sorted(manquantes)}")
    d["statut"] = np.where(d["commune"].isin(TRAITEES), "traitee", "comparaison")
    d["var_chomage_points"] = d["chomage_2024"] - d["chomage_2014"]
    d["log_emploi"] = np.log(d["occupes_2024"] / d["occupes_2014"])
    d = d.drop(columns="cle")

    lignes = []
    comp = d[d["statut"] == "comparaison"].set_index("commune")
    for mesure, colonne, sens in [("chômage (points)", "var_chomage_points", 1), ("emploi (log)", "log_emploi", -1)]:
        v = comp[colonne]
        placebos = np.array([v[c] - v.drop(c).mean() for c in v.index])
        for c in TRAITEES:
            x = float(d.loc[d["commune"] == c, colonne].iloc[0])
            ecart = x - v.mean()
            rang = 1 + int((sens * placebos >= sens * ecart).sum())
            lignes.append({"mesure": mesure, "commune": c, "type": "traitee", "valeur": x, "moyenne_comparaison": v.mean(),
                           "ecart": ecart, "ecart_pct": 100 * (np.exp(ecart) - 1) if colonne == "log_emploi" else np.nan,
                           "rang_sens_du_choc": rang, "n_unites": len(v) + 1, "p_unilateral": rang / (len(v) + 1)})
        for c, e in zip(v.index, placebos):
            lignes.append({"mesure": mesure, "commune": c, "type": "placebo", "valeur": v[c], "ecart": e,
                           "ecart_pct": 100 * (np.exp(e) - 1) if colonne == "log_emploi" else np.nan})
    res = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    d.round(4).to_csv(TABLES_DIR / "emploi_rgph_communes.csv", index=False, encoding="utf-8", lineterminator="\n")
    res.round(4).to_csv(TABLES_DIR / "emploi_rgph_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(d.round(2).sort_values("var_chomage_points", ascending=False).to_string(index=False))
    print(res[res["type"] == "traitee"].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
