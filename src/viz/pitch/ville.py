"""Modèle 3D de Fnideq pour le pitch : collecte et préparation des couches (plan M1).

Rassemble, sur Fnideq, Bab Sebta et Ceuta, tout ce dont Blender (src/viz/pitch/blender_ville.py)
et la page three.js (presentation/) ont besoin pour construire la ville :

- bâtiments : empreintes Overture Maps (fusion d'OpenStreetMap, Microsoft ML Buildings,
  Google Open Buildings et, à Ceuta, de l'IGN espagnol), via le client `overturemaps` ;
- hauteur : hauteur ou nombre d'étages Overture quand ils existent (3 m par étage), sinon la hauteur
  moyenne brute du bâti GHSL 2018 (JRC/GHSL/P2023A/GHS_BUILT_H/2018, maille de 100 m), au moins 3 m ;
- routes : segments Overture (`segment`, sous-type `road`) ;
- relief : Copernicus DEM GLO-30, version 2024 (COPERNICUS/DEM/GLO30_2024_1) ;
- frontière : la limite terrestre entre Ceuta et Fnideq, tirée des contours du dépôt ;
- lumière : chaque bâtiment de Fnideq reçoit l'identifiant du pixel VIIRS qui le contient
  (data/raw/viirs/viirs_pixels_traitees.csv, D21) et la radiance moyenne de ce pixel
  avant le choc (2018) et après (2025). Ceuta n'a pas de pixel : elle reste en bleu froid.

Toutes les coordonnées sortent en mètres, en UTM 30N (EPSG:32630), centrées sur ORIGINE.

Sorties (presentation/donnees/ville/) :
    batiments.json, routes.json, frontiere.json, relief.npy, relief.json, lumiere_pixels.json

Usage (depuis la racine du repo) :
    python -m src.viz.pitch.ville --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import subprocess
import sys
import urllib.request

import ee
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import unary_union

from src.config import DATA_PROCESSED, DATA_RAW, ROOT

SORTIE = ROOT / "presentation" / "donnees" / "ville"
CACHE = ROOT / "data" / "raw" / "pitch" / "_overture"
BBOX = (-5.40, 35.79, -5.27, 35.92)          # ouest, sud, est, nord : Fnideq, Bab Sebta, Ceuta
CRS = "EPSG:32630"
ORIGINE_LONLAT = (-5.345, 35.85)              # centre de Fnideq
METRES_PAR_ETAGE = 3.0
HAUTEUR_MIN = 3.0
PIXEL_DEG = 15 / 3600                         # grille VIIRS DNB mensuelle : 15 secondes d'arc
RESOLUTION_RELIEF = 20                        # m
RESOLUTION_SOL = 10                           # m
MESURE_SEULE = False                          # True : aucune valeur inventée (D59)
EMPRISES = {
    # maquette de jour (D58) : Fnideq, Bab Sebta, Ceuta
    "fnideq": ((-5.40, 35.79, -5.27, 35.92), "ville", "_overture"),
    # maquette de nuit « lumière et indicateurs » (D59) : préfecture de M'diq-Fnideq entière et Ceuta
    "prefecture": ((-5.47, 35.595, -5.26, 35.925), "prefecture", "_overture_prefecture"),
}


def configurer(nom: str) -> None:
    """Choisit l'emprise. « prefecture » active aussi la règle des données mesurées seules (D59)."""
    global BBOX, SORTIE, CACHE, MESURE_SEULE, RESOLUTION_SOL
    BBOX, dossier, cache = EMPRISES[nom]
    SORTIE = ROOT / "presentation" / "donnees" / dossier
    CACHE = ROOT / "data" / "raw" / "pitch" / cache
    MESURE_SEULE = nom == "prefecture"
    RESOLUTION_SOL = 15 if nom == "prefecture" else 10   # limite de taille des téléchargements Earth Engine


def overture(type_: str) -> gpd.GeoDataFrame:
    CACHE.mkdir(parents=True, exist_ok=True)
    chemin = CACHE / f"{type_}.parquet"
    if not chemin.exists():
        exe = os.path.join(os.path.dirname(sys.executable), "overturemaps")
        subprocess.run([exe, "download", "--bbox=" + ",".join(map(str, BBOX)), "-f", "geoparquet",
                        f"--type={type_}", "-o", str(chemin)], check=True)
    gdf = gpd.read_parquet(chemin)
    return gdf.set_crs(4326, allow_override=True)


def origine_utm() -> tuple[float, float]:
    p = gpd.GeoSeries([Point(*ORIGINE_LONLAT)], crs=4326).to_crs(CRS).iloc[0]
    return p.x, p.y


def ghsl_hauteurs(centres: gpd.GeoSeries, projet: str) -> np.ndarray:
    """Hauteur moyenne GHSL 2018 à l'emplacement de chaque bâtiment (m)."""
    ee.Initialize(project=projet)
    region = ee.Geometry.Rectangle(list(BBOX), proj="EPSG:4326", geodesic=False)
    img = ee.Image("JRC/GHSL/P2023A/GHS_BUILT_H/2018").select("built_height")
    url = img.getDownloadURL({"region": region, "scale": 100, "crs": "EPSG:4326", "format": "GEO_TIFF"})
    with urllib.request.urlopen(url, timeout=300) as r, rasterio.open(io.BytesIO(r.read())) as src:
        return np.array([v[0] for v in src.sample([(p.x, p.y) for p in centres])])


def relief(projet: str, x0: float, y0: float) -> None:
    ee.Initialize(project=projet)
    region = ee.Geometry.Rectangle(list(BBOX), proj="EPSG:4326", geodesic=False)
    dem = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(region).select("DEM").mosaic()
    url = dem.getDownloadURL({"region": region, "scale": RESOLUTION_RELIEF, "crs": CRS, "format": "GEO_TIFF"})
    with urllib.request.urlopen(url, timeout=600) as r, rasterio.open(io.BytesIO(r.read())) as src:
        z = src.read(1).astype("float32")
        t = src.transform
    z = np.where(np.isfinite(z), np.maximum(z, 0), 0).astype("float32")
    np.save(SORTIE / "relief.npy", z)
    meta = {"crs": CRS, "lignes": z.shape[0], "colonnes": z.shape[1], "pas_m": t.a,
            "x_min": t.c - x0, "y_max": t.f - y0, "z_max": float(z.max()),
            "source": "Copernicus DEM GLO-30 2024 (COPERNICUS/DEM/GLO30_2024_1) via Google Earth Engine"}
    (SORTIE / "relief.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"relief : {z.shape[1]} x {z.shape[0]} mailles de {t.a:.0f} m, altitude max {z.max():.0f} m")


def sol(projet: str, x0: float, y0: float) -> None:
    """Image Sentinel-2 en couleurs naturelles (10 m), en UTM, pour habiller le relief."""
    ee.Initialize(project=projet)
    region = ee.Geometry.Rectangle(list(BBOX), proj="EPSG:4326", geodesic=False)
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
          .filterDate("2025-05-01", "2025-10-01").filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 5)).median())
    rgb = s2.visualize(bands=["B4", "B3", "B2"], min=0, max=2600, gamma=1.25)
    url = rgb.getDownloadURL({"region": region, "scale": RESOLUTION_SOL, "crs": CRS, "format": "GEO_TIFF"})
    with urllib.request.urlopen(url, timeout=600) as r, rasterio.open(io.BytesIO(r.read())) as src:
        img = np.moveaxis(src.read([1, 2, 3]), 0, -1).astype("uint8")
        t = src.transform
    from PIL import Image
    Image.fromarray(img).save(SORTIE / "sol.png")
    meta = {"crs": CRS, "largeur": img.shape[1], "hauteur": img.shape[0], "pas_m": t.a,
            "x_min": t.c - x0, "y_max": t.f - y0,
            "source": "Copernicus Sentinel-2 L2A, médiane mai-sept. 2025, < 5 % de nuages, via Google Earth Engine"}
    (SORTIE / "sol.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"sol : image Sentinel-2 de {img.shape[1]} x {img.shape[0]} pixels de {t.a:.0f} m")


def lumiere_pixels() -> tuple[pd.DataFrame, dict]:
    """Radiance moyenne de chaque pixel de Fnideq en 2018 et en 2025 (nW/cm²/sr), et série mensuelle."""
    if MESURE_SEULE:   # tous les pixels éclairés de l'emprise (src.viz.pitch.lumiere_mesuree)
        p = pd.read_csv(DATA_RAW / "viirs" / "viirs_pixels_maquette.csv")
    else:
        p = pd.read_csv(DATA_RAW / "viirs" / "viirs_pixels_traitees.csv")
        p = p[p.commune == "Fnideq"].copy()
    p["avg_rad"] = p["avg_rad"].clip(lower=0)
    p["pixel"] = (p.lon.round(6).astype(str) + "," + p.lat.round(6).astype(str))
    p["annee"] = p.mois.str[:4]
    annuel = p.pivot_table(index=["pixel", "lon", "lat"], columns="annee", values="avg_rad").reset_index()
    annuel["id"] = np.arange(len(annuel))
    serie = p.pivot_table(index="mois", columns="pixel", values="avg_rad").sort_index()
    ids = dict(zip(annuel.pixel, annuel.id))
    mensuel = {"mois": list(serie.index),
               "pixels": {int(ids[c]): [round(float(v), 2) if pd.notna(v) else None for v in serie[c]] for c in serie.columns},
               "lonlat": {int(i): [float(a), float(b)] for i, a, b in zip(annuel.id, annuel.lon, annuel.lat)},
               "source": "NOAA VIIRS DNB mensuel VCMSLCFG, pixels éclairés (D2, D21)"}
    return annuel, mensuel




def ceuta_et_maroc():
    """Contours précis de Ceuta (ES-CE) et de la préfecture de M'diq-Fnideq, d'après Overture Maps."""
    d = overture("division_area")
    d["nom"] = d["names"].apply(lambda n: n["primary"] if n is not None else "")
    ceuta = d[(d.country == "ES") & (d.subtype == "region") & d.nom.str.contains("Ceuta")].geometry.union_all()
    prefecture = d[(d.country == "MA") & (d.subtype == "county") & d.nom.str.contains("Fnideq")].geometry.union_all()
    return ceuta, prefecture


def hauteurs(bati, centres, projet):
    """Hauteur de chaque bâtiment : OSM/Overture, sinon GHSL 2018 brut, au moins 3 m (D59)."""
    h_ghsl = ghsl_hauteurs(centres, projet)
    # D59 : OSM/Overture (hauteur, sinon étages), sinon la valeur GHSL brute de la maille ; rien d'autre
    h = np.where(bati["height"].notna(), bati["height"],
                 np.where(bati["num_floors"].notna(), bati["num_floors"].astype(float) * METRES_PAR_ETAGE, np.nan))
    origine = np.where(bati["height"].notna(), "osm_hauteur",
                       np.where(bati["num_floors"].notna(), "osm_etages", "ghsl_2018"))
    h = np.where(pd.isna(h), np.nan_to_num(h_ghsl, nan=0.0), h).astype(float)
    return np.maximum(h, HAUTEUR_MIN).round(1), origine


def reperes(ceuta, prefecture, bati, x0, y0):
    """Points et lignes de repère : postes frontière, clôtures, miradors, minarets et mosquées."""
    infra = overture("infrastructure")
    pres = infra[infra.intersects(ceuta.boundary.intersection(prefecture.buffer(0.0003)).buffer(0.004))]
    utm = lambda g: gpd.GeoSeries([g], crs=4326).to_crs(CRS).iloc[0]
    out = {"postes": [], "clotures": [], "miradors": [], "minarets": []}
    for _, r in pres.iterrows():
        g = utm(r.geometry)
        if r["class"] == "border_control":
            p = g.centroid
            out["postes"].append([round(p.x - x0, 1), round(p.y - y0, 1)])
        elif r["class"] in ("fence", "wall") and g.geom_type in ("LineString", "MultiLineString"):
            for l in (g.geoms if g.geom_type == "MultiLineString" else [g]):
                out["clotures"].append([[round(x - x0, 1), round(y - y0, 1)] for x, y in l.coords])
        elif r["class"] == "watchtower":
            c = g.centroid
            out["miradors"].append([round(c.x - x0, 1), round(c.y - y0, 1)])
    for _, r in infra[infra["class"] == "minaret"].iterrows():
        g = utm(r.geometry).centroid
        out["minarets"].append([round(g.x - x0, 1), round(g.y - y0, 1)])
    mosquees = bati[bati["class"] == "mosque"].to_crs(CRS)
    for g in mosquees.geometry:
        c = g.representative_point()
        if all(math.hypot(c.x - x0 - m[0], c.y - y0 - m[1]) > 40 for m in out["minarets"]):
            out["minarets"].append([round(c.x - x0, 1), round(c.y - y0, 1)])
    out["source"] = "Overture Maps infrastructure et bâtiments (OSM ODbL)"
    (SORTIE / "reperes.json").write_text(json.dumps(out), encoding="utf-8")
    print("repères :", {k: len(v) for k, v in out.items() if isinstance(v, list)})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    parser.add_argument("--seulement-sol", action="store_true", help="ne télécharge que l'image Sentinel-2")
    parser.add_argument("--emprise", choices=sorted(EMPRISES), default="fnideq",
                        help="fnideq : maquette de jour (D58) ; prefecture : maquette de nuit, données mesurées seules (D59)")
    args = parser.parse_args()
    configurer(args.emprise)
    if not args.project:
        parser.error("indique --project (Earth Engine)")
    SORTIE.mkdir(parents=True, exist_ok=True)
    x0, y0 = origine_utm()
    if args.seulement_sol:
        sol(args.project, x0, y0)
        return

    communes = gpd.read_file(DATA_PROCESSED / "communes.geojson").to_crs(4326)
    fnideq = communes[communes.commune == "Fnideq"].geometry.union_all()
    ceuta, prefecture = ceuta_et_maroc()

    # --- Bâtiments ---
    bati = overture("building")
    bati = bati[bati.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
    avant = len(bati)
    bati = bati[~bati.geometry.to_wkb().duplicated()].copy()
    print(f"bâtiments : {avant - len(bati)} doublons exacts retirés")
    centres = bati.geometry.representative_point()
    bati["zone"] = np.where(centres.within(ceuta), "Ceuta", np.where(centres.within(fnideq), "Fnideq", "Maroc"))
    if MESURE_SEULE:   # commune GADM du dépôt pour chaque bâtiment marocain
        j = gpd.sjoin(gpd.GeoDataFrame(geometry=centres, crs=4326), communes[["commune", "geometry"]],
                      predicate="within", how="left")
        j = j[~j.index.duplicated()]
        bati["zone"] = np.where(bati.zone == "Ceuta", "Ceuta", j["commune"].fillna("Maroc").values)
    bati["source"] = bati["sources"].apply(lambda s: s[0]["dataset"] if s is not None and len(s) else "")
    bati["hauteur"], bati["origine_hauteur"] = hauteurs(bati, centres, args.project)

    annuel, mensuel = lumiere_pixels()
    col_i = np.floor((centres.x - (annuel.lon.min() - PIXEL_DEG / 2)) / PIXEL_DEG)
    lig_i = np.floor((centres.y - (annuel.lat.min() - PIXEL_DEG / 2)) / PIXEL_DEG)
    annuel["ci"] = np.round((annuel.lon - annuel.lon.min()) / PIXEL_DEG).astype(int)
    annuel["li"] = np.round((annuel.lat - annuel.lat.min()) / PIXEL_DEG).astype(int)
    cle = dict(zip(zip(annuel.ci, annuel.li), annuel.id))
    bati["pixel"] = [cle.get((int(c), int(l)), -1) if (z == "Fnideq" or MESURE_SEULE) else -1
                     for c, l, z in zip(col_i, lig_i, bati.zone)]
    lum = annuel.set_index("id")
    bati["lum_2018"] = bati.pixel.map(lum["2018"]).fillna(0).round(2)
    bati["lum_2025"] = bati.pixel.map(lum["2025"]).fillna(0).round(2)
    bati["classe"] = bati["class"].fillna("")

    bati_utm = bati.to_crs(CRS)
    sortie = []
    for (_, b), geom in zip(bati.iterrows(), bati_utm.geometry):
        polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
        for poly in polys:
            anneau = [[round(x - x0, 1), round(y - y0, 1)] for x, y in poly.exterior.coords[:-1]]
            if len(anneau) >= 3:
                sortie.append({"z": b.zone, "h": float(b.hauteur), "p": int(b.pixel), "c": b.classe,
                               "o": b.origine_hauteur,
                               "l18": float(b.lum_2018), "l25": float(b.lum_2025), "a": anneau})
    (SORTIE / "batiments.json").write_text(json.dumps(
        {"crs": CRS, "origine_lonlat": ORIGINE_LONLAT, "batiments": sortie,
         "mesure_seule": MESURE_SEULE,
         "source": "Overture Maps (OSM ODbL, Microsoft ML Buildings, Google Open Buildings, IGN España) ; "
                   + "hauteurs : OSM, sinon GHSL 2018 brut, au moins 3 m (D59)"},
        separators=(",", ":")), encoding="utf-8")
    print(f"bâtiments : {len(sortie)}", bati.zone.value_counts().to_dict())
    print("  sources :", bati.source.value_counts().to_dict())
    print("  hauteurs :", bati.origine_hauteur.value_counts().to_dict(),
          f"médiane {bati.hauteur.median():.1f} m, max {bati.hauteur.max():.0f} m")
    print(f"  bâtiments de Fnideq reliés à un pixel VIIRS : {(bati.pixel >= 0).sum()} / {(bati.zone == 'Fnideq').sum()}")
    (SORTIE / "lumiere_pixels.json").write_text(json.dumps(mensuel, separators=(",", ":")), encoding="utf-8")

    # --- Routes ---
    seg = overture("segment")
    seg = seg[(seg["subtype"] == "road")].copy()
    seg = seg[seg.intersects(unary_union([prefecture, ceuta]).buffer(0.002))]
    seg_utm = seg.to_crs(CRS)
    routes = []
    for cl, geom in zip(seg["class"], seg_utm.geometry):
        lignes = list(geom.geoms) if isinstance(geom, MultiLineString) else [geom]
        for ligne in lignes:
            routes.append({"c": cl, "pts": [[round(x - x0, 1), round(y - y0, 1)] for x, y in ligne.coords]})
    (SORTIE / "routes.json").write_text(json.dumps({"routes": routes, "source": "Overture Maps transportation (OSM ODbL)"},
                                                   separators=(",", ":")), encoding="utf-8")
    print(f"routes : {len(routes)} segments", seg["class"].value_counts().head(6).to_dict())

    # --- Frontière terrestre Ceuta / préfecture de M'diq-Fnideq (Overture divisions) ---
    limite = ceuta.boundary.intersection(prefecture.buffer(0.0003))
    limite = gpd.GeoSeries([limite], crs=4326).to_crs(CRS).iloc[0]
    lignes = list(limite.geoms) if hasattr(limite, "geoms") else [limite]
    front = [[[round(x - x0, 1), round(y - y0, 1)] for x, y in l.coords] for l in lignes if isinstance(l, LineString)]
    (SORTIE / "frontiere.json").write_text(json.dumps(
        {"lignes": front, "source": "Overture Maps divisions : Ceuta (ES-CE) et préfecture de M'diq-Fnideq"}), encoding="utf-8")
    print(f"frontière : {len(front)} tronçons, {sum(LineString(l).length for l in front):.0f} m")

    reperes(ceuta, prefecture, bati, x0, y0)

    relief(args.project, x0, y0)
    sol(args.project, x0, y0)


if __name__ == "__main__":
    main()
