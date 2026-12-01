"""Dépôts des résidents, sans ceux des MRE : Fnideq a-t-elle moins épargné que ses donneuses ? (D47 ; tâche 7)

Règle fixée avant le calcul : docs/DECISIONS.md, D47 (commit 81d607f).

y = ln(dépôts en fin d'année) ; écart = [moyenne après (2019-2024) − moyenne avant (2014-2018)]
de la commune, moins la même différence en moyenne chez les donneuses. Test par permutation
unilatéral (moins de dépôts) : p = rang ÷ (donneuses + 1).

Mesures : dépôts des résidents (dirhams + devises, référence), dépôts totaux (variante c),
dépôts des MRE (variante d). Donneuses : D16 (15, référence) et D27 (37, variante a).
Variante b : « après » limité à 2022-2024.

Entrées : data/processed/bam_comptes_localites.csv, indice_bam.csv (D16), selection_donneuses_bam.csv (D27).
Sorties : reports/tables/depots_residents_ecarts.csv, depots_residents_part_mre.csv.
Usage   : python -m src.causal.depots_residents
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import BAM_COMPTES_CSV, DATA_PROCESSED, TABLES_DIR

TRAITEES = {"726": "Fnideq", "728": "M'diq", "727": "Martil"}
AVANT = range(2014, 2019)
APRES = {"2019-2024": range(2019, 2025), "2022-2024 (variante b)": range(2022, 2025)}
MESURES = {"residents": ["mt_res_dh", "mt_res_devises"], "total (variante c)": ["mt_total"],
           "MRE (variante d)": ["mt_mre_dh", "mt_mre_devises"]}


def donneuses() -> dict[str, list[str]]:
    d16 = pd.read_csv(DATA_PROCESSED / "indice_bam.csv")
    d16 = d16[d16["statut"] == "donneuse"].drop_duplicates("code_bam")
    d27 = pd.read_csv(DATA_PROCESSED / "selection_donneuses_bam.csv", dtype={"code_localite": str})
    return {"D16": sorted(d16["code_bam"].astype(int).astype(str).str.zfill(3)),
            "D27": sorted(d27.loc[d27["retenue"], "code_localite"])}


def main() -> None:
    c = pd.read_csv(BAM_COMPTES_CSV, dtype={"code_localite": str})
    groupes = donneuses()
    lignes = []
    for mesure, colonnes in MESURES.items():
        c["y"] = np.log(c[colonnes].sum(axis=1).where(lambda s: s > 0))
        large = c.pivot_table(index="annee", columns="code_localite", values="y")
        for groupe, codes in groupes.items():
            don = [d for d in codes if d in large.columns and large[d].notna().all()]
            manquantes = sorted(set(codes) - set(don))
            if manquantes:
                print(f"{mesure}, {groupe} : donneuses sans les 11 années, retirées : {manquantes}")
            for periode, annees in APRES.items():
                diff = large.loc[list(annees)].mean() - large.loc[list(AVANT)].mean()
                placebos = np.array([diff[d] - diff[[o for o in don if o != d]].mean() for d in don])
                for code, nom in TRAITEES.items():
                    ecart = diff[code] - diff[don].mean()
                    rang = 1 + int((placebos <= ecart).sum())
                    lignes.append({"mesure": mesure, "groupe": groupe, "apres": periode, "commune": nom,
                                   "ecart_log": ecart, "ecart_pct": 100 * (np.exp(ecart) - 1),
                                   "rang_unilateral": rang, "n_unites": len(don) + 1,
                                   "p_unilateral": rang / (len(don) + 1)})
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "depots_residents_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")

    c["part_mre"] = 100 * (c["mt_mre_dh"] + c["mt_mre_devises"]) / c["mt_total"]
    part = c.pivot_table(index="annee", columns="code_localite", values="part_mre")
    sortie = pd.DataFrame({nom: part[code] for code, nom in TRAITEES.items()})
    for groupe, codes in groupes.items():
        sortie[f"médiane des donneuses de {groupe}"] = part[[d for d in codes if d in part.columns]].median(axis=1)
    sortie.round(2).reset_index().to_csv(TABLES_DIR / "depots_residents_part_mre.csv", index=False,
                                         encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))
    print("\nPart des MRE dans les dépôts (%) :")
    print(sortie.round(1).to_string())


if __name__ == "__main__":
    main()
