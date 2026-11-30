"""Valider le contour de la zone industrielle de Haidara (D50 ; tâche 17).

Règle fixée avant la mesure : docs/DECISIONS.md, D50 (commit 7827ccd).

1. Surface du contour face aux 15 ha annoncés (±25 %).
2. Distance au village de Haïdra (OpenStreetMap, nœud 9118269280, API publique) : moins de 2 km.
3. Carte annuelle Esri 10 m (D44) : pixels devenus « bâti » entre 2019 et 2025 à moins de 1 km du
   contour ; au moins 70 % de leur surface doit être dans le contour élargi de 50 m.

Proposition (règle de D50, si le critère 3 échoue) : la tache de nouveau bâti qui touche le
contour (pixels voisins, 8 directions), vectorisée à 10 m. Elle n'est pas utilisée dans les résultats.

Entrée  : data/processed/zones_activites.geojson
Sorties : reports/tables/haidara_validation.csv, data/processed/haidara_contour_propose.geojson
Usage   : python -m src.collect.haidara_validation --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import os

import ee
import pandas as pd
import requests

from src.config import ESRI_LULC, HAIDARA_PROPOSE_GEOJSON, TABLES_DIR, ZONES_GEOJSON

NOEUD_HAIDRA = 9118269280
BATI = 7


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    args = parser.parse_args()
    ee.Initialize(project=args.project)

    zones = json.loads(ZONES_GEOJSON.read_text(encoding="utf-8"))["features"]
    haidara = next(f for f in zones if f["properties"]["zone"] == "Haidara")
    contour = ee.Geometry(haidara["geometry"])

    r = requests.get(f"https://api.openstreetmap.org/api/0.6/node/{NOEUD_HAIDRA}.json", timeout=60,
                     headers={"User-Agent": "datathon-fnideq/1.0 (recherche)"})
    r.raise_for_status()
    noeud = r.json()["elements"][0]
    village = ee.Geometry.Point([noeud["lon"], noeud["lat"]])

    def carte(annee: int) -> ee.Image:
        return (ee.ImageCollection(ESRI_LULC).filterDate(f"{annee}-01-01", f"{annee + 1}-01-01")
                .filterBounds(contour.buffer(2000)).mosaic())

    nouveau = carte(2019).neq(BATI).And(carte(2025).eq(BATI)).rename("nouveau")
    aire = nouveau.multiply(ee.Image.pixelArea())
    autour = contour.buffer(1000, 1)
    dedans = contour.buffer(50, 1)
    somme = lambda geo: aire.reduceRegion(ee.Reducer.sum(), geo, scale=10, maxPixels=1e9).get("nouveau")
    mesures = ee.Dictionary({
        "surface_ha": contour.area(1).divide(1e4),
        "distance_village_m": contour.distance(village, 1),
        "nouveau_bati_1km_ha": ee.Number(somme(autour)).divide(1e4),
        "nouveau_bati_contour_50m_ha": ee.Number(somme(dedans)).divide(1e4),
        "nouveau_bati_contour_ha": ee.Number(somme(contour)).divide(1e4),
    }).getInfo()
    mesures["part_dans_contour_50m"] = mesures["nouveau_bati_contour_50m_ha"] / mesures["nouveau_bati_1km_ha"]
    criteres = {
        "1. surface entre 11,25 et 18,75 ha": 11.25 <= mesures["surface_ha"] <= 18.75,
        "2. à moins de 2 km du village de Haïdra": mesures["distance_village_m"] < 2000,
        "3. au moins 70 % du nouveau bâti (1 km) dans le contour + 50 m": mesures["part_dans_contour_50m"] >= 0.70,
    }
    lignes = [{"mesure": k, "valeur": round(v, 3)} for k, v in mesures.items()]
    lignes += [{"mesure": k, "valeur": bool(v)} for k, v in criteres.items()]
    lignes.append({"mesure": "village de Haïdra (OSM), lon / lat", "valeur": f"{noeud['lon']} / {noeud['lat']}"})
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "haidara_validation.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(tab.to_string(index=False))
    print("\nContour validé selon D50 :", all(criteres.values()))

    # Contour proposé : la tache de nouveau bâti (Esri 2019 -> 2025) qui touche le contour actuel.
    taches = nouveau.selfMask().reduceToVectors(geometry=autour, scale=10, geometryType="polygon",
                                                eightConnected=True, maxPixels=1e9)
    tache = ee.Feature(taches.filterBounds(contour).map(
        lambda f: f.set("aire", f.geometry().area(1))).sort("aire", False).first())
    geo = tache.geometry().getInfo()
    surface = ee.Number(tache.geometry().area(1)).divide(1e4).getInfo()
    recouvrement = ee.Number(tache.geometry().intersection(contour, 1).area(1)).divide(1e4).getInfo()
    propose = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": geo, "properties": {
        "zone": "Haidara", "nom": "Zone industrielle de Haidara (contour proposé, D50)",
        "source": "Esri 10m Annual LULC : pixels non bâtis en 2019 et bâtis en 2025, tache qui touche le contour de D13",
        "validee": False, "surface_ha": round(surface, 2),
        "surface_commune_avec_contour_d13_ha": round(recouvrement, 2), "commune": "Fnideq"}}]}
    HAIDARA_PROPOSE_GEOJSON.write_text(json.dumps(propose, ensure_ascii=False), encoding="utf-8")
    print(f"Contour proposé : {surface:.2f} ha, dont {recouvrement:.2f} ha communs avec le contour de D13 "
          f"-> {HAIDARA_PROPOSE_GEOJSON}")


if __name__ == "__main__":
    main()
