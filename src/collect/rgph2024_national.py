"""RGPH 2024 du HCP pour tout le pays, par commune : activité, chômage, emploi (D64).

« Indicateurs démographiques et socioéconomiques du Royaume du Maroc selon les résultats du RGPH 2024 »,
fichier Excel publié par le HCP (page :
https://www.hcp.ma/Indicateurs-demographiques-et-socioeconomiques-du-Royaume-du-Maroc-selon-les-resultats-du-RGPH-2024_a4022.html).
Téléchargement accepté par Zakariae le 01/12/2026 (7,6 Mo). Le fichier est gardé tel quel ; son empreinte est affichée.

Sortie : data/raw/hcp/rgph2024_indicateurs_royaume.xlsx
Usage  : python -m src.collect.rgph2024_national
"""
from __future__ import annotations

import hashlib

import requests

from src.config import RGPH2024_ROYAUME_XLSX

URL = "https://www.hcp.ma/file/242671/"


def main() -> None:
    r = requests.get(URL, timeout=600, headers={"User-Agent": "Mozilla/5.0 (datathon-fnideq, recherche)"})
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit("La réponse n'est pas un classeur Excel : vérifier l'adresse sur la page du HCP.")
    RGPH2024_ROYAUME_XLSX.parent.mkdir(parents=True, exist_ok=True)
    RGPH2024_ROYAUME_XLSX.write_bytes(r.content)
    print(f"{URL}\n{len(r.content):,} octets, SHA-256 {hashlib.sha256(r.content).hexdigest()}\n-> {RGPH2024_ROYAUME_XLSX}")


if __name__ == "__main__":
    main()
