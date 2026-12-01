"""Croissance du PIB régional en volume, 2015-2024, depuis les fichiers du HCP (D40).

Entrée  : data/raw/hcp/comptes_regionaux/ (src.collect.comptes_regionaux)
Sortie  : data/processed/pib_regions.csv, une ligne par région et par année.

Règle de D40 :
- 2015 à 2018 : tableau « Croissance du produit intérieur brut par région » de la
  base 2007 (DCN du HCP) ;
- 2019 à 2024 : la publication des comptes régionaux de l'année N donne la
  croissance de l'année N (première estimation, « semi-définitive »).

Chaque publication donne aussi l'année N-1 révisée. On la garde dans
`croissance_revisee_pct` pour un contrôle descriptif, non prévu par D40.

Les fichiers .doc (2020, 2021) sont lus par src.clean.texte_doc, sans Word.
"""
from __future__ import annotations

import re
from pathlib import Path

import docx
import openpyxl
import pandas as pd
import pdfplumber

from src.clean.texte_doc import texte_doc
from src.config import COMPTES_REGIONAUX_DIR, PIB_REGIONS_CSV

# Numéro HCP -> (nom HCP, nom geoBoundaries). Les régions 11 et 12 n'ont pas de contour utilisable (D40).
REGIONS = {
    1: ("Tanger-Tétouan-Al Hoceima", "Tangier-Tetouan-Al Hoceima"),
    2: ("Oriental", "Oriental"),
    3: ("Fès-Meknès", "Fez-Meknes"),
    4: ("Rabat-Salé-Kénitra", "Rabat-Salé-Kenitra"),
    5: ("Béni Mellal-Khénifra", "Béni Mellal-Khénifra"),
    6: ("Casablanca-Settat", "Casablanca-Settat"),
    7: ("Marrakech-Safi", "Marrakech-Safi"),
    8: ("Drâa-Tafilalet", "Drâa-Tafilalet"),
    9: ("Souss-Massa", "Souss-Massa"),
    10: ("Guelmim-Oued Noun", "Guelmim-Oued Noun"),
    11: ("Laâyoune-Saguia al Hamra", None),
    12: ("Dakhla-Oued ed Dahab", None),
}
NOMBRE = r"(-?\d+[,.]\d+)"


def texte(chemin: Path) -> str:
    if chemin.suffix == ".pdf":
        with pdfplumber.open(chemin) as pdf:
            return "\n".join(p.extract_text() or "" for p in pdf.pages)
    if chemin.suffix == ".docx":
        d = docx.Document(chemin)
        lignes = [" ".join(c.text for c in rangee.cells) for t in d.tables for rangee in t.rows]
        return "\n".join(lignes)
    return texte_doc(chemin).replace("\x07", " ")


def tableau_croissance(chemin: Path) -> dict[int, tuple[float, float]]:
    """Premier tableau « Croissance (%) » : pour chaque région, (année N-1, année N)."""
    t = re.sub(r"\s+", " ", texte(chemin))
    debut = t.find("Croissance (%)")
    bloc = t[debut:t.find("Total", debut)]
    valeurs = {}
    for num in REGIONS:
        m = re.search(rf"(?<![\d,.]){num} [^\d]+? {NOMBRE} {NOMBRE}", bloc)
        if not m:
            raise ValueError(f"{chemin.name} : région {num} introuvable")
        valeurs[num] = (float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", ".")))
    return valeurs


def base_2007() -> pd.DataFrame:
    ws = openpyxl.load_workbook(COMPTES_REGIONAUX_DIR / "b2007_croissance_pib_regions.xlsx",
                                data_only=True).active
    lignes = [[v for v in r if v is not None] for r in ws.iter_rows(values_only=True)]
    lignes = [r for r in lignes if r]
    # Ligne des années : 2015 à 2019 pour la croissance, puis les mêmes pour les contributions.
    annees = next(r for r in lignes if all(isinstance(v, int) and v >= 2000 for v in r))[:5]
    sortie = []
    for cellules in lignes:
        if not (isinstance(cellules[0], int) and 1 <= cellules[0] <= 12 and len(cellules) >= 7):
            continue
        num = int(cellules[0])
        for annee, valeur in zip(annees, cellules[2:7]):
            sortie.append({"num_region": num, "annee": int(annee), "croissance_pct": float(valeur),
                           "base_comptes": 2007, "source": "b2007_croissance_pib_regions.xlsx"})
    return pd.DataFrame(sortie)


def main() -> None:
    b07 = base_2007()
    lignes = b07[b07["annee"].between(2015, 2018)].to_dict("records")
    revisees = []
    for annee in range(2019, 2025):
        chemin = next(COMPTES_REGIONAUX_DIR.glob(f"comptes_regionaux_{annee}.*"))
        for num, (precedente, courante) in tableau_croissance(chemin).items():
            lignes.append({"num_region": num, "annee": annee, "croissance_pct": courante,
                           "base_comptes": 2014, "source": chemin.name})
            revisees.append({"num_region": num, "annee": annee - 1,
                             "croissance_revisee_pct": precedente, "source_revisee": chemin.name})
    df = pd.DataFrame(lignes).merge(pd.DataFrame(revisees), on=["num_region", "annee"], how="left")
    df.insert(1, "region", df["num_region"].map(lambda n: REGIONS[n][0]))
    df.insert(2, "region_geoboundaries", df["num_region"].map(lambda n: REGIONS[n][1]))
    df = df.sort_values(["num_region", "annee"]).reset_index(drop=True)

    # Contrôle : la base 2007 et la publication 2019 doivent donner la même croissance 2019 (à l'arrondi).
    controle = b07[b07["annee"] == 2019].set_index("num_region")["croissance_pct"]
    pub = df[df["annee"] == 2019].set_index("num_region")["croissance_pct"]
    ecart = (controle - pub).abs().max()
    print(f"Contrôle 2019, base 2007 contre publication 2019 : écart maximal {ecart:.2f} point")
    assert ecart < 0.06, "les deux sources de 2019 ne concordent pas"

    PIB_REGIONS_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PIB_REGIONS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes, {df['annee'].min()}-{df['annee'].max()} -> {PIB_REGIONS_CSV}")
    print(df.pivot(index="region", columns="annee", values="croissance_pct").round(1).to_string())


if __name__ == "__main__":
    main()
