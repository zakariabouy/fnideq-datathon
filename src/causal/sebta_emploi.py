"""Le marché du travail de Ceuta après la fin des porteurs, face aux 50 provinces espagnoles (D53 ; tâche 19).

Règle fixée avant le calcul : docs/DECISIONS.md, D53 (commit 6e22804).

Phase 2 (test) : g = moyenne, de novembre 2019 à février 2020, de ln(X du mois) − ln(X du même mois un an
plus tôt). Écart de Ceuta = g de Ceuta − moyenne des provinces. Rang unilatéral dans le sens du choc
(chômage : hausse ; affiliés : baisse) parmi Ceuta et les 50 provinces, p = rang ÷ 51. Melilla montrée
sans être classée. Phase 4 (description) : écart au même mois d'octobre 2018 - septembre 2019, de juin
2022 au dernier mois.

Entrée  : data/raw/espagne/emploi_provinces_mensuel.csv (src.collect.espagne_emploi)
Sortie  : reports/tables/sebta_emploi_ecarts.csv
Usage   : python -m src.causal.sebta_emploi
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import ESPAGNE_EMPLOI_CSV, TABLES_DIR

CEUTA, MELILLA = 51, 52
MESURES = {"chômage inscrit (SEPE)": ("paro_registrado", +1), "affiliés (Seguridad Social)": ("afiliados", -1)}
PHASE2 = ("2019-11", "2020-02")
REFERENCE = ("2018-10", "2019-09")


def main() -> None:
    df = pd.read_csv(ESPAGNE_EMPLOI_CSV)
    lignes = []
    for nom, (colonne, sens) in MESURES.items():
        large = df.pivot(index="mois", columns="code_province", values=colonne)
        large.index = pd.PeriodIndex(large.index, freq="M")
        log = np.log(large.where(large > 0))
        provinces = [c for c in large.columns if c not in (CEUTA, MELILLA)]
        gliss = log - log.shift(12)
        g = gliss[(gliss.index >= pd.Period(PHASE2[0], "M")) & (gliss.index <= pd.Period(PHASE2[1], "M"))].mean()
        ref = log[(log.index >= pd.Period(REFERENCE[0], "M")) & (log.index <= pd.Period(REFERENCE[1], "M"))]
        ref.index = ref.index.month
        apres = log[log.index >= pd.Period("2022-06", "M")]
        base = ref.reindex(apres.index.month)
        base.index = apres.index
        y4 = (apres - base).mean()
        for phase, stat in [("2 (nov. 2019 - févr. 2020, test)", g), ("4 (juin 2022 - fin, description)", y4)]:
            pool = [p for p in provinces if pd.notna(stat.get(p))]
            moyenne = stat[pool].mean()
            for code, unite in [(CEUTA, "Ceuta"), (MELILLA, "Melilla")]:
                e = stat[code] - moyenne
                if code == CEUTA:
                    autres = stat[pool] - moyenne
                    rang = 1 + int((sens * autres > sens * e).sum())  # rang 1 = le plus fort dans le sens du choc
                else:
                    rang = None
                lignes.append({"mesure": nom, "phase": phase, "unite": unite, "valeur_log": stat[code],
                               "moyenne_provinces_log": moyenne, "ecart_log": e, "ecart_pct": 100 * (np.exp(e) - 1),
                               "rang_sens_du_choc": rang, "n_unites": len(pool) + 1 if rang else None,
                               "p_unilateral": rang / (len(pool) + 1) if rang else None})
        c = large[[CEUTA]].copy()
        c["glissement_pct"] = 100 * (large[CEUTA] / large[CEUTA].shift(12) - 1)
        print(f"\n{nom}, Ceuta, glissement annuel :")
        print(c[(c.index >= pd.Period("2019-07", "M")) & (c.index <= pd.Period("2020-02", "M"))].round(1).to_string())
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "sebta_emploi_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
