"""Débarquements de la pêche côtière et artisanale par port : lecture des rapports annuels de l'ONP (D49).

Tableau « Produits commercialisés de la pêche côtière et artisanale par port » de chaque rapport :
une ligne par port, « NOM a b c d x% y% » = poids N−1 et N (tonnes), valeur N−1 et N (milliers
de DH), variations du poids et de la valeur (%).

Les nombres ont des espaces comme séparateurs de milliers (« 25 907 ») : les quatre nombres sont
départagés en essayant tous les découpages possibles et en gardant celui qui redonne les deux
pourcentages de la ligne (à l'arrondi près). Une ligne sans découpage unique est écartée et signalée.

Noms harmonisés : majuscules, sans espaces, apostrophes ni accents, puis quelques alias
(« ALHOCEIMA » -> « HOCEIMA »…). Le premier port d'une région porte parfois le nom de la
région en tête (« ATLANTIQUE AGADIR ») : le préfixe est retiré. Les sous-totaux sont écartés.

Entrée  : data/raw/onp/onp_rapport_AAAA.pdf (src.collect.onp)
Sortie  : data/processed/onp_ports_annuel.csv
Usage   : python -m src.clean.onp
"""
from __future__ import annotations

import logging
import re
import unicodedata

import pandas as pd
import pdfplumber

from src.config import ONP_DIR, ONP_PORTS_CSV

ANNEES = range(2014, 2026)
SOUS_TOTAUX = {"MEDITERRANEE", "ATLANTIQUE", "TOTALGENERAL"}
ALIAS = {"ALHOCEIMA": "HOCEIMA", "RASKEBDANA": "RASKABDANA", "MOULAYBOUSSELHAM": "MYBOUSSELHAM",
         "MOULAYBOUSSELHA": "MYBOUSSELHAM", "ASILAH": "ASSILAH", "NTIRIFT": "NTIREFT", "RKOUNTE": "RKOUNT",
         "SIDELGHAZI": "SIDIELGHAZI"}
LIGNE = re.compile(r"^(?P<nom>[A-Z'’ .\-]+(?:\([^)]*\))?)\s+(?P<nombres>\d[\d ]*?)\s+"
                   r"(?P<p1>-?\d+)\s?%\s+(?P<p2>-?\d+)\s?%$")


def cle(nom: str) -> str:
    n = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().upper()
    for prefixe in ("MEDITERRANEE ", "ATLANTIQUE "):
        if n.startswith(prefixe) and n.strip() != prefixe.strip():
            n = n[len(prefixe):]
    n = re.sub(r"[^A-Z0-9()]", "", n)
    return ALIAS.get(n, n)


def decoupages(jetons: list[str], k: int = 4) -> list[list[int]]:
    """Tous les découpages des jetons en k nombres « 1 à 3 chiffres puis groupes de 3 chiffres »."""
    if k == 0:
        return [[]] if not jetons else []
    sortie = []
    if not jetons or not (1 <= len(jetons[0]) <= 3):
        return []
    for fin in range(1, len(jetons) + 1):
        if fin > 1 and len(jetons[fin - 1]) != 3:
            break
        nombre = int("".join(jetons[:fin]))
        for reste in decoupages(jetons[fin:], k - 1):
            sortie.append([nombre] + reste)
    return sortie


def compatible(avant: int, apres: int, pct: int) -> bool:
    """Le pourcentage affiché est-il compatible avec les deux nombres, arrondis à l'unité ?
    (Pour un petit port, 113 -> 230 tonnes peut afficher 105 % au lieu de 103,5 %.)"""
    if avant == 0:
        return False
    bas = 100 * (max(apres - 0.5, 0) / (avant + 0.5) - 1)
    haut = 100 * ((apres + 0.5) / max(avant - 0.5, 0.01) - 1)
    return bas - 1 <= pct <= haut + 1


def lire(annee: int) -> tuple[list[dict], list[str]]:
    lignes, rejets = [], []
    with pdfplumber.open(ONP_DIR / f"onp_rapport_{annee}.pdf") as pdf:
        dedans = False
        for page in pdf.pages:
            texte = (page.extract_text() or "")
            haut = texte.upper()
            if "PRODUITS COMMERCIALISES" in haut and "PAR PORT" in haut:
                dedans = True
            elif dedans and ("PAR PORT" in haut or "PAR ESPECE" in haut):
                break  # tableau suivant (par espèce, ou une espèce par port)
            if not dedans:
                continue
            for brute in texte.splitlines():
                m = LIGNE.match(brute.strip().upper())
                if not m:
                    continue
                nom = cle(m.group("nom"))
                if nom in SOUS_TOTAUX:
                    continue
                p1, p2 = int(m.group("p1")), int(m.group("p2"))
                jetons = m.group("nombres").split()
                candidats = decoupages(jetons)
                if len(jetons) == 4:  # rapports 2014-2016 : nombres écrits sans séparateur de milliers
                    candidats.append([int(j) for j in jetons])
                bons = sorted({tuple(c) for c in candidats
                               if compatible(c[0], c[1], p1) and compatible(c[2], c[3], p2)})
                if len(bons) != 1:
                    rejets.append(f"{annee} {nom} : {len(bons)} découpages possibles ({brute.strip()})")
                    continue
                a, b, c, d = bons[0]
                lignes.append({"annee": annee, "port": nom, "nom_rapport": m.group("nom").strip(),
                               "poids_t_annee_prec": a, "poids_t": b, "valeur_kdh_annee_prec": c,
                               "valeur_kdh": d})
    return lignes, rejets


def main() -> None:
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    tout, rejets = [], []
    for annee in ANNEES:
        l, r = lire(annee)
        tout += l
        rejets += r
        print(f"{annee} : {len(l)} ports, {len(r)} lignes écartées")
    for r in rejets:
        print("  écartée :", r)
    df = pd.DataFrame(tout).drop_duplicates(["annee", "port"]).sort_values(["port", "annee"])
    ONP_PORTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ONP_PORTS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    presence = df.groupby("port")["annee"].nunique()
    print(f"{len(df)} lignes -> {ONP_PORTS_CSV}")
    print(f"Ports présents les 12 années : {int((presence == 12).sum())} sur {len(presence)}")
    print("Ports présents moins de 12 ans :", presence[presence < 12].to_dict())


if __name__ == "__main__":
    main()
