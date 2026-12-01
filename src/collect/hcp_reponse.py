"""Fichiers envoyés par le HCP le 01/12/2026, en réponse à notre demande de données du 30/11 (D62, D63).

Le HCP (forumdata@hcp.ma) a répondu par courriel avec quatre fichiers Excel, tirés de ses publications :
résultats du RGPH 2014 et 2024 pour la région Tanger-Tétouan-Al Hoceima, cartographie des établissements
économiques 2023/2024 (CEE) pour tout le pays, et indices des prix à la consommation de Tétouan.
Ils ont été téléchargés depuis la boîte de Zakariae, avec son accord, puis renommés sans accents ni espaces.
Ce script ne télécharge rien : il vérifie que les fichiers sont là et écrit leur table d'origine (nom envoyé,
taille, empreinte SHA-256).

Sortie : data/raw/hcp/reponse_2026-12-01/fichiers.csv
Usage  : python -m src.collect.hcp_reponse
"""
from __future__ import annotations

import hashlib

import pandas as pd

from src.config import HCP_REPONSE_DIR

FICHIERS = {
    "rgph2014_resultats_tta.xlsx": "Résultats du RGPH 2014 TTA.xlsx",
    "rgph2024_indicateurs_tta.xlsx": "Indicateurs démographiques et socioéconomiques de la région TTA selon le RGPH 2024.xlsx",
    "cee2023_emploi_commune.xlsx": "CEE2023_emploi permanent_LUP_Lucratif_par_commune.xlsx",
    "ipc_2014_2019.xlsx": "IPC_histo_dernier_2014_2019.xlsx",
}


def main() -> None:
    lignes = []
    for fichier, nom_envoye in FICHIERS.items():
        chemin = HCP_REPONSE_DIR / fichier
        if not chemin.exists():
            raise SystemExit(f"{chemin} manque : le demander au HCP (forumdata@hcp.ma) ou le reprendre du courriel.")
        contenu = chemin.read_bytes()
        lignes.append({"fichier": fichier, "nom_envoye_par_le_hcp": nom_envoye, "recu_le": "2026-12-01",
                       "taille_octets": len(contenu), "sha256": hashlib.sha256(contenu).hexdigest()})
    sortie = HCP_REPONSE_DIR / "fichiers.csv"
    pd.DataFrame(lignes).to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
    print(pd.DataFrame(lignes)[["fichier", "taille_octets"]].to_string(index=False))
    print(f"-> {sortie}")


if __name__ == "__main__":
    main()
