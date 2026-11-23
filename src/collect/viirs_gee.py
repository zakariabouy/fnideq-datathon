"""Lumières nocturnes VIIRS mensuelles par commune, via Google Earth Engine.

Entrée  : data/processed/communes.geojson (produit par src.collect.boundaries)
Sortie  : data/raw/viirs/viirs_mensuel_communes.csv (une ligne par commune et par mois)

Source : NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG (composites mensuels corrigés de la
lumière parasite, 2014-01 -> dernier mois publié). Pixel d'environ 460 m.

Ce que calcule le script, pour chaque commune et chaque mois :
- sol_brut        : somme des radiances avg_rad sur la commune, sans aucun filtre.
- sol_masque      : somme des radiances positives, limitée aux pixels « éclairés ».
                    Un pixel est éclairé s'il a une radiance > 0 dans au moins un
                    composite annuel « masqué » 2014-2024 (NOAA VNL V2.1/V2.2, où le
                    bruit de fond et les feux sont déjà retirés). On prend l'union
                    des années pour garder les zones éclairées après 2019 (zone
                    d'activités). C'est la variable de base de l'indicateur.
- cf_cvg_moy      : nombre moyen d'observations sans nuage dans le mois (qualité).
- part_sans_obs   : part des pixels éclairés sans aucune observation valide
                    ce mois-là (radiance alors non fiable). À utiliser pour filtrer.
- n_pix_eclaires, n_pix_total : nombre de pixels (pondérés par leur part dans
                    la commune), constants dans le temps.

Le nettoyage (seuils, désaisonnalisation STL) se fait ensuite dans src/clean :
ce script ne fait que l'extraction.

Prérequis : un projet Google Cloud enregistré pour Earth Engine, puis
    earthengine authenticate
Usage (depuis la racine du repo) :
    python -m src.collect.viirs_gee --project MON-PROJET-GCP
"""
from __future__ import annotations

import argparse
import json
import os

import ee
import pandas as pd

from src.config import (
    COMMUNES_GEOJSON,
    DATE_DEBUT,
    DATE_FIN,
    VIIRS_ANNUAL,
    VIIRS_CSV,
    VIIRS_MONTHLY,
)

COLONNES_ID = ["gid_4", "commune", "statut"]


def communes_ee() -> ee.FeatureCollection:
    """Charge le GeoJSON local et l'envoie à Earth Engine (une vingtaine de polygones)."""
    geojson = json.loads(COMMUNES_GEOJSON.read_text(encoding="utf-8"))
    features = [
        ee.Feature(
            ee.Geometry(f["geometry"]),
            {k: f["properties"][k] for k in COLONNES_ID},
        )
        for f in geojson["features"]
    ]
    return ee.FeatureCollection(features)


def masque_eclaire() -> ee.Image:
    """1 si le pixel est éclairé au moins une année entre 2014 et 2024, sinon 0."""
    annuels = ee.ImageCollection(VIIRS_ANNUAL[0])
    for coll in VIIRS_ANNUAL[1:]:
        annuels = annuels.merge(ee.ImageCollection(coll))
    max_masque = (
        annuels.filterDate("2014-01-01", "2025-01-01").select("average_masked").max()
    )
    return max_masque.gt(0).unmask(0).rename("eclaire")


def image_mensuelle(img: ee.Image, eclaire: ee.Image) -> ee.Image:
    rad = img.select("avg_rad")
    cvg = img.select("cf_cvg")
    eclaire_masque = eclaire.selfMask()
    return ee.Image.cat(
        [
            rad.rename("sol_brut"),
            rad.max(0).updateMask(eclaire_masque).rename("sol_masque"),
            cvg.rename("cf_cvg"),
            cvg.eq(0).updateMask(eclaire_masque).rename("sans_obs"),
            eclaire.rename("pix_eclaires"),
            ee.Image.constant(1).rename("pix_total"),
        ]
    )


def extraire_annee(annee: int, communes: ee.FeatureCollection, eclaire: ee.Image) -> list[dict]:
    debut = max(f"{annee}-01-01", DATE_DEBUT)
    fin = min(f"{annee + 1}-01-01", DATE_FIN)
    mensuel = ee.ImageCollection(VIIRS_MONTHLY).filterDate(debut, fin)
    reducteur = ee.Reducer.sum().combine(ee.Reducer.mean(), sharedInputs=True)

    def par_mois(img):
        # On travaille dans la grille native VIIRS (pixels de 15 secondes d'arc,
        # environ 460 m) : pas de rééchantillonnage des radiances.
        stats = image_mensuelle(img, eclaire).reduceRegions(
            collection=communes,
            reducer=reducteur,
            crs=img.select("avg_rad").projection(),
            tileScale=2,
        )
        mois = img.date().format("YYYY-MM")
        # On jette la géométrie pour alléger le transfert.
        return stats.map(lambda f: ee.Feature(None, f.toDictionary()).set("mois", mois))

    fc = ee.FeatureCollection(mensuel.map(par_mois)).flatten()
    return [f["properties"] for f in fc.getInfo()["features"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--project",
        default=os.environ.get("EE_PROJECT"),
        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).",
    )
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")

    ee.Initialize(project=args.project)
    communes = communes_ee()
    eclaire = masque_eclaire()

    lignes = []
    for annee in range(int(DATE_DEBUT[:4]), int(DATE_FIN[:4]) + 1):
        lignes_annee = extraire_annee(annee, communes, eclaire)
        print(f"{annee} : {len(lignes_annee)} lignes")
        lignes.extend(lignes_annee)

    df = pd.DataFrame(lignes).rename(
        columns={
            "sol_brut_sum": "sol_brut",
            "sol_masque_sum": "sol_masque",
            "cf_cvg_mean": "cf_cvg_moy",
            "sans_obs_mean": "part_sans_obs",
            "pix_eclaires_sum": "n_pix_eclaires",
            "pix_total_sum": "n_pix_total",
        }
    )
    colonnes = COLONNES_ID + [
        "mois", "sol_brut", "sol_masque", "cf_cvg_moy", "part_sans_obs",
        "n_pix_eclaires", "n_pix_total",
    ]
    df = df[colonnes].sort_values(["commune", "mois"]).reset_index(drop=True)

    VIIRS_CSV.parent.mkdir(parents=True, exist_ok=True)
    # Fins de ligne LF sur tous les systèmes : même fichier, même empreinte SHA-256
    # (voir data/MANIFEST.md et .gitattributes).
    df.to_csv(VIIRS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(
        f"\n{len(df)} lignes, {df['commune'].nunique()} communes, "
        f"{df['mois'].min()} -> {df['mois'].max()}  ->  {VIIRS_CSV}"
    )


if __name__ == "__main__":
    main()
