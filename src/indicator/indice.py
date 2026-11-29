"""Indice d'activité mensuel par commune, à partir des lumières nocturnes VIIRS.

Entrée : data/raw/viirs/viirs_mensuel_communes.csv (produit par src.collect.viirs_gee)
Sortie : data/processed/indice_mensuel.csv, une ligne par commune et par mois
Avec --jeu elargi (donneuses élargies, D15) : viirs_mensuel_elargi.csv -> indice_mensuel_elargi.csv
Avec --jeu blackmarble (D18) : blackmarble_mensuel_communes.csv -> indice_blackmarble.csv
Avec --jeu bm_gee, bm_gee_brut ou bm_gee_elargi (D33) : Black Marble refait dans Earth Engine,
  avec le masque de D2 (sol_masque) ou sans (sol_brut) -> indice_bm_gee*.csv

Calcul (docs/DECISIONS.md, D2 et D7) :
1. Variable de base : sol_masque, la somme des radiances sur les pixels éclairés.
2. Un mois est mis à vide si plus de 50 % des pixels éclairés n'ont aucune
   observation (part_sans_obs > 0,5). Aucun mois n'est concerné au 22/11/2026.
3. Indice corrigé de la saisonnalité : 100 x sol_masque du mois, divisé par la
   moyenne du même mois calendaire sur 2014-2018 de la commune. 100 = le niveau
   habituel de ce mois-là avant le choc.

Ce module est la seule définition de l'indice : les figures (src.viz) et
l'analyse causale (src.causal) l'importent, pour que tout le monde utilise
exactement le même calcul.

Usage (depuis la racine du repo) :
    python -m src.indicator.indice
    python -m src.indicator.indice --jeu elargi
    python -m src.indicator.indice --jeu blackmarble
    python -m src.indicator.indice --jeu bm_gee
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.config import (
    BLACKMARBLE_CSV,
    BM_GEE_CSV,
    BM_GEE_ELARGI_CSV,
    INDICE_BM_CSV,
    INDICE_BM_GEE_BRUT_CSV,
    INDICE_BM_GEE_CSV,
    INDICE_BM_GEE_ELARGI_CSV,
    INDICE_CSV,
    INDICE_ELARGI_CSV,
    INDICE_ENCLAVES_CSV,
    INDICE_LUMIERE_BAM_CSV,
    VIIRS_BAM_CSV,
    VIIRS_ENCLAVES_CSV,
    VIIRS_CSV,
    VIIRS_ELARGI_CSV,
)

SEUIL_SANS_OBS = 0.5
JEUX = {"base": (VIIRS_CSV, INDICE_CSV), "elargi": (VIIRS_ELARGI_CSV, INDICE_ELARGI_CSV),
        "blackmarble": (BLACKMARBLE_CSV, INDICE_BM_CSV),
        "enclaves": (VIIRS_ENCLAVES_CSV, INDICE_ENCLAVES_CSV),  # Ceuta et Melilla (D31)
        # Black Marble refait dans Earth Engine (D33) : avec le masque de D2, sans, et donneuses de D15.
        "bm_gee": (BM_GEE_CSV, INDICE_BM_GEE_CSV),
        "bm_gee_brut": (BM_GEE_CSV, INDICE_BM_GEE_BRUT_CSV),
        "bm_gee_elargi": (BM_GEE_ELARGI_CSV, INDICE_BM_GEE_ELARGI_CSV),
        # Lumières NOAA des donneuses bancaires de tout le pays (D34).
        "bam": (VIIRS_BAM_CSV, INDICE_LUMIERE_BAM_CSV)}
# Jeux dont l'indice ne part pas de sol_masque (D33 : version sans masque).
VARIABLE = {"bm_gee_brut": "sol_brut"}
BASE = ("2014-01", "2018-12")


def charger_viirs(chemin: Path = VIIRS_CSV, variable: str = "sol_masque") -> pd.DataFrame:
    """Lit le CSV VIIRS et met à vide les mois sans observation fiable.

    Pour Black Marble (D14, D18), la somme des radiances `sol_bm` prend la place de
    `sol_masque`, sans filtre de qualité (comme le tableau de D14).
    Avec `variable` (D33), une autre somme prend la place de `sol_masque`, avec le
    même filtre de qualité.
    """
    df = pd.read_csv(chemin)
    df["mois"] = pd.to_datetime(df["mois"])
    if "sol_bm" in df.columns:
        return df.rename(columns={"sol_bm": "sol_masque"})
    if variable != "sol_masque":
        df["sol_masque"] = df[variable]
    df.loc[df["part_sans_obs"] > SEUIL_SANS_OBS, "sol_masque"] = float("nan")
    return df


def donneuses(df: pd.DataFrame) -> list[str]:
    """Communes donneuses, par ordre alphabétique."""
    return sorted(df.loc[df["statut"] == "donneuse", "commune"].unique())


def indice_large(df: pd.DataFrame) -> pd.DataFrame:
    """Indice corrigé de la saisonnalité : une ligne par mois, une colonne par commune."""
    large = df.pivot(index="mois", columns="commune", values="sol_masque").sort_index()
    base = large.loc[BASE[0]:BASE[1]]
    profil = base.groupby(base.index.month).mean()  # 12 lignes : janvier ... décembre
    reference = profil.reindex(large.index.month)
    reference.index = large.index
    return 100 * large / reference


def indice_long(df: pd.DataFrame) -> pd.DataFrame:
    """Format long à partager : identifiants, sol_masque et indice."""
    indice = indice_large(df).stack().rename("indice").reset_index()
    sortie = df[["gid_4", "commune", "statut", "mois", "sol_masque"]].merge(
        indice, on=["mois", "commune"], how="left"
    )
    sortie["mois"] = sortie["mois"].dt.strftime("%Y-%m")
    sortie["indice"] = sortie["indice"].round(4)
    return sortie.sort_values(["commune", "mois"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Indice d'activité mensuel par commune")
    parser.add_argument("--jeu", choices=JEUX, default="base",
                        help="base : les 23 communes ; elargi : les donneuses élargies de D15 ; "
                             "blackmarble : les 23 communes, lumières NASA (D18) ; "
                             "bm_gee, bm_gee_brut, bm_gee_elargi : Black Marble refait dans Earth Engine (D33)")
    jeu = parser.parse_args().jeu
    entree, chemin_sortie = JEUX[jeu]
    variable = VARIABLE.get(jeu, "sol_masque")
    sortie = indice_long(charger_viirs(entree, variable))
    if jeu == "blackmarble":
        sortie = sortie.rename(columns={"sol_masque": "sol_bm"})
    elif variable != "sol_masque":
        sortie = sortie.rename(columns={"sol_masque": variable})
    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.to_csv(chemin_sortie, index=False, encoding="utf-8", lineterminator="\n")
    print(
        f"{len(sortie)} lignes, {sortie['commune'].nunique()} communes, "
        f"{sortie['mois'].min()} -> {sortie['mois'].max()}  ->  {chemin_sortie}"
    )


if __name__ == "__main__":
    main()
