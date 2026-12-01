"""Exportations de l'Espagne vers Ceuta après la fin des porteurs, face aux autres partenaires (D54 ; tâche 19).

Règle fixée avant le calcul : docs/DECISIONS.md, D54 (commit decd004).

Comparaison : pays partenaires hors UE et hors Royaume-Uni, au moins 100 millions d'euros d'exportations
espagnoles en 2018, valeur positive chaque mois de novembre 2017 à février 2020 ; codes non-pays écartés.
Phase 2 (test) : g = moyenne, de novembre 2019 à février 2020, du glissement annuel de ln(exportations) ;
écart de Ceuta face à la moyenne des pays ; rang unilatéral (baisse), p = rang ÷ (pays + 1). Melilla et
le Maroc montrés sans être classés. Phase 4 (description) : écart au même mois d'octobre 2018 - septembre 2019.

Entrée  : data/raw/comext/comext_espagne_partenaires.csv (src.collect.comext)
Sortie  : reports/tables/sebta_commerce_ecarts.csv
Usage   : python -m src.causal.sebta_commerce
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import COMEXT_CSV, TABLES_DIR

UE27 = {"AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT",
        "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "SE", "ES"}
MONTRES = {"XC": "Ceuta", "XL": "Melilla", "MA": "Maroc"}
PHASE2 = ("2019-11", "2020-02")
REFERENCE = ("2018-10", "2019-09")


def main() -> None:
    df = pd.read_csv(COMEXT_CSV, keep_default_na=False, na_values=[""])
    large = df.pivot(index="mois", columns="partenaire", values="valeur_eur")
    large.index = pd.PeriodIndex(large.index, freq="M")
    pays = [p for p in large.columns if len(p) == 2 and p.isalpha() and p[0] not in "QX"
            and p not in UE27 | {"GB"} | set(MONTRES)]
    annee_2018 = large[large.index.year == 2018][pays].sum()
    fenetre = large[(large.index >= pd.Period("2017-11", "M")) & (large.index <= pd.Period("2020-02", "M"))]
    comparaison = [p for p in pays if annee_2018[p] >= 100e6 and (fenetre[p].fillna(0) > 0).all()]
    log = np.log(large.where(large > 0))
    gliss = log - log.shift(12)
    g = gliss[(gliss.index >= pd.Period(PHASE2[0], "M")) & (gliss.index <= pd.Period(PHASE2[1], "M"))].mean()
    ref = log[(log.index >= pd.Period(REFERENCE[0], "M")) & (log.index <= pd.Period(REFERENCE[1], "M"))]
    ref.index = ref.index.month
    apres = log[log.index >= pd.Period("2022-06", "M")]
    base = ref.reindex(apres.index.month)
    base.index = apres.index
    y4 = (apres - base).mean()
    lignes = []
    for phase, stat in [("2 (nov. 2019 - févr. 2020, test)", g), ("4 (juin 2022 - fin, description)", y4)]:
        pool = [p for p in comparaison if pd.notna(stat.get(p))]
        moyenne = stat[pool].mean()
        for code, nom in MONTRES.items():
            e = stat[code] - moyenne
            rang = 1 + int(((stat[pool] - moyenne) < e).sum()) if code == "XC" else None
            lignes.append({"phase": phase, "partenaire": nom, "valeur_log": stat[code], "moyenne_pays_log": moyenne,
                           "ecart_log": e, "ecart_pct": 100 * (np.exp(e) - 1), "rang_unilateral": rang,
                           "n_unites": len(pool) + 1 if rang else None,
                           "p_unilateral": rang / (len(pool) + 1) if rang else None})
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "sebta_commerce_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(comparaison)} pays de comparaison")
    c = large[["XC"]].copy()
    c["glissement_pct"] = 100 * (large["XC"] / large["XC"].shift(12) - 1)
    print(c[(c.index >= pd.Period("2019-07", "M")) & (c.index <= pd.Period("2020-02", "M"))].round(1).to_string())
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
