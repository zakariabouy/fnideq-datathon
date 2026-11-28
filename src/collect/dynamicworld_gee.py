"""Bâti mensuel par commune, d'après Dynamic World (Sentinel-2, 10 m), via Google Earth Engine.

Rôle : deuxième indicateur satellite, indépendant de l'éclairage. Il répond à
deux questions laissées ouvertes par les lumières (docs/DECISIONS.md, D12) :
- la ville a-t-elle continué à se construire après 2019 (analyse « structure »,
  H3) ?
- la baisse des lumières vient-elle de l'économie ou d'un effet technique,
  comme le passage aux LED ? Si le bâti ne décroche pas alors que la lumière
  décroche, la piste LED se renforce.

Entrée  : data/processed/communes.geojson (produit par src.collect.boundaries)
Sortie  : data/raw/dynamicworld/dynamicworld_mensuel_communes.csv (une ligne par
          commune et par mois). Cache mois par mois dans _mois/ : une relance
          reprend là où elle s'est arrêtée.

Source : GOOGLE/DYNAMICWORLD/V1. Chaque image Sentinel-2 donne, pour chaque
pixel de 10 m sans nuage, une probabilité pour 9 classes (eau, arbres, bâti…).
Données de 2015-07 à aujourd'hui. Peu d'images en 2015-2016 : un seul satellite
Sentinel-2 jusqu'en 2017.

Calcul, pour chaque commune et chaque mois :
1. Moyenne, pixel par pixel, de la probabilité « built » sur les images du mois
   (seuls les passages sans nuage comptent).
2. Variables :
   - part_bati      : part de la surface observée dont la probabilité moyenne
                      de bâti est d'au moins SEUIL_BATI (0,5).
   - proba_bati_moy : probabilité moyenne de bâti sur la surface observée.
                      Ne dépend d'aucun seuil.
   - part_observee  : part de la surface de la commune vue au moins une fois
                      sans nuage dans le mois. Un mois peu observé est moins
                      fiable : à filtrer.
   - n_images       : nombre d'images Dynamic World du mois qui touchent la
                      commune.
   La surface bâtie en km² s'obtient ensuite en multipliant part_bati par
   surface_km2 (dans communes.geojson).

Prérequis : un projet Google Cloud enregistré pour Earth Engine, puis
    earthengine authenticate

Autres jeux de polygones (docs/DECISIONS.md, D21) :
- --jeu elargi : les donneuses élargies de D15 (communes_elargi.geojson)
                 -> dynamicworld_mensuel_elargi.csv, cache _mois_elargi/
- --jeu zones  : ZAEF, Haidara, leurs anneaux de 0-1 et 1-2 km et le reste de
                 Fnideq (anneaux_zones.geojson, src.collect.anneaux_zones)
                 -> dynamicworld_mensuel_zones.csv, cache _mois_zones/

Usage (depuis la racine du repo) :
    python -m src.collect.dynamicworld_gee --project fnideq-datathon --debut 2019-10 --fin 2019-10   # test
    python -m src.collect.dynamicworld_gee --project fnideq-datathon                                 # tout
    python -m src.collect.dynamicworld_gee --project fnideq-datathon --jeu elargi --debut 2017-01 --fin 2026-09
    python -m src.collect.dynamicworld_gee --project fnideq-datathon --jeu zones --debut 2017-01 --fin 2026-09
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import ee
import pandas as pd

from src.config import (
    ANNEAUX_GEOJSON,
    COMMUNES_ELARGI_GEOJSON,
    COMMUNES_GEOJSON,
    DATA_RAW,
    DW_ELARGI_CSV,
    DW_ZONES_CSV,
)

DYNAMIC_WORLD = "GOOGLE/DYNAMICWORLD/V1"
DATE_DEBUT_DW = "2015-07"  # première image Dynamic World
SEUIL_BATI = 0.5
ECHELLE_M = 10

DOSSIER = DATA_RAW / "dynamicworld"
SORTIE_CSV = DOSSIER / "dynamicworld_mensuel_communes.csv"
DOSSIER_MOIS = DOSSIER / "_mois"
COLONNES_ID = ["gid_4", "commune", "statut"]
# Jeu de polygones -> (contours en entrée, CSV en sortie, cache mois par mois).
JEUX = {
    "base": (COMMUNES_GEOJSON, SORTIE_CSV, DOSSIER_MOIS),
    "elargi": (COMMUNES_ELARGI_GEOJSON, DW_ELARGI_CSV, DOSSIER / "_mois_elargi"),
    "zones": (ANNEAUX_GEOJSON, DW_ZONES_CSV, DOSSIER / "_mois_zones"),
}


def communes_ee(chemin: Path = COMMUNES_GEOJSON) -> ee.FeatureCollection:
    """Charge le GeoJSON local et l'envoie à Earth Engine (une vingtaine de polygones)."""
    geojson = json.loads(chemin.read_text(encoding="utf-8"))
    return ee.FeatureCollection([
        ee.Feature(ee.Geometry(f["geometry"]), {k: f["properties"][k] for k in COLONNES_ID})
        for f in geojson["features"]
    ])


def extraire_mois(mois: pd.Timestamp, communes: ee.FeatureCollection) -> list[dict]:
    debut = ee.Date(mois.strftime("%Y-%m-%d"))
    images = ee.ImageCollection(DYNAMIC_WORLD).filterDate(debut, debut.advance(1, "month"))
    bati = images.select("built")
    proba = bati.mean()
    observe = bati.count().gt(0)
    couches = ee.Image.cat([
        proba.gte(SEUIL_BATI).rename("part_bati"),
        proba.rename("proba_bati_moy"),
    ]).updateMask(observe).addBands(observe.unmask(0).rename("part_observee"))

    stats = couches.reduceRegions(
        collection=communes, reducer=ee.Reducer.mean(), scale=ECHELLE_M, tileScale=4,
    )

    def avec_nb_images(f):
        n = images.filterBounds(f.geometry()).size()
        return ee.Feature(None, f.toDictionary()).set("n_images", n)

    return [f["properties"] for f in stats.map(avec_nb_images).getInfo()["features"]]


def extraire_avec_relances(mois: pd.Timestamp, communes: ee.FeatureCollection, essais: int = 4) -> list[dict]:
    """Les gros calculs Earth Engine échouent parfois (délai, quota) : on réessaie."""
    for essai in range(1, essais + 1):
        try:
            return extraire_mois(mois, communes)
        except ee.EEException as erreur:
            if essai == essais:
                raise
            attente = 15 * essai
            print(f"{mois:%Y-%m} : erreur Earth Engine ({erreur}), nouvel essai dans {attente} s")
            time.sleep(attente)
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    parser.add_argument("--debut", default=DATE_DEBUT_DW, help="premier mois, AAAA-MM")
    parser.add_argument("--fin", default=None, help="dernier mois, AAAA-MM (défaut : mois précédent)")
    parser.add_argument("--jeu", choices=JEUX, default="base",
                        help="base : communes.geojson ; elargi : donneuses de D15 ; "
                             "zones : zones d'activités et anneaux (D21)")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")

    entree, sortie, dossier_mois = JEUX[args.jeu]
    ee.Initialize(project=args.project)
    communes = communes_ee(entree)
    # Par défaut, on s'arrête au dernier mois complet.
    fin = args.fin or (pd.Timestamp.today().normalize().replace(day=1) - pd.DateOffset(months=1)).strftime("%Y-%m")
    mois_liste = pd.date_range(f"{args.debut}-01", f"{fin}-01", freq="MS")
    print(f"{len(mois_liste)} mois demandés ({args.debut} -> {fin})")

    dossier_mois.mkdir(parents=True, exist_ok=True)
    colonnes = COLONNES_ID + ["mois", "part_bati", "proba_bati_moy", "part_observee", "n_images"]
    for mois in mois_liste:
        cache = dossier_mois / f"{mois:%Y-%m}.csv"
        if cache.exists():
            continue
        lignes = extraire_avec_relances(mois, communes)
        df_mois = pd.DataFrame(lignes).assign(mois=f"{mois:%Y-%m}").reindex(columns=colonnes)
        df_mois.to_csv(cache, index=False, encoding="utf-8", lineterminator="\n")
        print(f"{mois:%Y-%m} : ok ({df_mois['part_bati'].notna().sum()} communes observées)")

    df = pd.concat([pd.read_csv(f, dtype={"gid_4": str}) for f in sorted(dossier_mois.glob("*.csv"))],
                   ignore_index=True)
    df = df.sort_values(["commune", "mois"]).reset_index(drop=True)
    # Fins de ligne LF sur tous les systèmes : même fichier, même empreinte SHA-256.
    df.to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
    print(f"\n{len(df)} lignes, {df['commune'].nunique()} polygones, "
          f"{df['mois'].min()} -> {df['mois'].max()}  ->  {sortie}")


if __name__ == "__main__":
    main()
