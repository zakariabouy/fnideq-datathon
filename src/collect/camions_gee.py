"""Camions en mouvement sur les routes de chaque commune, Sentinel-2, via Earth Engine (D51 ; tâche 14).

Règle fixée avant le calcul : docs/DECISIONS.md, D51 (commit d5cad79).

1. Forêt aléatoire (800 arbres) entraînée dans Earth Engine sur les 10 000 pixels étiquetés de
   Fisser et al. (2022) ; contrôle sur leurs 1 400 pixels de validation (au moins 75 % bien classés).
2. Pour chaque image Sentinel-2 niveau 2A et chaque commune : masque routier (routes_communes.geojson),
   part du masque sans nuage ni ombre (classification de scène), sept variables (bandes centrées sur
   leur moyenne dans le masque routier, rapports normalisés rouge/bleu et vert/bleu, variance des
   bandes visibles), classe la plus probable (fond, bleu, vert, rouge).
3. Objet = pixels voisins (8 directions) classés bleu, vert ou rouge, avec les trois couleurs,
   3 à 25 pixels, et score S = moyenne + maximum de la probabilité retenue >= 1,2.
4. Une date = l'image de la commune la plus claire ce jour-là (les tuiles se recouvrent).

Calcul : la part claire est d'abord calculée pour toutes les images (léger) ; la forêt n'est appliquée
qu'aux images retenues par la règle (au moins 80 % de route claire, la plus claire du jour), par lots
de 10 images et en parallèle. Une année entière dans une seule requête dépasse la mémoire d'Earth
Engine. Les lots déjà comptés sont gardés dans data/raw/camions/_cache/ : relancer reprend où on s'est arrêté.

Sortie : data/raw/camions/camions_par_image.csv (commune, date, tuile, part claire, camions, longueur de route).
Usage  : python -m src.collect.camions_gee --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import ee
import pandas as pd

from src.config import CAMIONS_CSV, CAMIONS_DIR, ROUTES_GEOJSON, S2_SR

VARIABLES = ["blue_normalized", "green_normalized", "red_normalized", "nir_normalized",
             "red_blue_ratio", "green_blue_ratio", "reflectance_var"]
SCL_EXCLUES = [0, 1, 3, 8, 9, 10]  # sans donnée, saturé, ombre, nuages (moyens, hauts), cirrus
DEBUT, FIN = "2017-04-01", "2026-11-01"
CACHE = CAMIONS_DIR / "_cache"
PART_CLAIRE_MIN = 0.8
LOT = 10    # images par requête : au-delà de 12, Earth Engine dépasse sa mémoire
FILS = 8


def foret() -> tuple[ee.Classifier, float]:
    def fc(chemin: Path) -> ee.FeatureCollection:
        df = pd.read_csv(chemin)
        return ee.FeatureCollection([ee.Feature(None, {**{v: float(r[v]) for v in VARIABLES}, "classe": int(r.label_int)})
                                     for _, r in df.iterrows()])
    entrainement = fc(CAMIONS_DIR / "spectra_ml_training_tiles.csv")
    rf = ee.Classifier.smileRandomForest(numberOfTrees=800, bagFraction=1.0, seed=42).train(
        entrainement, "classe", VARIABLES)
    exactitude = fc(CAMIONS_DIR / "spectra_ml_validation_tiles.csv").classify(rf, "pred") \
        .errorMatrix("classe", "pred").accuracy().getInfo()
    return rf.setOutputMode("MULTIPROBABILITY"), exactitude


def compter(img: ee.Image, routes: ee.Geometry, rf: ee.Classifier) -> ee.Feature:
    scl = img.select("SCL")
    clair = scl.remap(SCL_EXCLUES, [0] * len(SCL_EXCLUES), 1)
    part_claire = clair.unmask(0).reduceRegion(ee.Reducer.mean(), routes, 10, maxPixels=1e8).get("remapped")
    b = img.select(["B2", "B3", "B4", "B8"]).divide(10000).updateMask(clair.eq(1)).clip(routes)
    moy = b.reduceRegion(ee.Reducer.mean(), routes, 10, maxPixels=1e8)
    # Route entièrement couverte : moyenne vide, remplacée par 0 (l'image sera écartée, part claire < 0,8).
    m = {n: ee.Number(ee.Algorithms.If(moy.get(n), moy.get(n), 0)) for n in ["B2", "B3", "B4", "B8"]}
    bleu, vert, rouge, pir = (b.select(n) for n in ["B2", "B3", "B4", "B8"])
    m3 = bleu.add(vert).add(rouge).divide(3)
    variables = ee.Image.cat([
        bleu.subtract(m["B2"]), vert.subtract(m["B3"]),
        rouge.subtract(m["B4"]), pir.subtract(m["B8"]),
        rouge.subtract(bleu).divide(rouge.add(bleu)), vert.subtract(bleu).divide(vert.add(bleu)),
        bleu.subtract(m3).pow(2).add(vert.subtract(m3).pow(2)).add(rouge.subtract(m3).pow(2)).divide(3),
    ]).rename(VARIABLES)
    proba = variables.classify(rf)
    classe = proba.arrayArgmax().arrayGet([0]).add(1).rename("classe")
    pmax = proba.arrayReduce(ee.Reducer.max(), [0]).arrayGet([0]).rename("pmax")
    candidat = classe.gte(2).selfMask()
    etiquettes = candidat.rename("c").connectedComponents(ee.Kernel.square(1), 64).select("labels")
    ncouleurs = classe.updateMask(candidat).addBands(etiquettes).reduceConnectedComponents(
        ee.Reducer.countDistinct(), "labels", 64)
    npix = etiquettes.connectedPixelCount(64, True)
    pmoy = pmax.addBands(etiquettes).reduceConnectedComponents(ee.Reducer.mean(), "labels", 64)
    pmaxi = pmax.addBands(etiquettes).reduceConnectedComponents(ee.Reducer.max(), "labels", 64)
    valide = ncouleurs.eq(3).And(npix.gte(3)).And(npix.lte(25)).And(pmoy.add(pmaxi).gte(1.2))
    # Nombre d'objets = nombre d'étiquettes distinctes. countDistinct renvoie 1 sur une zone
    # entièrement masquée (il compte la valeur vide) : on compte les clés d'un histogramme.
    histo = etiquettes.updateMask(valide).reduceRegion(ee.Reducer.frequencyHistogram(), routes, 10, maxPixels=1e8)
    n = ee.Dictionary(ee.Algorithms.If(histo.get("labels"), histo.get("labels"), {})).size()
    return ee.Feature(None, {"date": img.date().format("YYYY-MM-dd"), "part_claire": part_claire, "camions": n,
                             "tuile": img.get("MGRS_TILE")})


def clarte(img: ee.Image, routes: ee.Geometry) -> ee.Feature:
    """Part du masque routier sans nuage ni ombre (calcul léger, fait pour toutes les images)."""
    clair = img.select("SCL").remap(SCL_EXCLUES, [0] * len(SCL_EXCLUES), 1)
    part = clair.unmask(0).reduceRegion(ee.Reducer.mean(), routes, 10, maxPixels=1e8).get("remapped")
    return ee.Feature(None, {"id": img.get("system:index"), "date": img.date().format("YYYY-MM-dd"),
                             "part_claire": part, "tuile": img.get("MGRS_TILE")})


def avec_reprises(fonction, libelle: str):
    for essai in range(1, 8):
        try:
            return fonction()
        except (ee.EEException, OSError) as erreur:
            if essai == 7:
                raise
            print(f"  {libelle} : reprise {essai} après : {erreur}")
            time.sleep(20 * essai)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    parser.add_argument("--fils", type=int, default=FILS, help="requêtes Earth Engine en parallèle")
    args = parser.parse_args()
    ee.Initialize(project=args.project)
    ee.data.setDeadline(600_000)
    rf, exactitude = foret()
    print(f"Forêt Earth Engine : {exactitude:.3f} des pixels de validation bien classés (seuil 0,75)")
    if exactitude < 0.75:
        raise SystemExit("Contrôle de D51 non passé : on s'arrête.")
    routes = json.loads(ROUTES_GEOJSON.read_text(encoding="utf-8"))["features"]
    par_commune: dict[str, list] = {}
    for f in routes:
        par_commune.setdefault(f["properties"]["commune"], []).append(f)
    CACHE.mkdir(parents=True, exist_ok=True)

    # 1. Part claire de chaque image, commune par commune (léger).
    geos, clartes = {}, []
    for commune, feats in par_commune.items():
        geo = ee.FeatureCollection([ee.Feature(ee.Geometry(f["geometry"])) for f in feats]).geometry()
        geos[commune] = geo
        cache = CACHE / f"clarte_{commune.replace(chr(39), '')}.csv"
        if not cache.exists():
            def une_annee(annee: int, geo=geo, commune=commune) -> list:
                col = ee.ImageCollection(S2_SR).filterBounds(geo).filterDate(
                    max(DEBUT, f"{annee}-01-01"), min(FIN, f"{annee + 1}-01-01"))
                return avec_reprises(lambda: ee.FeatureCollection(col.map(lambda i: clarte(i, geo)))
                                     .getInfo()["features"], f"{commune} {annee} (part claire)")
            with ThreadPoolExecutor(max_workers=args.fils) as pool:
                lignes = [l for lot in pool.map(une_annee, range(int(DEBUT[:4]), int(FIN[:4]) + 1)) for l in lot]
            df = pd.DataFrame([l["properties"] for l in lignes])
            df.insert(0, "commune", commune)
            df["longueur_km"] = sum(f["properties"]["longueur_km"] for f in feats)
            df.to_csv(cache, index=False, encoding="utf-8", lineterminator="\n")
        df = pd.read_csv(cache)
        clartes.append(df)
        print(f"{commune} : {len(df)} images, dont {int((df['part_claire'] >= PART_CLAIRE_MIN).sum())} claires")
    clartes = pd.concat(clartes, ignore_index=True)

    # 2. Images à classer : au moins 80 % de route claire, la plus claire de chaque jour (règle de D51).
    retenues = (clartes[clartes["part_claire"] >= PART_CLAIRE_MIN].sort_values("part_claire", ascending=False)
                .drop_duplicates(["commune", "date"]).sort_values(["commune", "date"]))
    lots = []
    for commune, g in retenues.groupby("commune"):
        ids = g["id"].tolist()
        for k in range(0, len(ids), LOT):
            lots.append((commune, k // LOT, ids[k:k + LOT]))
    print(f"{len(retenues)} images retenues, {len(lots)} lots de {LOT} au plus")

    def traiter(commune: str, numero: int, ids: list[str]) -> None:
        cache = CACHE / f"camions_{commune.replace(chr(39), '')}_{numero:03d}.csv"
        if cache.exists() and set(pd.read_csv(cache)["id"]) == set(ids):
            return
        geo = geos[commune]
        col = ee.ImageCollection(S2_SR).filter(ee.Filter.inList("system:index", ids))
        lignes = avec_reprises(lambda: ee.FeatureCollection(col.map(lambda i: compter(i, geo, rf)
                                                                     .set("id", i.get("system:index"))))
                               .getInfo()["features"], f"{commune} lot {numero}")
        pd.DataFrame([l["properties"] for l in lignes])[["id", "camions"]].to_csv(
            cache, index=False, encoding="utf-8", lineterminator="\n")

    faits = 0
    with ThreadPoolExecutor(max_workers=args.fils) as pool:
        for futur in as_completed([pool.submit(traiter, *lot) for lot in lots]):
            futur.result()
            faits += 1
            if faits % 20 == 0 or faits == len(lots):
                print(f"  {faits}/{len(lots)} lots")

    comptes = pd.concat([pd.read_csv(f) for f in CACHE.glob("camions_*.csv")], ignore_index=True)
    out = retenues.merge(comptes.drop_duplicates("id"), on="id", how="left")
    manquants = int(out["camions"].isna().sum())
    if manquants:
        raise SystemExit(f"{manquants} images retenues sans comptage : relancer le script.")
    out = out[["commune", "date", "tuile", "part_claire", "camions", "longueur_km"]]
    out["camions"] = out["camions"].astype(int)
    out.to_csv(CAMIONS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(out)} dates-communes -> {CAMIONS_CSV}")


if __name__ == "__main__":
    main()
