"""La pêche débarquée, placebo sectoriel : M'diq, Fnideq et Martil face aux autres ports (D49 ; tâche 22).

Règle fixée avant le calcul : docs/DECISIONS.md, D49 (commit c3657ad).

y = ln(valeur débarquée de l'année, rapport de l'année) ; écart = [moyenne 2020-2025 − moyenne
2014-2018] de l'unité, moins la même différence en moyenne chez les ports de comparaison
(présents les 12 années avec une valeur positive, hors préfecture de M'diq-Fnideq, province de
Tétouan et Nador). 2019 écartée. Test par permutation, unilatéral (baisse) et bilatéral.

Variantes : (a) poids en tonnes ; (b) « après » = 2022-2025.
Entrée  : data/processed/onp_ports_annuel.csv (src.clean.onp)
Sortie  : reports/tables/peche_ecarts.csv
Usage   : python -m src.causal.peche
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import ONP_PORTS_CSV, TABLES_DIR

TRAITEES = {"MDIQ": "M'diq", "FNIDEQ": "Fnideq", "MARTIL": "Martil"}
# Préfecture de M'diq-Fnideq (Belyounech), province de Tétouan (Oued Laou, Kaa Asras), Nador (D26).
EXCLUS = {"BELYOUNECH", "OUEDLAOU", "KAAASRAS", "NADOR"}
AVANT = range(2014, 2019)
APRES = {"2020-2025": range(2020, 2026), "2022-2025 (variante b)": range(2022, 2026)}
MESURES = {"valeur (kDH)": "valeur_kdh", "poids (t), variante a": "poids_t"}


def main() -> None:
    df = pd.read_csv(ONP_PORTS_CSV)
    lignes = []
    for nom_mesure, colonne in MESURES.items():
        large = df.pivot(index="annee", columns="port", values=colonne)
        complets = [p for p in large.columns if large[p].notna().all() and (large[p] > 0).all()]
        comparaison = sorted(set(complets) - set(TRAITEES) - EXCLUS)
        y = np.log(large[complets])
        for periode, annees in APRES.items():
            diff = y.loc[list(annees)].mean() - y.loc[list(AVANT)].mean()
            placebos = np.array([diff[p] - diff[[o for o in comparaison if o != p]].mean() for p in comparaison])
            for code, nom in TRAITEES.items():
                if code not in complets:
                    print(f"{nom} : pas les 12 années positives pour {nom_mesure}")
                    continue
                ecart = diff[code] - diff[comparaison].mean()
                rang_u = 1 + int((placebos <= ecart).sum())
                rang_b = 1 + int((np.abs(placebos) >= abs(ecart)).sum())
                n = len(comparaison) + 1
                lignes.append({"mesure": nom_mesure, "apres": periode, "unite": nom, "ecart_log": ecart,
                               "ecart_pct": 100 * (np.exp(ecart) - 1), "rang_unilateral": rang_u,
                               "rang_bilateral": rang_b, "n_unites": n, "p_unilateral": rang_u / n,
                               "p_bilateral": rang_b / n})
        print(f"{nom_mesure} : {len(comparaison)} ports de comparaison")
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "peche_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))
    v = df.pivot(index="annee", columns="port", values="valeur_kdh")[list(TRAITEES)]
    print("\nValeur débarquée (milliers de DH) :")
    print(v.to_string())


if __name__ == "__main__":
    main()
