"""Historique d'OpenStreetMap par commune : bâtiments, commerces et services (D52 ; tâche 25, descriptif).

Règle : docs/DECISIONS.md, D52, avec son amendement du 30/11/2026 (avant tout calcul). L'API ohsome,
prévue d'abord, répondait « 503 » aux calculs les 29 et 30/11/2026 ; on passe par l'historique
d'Overpass (requêtes datées, « attic »), sans téléchargement de fichier.

- Dates : le 1er janvier de chaque année de 2014 à 2026, et le 1er juillet 2026.
- Unités : Fnideq, M'diq, Martil et les 20 donneuses de D15, dans leur contour GADM exact.
- Mesures : bâtiments (`building=*`, chemins et relations) ; commerces et services
  (`shop=*` ou `amenity=*`, points, chemins et relations).
- Une requête par commune, par date et par mesure, sur le rectangle de la commune (les filtres par
  polygone d'Overpass dépassaient son délai) ; Overpass renvoie l'identifiant et le centre de chaque
  objet, et le contour exact est appliqué ensuite en local, au centre de l'objet.

© contributeurs d'OpenStreetMap, ODbL.

Sortie : data/raw/osm/osm_historique_communes.csv (commune, mesure, date, nombre).
Usage  : python -m src.collect.osm_historique
"""
from __future__ import annotations

import time

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import Point

from src.config import COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, OSM_HISTORIQUE_CSV

# Serveurs Overpass avec historique (« attic »). overpass-api.de était saturé (502) le 01/12/2026 ;
# maps.mail.ru y redonne les mêmes comptes (Fnideq au 01/01/2019 : 435 bâtiments, 48 commerces et services).
SERVEURS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass-api.de/api/interpreter"]
TRAITEES = ["Fnideq", "M'diq", "Martil"]
DATES = [f"{a}-01-01" for a in range(2014, 2027)] + ["2026-07-01"]
MESURES = {"batiments": 'way["building"]{b};relation["building"]{b};',
           "commerces_services": 'nwr["shop"]{b};nwr["amenity"]{b};'}
CACHE = OSM_HISTORIQUE_CSV.parent / "_cache"


def compter(session: requests.Session, date: str, mesure: str, geom) -> int:
    o, s, e, n = geom.bounds
    b = f"({s:.5f},{o:.5f},{n:.5f},{e:.5f})"
    q = f'[out:json][timeout:600][date:"{date}T00:00:00Z"];(' + MESURES[mesure].format(b=b) + ");out ids center qt;"
    for essai in range(1, 11):
        try:
            r = session.post(SERVEURS[(essai - 1) % len(SERVEURS)], data={"data": q}, timeout=700)
            if r.status_code == 200:
                break
            print(f"  HTTP {r.status_code}, reprise {essai}")
        except requests.RequestException as erreur:
            print(f"  {erreur}, reprise {essai}")
        time.sleep(min(15 * essai, 300))
    else:
        raise SystemExit("Overpass indisponible : relancer plus tard (ce qui est fait est gardé).")
    pts = [Point(el["lon"], el["lat"]) if "lon" in el else Point(el["center"]["lon"], el["center"]["lat"])
           for el in r.json()["elements"] if "lon" in el or "center" in el]
    return int(sum(geom.contains(pt) for pt in pts))


def main() -> None:
    base = gpd.read_file(COMMUNES_GEOJSON)
    base = base[base["commune"].isin(TRAITEES)][["commune", "geometry"]]
    elargi = gpd.read_file(COMMUNES_ELARGI_GEOJSON)[["commune", "geometry"]]
    communes = pd.concat([base, elargi], ignore_index=True).to_crs("EPSG:4326")
    CACHE.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche)"
    lignes = []
    # Les deux dates de la présentation (janvier 2019, juillet 2026) d'abord, puis les autres années.
    ordre = ["2019-01-01", "2026-07-01"] + [d for d in DATES if d not in ("2019-01-01", "2026-07-01")]
    for date in ordre:
        for mesure in MESURES:
            for commune, geom in zip(communes["commune"], communes.geometry):
                cache = CACHE / f"{mesure}_{date}_{commune.replace(chr(39), '')}.txt"
                if not cache.exists():
                    cache.write_text(str(compter(session, date, mesure, geom)), encoding="utf-8")
                    time.sleep(2)
                lignes.append({"commune": commune, "mesure": mesure, "date": date,
                               "nombre": int(cache.read_text(encoding="utf-8"))})
            print(f"{mesure} {date} : fait", flush=True)
    df = pd.DataFrame(lignes).sort_values(["mesure", "commune", "date"])
    df.to_csv(OSM_HISTORIQUE_CSV, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(df)} lignes -> {OSM_HISTORIQUE_CSV}")


if __name__ == "__main__":
    main()
