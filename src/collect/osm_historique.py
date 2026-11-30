"""Historique d'OpenStreetMap par commune : bâtiments, commerces et services (D52 ; tâche 25, descriptif).

Règle : docs/DECISIONS.md, D52, avec son amendement du 30/11/2026 (avant tout calcul). L'API ohsome,
prévue d'abord, répondait « 503 » aux calculs les 29 et 30/11/2026 ; on passe par l'historique
d'Overpass (requêtes datées, « attic »), sans téléchargement de fichier.

- Dates : le 1er janvier de chaque année de 2014 à 2026, et le 1er juillet 2026.
- Unités : Fnideq, M'diq, Martil et les 20 donneuses de D15, dans leur contour GADM simplifié
  (tolérance de 0,0005°, environ 50 m) pour tenir dans une requête Overpass.
- Mesures : bâtiments (`building=*`, chemins et relations) ; commerces et services
  (`shop=*` ou `amenity=*`, points, chemins et relations).
- Une requête par date et par mesure, avec les 23 communes : chaque commune donne une ligne « count ».

© contributeurs d'OpenStreetMap, ODbL.

Sortie : data/raw/osm/osm_historique_communes.csv (commune, mesure, date, nombre).
Usage  : python -m src.collect.osm_historique
"""
from __future__ import annotations

import time

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import MultiPolygon

from src.config import COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, OSM_HISTORIQUE_CSV

OVERPASS = "https://overpass-api.de/api/interpreter"
TRAITEES = ["Fnideq", "M'diq", "Martil"]
DATES = [f"{a}-01-01" for a in range(2014, 2027)] + ["2026-07-01"]
TOLERANCE = 0.0005
MESURES = {"batiments": 'way["building"]{p};relation["building"]{p};',
           "commerces_services": 'nwr["shop"]{p};nwr["amenity"]{p};'}
CACHE = OSM_HISTORIQUE_CSV.parent / "_cache"


def polygones(geom) -> list[str]:
    """Filtres « poly » d'Overpass (lat lon ...) pour chaque partie du contour simplifié."""
    geom = geom.simplify(TOLERANCE, preserve_topology=True)
    parties = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    return [f'(poly:"{" ".join(f"{y:.5f} {x:.5f}" for x, y in p.exterior.coords)}")' for p in parties]


def requete(date: str, mesure: str, communes: gpd.GeoDataFrame) -> str:
    blocs = []
    for geom in communes.geometry:
        union = "".join(MESURES[mesure].format(p=p) for p in polygones(geom))
        blocs.append(f"({union});out count;")
    return f'[out:json][timeout:900][date:"{date}T00:00:00Z"];' + "".join(blocs)


def main() -> None:
    base = gpd.read_file(COMMUNES_GEOJSON)
    base = base[base["commune"].isin(TRAITEES)][["commune", "geometry"]]
    elargi = gpd.read_file(COMMUNES_ELARGI_GEOJSON)[["commune", "geometry"]]
    communes = pd.concat([base, elargi], ignore_index=True).to_crs("EPSG:4326")
    CACHE.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche)"
    tables = []
    for mesure in MESURES:
        for date in DATES:
            cache = CACHE / f"{mesure}_{date}.csv"
            if not cache.exists():
                for essai in range(1, 9):
                    try:
                        r = session.post(OVERPASS, data={"data": requete(date, mesure, communes)}, timeout=1000)
                        if r.status_code == 200:
                            break
                        print(f"  {mesure} {date} : HTTP {r.status_code}, reprise {essai}")
                    except requests.RequestException as erreur:
                        print(f"  {mesure} {date} : {erreur}, reprise {essai}")
                    time.sleep(30 * essai)
                else:
                    raise SystemExit("Overpass indisponible : relancer plus tard (les dates faites sont gardées).")
                comptes = [int(e["tags"]["total"]) for e in r.json()["elements"] if e["type"] == "count"]
                if len(comptes) != len(communes):
                    raise SystemExit(f"{mesure} {date} : {len(comptes)} comptes pour {len(communes)} communes")
                pd.DataFrame({"commune": communes["commune"], "mesure": mesure, "date": date,
                              "nombre": comptes}).to_csv(cache, index=False, encoding="utf-8", lineterminator="\n")
                time.sleep(5)
            tables.append(pd.read_csv(cache))
            print(f"{mesure} {date} : fait")
    df = pd.concat(tables, ignore_index=True).sort_values(["mesure", "commune", "date"])
    df.to_csv(OSM_HISTORIQUE_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes -> {OSM_HISTORIQUE_CSV}")


if __name__ == "__main__":
    main()
