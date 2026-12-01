"""Lacunes du modèle 3D : ce qui est bâti en 2025 mais absent des empreintes Overture.

Les empreintes de bâtiments (Overture : OpenStreetMap, Microsoft, Google, IGN) datent souvent
d'avant 2023. Les constructions récentes, dont la zone de Haidara (D35), y manquent.

Méthode :
1. probabilité « bâti » moyenne de Dynamic World sur 2025 (GOOGLE/DYNAMICWORLD/V1, 10 m), comme D12 ;
2. une maille de 10 m est « bâtie » si cette probabilité vaut au moins SEUIL ;
3. elle est « couverte » si une empreinte se trouve à moins de TOLERANCE_M ;
   les routes (largeur selon la classe) sont retirées : Dynamic World les compte comme bâti ;
4. les mailles bâties non couvertes sont regroupées en taches ; on garde celles de SURFACE_MIN_M2 à
   SURFACE_MAX_M2, dans Fnideq ou dans une zone d'activités (Ceuta est cartographiée en entier par l'IGN) ;
5. chaque tache retenue est découpée en lots de LOT_M mètres ; une part EMPRISE des lots devient un
   bâtiment « complété » (synthetique = true), de 1 à 3 étages, ou un hangar de 9 m dans les zones.
   Ces bâtiments sont illustratifs : ils montrent que la ville est plus étendue que les empreintes,
   pas où se trouve chaque bâtiment.

Sortie : presentation/donnees/ville/lacunes.json (taches et bâtiments complétés, en mètres,
         mêmes coordonnées que ville.py) et un résumé imprimé.

Usage : python -m src.viz.pitch.lacunes --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import io
import json
import os
import urllib.request

import ee
import geopandas as gpd
import numpy as np
import rasterio
from rasterio import features
from shapely.affinity import translate
from shapely.geometry import Polygon, box, shape

from src.config import DATA_PROCESSED
from src.viz.pitch.ville import BBOX, CRS, SORTIE, ceuta_et_maroc, origine_utm, overture

SEUIL = 0.65                    # plus strict que D12 : Dynamic World compte aussi sols nus et chantiers
TOLERANCE_M = 10
SURFACE_MIN_M2 = 300
SURFACE_MAX_M2 = 20000          # au-delà : carrière, terrain nu ou chantier, pas un quartier
LOT_M = 13.0                    # côté d'un lot de bâtiment complété
EMPRISE = 0.45                  # part de la tache couverte par les bâtiments complétés
GRAINE = 7
LARGEUR_ROUTE = {"motorway": 14, "trunk": 12, "primary": 10, "secondary": 9, "tertiary": 8}


def bati_2025(projet: str):
    ee.Initialize(project=projet)
    region = ee.Geometry.Rectangle(list(BBOX), proj="EPSG:4326", geodesic=False)
    dw = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region)
          .filterDate("2025-01-01", "2026-01-01").select("built").mean())
    url = dw.getDownloadURL({"region": region, "scale": 10, "crs": CRS, "format": "GEO_TIFF"})
    with urllib.request.urlopen(url, timeout=600) as r, rasterio.open(io.BytesIO(r.read())) as src:
        return src.read(1), src.transform


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    args = parser.parse_args()
    proba, t = bati_2025(args.project)
    bati = proba >= SEUIL

    ceuta, _ = ceuta_et_maroc()
    emp = overture("building").to_crs(CRS)
    routes = overture("segment")
    routes = routes[routes["subtype"] == "road"].to_crs(CRS)
    largeur = routes["class"].map(LARGEUR_ROUTE).fillna(6)
    formes = [(g, 1) for g in emp.geometry.buffer(TOLERANCE_M)]
    formes += [(g, 1) for g in routes.geometry.buffer(largeur / 2)]
    formes += [(gpd.GeoSeries([ceuta], crs=4326).to_crs(CRS).iloc[0], 1)]
    couvert = features.rasterize(formes, out_shape=bati.shape, transform=t, fill=0, dtype="uint8").astype(bool)

    manque = bati & ~couvert
    communes = gpd.read_file(DATA_PROCESSED / "communes.geojson").to_crs(CRS)
    fnideq = communes[communes.commune == "Fnideq"].geometry.union_all()
    zones = gpd.read_file(DATA_PROCESSED / "zones_activites.geojson").to_crs(CRS).geometry.union_all()
    taches, complets = [], []
    rng = np.random.default_rng(GRAINE)
    x0, y0 = origine_utm()
    for geom, val in features.shapes(manque.astype("uint8"), mask=manque, transform=t):
        poly = shape(geom).buffer(0)
        en_zone = poly.intersects(zones)
        if poly.area < SURFACE_MIN_M2 or not (poly.intersects(fnideq) or en_zone):
            continue
        if poly.area > SURFACE_MAX_M2 and not en_zone:
            continue
        taches.append([[round(x - x0, 1), round(y - y0, 1)] for x, y in poly.exterior.coords[:-1]])
        cote = LOT_M * (2.2 if en_zone else 1.0)
        minx, miny, maxx, maxy = poly.bounds
        for gx in np.arange(minx, maxx, cote):
            for gy in np.arange(miny, maxy, cote):
                if rng.random() > EMPRISE:
                    continue
                lot = box(gx + 1.5, gy + 1.5, gx + cote - 1.5, gy + cote - 1.5).intersection(poly)
                if lot.is_empty or lot.geom_type != "Polygon" or lot.area < 0.5 * (cote - 3) ** 2:
                    continue
                h = 9.0 if en_zone else float(rng.choice([1, 2, 2, 3])) * 3.0 + 0.5
                complets.append({"h": h, "zone": bool(en_zone),
                                 "a": [[round(x - x0, 1), round(y - y0, 1)] for x, y in lot.exterior.coords[:-1]]})

    maroc = ~features.rasterize([(gpd.GeoSeries([ceuta], crs=4326).to_crs(CRS).iloc[0], 1)],
                                out_shape=bati.shape, transform=t, fill=0, dtype="uint8").astype(bool)
    couv_emp = features.rasterize([(g, 1) for g in emp.geometry.buffer(TOLERANCE_M)],
                                  out_shape=bati.shape, transform=t, fill=0, dtype="uint8").astype(bool)
    n_bati = (bati & maroc).sum()
    resume = {
        "mailles_baties_2025_maroc": int(n_bati),
        "part_couverte_par_empreintes": round(float((bati & maroc & (couv_emp | couvert)).sum() / n_bati), 3),
        "taches_retenues": len(taches),
        "batiments_completes": len(complets),
        "surface_completee_m2": round(sum(Polygon(c["a"]).area for c in complets)),
        "surface_taches_m2": round(sum(gpd.GeoSeries([shape({"type": "Polygon", "coordinates": [p + [p[0]]]})]).area.iloc[0]
                                       for p in taches)),
        "seuil": SEUIL, "tolerance_m": TOLERANCE_M, "surface_min_m2": SURFACE_MIN_M2, "surface_max_m2": SURFACE_MAX_M2,
        "emprise": EMPRISE, "graine": GRAINE,
        "source": "Dynamic World V1, probabilité « built » moyenne 2025, 10 m (GEE)",
    }
    (SORTIE / "lacunes.json").write_text(json.dumps({"resume": resume, "taches": taches, "complets": complets}, separators=(",", ":")),
                                         encoding="utf-8")
    print(json.dumps(resume, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
