"""Radar Sentinel-1 : rétrodiffusion mensuelle par commune et autour des zones d'activités (D35).

Le radar envoie son propre signal et mesure ce qui revient. Les murs et le sol forment des
coins qui renvoient beaucoup de signal : la rétrodiffusion croît avec le bâti. Elle ne dépend
ni de l'éclairage ni des nuages.

Source : COPERNICUS/S1_GRD dans Earth Engine (signal calibré, débruité, corrigé du relief),
mode IW, polarisations VV et VH, 10 m. Période : 2015-01 à --fin.

Pour chaque polygone :
- orbite relative fixe : celle qui a le plus d'images couvrant le centre du polygone sur la
  période (choisie sur le seul nombre d'images) ; pour les polygones des zones, celle de Fnideq ;
- valeur du mois d'un pixel : moyenne des images du mois, en unités linéaires (10^(dB/10)) ;
- valeur du polygone : moyenne des pixels, à 20 m. Pour les communes, sur la zone éclairée de
  D2 seulement (comme les lumières) ; pour les polygones des zones, sur tout le polygone.

Variables : gid_4, commune, statut, mois, orbite, passage (ASCENDING ou DESCENDING),
n_images (images du mois), vv, vh (rétrodiffusion moyenne, linéaire), part_valide (part de la
surface mesurée qui a une valeur ce mois-là).

Sorties : data/raw/sentinel1/sentinel1_mensuel_communes.csv (communes.geojson),
          sentinel1_mensuel_elargi.csv (communes_elargi.geojson, D15),
          sentinel1_mensuel_zones.csv (anneaux_zones.geojson, D21).
Cache : data/raw/sentinel1/_cache/ (gitignoré), un fichier par polygone et par année.

Usage (depuis la racine du repo) :
    python -m src.collect.sentinel1_gee --project fnideq-datathon --fin 2026-09
"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import ee
import pandas as pd

from src.collect.viirs_gee import masque_eclaire
from src.config import (
    ANNEAUX_GEOJSON,
    COMMUNES_ELARGI_GEOJSON,
    COMMUNES_GEOJSON,
    S1_GRD,
    SENTINEL1_CSV,
    SENTINEL1_DIR,
    SENTINEL1_ELARGI_CSV,
    SENTINEL1_ZONES_CSV,
    VIIRS_ANNUAL,
)

DEBUT = "2015-01-01"
ECHELLE_M = 20
COLONNES_ID = ["gid_4", "commune", "statut"]
JEUX = {"base": (COMMUNES_GEOJSON, SENTINEL1_CSV, True),
        "elargi": (COMMUNES_ELARGI_GEOJSON, SENTINEL1_ELARGI_CSV, True),
        "zones": (ANNEAUX_GEOJSON, SENTINEL1_ZONES_CSV, False)}  # (contours, sortie, masque de D2)
DOSSIER_CACHE = SENTINEL1_DIR / "_cache"
COLONNES = COLONNES_ID + ["mois", "orbite", "passage", "n_images", "vv", "vh", "part_valide"]


def collection(fin: str) -> ee.ImageCollection:
    return (ee.ImageCollection(S1_GRD).filterDate(DEBUT, fin)
            .filter(ee.Filter.eq("instrumentMode", "IW"))
            .filter(ee.Filter.eq("resolution_meters", 10))
            .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
            .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH")))


def choisir_orbite(col: ee.ImageCollection, geom: ee.Geometry) -> tuple[int, str]:
    """Orbite relative avec le plus d'images couvrant le centre du polygone."""
    centre = geom.centroid(1)
    histo = col.filterBounds(centre).aggregate_histogram("relativeOrbitNumber_start").getInfo()
    orbite = int(float(max(histo, key=lambda k: histo[k])))
    passage = (col.filterBounds(centre).filter(ee.Filter.eq("relativeOrbitNumber_start", orbite))
               .first().get("orbitProperties_pass").getInfo())
    return orbite, passage


def valeurs_annee(col: ee.ImageCollection, geom: ee.Geometry, orbite: int, annee: int, fin: str,
                  masque: ee.Image | None) -> list[dict]:
    serie = col.filterBounds(geom).filter(ee.Filter.eq("relativeOrbitNumber_start", orbite))
    debut = ee.Date(f"{annee}-01-01")
    n_mois = min(12, (pd.Period(fin[:7], "M") - pd.Period(f"{annee}-01", "M")).n)

    def mois(i):
        d = debut.advance(i, "month")
        c = serie.filterDate(d, d.advance(1, "month"))
        cle = d.format("YYYY-MM")

        def calcul():
            lin = c.map(lambda im: ee.Image(10).pow(im.select(["VV", "VH"]).divide(10)))
            moy = lin.mean()
            valide = moy.select("VV").mask().unmask(0).rename("valide")
            couches = ee.Image.cat([moy.select(["VV", "VH"]), valide])
            if masque is not None:
                couches = couches.updateMask(masque)
            stats = couches.reduceRegion(ee.Reducer.mean(), geom, ECHELLE_M, maxPixels=1e10, tileScale=4)
            return ee.Feature(None, {"mois": cle, "n_images": c.size(), "vv": stats.get("VV"),
                                     "vh": stats.get("VH"), "part_valide": stats.get("valide")})

        vide = ee.Feature(None, {"mois": cle, "n_images": 0, "vv": None, "vh": None, "part_valide": 0})
        return ee.Algorithms.If(c.size().gt(0), calcul(), vide)

    fc = ee.FeatureCollection(ee.List.sequence(0, n_mois - 1).map(mois))
    return [f["properties"] for f in fc.getInfo()["features"]]


def traiter(tache: dict, col: ee.ImageCollection, fin: str, masque: ee.Image, essais: int = 4) -> pd.DataFrame:
    cache = DOSSIER_CACHE / f"{tache['cle']}_{tache['annee']}.csv"
    if cache.exists():
        return pd.read_csv(cache)
    geom = ee.Geometry(tache["geometrie"])
    for essai in range(1, essais + 1):
        try:
            lignes = valeurs_annee(col, geom, tache["orbite"], tache["annee"], fin,
                                   masque if tache["masque"] else None)
            break
        except (ee.EEException, OSError) as erreur:
            if essai == essais:
                raise
            print(f"{tache['cle']} {tache['annee']} : erreur ({erreur}), nouvel essai dans {20 * essai} s")
            time.sleep(20 * essai)
    df = pd.DataFrame(lignes).reindex(columns=["mois", "n_images", "vv", "vh", "part_valide"])
    df.to_csv(cache, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{tache['cle']} {tache['annee']} : ok")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"),
                        help="ID du projet Google Cloud enregistré pour Earth Engine (ou variable EE_PROJECT).")
    parser.add_argument("--fin", metavar="AAAA-MM", required=True, help="dernier mois extrait, ex. 2026-09")
    parser.add_argument("--fils", type=int, default=6, help="requêtes Earth Engine en parallèle")
    args = parser.parse_args()
    if not args.project:
        parser.error("indique --project ou la variable d'environnement EE_PROJECT")
    ee.Initialize(project=args.project)
    ee.data.setDeadline(300_000)
    fin = str(pd.Period(args.fin, "M") + 1) + "-01"  # borne exclusive
    col = collection(fin)
    noaa = ee.ImageCollection(VIIRS_ANNUAL[0]).first().projection()
    masque = masque_eclaire().setDefaultProjection(noaa).selfMask()
    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)

    # Polygones des trois jeux ; une commune présente dans deux jeux n'est calculée qu'une fois.
    polygones, vus = [], set()
    for jeu, (chemin, _, avec_masque) in JEUX.items():
        for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]:
            cle = f["properties"]["gid_4"]
            if cle not in vus:
                vus.add(cle)
                polygones.append({"cle": cle, "geometrie": f["geometry"], "masque": avec_masque,
                                  "jeu": jeu, "commune": f["properties"]["commune"]})

    # Orbite de chaque commune ; les polygones des zones prennent celle de Fnideq.
    orbites_csv = DOSSIER_CACHE / "orbites.csv"
    orbites = pd.read_csv(orbites_csv).set_index("cle").to_dict("index") if orbites_csv.exists() else {}
    for p in polygones:
        if p["jeu"] != "zones" and p["cle"] not in orbites:
            orbite, passage = choisir_orbite(col, ee.Geometry(p["geometrie"]))
            orbites[p["cle"]] = {"orbite": orbite, "passage": passage}
            print(f"{p['commune']} : orbite {orbite} ({passage})")
    fnideq = next(p["cle"] for p in polygones if p["commune"] == "Fnideq")
    for p in polygones:
        if p["jeu"] == "zones":
            orbites[p["cle"]] = orbites[fnideq]
        p |= orbites[p["cle"]]
    pd.DataFrame.from_dict(orbites, orient="index").rename_axis("cle").reset_index().to_csv(
        orbites_csv, index=False, encoding="utf-8", lineterminator="\n")

    annees = range(int(DEBUT[:4]), int(args.fin[:4]) + 1)
    taches = [p | {"annee": a} for p in polygones for a in annees]
    print(f"{len(polygones)} polygones, {len(taches)} calculs (polygone × année)")
    with ThreadPoolExecutor(max_workers=args.fils) as pool:
        resultats = list(pool.map(lambda t: traiter(t, col, fin, masque), taches))
    valeurs = pd.concat([r.assign(cle=t["cle"], orbite=t["orbite"], passage=t["passage"])
                         for t, r in zip(taches, resultats)], ignore_index=True)

    for jeu, (chemin, sortie, _) in JEUX.items():
        ids = pd.DataFrame([{k: f["properties"][k] for k in COLONNES_ID}
                            for f in json.loads(chemin.read_text(encoding="utf-8"))["features"]])
        df = ids.merge(valeurs, left_on="gid_4", right_on="cle")[COLONNES]
        for col_ in ["vv", "vh"]:
            df[col_] = df[col_].round(6)
        df["part_valide"] = df["part_valide"].round(4)
        df = df.sort_values(["commune", "mois"]).reset_index(drop=True)
        df.to_csv(sortie, index=False, encoding="utf-8", lineterminator="\n")
        print(f"{jeu} : {len(df)} lignes, {df['commune'].nunique()} polygones, "
              f"{int((df['n_images'] == 0).sum())} mois sans image, "
              f"{int((df['part_valide'] < 0.5).sum())} mois à moins de 50 % de surface valide  ->  {sortie}")


if __name__ == "__main__":
    main()
