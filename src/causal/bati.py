"""Bâti par commune (Dynamic World) : Fnideq a-t-elle continué à construire après 2019 ? (D21, A)

Entrées : data/raw/dynamicworld/dynamicworld_mensuel_communes.csv (traitées et 15 donneuses de D4)
          data/raw/dynamicworld/dynamicworld_mensuel_elargi.csv (20 donneuses de D15)
Sorties : reports/tables/bati_did_effets.csv, bati_did_placebos.csv, bati_did_evenements.csv
          reports/figures/07_bati_etude_evenement_fnideq.png

Méthode (docs/DECISIONS.md, D21, partie A) :
1. Nettoyage (constats de D12) : un mois est mis à vide si part_observee < 0,5.
   Période : 2017-01 à 2026-09.
2. Indice (formule de D7) : 100 × part_bati du mois ÷ moyenne du même mois
   calendaire en 2017-2018, mois valides seulement.
3. Trimestre : moyenne des mois valides (au moins un). Panel cylindré : une
   donneuse à qui il manque un trimestre est retirée, et le script le dit. Un
   trimestre d'indice nul (part bâtie mesurée à 0) compte comme manquant.
4. DiD, placebos et étude d'événement de D17 (src.causal.did), sans changement.
   Le test est unilatéral : le choc prédit une construction plus lente (β < 0).
Deux groupes de donneuses : les 20 de D15 (référence) et les 15 de D4 (variante).

Usage (depuis la racine du repo) :
    python -m src.causal.bati
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.causal import did
from src.causal.controle_synthetique import STATUT_ELARGI, TRAITEES, ecrire
from src.config import DW_CSV, DW_ELARGI_CSV, FIGURES_DIR

PERIODE = ("2017-01", "2026-09")
BASE = ("2017", "2018")
SEUIL_OBSERVEE = 0.5
GROUPES = {"bati_elargi": "D15", "bati_base": "D4"}  # groupe -> règle de choix des donneuses
FIGURE = FIGURES_DIR / "07_bati_etude_evenement_fnideq.png"


def indice_mensuel(df: pd.DataFrame) -> pd.DataFrame:
    """Indice de D7 sur part_bati, commune par commune (mois peu observés mis à vide)."""
    df = df[df["mois"].between(*PERIODE)].copy()
    df.loc[df["part_observee"] < SEUIL_OBSERVEE, "part_bati"] = np.nan
    df["mois_cal"] = df["mois"].str[5:7]
    dans_base = df["mois"].str[:4].between(*BASE)
    reference = (df[dans_base].groupby(["commune", "mois_cal"])["part_bati"].mean()
                 .rename("reference").reset_index())
    df = df.merge(reference, on=["commune", "mois_cal"], how="left")
    with np.errstate(divide="ignore", invalid="ignore"):
        df["indice"] = 100 * df["part_bati"] / df["reference"]
    # Ajout à D21 : une référence nulle ne définit pas d'indice ; le mois est mis à vide.
    df.loc[~np.isfinite(df["indice"]), "indice"] = np.nan
    return df[["commune", "statut", "mois", "indice"]]


def trimestriel(df: pd.DataFrame) -> pd.DataFrame:
    df = df.assign(trimestre=pd.PeriodIndex(df["mois"], freq="Q"))
    trim = (df.dropna(subset=["indice"])
              .groupby(["commune", "statut", "trimestre"], as_index=False)["indice"].mean())
    # Ajout à D21 (avant le calcul des résultats) : un trimestre d'indice nul n'a pas de
    # logarithme ; il compte comme manquant, donc la règle du panel cylindré s'applique.
    return trim[trim["indice"] > 0]


def charger(groupe: str) -> tuple[pd.DataFrame, list[str]]:
    """Panel trimestriel cylindré (commune, trimestre, y = ln de l'indice) et donneuses."""
    base = trimestriel(indice_mensuel(pd.read_csv(DW_CSV)))
    traitees = base[base["commune"].isin(TRAITEES)]
    if groupe == "bati_elargi":
        candidats = trimestriel(indice_mensuel(pd.read_csv(DW_ELARGI_CSV)))
        candidats = candidats[candidats["statut"] == STATUT_ELARGI]
    else:
        candidats = base[base["statut"] == "donneuse"]
    # Trimestres communs aux trois traitées ; une donneuse doit les avoir tous.
    communs = set.intersection(*(set(t["trimestre"]) for _, t in traitees.groupby("commune")))
    traitees = traitees[traitees["trimestre"].isin(communs)]
    candidats = candidats[candidats["trimestre"].isin(communs)]
    n = candidats.groupby("commune")["trimestre"].nunique()
    donneuses = sorted(n.index[n == len(communs)])
    for nom in sorted(set(n.index) - set(donneuses)):
        print(f"{groupe} : {nom} retirée, {n[nom]} trimestres sur {len(communs)}")
    panel = pd.concat([traitees, candidats[candidats["commune"].isin(donneuses)]], ignore_index=True)
    panel["y"] = np.log(panel["indice"])
    if not np.isfinite(panel["y"]).all():
        raise ValueError(f"{groupe} : indice nul ou vide dans le panel")
    return panel[["commune", "trimestre", "y"]], donneuses


def main() -> None:
    resultats, libelles = [], {}
    for groupe, regle in GROUPES.items():
        panel, donneuses = charger(groupe)
        libelles[groupe] = f"Bâti (Dynamic World), {len(donneuses)} donneuses de {regle}"
        print(f"{groupe} : {len(donneuses)} donneuses, {panel['trimestre'].nunique()} trimestres "
              f"({panel['trimestre'].min()} -> {panel['trimestre'].max()})")
        resultats.append(did.analyser(groupe, panel, donneuses))
    effets = pd.concat([r[0] for r in resultats], ignore_index=True)
    placebos = pd.concat([r[1] for r in resultats], ignore_index=True)
    evenements = pd.concat([r[2] for r in resultats], ignore_index=True)
    for df in (effets, placebos, evenements):
        for col in df.select_dtypes("float").columns:
            df[col] = df[col].round(4)
    for col in ("rang_permutation", "n_unites", "rang_pente_avant"):
        effets[col] = effets[col].astype("Int64")
    ecrire(effets, "bati_did_effets.csv")
    ecrire(placebos, "bati_did_placebos.csv")
    ecrire(evenements, "bati_did_evenements.csv")
    did.tracer(evenements, effets, libelles=libelles, figure=FIGURE,
               sources="Dynamic World (Google, Sentinel-2)")

    print("\nEffet moyen après 2019T4 sur le bâti (β en %, IC indicatif, test par permutation) :")
    apres = effets[effets["specification"] == "apres"]
    print(apres[["indicateur", "commune", "effet_pct", "ic95_bas_pct_indicatif",
                 "ic95_haut_pct_indicatif", "rang_permutation", "n_unites", "p_permutation",
                 "pente_avant_pct_an", "rang_pente_avant"]].round(2).to_string(index=False))
    print("\nEffet par phase (%) :")
    par_phase = effets[effets["specification"] != "apres"]
    print(par_phase.pivot_table(index=["indicateur", "specification"], columns="commune",
                                values="effet_pct").round(1).to_string())
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
