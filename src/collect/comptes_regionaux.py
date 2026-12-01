"""Comptes régionaux du HCP : téléchargement des fichiers sources (D40).

Télécharge, s'ils ne sont pas déjà là, les tableaux de la base 2007 et les
publications annuelles des comptes régionaux 2019 à 2024 (base 2014), en version
française, dans data/raw/hcp/comptes_regionaux/. Téléchargement accepté par
Zakariae le 30/11/2026.

Écrit data/raw/hcp/comptes_regionaux/sources.csv : fichier, adresse, page de la
publication, taille, empreinte SHA-256, type réel (signature des premiers octets),
date de téléchargement.

L'extraction des taux de croissance se fait dans src.clean.comptes_regionaux.

Usage (depuis la racine du repo) :
    python -m src.collect.comptes_regionaux
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re

import pandas as pd
import requests

from src.config import COMPTES_REGIONAUX_DIR

HCP = "https://www.hcp.ma"
DCN = "https://applications-web.hcp.ma/DCN"
# (fichier local, adresse du fichier, page de la publication)
FICHIERS = [
    ("b2007_croissance_pib_regions.xlsx", f"{DCN}/ress/b07/croissancePIBReg.xlsx", f"{DCN}/CRegPIB.html"),
    ("b2007_pib_regions_prix_courants.xlsx", f"{DCN}/ress/b07/PIBRegCour.xlsx", f"{DCN}/CRegPIB.html"),
    ("comptes_regionaux_2019", f"{HCP}/file/229956/",
     f"{HCP}/Comptes-regionaux-Produit-interieur-brut-et-depenses-de-consommation-finale-des-menages-2019_a3129.html"),
    ("comptes_regionaux_2020", f"{HCP}/file/234493/",
     f"{HCP}/Les-comptes-regionaux-Produit-interieur-brut-et-depenses-de-consommation-finale-des-menages-2020_a3572.html"),
    ("comptes_regionaux_2021", f"{HCP}/file/238235/",
     f"{HCP}/Note-d-information-relative-aux-comptes-regionaux-de-l-annee-2021-Base-2014_a3746.html"),
    ("comptes_regionaux_2022", f"{HCP}/file/241695/",
     f"{HCP}/Les-comptes-regionaux-Produit-interieur-brut-et-depenses-de-consommation-finale-des-menages-2022_a3941.html"),
    ("comptes_regionaux_2023", f"{HCP}/file/245068/",
     f"{HCP}/Les-comptes-regionaux-Produit-interieur-brut-et-depenses-de-consommation-finale-des-menages-2023_a4168.html"),
    ("comptes_regionaux_2024", f"{HCP}/file/248487/",
     f"{HCP}/Les-comptes-regionaux-Produit-interieur-brut-et-depenses-de-consommation-finale-des-menages-2024_a4334.html"),
]
SIGNATURES = {b"%PDF": ".pdf", b"PK\x03\x04": ".zip", b"\xd0\xcf\x11\xe0": ".ole"}
EXTENSIONS = {"application/pdf": ".pdf", "application/msword": ".doc",
              "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx"}


def type_reel(contenu: bytes) -> str:
    for signature, nom in SIGNATURES.items():
        if contenu.startswith(signature):
            return nom
    return "inconnu"


def main() -> None:
    COMPTES_REGIONAUX_DIR.mkdir(parents=True, exist_ok=True)
    lignes = []
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq (recherche, donnees publiques)"
    for nom, adresse, page in FICHIERS:
        existants = sorted(COMPTES_REGIONAUX_DIR.glob(nom + "*"))
        if existants:
            chemin = existants[0]
            contenu = chemin.read_bytes()
            date = None
        else:
            reponse = session.get(adresse, timeout=120)
            reponse.raise_for_status()
            contenu = reponse.content
            if "." not in nom:
                # Extension du nom de fichier annoncé par le serveur : le HCP sert le .docx de 2022
                # avec le type « application/msword ».
                annonce = re.search(r'filename="[^"]*(\.\w+)"',
                                    reponse.headers.get("content-disposition", ""))
                type_annonce = reponse.headers.get("content-type", "").split(";")[0]
                nom += annonce.group(1).lower() if annonce else EXTENSIONS.get(type_annonce, ".bin")
            chemin = COMPTES_REGIONAUX_DIR / nom
            chemin.write_bytes(contenu)
            date = dt.date.today().isoformat()
        lignes.append({
            "fichier": chemin.name, "adresse": adresse, "page": page,
            "octets": len(contenu), "sha256": hashlib.sha256(contenu).hexdigest(),
            "type_reel": type_reel(contenu), "telecharge_le": date,
        })
        print(f"{chemin.name:<45} {len(contenu):>10,} octets  {type_reel(contenu)}")
    sortie = COMPTES_REGIONAUX_DIR / "sources.csv"
    ancien = pd.read_csv(sortie) if sortie.exists() else None
    df = pd.DataFrame(lignes)
    if ancien is not None:  # garder la date du premier téléchargement
        dates = dict(zip(ancien["fichier"], ancien["telecharge_le"]))
        df["telecharge_le"] = [d or dates.get(f) for f, d in zip(df["fichier"], df["telecharge_le"])]
    df.to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
    print(f"-> {sortie}")


if __name__ == "__main__":
    main()
