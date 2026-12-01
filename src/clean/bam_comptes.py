"""Comptes de dépôt par localité, fin d'année 2014-2024 : lecture des PDF de Bank Al-Maghrib (D47).

Section « Total des comptes » de chaque PDF : pour chaque localité, 14 nombres, dans l'ordre :
dirhams (résidents, MRE, autres non-résidents) puis devises (mêmes catégories), chacun en
nombre de comptes et en montant (milliers de DH), puis le total (nombre, montant).

Contrôle : le total égale la somme des six montants et des six nombres ; une ligne qui ne
passe pas est écartée et signalée.

Entrée  : data/raw/bam/comptes/comptes_depot_AAAA.pdf (src.collect.bam_comptes)
Sortie  : data/processed/bam_comptes_localites.csv
Usage   : python -m src.clean.bam_comptes
"""
from __future__ import annotations

import re
from collections import defaultdict

import pandas as pd

from src.collect.bam import cases, entier
from src.config import BAM_COMPTES_DIR, BAM_COMPTES_CSV

# Ordre des 12 premières colonnes du PDF : n_res_dh, mt_res_dh, n_mre_dh, mt_mre_dh, ...
COLONNES = [f"{m}_{cat}_{dev}" for dev in ("dh", "devises") for cat in ("res", "mre", "autres")
            for m in ("n", "mt")] + ["n_total", "mt_total"]


def lire(annee: int) -> tuple[pd.DataFrame, list[str]]:
    toutes = cases(BAM_COMPTES_DIR / f"comptes_depot_{annee}.pdf")
    pages_total = {p for p, x, y, t in toutes if t.startswith("Total des comptes en dirhams")}
    par_page = defaultdict(list)
    for p, x, y, t in toutes:
        if p in pages_total:
            par_page[p].append((x, y, t))
    # Une ligne = un nom de localité ; le code et les nombres sont à un point près plus haut
    # ou plus bas que lui (constaté en 2016 et 2017) : on les prend à ±1,6 point.
    rangs, rejets = [], []
    for p, cellules in par_page.items():
        for xn, yn, tn in cellules:
            if not (40 < xn < 150 and re.search(r"[A-Za-z]", tn)):
                continue
            voisines = [(x, t) for x, y, t in cellules if abs(y - yn) <= 1.6]
            code = [t for x, t in voisines if x < 35 and re.fullmatch(r"\d{3}", t)]
            if not code:
                continue
            nom = [tn]
            nombres = sorted((x, entier(t)) for x, t in voisines if x > 150 and entier(t) is not None)
            if len(nombres) != 14:
                rejets.append(f"{annee} {code[0]} {nom[0]} : {len(nombres)} nombres")
                continue
            valeurs = dict(zip(COLONNES, (v for _, v in nombres)))
            somme_mt = sum(valeurs[c] for c in COLONNES[:12] if c.startswith("mt_"))
            somme_n = sum(valeurs[c] for c in COLONNES[:12] if c.startswith("n_"))
            if abs(somme_mt - valeurs["mt_total"]) > 2 or abs(somme_n - valeurs["n_total"]) > 2:
                rejets.append(f"{annee} {code[0]} {nom[0]} : total {valeurs['mt_total']} contre somme {somme_mt}")
                continue
            rangs.append({"annee": annee, "code_localite": code[0], "localite": nom[0], **valeurs})
    return pd.DataFrame(rangs).drop_duplicates(["annee", "code_localite"]), rejets


def main() -> None:
    tables, rejets = [], []
    for annee in range(2014, 2025):
        df, r = lire(annee)
        tables.append(df)
        rejets += r
        print(f"{annee} : {len(df)} localités, {len(r)} lignes écartées")
    out = pd.concat(tables, ignore_index=True).sort_values(["code_localite", "annee"])
    for r in rejets:
        print("  écartée :", r)
    BAM_COMPTES_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(BAM_COMPTES_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(out)} lignes -> {BAM_COMPTES_CSV}")
    print(out[out["code_localite"].isin(["726", "728", "727"])][["annee", "localite", "mt_res_dh", "mt_mre_dh",
                                                                 "mt_total"]].to_string(index=False))


if __name__ == "__main__":
    main()
