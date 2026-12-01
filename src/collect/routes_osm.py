"""Routes principales de chaque commune (OpenStreetMap), pour compter les camions (D51 ; tâche 14).

Routes `motorway`, `trunk` et `primary` (comme Fisser et al. 2022), découpées dans le contour GADM
de chaque commune (Fnideq, M'diq, Martil et les 20 donneuses de D15), puis élargies de 20, 15 et
10 m dans une projection métrique (UTM de la commune). API Overpass, sans téléchargement de fichier.

Sortie : data/processed/routes_communes.geojson (un polygone par commune et par type de route,
avec la longueur en km). Données © contributeurs d'OpenStreetMap, licence ODbL.
Usage  : python -m src.collect.routes_osm
"""
from __future__ import annotations

import json
import time

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import LineString, shape

from src.config import COMMUNES_ELARGI_GEOJSON, COMMUNES_GEOJSON, ROUTES_GEOJSON

OVERPASS = ["https://overpass-api.de/api/interpreter"]  # le miroir kumi.systems dépassait le délai (30/11/2026)
TAMPONS = {"motorway": 20, "trunk": 15, "primary": 10}
TRAITEES = ["Fnideq", "M'diq", "Martil"]


def communes() -> gpd.GeoDataFrame:
    base = gpd.read_file(COMMUNES_GEOJSON)
    base = base[base["commune"].isin(TRAITEES)][["gid_4", "commune", "statut", "geometry"]]
    elargi = gpd.read_file(COMMUNES_ELARGI_GEOJSON)[["gid_4", "commune", "statut", "geometry"]]
    return pd.concat([base, elargi], ignore_index=True)


def routes(bbox: tuple[float, float, float, float], session: requests.Session) -> list[dict]:
    sud, ouest, nord, est = bbox[1], bbox[0], bbox[3], bbox[2]
    requete = (f'[out:json][timeout:120];way["highway"~"^(motorway|trunk|primary)$"]'
               f'({sud},{ouest},{nord},{est});out geom;')
    for essai in range(1, 9):
        serveur = OVERPASS[essai % len(OVERPASS)]
        try:
            r = session.post(serveur, data={"data": requete}, timeout=180)
        except requests.RequestException:
            time.sleep(15 * essai)
            continue
        if r.status_code in (429, 502, 503, 504):  # serveur surchargé : on attend et on change de serveur
            time.sleep(15 * essai)
            continue
        r.raise_for_status()
        return r.json()["elements"]
    raise RuntimeError("Overpass indisponible")


def main() -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche)"
    lignes = []
    for _, c in communes().iterrows():
        elements = routes(c.geometry.bounds, session)
        segments = [{"type": e["tags"]["highway"], "geometry": LineString([(p["lon"], p["lat"]) for p in e["geometry"]])}
                    for e in elements if len(e.get("geometry", [])) > 1]
        if not segments:
            print(f"{c.commune} : aucune route motorway, trunk ou primary")
            continue
        g = gpd.GeoDataFrame(segments, crs="EPSG:4326")
        utm = g.estimate_utm_crs()
        g = g.to_crs(utm)
        contour = gpd.GeoSeries([c.geometry], crs="EPSG:4326").to_crs(utm).iloc[0]
        g["geometry"] = g.intersection(contour)
        g = g[~g.is_empty]
        for type_route, sous in g.groupby("type"):
            longueur = sous.length.sum() / 1000
            if longueur < 0.1:
                continue
            tampon = sous.buffer(TAMPONS[type_route]).union_all().intersection(contour)
            lignes.append({"gid_4": c.gid_4, "commune": c.commune, "statut": c.statut, "type": type_route,
                           "longueur_km": round(longueur, 3),
                           "geometry": gpd.GeoSeries([tampon], crs=utm).to_crs("EPSG:4326").iloc[0]})
        print(f"{c.commune} : {', '.join(f'{t} {sous.length.sum() / 1000:.1f} km' for t, sous in g.groupby('type'))}")
        time.sleep(5)
    out = gpd.GeoDataFrame(lignes, crs="EPSG:4326")
    ROUTES_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    ROUTES_GEOJSON.write_text(out.to_json(drop_id=True), encoding="utf-8")
    print(f"{len(out)} polygones, {out['commune'].nunique()} communes -> {ROUTES_GEOJSON}")


if __name__ == "__main__":
    main()
