"""Exportations mensuelles de l'Espagne par pays partenaire, Eurostat Comext (D54 ; tâche 19).

API publique d'Eurostat (Comext, jeu DS-045409), sans téléchargement de fichier : déclarant
Espagne, exportations, total des produits, valeur en euros, tous les partenaires, de 2014-01 au
dernier mois publié. Ceuta (XC) et Melilla (XL) sont des partenaires à part.

Sortie : data/raw/comext/comext_espagne_partenaires.csv (partenaire, libellé, mois, valeur en euros).
Usage  : python -m src.collect.comext
"""
from __future__ import annotations

import itertools

import pandas as pd
import requests

from src.config import COMEXT_CSV

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"


def main() -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche ; donnees publiques)"
    lignes = []
    for annee in range(2014, 2027):
        params = {"format": "JSON", "lang": "EN", "freq": "M", "reporter": "ES", "product": "TOTAL",
                  "flow": "2", "indicators": "VALUE_IN_EUROS",
                  "time": [f"{annee}-{m:02d}" for m in range(1, 13)]}
        r = session.get(API, params=params, timeout=300)
        if r.status_code == 404 or (r.ok and not r.json().get("value")):
            print(f"{annee} : aucune donnée")
            continue
        r.raise_for_status()
        j = r.json()
        dims = j["id"]
        index = {d: {v: k for k, v in j["dimension"][d]["category"]["index"].items()} for d in dims}
        tailles = j["size"]
        libelles = j["dimension"]["partner"]["category"]["label"]
        for cle, valeur in j["value"].items():
            pos, coords = int(cle), []
            for t in reversed(tailles):
                coords.append(pos % t)
                pos //= t
            coords = dict(zip(dims, reversed(coords)))
            partenaire = index["partner"][coords["partner"]]
            lignes.append({"partenaire": partenaire, "libelle": libelles.get(partenaire, ""),
                           "mois": index["time"][coords["time"]], "valeur_eur": valeur})
        print(f"{annee} : {len(j['value'])} valeurs")
    df = pd.DataFrame(lignes).sort_values(["partenaire", "mois"])
    COMEXT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(COMEXT_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes, {df['partenaire'].nunique()} partenaires, {df['mois'].min()} -> {df['mois'].max()} "
          f"-> {COMEXT_CSV}")


if __name__ == "__main__":
    main()
