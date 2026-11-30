"""Indice de richesse relative de Meta (Relative Wealth Index), Maroc (D55 ; tâche 25, descriptif).

Meta, Data for Good, « Relative Wealth Index », fichier du Maroc publié sur HDX (licence CC BY 4.0).
Téléchargement accepté par Zakariae le 30/11/2026 (2,1 Mo). Le fichier est réécrit avec des fins de
ligne LF, sans autre changement ; l'empreinte du fichier d'origine est affichée.

Sortie : data/raw/meta/morocco_relative_wealth_index.csv
Usage  : python -m src.collect.meta_rwi
"""
from __future__ import annotations

import hashlib

import requests

from src.config import META_RWI_CSV

URL = ("https://data.humdata.org/dataset/76f2a2ea-ba50-40f5-b79c-db95d668b843/resource/"
       "8313c04c-c927-46ad-9aaa-6214b9e4ee97/download/morocco_relative_wealth_index.csv")


def main() -> None:
    r = requests.get(URL, timeout=300, headers={"User-Agent": "datathon-fnideq/1.0 (recherche)"})
    r.raise_for_status()
    print(f"{URL}\n{len(r.content):,} octets, SHA-256 d'origine {hashlib.sha256(r.content).hexdigest()}")
    META_RWI_CSV.parent.mkdir(parents=True, exist_ok=True)
    META_RWI_CSV.write_bytes(r.content.replace(b"\r\n", b"\n"))
    print(f"-> {META_RWI_CSV}")


if __name__ == "__main__":
    main()
