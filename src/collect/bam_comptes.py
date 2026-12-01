"""Bank Al-Maghrib : nombre de comptes de dépôt par localité, fin d'année 2014-2024 (tâche 7).

Page : « Ventilation par localités des comptes de dépôt de l'ensemble des banques »
(BAM_COMPTES_PAGE). Un PDF par fin d'année. Téléchargement accepté par Zakariae le 30/11/2026.

Étape 1 (ce script) : télécharge les PDF de 2014 à 2024 dans data/raw/bam/comptes/ et
écrit data/raw/bam/bam_comptes_fichiers.csv (année, adresse, fichier, taille, empreinte).
L'extraction des comptes se fait ensuite, une fois la structure des fichiers lue.

Usage (depuis la racine du repo) :
    python -m src.collect.bam_comptes
"""
from __future__ import annotations

import hashlib
import html
import re
import time
import urllib.parse

import pandas as pd

from src.collect.bam import SITE, lire_url
from src.config import BAM_COMPTES_DIR, BAM_COMPTES_FICHIERS_CSV, BAM_COMPTES_PAGE

ANNEES = range(2014, 2025)


def liens() -> dict[int, str]:
    page = lire_url(BAM_COMPTES_PAGE).decode("utf-8", errors="replace")
    sortie = {}
    for chemin in re.findall(r'href="(/content/download/\d+/\d+/[^"]+?\.(?:pdf|xls))"', page, flags=re.I):
        nom = urllib.parse.unquote_plus(html.unescape(chemin))
        annees = [int(a) for a in re.findall(r"(20\d\d)", nom) if int(a) in ANNEES]
        if annees and annees[-1] not in sortie:
            sortie[annees[-1]] = SITE + urllib.parse.quote(html.unescape(chemin), safe="/%+,'()-._~")
    return dict(sorted(sortie.items()))


def main() -> None:
    BAM_COMPTES_DIR.mkdir(parents=True, exist_ok=True)
    lignes = []
    for annee, url in liens().items():
        fichier = BAM_COMPTES_DIR / f"comptes_depot_{annee}.pdf"
        if not fichier.exists():
            contenu = lire_url(url)
            if not contenu.startswith(b"%PDF"):
                raise ValueError(f"{url} ne renvoie pas un PDF")
            fichier.write_bytes(contenu)
            time.sleep(0.5)
        contenu = fichier.read_bytes()
        lignes.append({"annee": annee, "url": url, "fichier": fichier.name, "taille_octets": len(contenu),
                       "sha256": hashlib.sha256(contenu).hexdigest()})
        print(f"{annee} : {len(contenu):,} octets")
    pd.DataFrame(lignes).to_csv(BAM_COMPTES_FICHIERS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(lignes)} fichiers -> {BAM_COMPTES_FICHIERS_CSV}")


if __name__ == "__main__":
    main()
