"""Contours GADM des 37 donneuses bancaires de tout le pays (D27), pour extraire leurs lumières (D34).

Entrées : data/processed/selection_donneuses_bam.csv (src.collect.donneuses_bam, colonnes
          gid_4 et retenue), data/processed/indice_bam_elargi.csv (noms des communes,
          les mêmes que pour les dépôts), GADM 4.1 (src.collect.boundaries).
Sortie  : data/processed/communes_bam_elargi.geojson, un polygone par donneuse retenue,
          avec gid_4, commune et statut (« donneuse_bam »). Gitignoré : licence GADM.

Usage (depuis la racine du repo) :
    python -m src.collect.contours_donneuses_bam
"""
from __future__ import annotations

import sys

import pandas as pd

from src.collect.boundaries import charger_gadm, telecharger_gadm
from src.config import COMMUNES_BAM_GEOJSON, INDICE_BAM_ELARGI_CSV, SELECTION_BAM_CSV

STATUT = "donneuse_bam"


def main() -> None:
    selection = pd.read_csv(SELECTION_BAM_CSV, dtype={"gid_4": str, "code_localite": str})
    retenues = selection[selection["retenue"]]
    # Le nom de chaque commune est celui de l'indice des dépôts, pour apparier lumières et dépôts.
    bam = pd.read_csv(INDICE_BAM_ELARGI_CSV, dtype={"gid_4": str})
    noms = bam[bam["statut"] == "donneuse"].drop_duplicates("gid_4").set_index("gid_4")["commune"]
    manquants = set(retenues["gid_4"]) - set(noms.index)
    if manquants:
        sys.exit(f"Donneuses absentes de l'indice des dépôts : {sorted(manquants)}")

    telecharger_gadm()
    gadm = charger_gadm()
    contours = gadm[["GID_4", "geometry"]].merge(retenues[["gid_4"]], left_on="GID_4", right_on="gid_4")
    if len(contours) != len(retenues):
        sys.exit(f"{len(contours)} contours GADM trouvés pour {len(retenues)} donneuses")
    contours = contours.drop(columns="GID_4").assign(commune=lambda d: d["gid_4"].map(noms), statut=STATUT)
    if contours["commune"].duplicated().any():
        sys.exit("Noms en double parmi les donneuses")
    COMMUNES_BAM_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    contours[["gid_4", "commune", "statut", "geometry"]].to_file(COMMUNES_BAM_GEOJSON, driver="GeoJSON")
    print(f"{len(contours)} contours  ->  {COMMUNES_BAM_GEOJSON}")


if __name__ == "__main__":
    main()
