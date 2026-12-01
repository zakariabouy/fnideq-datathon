"""Office National des Pêches : rapports statistiques annuels, 2014-2025 et octobre 2026 (tâche 22).

Page : https://www.onp.ma/statistiques/ (onglet « Rapports »). Téléchargement accepté par
Zakariae le 30/11/2026 (13 PDF, 14,6 Mo).

Écrit les PDF dans data/raw/onp/ (gitignorés) et data/raw/onp/onp_fichiers.csv
(année, adresse, fichier, taille, empreinte). L'extraction des débarquements par port se
fait ensuite, une fois la structure des rapports lue.

Usage : python -m src.collect.onp
"""
from __future__ import annotations

import hashlib
import re
import time

import pandas as pd
import requests

from src.config import ONP_DIR, ONP_FICHIERS_CSV

PAGE = "https://www.onp.ma/statistiques/"


def liens() -> dict[str, str]:
    page = requests.get(PAGE, timeout=60, headers={"User-Agent": "datathon-fnideq/1.0"}).text
    sortie = {}
    for url in re.findall(r'href="(https?://www\.onp\.ma/wp-content/uploads/[^"]+?\.pdf)"', page, flags=re.I):
        nom = url.rsplit("/", 1)[-1]
        annee = re.findall(r"(20\d\d)", nom)
        if not annee or not 2014 <= int(annee[-1]) <= 2026:
            continue
        etiquette = f"{annee[-1]}-10" if "OCTOBRE" in nom.upper() else annee[-1]
        sortie.setdefault(etiquette, url.replace("http://", "https://"))
    return dict(sorted(sortie.items()))


def main() -> None:
    ONP_DIR.mkdir(parents=True, exist_ok=True)
    lignes = []
    for etiquette, url in liens().items():
        fichier = ONP_DIR / f"onp_rapport_{etiquette}.pdf"
        if not fichier.exists():
            r = requests.get(url, timeout=120, headers={"User-Agent": "datathon-fnideq/1.0"})
            r.raise_for_status()
            if not r.content.startswith(b"%PDF"):
                raise ValueError(f"{url} ne renvoie pas un PDF")
            fichier.write_bytes(r.content)
            time.sleep(0.5)
        contenu = fichier.read_bytes()
        lignes.append({"periode": etiquette, "url": url, "fichier": fichier.name, "taille_octets": len(contenu),
                       "sha256": hashlib.sha256(contenu).hexdigest()})
        print(f"{etiquette} : {len(contenu):,} octets")
    pd.DataFrame(lignes).to_csv(ONP_FICHIERS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(lignes)} fichiers -> {ONP_FICHIERS_CSV}")


if __name__ == "__main__":
    main()
