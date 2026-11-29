"""Indice bancaire mensuel par commune : dépôts et crédits (Bank Al-Maghrib), règle de D16.

Entrées : data/raw/bam/bam_localites_mensuel.csv (src.collect.bam)
          config/correspondance_bam.csv (code BAM de chaque commune)
Sortie  : data/processed/indice_bam.csv, une ligne par commune et par mois

Calcul (docs/DECISIONS.md, D16) :
1. Communes : Fnideq, M'diq et Martil (traitées), Tétouan (voisine, description
   seulement) et les 20 donneuses élargies de D15.
2. Règle des donneuses : une donneuse est gardée (statut « donneuse ») si elle a sa
   propre ligne BAM, avec dépôts et crédits, chaque mois où les trois traitées en
   ont une. Sinon, statut « donneuse_exclue ». Aucun rattachement à une autre localité.
3. Indice corrigé de la saisonnalité, comme D7 : 100 x montant du mois ÷ moyenne
   du même mois calendaire sur les années de base 2014, 2016, 2017 et 2018 (2015
   n'est pas publiée par BAM). Montants en dirhams courants, sans déflation.

Avec --jeu elargi (docs/DECISIONS.md, D27) : les trois traitées et les donneuses
retenues dans data/processed/selection_donneuses_bam.csv (src.collect.donneuses_bam),
-> data/processed/indice_bam_elargi.csv. Même formule ; le fichier de D16 ne change pas.

Usage (depuis la racine du repo) :
    python -m src.indicator.indice_bam
    python -m src.indicator.indice_bam --jeu elargi
"""
from __future__ import annotations

import argparse

import pandas as pd

from src.config import BAM_CSV, CORRESPONDANCE_BAM_CSV, INDICE_BAM_CSV, INDICE_BAM_ELARGI_CSV, SELECTION_BAM_CSV

ANNEES_BASE = (2014, 2016, 2017, 2018)
VARIABLES = {"depots_kdh": "indice_depots", "credits_kdh": "indice_credits"}


def indice(large: pd.DataFrame) -> pd.DataFrame:
    """Indice corrigé de la saisonnalité : une ligne par mois, une colonne par commune."""
    large = large.sort_index()
    base = large[large.index.year.isin(ANNEES_BASE)]
    profil = base.groupby(base.index.month).mean()       # 12 lignes : janvier … décembre
    reference = profil.reindex(large.index.month)
    reference.index = large.index
    return 100 * large / reference


def correspondance_elargie() -> pd.DataFrame:
    """Traitées de D16 et donneuses retenues par D27, au format de correspondance_bam.csv."""
    base = pd.read_csv(CORRESPONDANCE_BAM_CSV, dtype=str).fillna("")
    traitees = base[base["statut_d15"] == "traitee"]
    selection = pd.read_csv(SELECTION_BAM_CSV, dtype={"code_localite": str})
    retenues = selection[selection["retenue"]]
    donneuses = pd.DataFrame({"gid_4": retenues["gid_4"], "commune": retenues["localite"].str.title(),
                              "statut_d15": "donneuse", "code_bam": retenues["code_localite"],
                              "nom_bam": retenues["localite"], "note": ""})
    return pd.concat([traitees, donneuses], ignore_index=True).fillna("")


def main() -> None:
    parser = argparse.ArgumentParser(description="Indice bancaire mensuel par commune")
    parser.add_argument("--jeu", choices=["base", "elargi"], default="base",
                        help="base : traitées, Tétouan et donneuses de D16 ; elargi : donneuses de D27")
    jeu = parser.parse_args().jeu
    bam = pd.read_csv(BAM_CSV, dtype={"code_localite": str})
    if jeu == "base":
        corr = pd.read_csv(CORRESPONDANCE_BAM_CSV, dtype=str).fillna("")
        chemin = INDICE_BAM_CSV
    else:
        corr = correspondance_elargie()
        chemin = INDICE_BAM_ELARGI_CSV
    bam["mois"] = pd.to_datetime(bam["mois"])

    # Les mois où les trois traitées ont dépôts et crédits.
    traitees = corr[corr["statut_d15"] == "traitee"]
    sous = bam[bam["code_localite"].isin(traitees["code_bam"])].dropna(subset=list(VARIABLES))
    par_mois = sous.groupby("mois")["code_localite"].nunique()
    mois_traites = set(par_mois.index[par_mois == len(traitees)])

    lignes, exclues = [], []
    for c in corr.itertuples():
        donnees = bam[bam["code_localite"] == c.code_bam].dropna(subset=list(VARIABLES)) \
            if c.code_bam else bam.iloc[0:0]
        statut = {"traitee": "traitee", "voisine": "voisine"}.get(c.statut_d15, "donneuse")
        if statut == "donneuse":
            manquants = mois_traites - set(donnees["mois"])
            if not c.code_bam or manquants:
                statut = "donneuse_exclue"
                motif = c.note or "ligne BAM absente"
                if c.code_bam:
                    motif = f"{len(manquants)} mois sans ligne propre (premier : {min(manquants):%Y-%m})"
                exclues.append((c.commune, motif))
        if donnees.empty:
            continue
        lignes.append(donnees.assign(gid_4=c.gid_4, commune=c.commune, statut=statut,
                                     code_bam=c.code_bam))
    tout = pd.concat(lignes, ignore_index=True)

    for var, nom in VARIABLES.items():
        large = tout.pivot(index="mois", columns="commune", values=var).astype(float)
        tout = tout.merge(indice(large).stack().rename(nom).reset_index(),
                          on=["mois", "commune"], how="left")
        tout[nom] = tout[nom].round(4)

    tout["mois"] = tout["mois"].dt.strftime("%Y-%m")
    colonnes = ["gid_4", "commune", "statut", "code_bam", "mois", "guichets",
                "depots_kdh", "credits_kdh", *VARIABLES.values()]
    sortie = tout[colonnes].sort_values(["commune", "mois"]).reset_index(drop=True)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    sortie.to_csv(chemin, index=False, encoding="utf-8", lineterminator="\n")

    donneuses = sorted(sortie.loc[sortie["statut"] == "donneuse", "commune"].unique())
    print(f"{len(sortie)} lignes, {sortie['commune'].nunique()} communes, "
          f"{sortie['mois'].min()} -> {sortie['mois'].max()}  ->  {chemin}")
    print(f"Mois où les trois traitées ont une ligne : {len(mois_traites)}")
    regle = "D16" if jeu == "base" else "D27"
    print(f"\nDonneuses retenues par la règle de {regle} ({len(donneuses)}) : {', '.join(donneuses)}")
    print("Donneuses exclues :")
    for commune, motif in exclues:
        print(f"  {commune} : {motif}")


if __name__ == "__main__":
    main()
