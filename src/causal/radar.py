"""Radar Sentinel-1 : Fnideq a-t-elle continué à construire après 2019 ? (D35)

Même question et même test que le bâti Dynamic World de D21 (partie A), avec une mesure
qui ne dépend ni de l'éclairage ni des nuages : la rétrodiffusion radar VV (src.collect.sentinel1_gee).

Entrées : data/raw/sentinel1/sentinel1_mensuel_communes.csv (traitées et 15 donneuses de D4),
          sentinel1_mensuel_elargi.csv (20 donneuses de D15), sentinel1_mensuel_zones.csv (D21, B)
Sorties : reports/tables/radar_did_effets.csv, radar_did_placebos.csv, radar_did_evenements.csv,
          radar_zones_trimestriel.csv ; reports/figures/18_radar_etude_evenement_fnideq.png

Méthode (docs/DECISIONS.md, D35) :
1. Un mois est mis à vide s'il n'a aucune image ou si part_valide < 0,5.
2. Indice (formule de D7) : 100 × vv du mois ÷ moyenne du même mois calendaire en 2015-2018.
3. Trimestre : moyenne des mois valides (au moins un) ; panel cylindré (src.causal.bati).
4. DiD, placebos et étude d'événement de D17 (src.causal.did), test unilatéral (β < 0).
Deux groupes de donneuses : les 20 de D15 (référence) et les 15 de D4 (variante).
Partie descriptive : vv trimestriel des polygones des zones, en base 100 = 2015-2018.

Usage (depuis la racine du repo) :
    python -m src.causal.radar
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.causal import did
from src.causal.bati import trimestriel
from src.causal.controle_synthetique import STATUT_ELARGI, TRAITEES, ecrire
from src.config import FIGURES_DIR, SENTINEL1_CSV, SENTINEL1_ELARGI_CSV, SENTINEL1_ZONES_CSV

PERIODE = ("2015-01", "2026-09")
BASE = ("2015", "2018")
SEUIL_VALIDE = 0.5
GROUPES = {"radar_elargi": "D15", "radar_base": "D4"}
FIGURE = FIGURES_DIR / "18_radar_etude_evenement_fnideq.png"


def indice_mensuel(df: pd.DataFrame) -> pd.DataFrame:
    """Indice de D7 sur vv, commune par commune (mois sans image ou peu couverts mis à vide)."""
    df = df[df["mois"].between(*PERIODE)].copy()
    df.loc[(df["n_images"] == 0) | (df["part_valide"] < SEUIL_VALIDE), "vv"] = np.nan
    df["mois_cal"] = df["mois"].str[5:7]
    dans_base = df["mois"].str[:4].between(*BASE)
    reference = (df[dans_base].groupby(["commune", "mois_cal"])["vv"].mean()
                 .rename("reference").reset_index())
    df = df.merge(reference, on=["commune", "mois_cal"], how="left")
    with np.errstate(divide="ignore", invalid="ignore"):
        df["indice"] = 100 * df["vv"] / df["reference"]
    df.loc[~np.isfinite(df["indice"]), "indice"] = np.nan
    return df[["commune", "statut", "mois", "indice"]]


def charger(groupe: str) -> tuple[pd.DataFrame, list[str]]:
    """Panel trimestriel cylindré (commune, trimestre, y = ln de l'indice) et donneuses."""
    base = trimestriel(indice_mensuel(pd.read_csv(SENTINEL1_CSV)))
    traitees = base[base["commune"].isin(TRAITEES)]
    if groupe == "radar_elargi":
        candidats = trimestriel(indice_mensuel(pd.read_csv(SENTINEL1_ELARGI_CSV)))
        candidats = candidats[candidats["statut"] == STATUT_ELARGI]
    else:
        candidats = base[base["statut"] == "donneuse"]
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


def zones() -> pd.DataFrame:
    """Rétrodiffusion trimestrielle des polygones des zones, base 100 = moyenne 2015-2018."""
    df = pd.read_csv(SENTINEL1_ZONES_CSV)
    df.loc[(df["n_images"] == 0) | (df["part_valide"] < SEUIL_VALIDE), "vv"] = np.nan
    df["trimestre"] = pd.PeriodIndex(df["mois"], freq="Q").astype(str)
    trim = df.dropna(subset=["vv"]).groupby(["commune", "statut", "trimestre"], as_index=False)["vv"].mean()
    ref = trim[trim["trimestre"].str[:4].between(*BASE)].groupby("commune")["vv"].mean().rename("ref")
    trim = trim.merge(ref, on="commune")
    trim["indice"] = 100 * trim["vv"] / trim["ref"]
    return trim.drop(columns="ref")


def main() -> None:
    resultats, libelles = [], {}
    for groupe, regle in GROUPES.items():
        panel, donneuses = charger(groupe)
        libelles[groupe] = f"Radar Sentinel-1 (VV), {len(donneuses)} donneuses de {regle}"
        print(f"{groupe} : {len(donneuses)} donneuses, {panel['trimestre'].nunique()} trimestres "
              f"({panel['trimestre'].min()} -> {panel['trimestre'].max()})")
        resultats.append(did.analyser(groupe, panel, donneuses))
    effets = pd.concat([r[0] for r in resultats], ignore_index=True)
    placebos = pd.concat([r[1] for r in resultats], ignore_index=True)
    evenements = pd.concat([r[2] for r in resultats], ignore_index=True)
    z = zones()
    for df in (effets, placebos, evenements, z):
        for col in df.select_dtypes("float").columns:
            df[col] = df[col].round(4)
    for col in ("rang_permutation", "n_unites", "rang_pente_avant"):
        effets[col] = effets[col].astype("Int64")
    ecrire(effets, "radar_did_effets.csv")
    ecrire(placebos, "radar_did_placebos.csv")
    ecrire(evenements, "radar_did_evenements.csv")
    ecrire(z, "radar_zones_trimestriel.csv")
    did.tracer(evenements, effets, libelles=libelles, figure=FIGURE,
               sources="Copernicus Sentinel-1 (COPERNICUS/S1_GRD, Earth Engine)")

    print("\nEffet moyen après 2019T4 sur la rétrodiffusion (β en %, IC indicatif, test par permutation) :")
    apres = effets[effets["specification"] == "apres"]
    print(apres[["indicateur", "commune", "effet_pct", "ic95_bas_pct_indicatif",
                 "ic95_haut_pct_indicatif", "rang_permutation", "n_unites", "p_permutation",
                 "pente_avant_pct_an", "rang_pente_avant"]].round(2).to_string(index=False))
    print("\nEffet par phase (%) :")
    par_phase = effets[effets["specification"] != "apres"]
    print(par_phase.pivot_table(index=["indicateur", "specification"], columns="commune",
                                values="effet_pct").round(1).to_string())
    print("\nZones (indice annuel moyen, base 100 = 2015-2018) :")
    z["annee"] = z["trimestre"].str[:4]
    print(z.pivot_table(index="commune", columns="annee", values="indice").round(0).to_string())
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
