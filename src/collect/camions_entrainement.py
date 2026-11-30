"""Exemples d'entraînement publiés par Fisser et al. (2022) pour détecter les camions sur Sentinel-2 (tâche 14).

Fisser, H., Khorsandi, E., Wegmann, M., Baier, F. (2022), « Detecting Moving Trucks on Roads Using
Sentinel-2 Data », Remote Sensing 14(7), 1595, doi:10.3390/rs14071595. Données complémentaires des
auteurs sur Google Drive (dossier « Supplementary_material/Random_forest »). Téléchargement accepté
par Zakariae le 30/11/2026 (4 fichiers, environ 4 Mo). On n'exécute aucun code des auteurs :
seules leurs données servent à entraîner notre propre forêt aléatoire.

Sorties : data/raw/camions/ (les 4 fichiers) et data/raw/camions/camions_fichiers.csv.
Usage   : python -m src.collect.camions_entrainement
"""
from __future__ import annotations

import hashlib

import pandas as pd
import requests

from src.config import CAMIONS_DIR

FICHIERS = {
    "hyper_parameter_tuning.csv": "1xwpzEV2ePosqSDHl6VXdZbS4dJ49nBts",
    "spectra_ml_training_tiles.csv": "1cEKGgCHBJU8sdUVY8dgPtBkxJmGxgIGt",
    "spectra_ml_validation_tiles.csv": "1rWJYQlRAfHt3vyiVrqsH6d98AKnVg67Z",
    "Supplemental_random_forest.docx": "1IajuBTnGblfPGCU0cWIIEaL3xwiF4dHI",
}
DOSSIER = "https://drive.google.com/drive/folders/13dNLxjWmYApaOw4R36Inw9fRNYAkUyEe"


def main() -> None:
    CAMIONS_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    lignes = []
    for nom, identifiant in FICHIERS.items():
        chemin = CAMIONS_DIR / nom
        url = f"https://drive.google.com/uc?export=download&id={identifiant}"
        if not chemin.exists():
            r = session.get(url, timeout=120)
            r.raise_for_status()
            if r.content[:15].lower().startswith(b"<!doctype html") or b"<html" in r.content[:200].lower():
                raise ValueError(f"{nom} : Google Drive renvoie une page HTML, pas le fichier")
            chemin.write_bytes(r.content)
        contenu = chemin.read_bytes()
        lignes.append({"fichier": nom, "id_drive": identifiant, "url": url, "dossier": DOSSIER,
                       "taille_octets": len(contenu), "sha256": hashlib.sha256(contenu).hexdigest()})
        print(f"{nom} : {len(contenu):,} octets")
    pd.DataFrame(lignes).to_csv(CAMIONS_DIR / "camions_fichiers.csv", index=False, encoding="utf-8",
                                lineterminator="\n")


if __name__ == "__main__":
    main()
