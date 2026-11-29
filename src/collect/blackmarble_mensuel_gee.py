"""Black Marble mensuel refait dans Earth Engine, sans et avec le masque des pixels éclairés (D33).

Rôle : vérifier si la perte de significativité de D18 vient de l'absence de masque.
Les rasters mensuels VNP46A3 de D14 ne sont pas disponibles ici, et Earth Engine
n'a pas VNP46A3 : on fabrique le composite mensuel à partir du produit quotidien.

Source : NASA/VIIRS/002/VNP46A2 dans Earth Engine (15 secondes d'arc, une image par nuit).
- bande DNB_BRDF_Corrected_NTL (corrigée de la lune), et non la bande comblée,
  qui recopie le passé et peut masquer une rupture ;
- nuit valide, comme dans D24 : Mandatory_Quality_Flag à 0 ou 1, et bits 6-7 de
  QF_Cloud_Mask à 0 ou 1 (« confident clear » ou « probably clear ») ;
- valeur du mois pour un pixel : moyenne de ses nuits valides. Un pixel sans
  aucune nuit valide est vide ce mois-là.

Masque de D2 sur la grille Black Marble : les pixels NOAA et Black Marble ont la
même taille mais sont décalés d'un demi-pixel. Chaque pixel Black Marble reçoit la
part de sa surface couverte par des pixels éclairés NOAA (0, 1/4, 1/2, 3/4 ou 1),
et sa radiance est pondérée par cette part.

Variables, pour chaque commune et chaque mois (mêmes noms que viirs_gee.py, pour
réutiliser l'indice de D7 sans le changer) :
- sol_brut       : somme des radiances sur toute la commune, sans masque (comme sol_bm de D18).
- sol_masque     : somme des radiances positives, pondérées par la part éclairée.
- part_sans_obs  : part de la surface éclairée sans aucune nuit valide dans le mois.
- nuits_moy      : nombre moyen de nuits valides par pixel éclairé.
- n_pix_eclaires, n_pix_total : surfaces en pixels (pondérées par la part dans la commune).
Les sommes pondèrent chaque pixel par sa part de surface dans la commune, comme viirs_gee.py.

Sorties :
- data/raw/blackmarble/blackmarble_gee_mensuel_communes.csv : les communes de communes.geojson ;
- data/raw/blackmarble/blackmarble_gee_mensuel_elargi.csv : celles de communes_elargi.geojson (D15).
Cache : data/raw/blackmarble/_mois_gee/AAAA-MM.csv (gitignoré) ; une relance reprend là où elle s'est arrêtée.

Usage (depuis la racine du repo) :
    python -m src.collect.blackmarble_mensuel_gee --project fnideq-datathon --fin 2026-09
"""
from __future__ import annotations

import argparse
import json
import os
import time

import ee
import pandas as pd

from src.collect.viirs_gee import masque_eclaire
from src.config import (
    BM_GEE_CSV,
    BM_GEE_ELARGI_CSV,
    BM_QUOTIDIEN,
    COMMUNES_ELARGI_GEOJSON,
    COMMUNES_GEOJSON,
    DATE_DEBUT,
    VIIRS_ANNUAL,
)

COLONNES_ID = ["gid_4", "commune", "statut"]
JEUX = {"base": (COMMUNES_GEOJSON, BM_GEE_CSV), "elargi": (COMMUNES_ELARGI_GEOJSON, BM_GEE_ELARGI_CSV)}
DOSSIER_CACHE = BM_GEE_CSV.parent / "_mois_gee"
COLONNES = ["gid_4", "commune", "statut", "mois", "sol_brut", "sol_masque", "part_sans_obs",
            "nuits_moy", "n_pix_eclaires", "n_pix_total"]


def lire_communes() -> list[dict]:
    """Communes des deux jeux, chacune une seule fois (même gid_4 = même polygone GADM)."""
    vues, communes = set(), []
    for chemin, _ in JEUX.values():
        for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]:
            gid = f["properties"]["gid_4"]
            if gid not in vues:
                vues.add(gid)
                communes.append(f)
    return communes


def communes_ee(features: list[dict]) -> ee.FeatureCollection:
    return ee.FeatureCollection([ee.Feature(ee.Geometry(f["geometry"]), {"gid_4": f["properties"]["gid_4"]})
                                 for f in features])


def part_eclairee(projection: ee.Projection) -> ee.Image:
    """Part de chaque pixel Black Marble couverte par des pixels éclairés de D2."""
    noaa = ee.ImageCollection(VIIRS_ANNUAL[0]).first().projection()
    return (masque_eclaire().setDefaultProjection(noaa).toFloat()
            .reduceResolution(ee.Reducer.mean(), maxPixels=64).reproject(projection).rename("part"))


def couches_du_mois(debut: str, fin: str, projection: ee.Projection, part: ee.Image) -> ee.Image:
    def valide(img):
        qualite = img.select("Mandatory_Quality_Flag")
        nuage = img.select("QF_Cloud_Mask").rightShift(6).bitwiseAnd(3)
        return img.select("DNB_BRDF_Corrected_NTL").updateMask(qualite.lte(1).And(nuage.lte(1)))

    nuits = ee.ImageCollection(BM_QUOTIDIEN).filterDate(debut, fin).map(valide)
    rad = nuits.mean().setDefaultProjection(projection)
    n = nuits.count().unmask(0).setDefaultProjection(projection)
    return ee.Image.cat([
        rad.rename("sol_brut"),
        rad.max(0).multiply(part).rename("sol_masque"),
        n.eq(0).multiply(part).rename("sans_obs"),
        n.multiply(part).rename("nuits"),
        part.rename("n_pix_eclaires"),
        ee.Image.constant(1).rename("n_pix_total"),
    ])


def extraire_mois(mois: pd.Timestamp, communes: ee.FeatureCollection, projection: ee.Projection,
                  part: ee.Image, essais: int = 4) -> pd.DataFrame:
    debut, fin = mois.strftime("%Y-%m-%d"), (mois + pd.offsets.MonthBegin(1)).strftime("%Y-%m-%d")
    for essai in range(1, essais + 1):
        try:
            stats = couches_du_mois(debut, fin, projection, part).reduceRegions(
                collection=communes, reducer=ee.Reducer.sum(), crs=projection, tileScale=2)
            lignes = [f["properties"] for f in
                      stats.map(lambda f: ee.Feature(None, f.toDictionary())).getInfo()["features"]]
            df = pd.DataFrame(lignes)
            df["part_sans_obs"] = df["sans_obs"] / df["n_pix_eclaires"]
            df["nuits_moy"] = df["nuits"] / df["n_pix_eclaires"]
            df["mois"] = f"{mois:%Y-%m}"
            return df[["gid_4", "mois", "sol_brut", "sol_masque", "part_sans_obs", "nuits_moy",
                       "n_pix_eclaires", "n_pix_total"]]
        except (ee.EEException, OSError) as erreur:  # OSError : coupure réseau ou délai dépassé
            if essai == essais:
                raise
            print(f"{mois:%Y-%m} : erreur Earth Engine ou réseau ({erreur}), nouvel essai dans {15 * essai} s")
            time.sleep(15 * essai)
    return pd.DataFrame()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    parser.add_argument("--fin", metavar="AAAA-MM", required=True, help="dernier mois extrait, ex. 2026-09")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    # Sans délai maximal, une requête restée sans réponse (coupure réseau) bloque le script
    # indéfiniment : constaté le 29/11/2026 sur 2022-03, qui passe ensuite en moins d'une seconde.
    ee.data.setDeadline(120_000)

    features = lire_communes()
    communes = communes_ee(features)
    projection = ee.ImageCollection(BM_QUOTIDIEN).first().select("DNB_BRDF_Corrected_NTL").projection()
    part = part_eclairee(projection)
    mois_liste = pd.date_range(DATE_DEBUT, f"{args.fin}-01", freq="MS")
    print(f"{len(features)} communes, {len(mois_liste)} mois")

    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    morceaux = []
    for mois in mois_liste:
        cache = DOSSIER_CACHE / f"{mois:%Y-%m}.csv"
        if not cache.exists():
            extraire_mois(mois, communes, projection, part).to_csv(
                cache, index=False, encoding="utf-8", lineterminator="\n")
            print(f"{mois:%Y-%m} : ok")
        morceaux.append(pd.read_csv(cache, dtype={"gid_4": str}))
    valeurs = pd.concat(morceaux, ignore_index=True)

    for nom, (chemin, sortie) in JEUX.items():
        ids = pd.DataFrame([{k: f["properties"][k] for k in COLONNES_ID}
                            for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]])
        df = ids.merge(valeurs, on="gid_4", how="left")[COLONNES]
        for col in ["sol_brut", "sol_masque"]:
            df[col] = df[col].round(4)
        for col in ["part_sans_obs", "nuits_moy", "n_pix_eclaires", "n_pix_total"]:
            df[col] = df[col].round(4)
        df = df.sort_values(["commune", "mois"]).reset_index(drop=True)
        df.to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
        print(f"{nom} : {len(df)} lignes, {df['commune'].nunique()} communes, "
              f"{(df['part_sans_obs'] > 0.5).sum()} commune-mois avec part_sans_obs > 0,5  ->  {sortie}")


if __name__ == "__main__":
    main()
