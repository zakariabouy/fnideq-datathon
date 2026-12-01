"""Bâti annuel d'Esri : Fnideq construit-elle moins que ses donneuses depuis 2019 ? (D44 ; tâche 10)

Règle fixée avant le calcul : docs/DECISIONS.md, D44 (commit 1d6ff21).

y = ln(part_bati) ; écart d'une commune = [moyenne de y « après » − moyenne de 2017 à 2019],
moins la même différence en moyenne chez les donneuses. « Après » = 2020-2025 (référence)
ou 2022-2025 (variante b). Test par permutation unilatéral : p = rang ÷ (donneuses + 1).
Donneuses de D15 (référence) et de D4 (variante a).

Entrée  : data/raw/esri/esri_bati_annuel.csv (src.collect.esri_lulc_gee)
Sorties : reports/tables/esri_ecarts.csv, reports/tables/esri_zones.csv.
Usage   : python -m src.causal.bati_esri
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.causal.controle_synthetique import TRAITEES
from src.config import COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, ESRI_BATI_CSV, TABLES_DIR

AVANT = range(2017, 2020)
APRES = {"2020-2025": range(2020, 2026), "2022-2025 (variante b)": range(2022, 2026)}


def donneuses() -> dict[str, list[str]]:
    base = json.loads(COMMUNES_GEOJSON.read_text(encoding="utf-8"))["features"]
    elargi = json.loads(COMMUNES_ELARGI_GEOJSON.read_text(encoding="utf-8"))["features"]
    return {"D15": sorted(f["properties"]["commune"] for f in elargi),
            "D4": sorted(f["properties"]["commune"] for f in base if f["properties"]["statut"] == "donneuse")}


def main() -> None:
    df = pd.read_csv(ESRI_BATI_CSV)
    communes = df[df["type"] == "commune"].pivot(index="annee", columns="nom", values="part_bati")
    nulles = [c for c in communes.columns if (communes[c] <= 0).any()]
    for c in nulles:
        print(f"{c} retirée (part bâtie nulle au moins une année)")
    y = np.log(communes.drop(columns=nulles))
    lignes = []
    for groupe, don in donneuses().items():
        don = [d for d in don if d in y.columns]
        for periode, annees in APRES.items():
            diff = y.loc[list(annees)].mean() - y.loc[list(AVANT)].mean()
            placebos = np.array([diff[d] - diff[[o for o in don if o != d]].mean() for d in don])
            for c in TRAITEES:
                ecart = diff[c] - diff[don].mean()
                rang = 1 + int((placebos <= ecart).sum())
                lignes.append({"groupe": groupe, "apres": periode, "commune": c, "type": "traitee",
                               "ecart_log": ecart, "ecart_pct": 100 * (np.exp(ecart) - 1), "rang_unilateral": rang,
                               "n_unites": len(don) + 1, "p_unilateral": rang / (len(don) + 1)})
            for d, e in zip(don, placebos):
                lignes.append({"groupe": groupe, "apres": periode, "commune": d, "type": "placebo",
                               "ecart_log": e, "ecart_pct": 100 * (np.exp(e) - 1)})
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "esri_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    zones = df[df["type"] == "zone"].pivot(index="annee", columns="nom", values="part_bati")
    zones = (100 * zones).round(2)
    zones.reset_index().to_csv(TABLES_DIR / "esri_zones.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab[tab["type"] == "traitee"].drop(columns="type").round(3).to_string(index=False))
    print("\nPart bâtie (%) des zones et de leurs anneaux :")
    print(zones.to_string())
    print("\nPart bâtie (%) des traitées :")
    print((100 * communes[TRAITEES]).round(2).to_string())


if __name__ == "__main__":
    main()
