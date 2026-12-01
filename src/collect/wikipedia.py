"""Consultations mensuelles des articles Wikipédia des villes (D46 ; tâche 25, descriptif).

API publique de Wikimedia (pageviews, vues des utilisateurs, tous accès), de 2015-07 au mois --fin.
Articles en français, arabe, anglais et espagnol, d'après les liens entre langues de
l'article français (vérifiés le 30/11/2026).

Sortie : data/raw/wikipedia/wikipedia_vues_mensuelles.csv, une ligne par ville, langue et mois.
Usage  : python -m src.collect.wikipedia --fin 2026-10
"""
from __future__ import annotations

import argparse
import time
import urllib.parse

import pandas as pd
import requests

from src.config import WIKIPEDIA_CSV

ARTICLES = {
    "Fnideq": {"fr": "Fnideq", "ar": "الفنيدق", "en": "Fnideq", "es": "Castillejos"},
    "M'diq": {"fr": "M'diq", "ar": "المضيق (المغرب)", "en": "M'diq", "es": "Rincón del Medik"},
    "Martil": {"fr": "Martil", "ar": "مرتيل", "en": "Martil", "es": "Río Martín"},
    "Tétouan": {"fr": "Tétouan", "ar": "تطوان", "en": "Tétouan", "es": "Tetuán"},
    "Larache": {"fr": "Larache", "ar": "العرائش", "en": "Larache", "es": "Larache"},
    "Assilah": {"fr": "Assilah", "ar": "أصيلة", "en": "Asilah", "es": "Arcila"},
    "Al Hoceima": {"fr": "Al Hoceïma", "ar": "الحسيمة", "en": "Al Hoceima", "es": "Alhucemas"},
    "Essaouira": {"fr": "Essaouira", "ar": "الصويرة", "en": "Essaouira", "es": "Esauira"},
    "El Jadida": {"fr": "El Jadida", "ar": "الجديدة (المغرب)", "en": "El Jadida", "es": "El Yadida"},
}
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"


def vues(session: requests.Session, langue: str, titre: str, fin: str) -> list[dict]:
    article = urllib.parse.quote(titre.replace(" ", "_"), safe="")
    url = f"{API}/{langue}.wikipedia/all-access/user/{article}/monthly/2015070100/{fin}"
    for essai in range(1, 8):
        r = session.get(url, timeout=60)
        if r.status_code != 429:  # 429 : trop de requêtes, on attend et on reprend
            break
        time.sleep(float(r.headers.get("Retry-After", 10 * essai)))
    if r.status_code == 404:
        print(f"  {langue} « {titre} » : aucune donnée")
        return []
    r.raise_for_status()
    return [{"langue": langue, "article": titre, "mois": f"{i['timestamp'][:4]}-{i['timestamp'][4:6]}",
             "vues": i["views"]} for i in r.json()["items"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--fin", metavar="AAAA-MM", required=True)
    args = parser.parse_args()
    fin = pd.Period(args.fin, "M").end_time.strftime("%Y%m%d00")
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche ; donnees publiques)"
    lignes = []
    for ville, articles in ARTICLES.items():
        for langue, titre in articles.items():
            for l in vues(session, langue, titre, fin):
                lignes.append({"ville": ville, **l})
            time.sleep(1.5)
        print(ville)
    df = pd.DataFrame(lignes).sort_values(["ville", "langue", "mois"])
    WIKIPEDIA_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(WIKIPEDIA_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes -> {WIKIPEDIA_CSV}")


if __name__ == "__main__":
    main()
