"""Camions en mouvement (Sentinel-2) : moins de camions sur les routes de Fnideq après le choc ? (D51 ; tâche 14)

Règle fixée avant le calcul : docs/DECISIONS.md, D51 (commit d5cad79).

- une image compte pour une commune si au moins 80 % de son masque routier est sans nuage ni ombre ;
- mesure d'une période = nombre moyen de camions par image claire et par 10 km de route ;
- écart d'une commune = ln(après ÷ avant) − moyenne de ce logarithme chez les donneuses de D15 ;
  une commune sans aucun camion « avant » sort (logarithme impossible) ;
- test par permutation, unilatéral (moins de camions) : chaque donneuse traitée à tort face aux
  autres ; p = rang ÷ (donneuses + 1). Le test bilatéral est donné en plus.
- référence : « après » = juin 2022 - octobre 2026 ; variante : novembre 2019 - février 2020.

Entrée  : data/raw/camions/camions_par_image.csv (python -m src.collect.camions_gee).
Sorties : reports/tables/camions_communes.csv, reports/tables/camions_ecarts.csv.
Usage   : python -m src.causal.camions
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.causal.controle_synthetique import TRAITEES
from src.config import CAMIONS_CSV, TABLES_DIR

PART_CLAIRE_MIN = 0.8
AVANT = ("2017-04-01", "2019-09-30")
APRES = {"reference : juin 2022 - octobre 2026": ("2022-06-01", "2026-10-31"),
         "variante : novembre 2019 - fevrier 2020": ("2019-11-01", "2020-02-29")}


def mesures(df: pd.DataFrame) -> pd.DataFrame:
    """Camions par image claire et par 10 km de route, par commune et par période."""
    d = df[df["part_claire"] >= PART_CLAIRE_MIN].copy()
    d["date"] = pd.to_datetime(d["date"])
    d["camions_10km"] = 10 * d["camions"] / d["longueur_km"]
    lignes = []
    for periode, (debut, fin) in {"avant": AVANT, **APRES}.items():
        p = d[(d["date"] >= debut) & (d["date"] <= fin)]
        g = p.groupby("commune").agg(images=("camions", "size"), camions_total=("camions", "sum"),
                                     camions_10km=("camions_10km", "mean"))
        g["periode"] = periode
        lignes.append(g.reset_index())
    return pd.concat(lignes, ignore_index=True)


def ecarts(tab: pd.DataFrame, communes: list[str]) -> pd.DataFrame:
    avant = tab[tab["periode"] == "avant"].set_index("commune")["camions_10km"]
    donneuses = [c for c in communes if c not in TRAITEES]
    lignes = []
    for periode in APRES:
        apres = tab[tab["periode"] == periode].set_index("commune")["camions_10km"]
        log = {}
        for c in communes:
            a, b = avant.get(c, np.nan), apres.get(c, np.nan)
            if pd.isna(a) or pd.isna(b):
                print(f"  {periode} : {c} sort (aucune image claire sur l'une des périodes)")
            elif a == 0:
                print(f"  {periode} : {c} sort (aucun camion « avant », règle de D51)")
            elif b == 0:
                print(f"  {periode} : {c} sort (aucun camion « après » : logarithme impossible)")
            else:
                log[c] = np.log(b / a)
        don = [d for d in donneuses if d in log]
        placebos = np.array([log[d] - np.mean([log[o] for o in don if o != d]) for d in don])
        for c in [t for t in TRAITEES if t in log]:
            ecart = log[c] - np.mean([log[d] for d in don])
            rang_u = 1 + int((placebos <= ecart).sum())
            rang_b = 1 + int((np.abs(placebos) >= abs(ecart)).sum())
            lignes.append({"periode_apres": periode, "commune": c, "type": "traitee", "log_apres_avant": log[c],
                           "ecart_log": ecart, "ecart_pct": 100 * (np.exp(ecart) - 1),
                           "rang_unilateral": rang_u, "rang_bilateral": rang_b, "n_unites": len(don) + 1,
                           "p_unilateral": rang_u / (len(don) + 1), "p_bilateral": rang_b / (len(don) + 1)})
        for d, e in zip(don, placebos):
            lignes.append({"periode_apres": periode, "commune": d, "type": "placebo", "log_apres_avant": log[d],
                           "ecart_log": e, "ecart_pct": 100 * (np.exp(e) - 1)})
    return pd.DataFrame(lignes)


def main() -> None:
    df = pd.read_csv(CAMIONS_CSV)
    communes = sorted(df["commune"].unique())
    tab = mesures(df)
    longueurs = df.groupby("commune")["longueur_km"].first()
    tab["longueur_km"] = tab["commune"].map(longueurs)
    tab["statut"] = np.where(tab["commune"].isin(TRAITEES), "traitee", "donneuse_d15")
    res = ecarts(tab, communes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.round(4).to_csv(TABLES_DIR / "camions_communes.csv", index=False, encoding="utf-8", lineterminator="\n")
    res.round(4).to_csv(TABLES_DIR / "camions_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab.pivot(index="commune", columns="periode", values="camions_10km").round(2).to_string())
    print(tab.pivot(index="commune", columns="periode", values="images").to_string())
    print(res[res["type"] == "traitee"].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
