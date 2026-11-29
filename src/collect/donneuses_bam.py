"""Donneuses bancaires de tout le pays : application de la règle de D27.

Entrées : data/raw/bam/bam_localites_mensuel.csv (src.collect.bam)
          data/raw/boundaries/gadm41_MAR_4.json.zip (src.collect.boundaries)
          config/correspondance_bam.csv (correspondances manuelles de D16)
Sortie  : data/processed/selection_donneuses_bam.csv, une ligne par localité BAM,
          avec chaque critère et la décision.

Règle (docs/DECISIONS.md, D27, fixée avant le calcul) :
1. rattachement à une commune GADM : correspondance manuelle de D16, sinon nom
   identique (sans accents ni signes) à celui d'une seule commune GADM ;
2. commune urbaine dans GADM (TYPE_4 = CommuneUrbaine) ;
3. hors de la région de l'Oriental et des provinces GADM de Tétouan et de Fahs-Anjra ;
4. dépôts mensuels moyens 2014-2018 entre min(traitées) ÷ 1,5 et max(traitées) × 1,5 ;
5. série complète : dépôts et crédits chaque mois où les trois traitées en ont.

Usage (depuis la racine du repo) :
    python -m src.collect.donneuses_bam
"""
from __future__ import annotations

import re
import unicodedata
import zipfile

import geopandas as gpd
import pandas as pd

from src.config import BAM_CSV, CORRESPONDANCE_BAM_CSV, GADM_ZIP, SELECTION_BAM_CSV

TRAITEES = {"726": "Fnideq", "728": "M'diq", "727": "Martil"}
REGIONS_EXCLUES = {"Oriental"}
PROVINCES_EXCLUES = {"Tétouan", "FahsAnjra"}
FACTEUR_TAILLE = 1.5
PERIODE_TAILLE = ("2014-01", "2018-12")


def cle(nom: str) -> str:
    """Nom en majuscules, sans accents, espaces ni signes."""
    texte = unicodedata.normalize("NFKD", str(nom)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z]", "", texte)


def charger_gadm() -> pd.DataFrame:
    with zipfile.ZipFile(GADM_ZIP) as zf:
        g = gpd.read_file(zf.open(zf.namelist()[0]))
    return pd.DataFrame(g.drop(columns="geometry"))[["GID_4", "NAME_1", "NAME_2", "NAME_4", "TYPE_4"]]


def main() -> None:
    bam = pd.read_csv(BAM_CSV, dtype={"code_localite": str})
    gadm = charger_gadm()
    gadm["cle"] = gadm["NAME_4"].map(cle)
    uniques = gadm[gadm["cle"].map(gadm["cle"].value_counts()) == 1].set_index("cle")
    manuelles = (pd.read_csv(CORRESPONDANCE_BAM_CSV, dtype=str).dropna(subset=["gid_4", "code_bam"])
                 .set_index("code_bam")["gid_4"])

    loc = bam.groupby("code_localite").agg(localite=("localite", "last")).reset_index()
    loc = loc[~loc["code_localite"].isin(TRAITEES)].copy()

    # 1. Rattachement à GADM.
    gid = loc["code_localite"].map(manuelles)
    loc["rattachement"] = gid.notna().map({True: "manuel (D16)", False: ""})
    par_nom = loc["localite"].map(cle).map(uniques["GID_4"])
    loc.loc[gid.isna() & par_nom.notna(), "rattachement"] = "nom identique"
    loc["gid_4"] = gid.fillna(par_nom)
    loc = loc.merge(gadm.drop(columns="cle").rename(columns={"GID_4": "gid_4", "NAME_1": "region_gadm",
                                                             "NAME_2": "province_gadm", "NAME_4": "nom_gadm",
                                                             "TYPE_4": "type_gadm"}),
                    on="gid_4", how="left")

    # 4. Taille : dépôts moyens 2014-2018 (mois disponibles), bornes tirées des traitées.
    avant = bam[bam["mois"].between(*PERIODE_TAILLE)].groupby("code_localite")["depots_kdh"].mean()
    taille_traitees = avant.reindex(list(TRAITEES))
    borne_basse = taille_traitees.min() / FACTEUR_TAILLE
    borne_haute = taille_traitees.max() * FACTEUR_TAILLE
    loc["depots_moy_2014_2018_kdh"] = loc["code_localite"].map(avant).round(0)

    # 5. Série complète : chaque mois où les trois traitées ont dépôts et crédits.
    complets = bam.dropna(subset=["depots_kdh", "credits_kdh"])
    mois_traites = complets[complets["code_localite"].isin(TRAITEES)].groupby("mois")["code_localite"].nunique()
    mois_traites = set(mois_traites.index[mois_traites == len(TRAITEES)])
    presents = complets.groupby("code_localite")["mois"].apply(set)
    loc["mois_manquants"] = loc["code_localite"].map(lambda c: len(mois_traites - presents.get(c, set())))

    loc["c1_rattachee"] = loc["gid_4"].notna()
    loc["c2_urbaine"] = loc["type_gadm"].eq("CommuneUrbaine")
    loc["c3_hors_frontiere"] = loc["c1_rattachee"] & ~loc["region_gadm"].isin(REGIONS_EXCLUES) \
        & ~loc["province_gadm"].isin(PROVINCES_EXCLUES)
    loc["c4_taille"] = loc["depots_moy_2014_2018_kdh"].between(borne_basse, borne_haute)
    loc["c5_complete"] = loc["mois_manquants"].eq(0)
    criteres = ["c1_rattachee", "c2_urbaine", "c3_hors_frontiere", "c4_taille", "c5_complete"]
    loc["retenue"] = loc[criteres].all(axis=1)
    motifs = {"c1_rattachee": "non rattachée à GADM", "c2_urbaine": "commune rurale",
              "c3_hors_frontiere": "zone frontalière", "c4_taille": "taille hors bande",
              "c5_complete": "série incomplète"}
    loc["motif_exclusion"] = loc[criteres].apply(
        lambda r: next((motifs[c] for c in criteres if not r[c]), ""), axis=1)

    colonnes = ["code_localite", "localite", "rattachement", "gid_4", "nom_gadm", "province_gadm", "region_gadm",
                "type_gadm", "depots_moy_2014_2018_kdh", "mois_manquants", *criteres, "retenue", "motif_exclusion"]
    sortie = loc[colonnes].sort_values("code_localite").reset_index(drop=True)
    SELECTION_BAM_CSV.parent.mkdir(parents=True, exist_ok=True)
    sortie.to_csv(SELECTION_BAM_CSV, index=False, encoding="utf-8", lineterminator="\n")

    print(f"Bande de taille : {borne_basse:,.0f} à {borne_haute:,.0f} kDH "
          f"(traitées : {taille_traitees.min():,.0f} à {taille_traitees.max():,.0f})")
    print(f"{len(sortie)} candidates ; écartées par critère (premier critère manqué) :")
    print(sortie.loc[~sortie["retenue"], "motif_exclusion"].value_counts().to_string())
    retenues = sortie[sortie["retenue"]]
    print(f"\n{len(retenues)} donneuses retenues  ->  {SELECTION_BAM_CSV}")
    print(retenues.groupby("region_gadm")["localite"].apply(lambda s: ", ".join(sorted(s))).to_string())


if __name__ == "__main__":
    main()
