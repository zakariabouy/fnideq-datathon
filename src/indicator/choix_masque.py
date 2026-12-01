"""Choisir le masque des lumières par les données : D2, bâti ou population (D43 ; tâche 32).

Règle fixée avant le calcul : docs/DECISIONS.md, D43 (commit 1ddd405).

Critères, sur les donneuses seulement :
- C1 : Spearman entre Δln(lumière) et Δln(ménages RGPH), 2014 -> 2024, donneuses de D4 et de D15 ;
- C2 : Spearman entre Δln(lumière) et Δln(dépôts bancaires), 2014 -> 2024, donneuses de D16 et de D27.
Lumière : moyenne annuelle des sommes mensuelles de 2014 et de 2024 ; dépôts : moyenne annuelle.
Note = moyenne de C1 et C2 ; on garde D2 si le meilleur masque ne le dépasse que de moins de 0,05.

Entrées : data/raw/viirs/viirs_masques_communes.csv (src.collect.viirs_masques_gee),
          data/processed/hcp_communes.csv, hcp_communes_elargi.csv, indice_bam.csv,
          selection_donneuses_bam.csv, data/raw/bam/bam_localites_mensuel.csv.
Sorties : reports/tables/masque_criteres.csv (une ligne par masque et critère)
          et reports/tables/masque_unites.csv (les variations de chaque donneuse).
Usage : python -m src.indicator.choix_masque
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src.config import (
    BAM_CSV,
    DATA_PROCESSED,
    HCP_CSV,
    HCP_ELARGI_CSV,
    TABLES_DIR,
    VIIRS_MASQUES_CSV,
)

MASQUES = {"d2": "sol_d2", "bati": "sol_bati", "pop": "sol_pop"}
MARGE = 0.05


def lumiere() -> pd.DataFrame:
    v = pd.read_csv(VIIRS_MASQUES_CSV)
    v["annee"] = v["mois"].str[:4].astype(int)
    a = v[v["annee"].isin([2014, 2024])].groupby(["gid_4", "commune", "annee"])[list(MASQUES.values())].mean()
    a = a.unstack("annee")
    out = pd.DataFrame(index=a.index)
    for nom, col in MASQUES.items():
        out[f"dln_lum_{nom}"] = np.log(a[(col, 2024)] / a[(col, 2014)])
    return out.reset_index()


def unites_c1() -> pd.DataFrame:
    base = pd.read_csv(HCP_CSV)
    base = base[base["statut"] == "donneuse"]
    elargi = pd.read_csv(HCP_ELARGI_CSV)
    h = pd.concat([base, elargi]).drop_duplicates("gid_4")
    h["dln_menages"] = np.log(h["menages_2024"] / h["menages_2014"])
    return h[["gid_4", "commune", "dln_menages"]]


def unites_c2() -> pd.DataFrame:
    bam = pd.read_csv(BAM_CSV, dtype={"code_localite": str})
    bam["annee"] = bam["mois"].str[:4].astype(int)
    dep = (bam[bam["annee"].isin([2014, 2024])].groupby(["code_localite", "annee"])["depots_kdh"].mean()
           .unstack("annee"))
    dep["dln_depots"] = np.log(dep[2024] / dep[2014])
    d16 = pd.read_csv(DATA_PROCESSED / "indice_bam.csv")
    d16 = d16[d16["statut"] == "donneuse"].drop_duplicates("gid_4")
    d16["code_localite"] = d16["code_bam"].astype(int).astype(str).str.zfill(3)
    d27 = pd.read_csv(DATA_PROCESSED / "selection_donneuses_bam.csv", dtype={"code_localite": str})
    d27 = d27[d27["retenue"]]
    u = pd.concat([d16[["gid_4", "code_localite"]], d27[["gid_4", "code_localite"]]]).drop_duplicates("gid_4")
    return u.merge(dep[["dln_depots"]], left_on="code_localite", right_index=True, how="inner")


def main() -> None:
    lum = lumiere()
    c1 = unites_c1().merge(lum.drop(columns="commune"), on="gid_4", how="inner")
    c2 = unites_c2().merge(lum, on="gid_4", how="inner")
    lignes = []
    for nom in MASQUES:
        for critere, df, y in [("C1 ménages (RGPH)", c1, "dln_menages"), ("C2 dépôts (BAM)", c2, "dln_depots")]:
            d = df[[f"dln_lum_{nom}", y]].replace([np.inf, -np.inf], np.nan).dropna()
            rho, p = spearmanr(d[f"dln_lum_{nom}"], d[y])
            lignes.append({"masque": nom, "critere": critere, "n": len(d), "spearman": rho, "p": p})
    tab = pd.DataFrame(lignes)
    notes = tab.groupby("masque")["spearman"].mean()
    tab["note_masque"] = tab["masque"].map(notes)
    meilleur = notes.idxmax()
    retenu = meilleur if meilleur != "d2" and notes[meilleur] - notes["d2"] >= MARGE else "d2"
    tab["retenu"] = tab["masque"] == retenu
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "masque_criteres.csv", index=False, encoding="utf-8", lineterminator="\n")
    unites = pd.concat([c1.assign(critere="C1"), c2.assign(critere="C2")], ignore_index=True)
    unites.to_csv(TABLES_DIR / "masque_unites.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(tab.round(3).to_string(index=False))
    print(f"\nNotes : {notes.round(3).to_dict()} ; meilleur : {meilleur} ; retenu selon D43 : {retenu}")


if __name__ == "__main__":
    main()
