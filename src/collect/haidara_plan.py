"""Plan de la zone industrielle de Haidara pour la maquette 3D du pitch (D82) : ce qu'OpenStreetMap n'a pas, mesuré sur Sentinel-2.

OpenStreetMap (au 6 décembre 2026) a la gare routière, ses voies de service, la route du sud-est et la voie
latérale de l'autoroute, mais ni les trois grands bâtiments de la zone ni sa route de ceinture. On les mesure sur
Sentinel-2 (Copernicus, licence ouverte), sans recopier aucune image commerciale :

1. Image : médiane Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED) des images de juin 2025 à novembre 2026 à moins
   de 10 % de nuages ; bandes B2, B3, B4 et B8 à 10 m, lues sur leur grille native (UTM 30N, pixels calés sur les
   multiples de 10 m).
2. Toits : une toiture de tôle grise a un spectre plat ; le score -(B8 - B2) la sépare du béton, de l'enrobé, du
   sol nu et de la végétation, et il se mélange linéairement dans un pixel. Les taches du score suréchantillonné
   au-dessus de -750 (plus de 1 000 m², près de la zone, sans végétation : NDVI moyen < 0,10, ce qui écarte le
   gazon synthétique du stade) donnent un départ ; chaque toit est ensuite un rectangle
   orienté ajusté sous le pixel : moindres carrés entre le score observé et la part de chaque pixel de 10 m que
   couvre le rectangle (fond et contraste libres). Contrôle : la même méthode sur le terrain de football
   d'OpenStreetMap (way 1149227802), avec un score « gazon synthétique » -(B2 + B3 + B4).
3. Voies : plus court chemin sur une carte de coût « enrobé » au pas de 2 m (saturation et bleu de l'enrobé, peu
   de végétation ; toits interdits), entre des nœuds d'OpenStreetMap et un point de passage lu sur Sentinel-2
   (recalé sur le coût le plus bas à moins de 12 m), puis spline lissante (écart type de 2,5 m). Une chaussée ne
   mord pas sur un bâtiment : le plus court chemin serre l'intérieur des virages et le lissage coupe les angles,
   donc l'axe lissé est repoussé hors d'une bande de 7 m autour des toits (demi-chaussée et accotement).
4. Plateforme : surface fermée par la route de ceinture, la route du sud-est (OSM 184791662) et la voie latérale
   de l'autoroute (OSM 691845719), close au sud-ouest à 10 m du dernier bâtiment, élargie de 5 m pour comprendre
   les voies. Contour d'affichage pour la maquette : non validé, non utilisé dans les résultats (D13 et D50 restent).

Sortie : data/processed/haidara_plan.geojson (WGS84) : 3 bâtiments, 2 voies, 1 plateforme, avec leur précision.
Usage  : python -m src.collect.haidara_plan --project fnideq-datathon
"""
from __future__ import annotations

import argparse
import json
import math
import os
import urllib.parse
import urllib.request

import ee
import numpy as np
import shapely
from pyproj import Transformer
from scipy import ndimage
from scipy.interpolate import splev, splprep
from scipy.optimize import minimize
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString, MultiPoint, Point, Polygon, mapping, shape
from shapely.ops import nearest_points, polygonize, unary_union

from src.config import DATA_PROCESSED, ZONES_GEOJSON

SORTIE = DATA_PROCESSED / "haidara_plan.geojson"
CRS = "EPSG:32630"
DATES_S2, NUAGES_MAX = ("2025-06-01", "2026-12-01"), 10
DATE_OSM = "2026-12-06T00:00:00Z"                    # état d'OpenStreetMap utilisé, comme src/viz/pitch/zones_3d.py
SERVEURS_OVERPASS = ("https://overpass-api.de/api/interpreter", "https://z.overpass-api.de/api/interpreter")
ROUTE_SUD_EST, VOIE_AUTOROUTE, ROUTE_SUD_OUEST, TERRAIN = 184791662, 691845719, 1149227803, 1149227802
NOEUD_CARREFOUR, NOEUD_SUD_OUEST = 4620769910, 4620769821     # 184791662 x 691845719 ; bout de la ceinture sur 1149227803
# points lus sur Sentinel-2 (lon, lat) : bout est de la route nord (projeté sur la voie de l'autoroute), passage de la
# ceinture au nord-ouest, départ de la route diagonale (projeté sur la ceinture)
POINT_NORD_EST = (-5.367433, 35.822037)
POINT_NORD_OUEST = (-5.369869, 35.821169)
POINT_DIAGONALE = (-5.369222, 35.821740)
SEUIL_TOIT, AIRE_MIN, RAYON, NDVI_MAX = -750.0, 1000.0, 400.0, 0.10  # score, m², distance au centre de D13 (m), NDVI
PAS_S2, PAS_COUT, SOUS = 10.0, 2.0, 10                # pixel Sentinel-2, carte de coût, sous-échantillons par côté
RECUL = 7.0                                           # distance minimale de l'axe d'une voie à un toit (m)
NOMS = ("batiment_nord_est", "batiment_centre", "batiment_sud_ouest")


def overpass() -> dict[int, dict]:
    """Voies d'OpenStreetMap utilisées, à la date DATE_OSM, avec leurs nœuds."""
    ids = ",".join(str(i) for i in (ROUTE_SUD_EST, VOIE_AUTOROUTE, ROUTE_SUD_OUEST, TERRAIN))
    q = f'[out:json][timeout:60][date:"{DATE_OSM}"];way(id:{ids});out body geom;'
    for url in SERVEURS_OVERPASS:
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "zones3d-script/1.0"})
            d = json.loads(urllib.request.urlopen(req, timeout=120).read())
            return {e["id"]: e for e in d["elements"]}
        except Exception as e:                        # serveur saturé : on essaie le suivant
            print(f"Overpass {url} : {e}")
    raise SystemExit("Overpass indisponible")


def image_s2(cx: float, cy: float) -> tuple[np.ndarray, float, float, int]:
    """Médiane Sentinel-2 (B2, B3, B4, B8) sur la grille native de 10 m, autour de (cx, cy) en UTM 30N."""
    x0 = math.floor((cx - 460) / PAS_S2) * PAS_S2; x1 = math.floor((cx + 370) / PAS_S2) * PAS_S2 + PAS_S2
    y0 = math.floor((cy - 360) / PAS_S2) * PAS_S2; y1 = math.floor((cy + 310) / PAS_S2) * PAS_S2 + PAS_S2
    w, h = int(round((x1 - x0) / PAS_S2)), int(round((y1 - y0) / PAS_S2))
    reg = ee.Geometry.Rectangle([x0, y0, x1, y1], ee.Projection(CRS), False)
    col = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(reg).filterDate(*DATES_S2)
           .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", NUAGES_MAX)))
    n = col.size().getInfo()
    px = ee.data.computePixels({
        "expression": col.median().select(["B2", "B3", "B4", "B8"]).toFloat(), "fileFormat": "NUMPY_NDARRAY",
        "grid": {"dimensions": {"width": w, "height": h}, "crsCode": CRS,
                 "affineTransform": {"scaleX": PAS_S2, "shearX": 0, "translateX": x0,
                                     "shearY": 0, "scaleY": -PAS_S2, "translateY": y1}}})
    return np.stack([px[b] for b in ("B2", "B3", "B4", "B8")]).astype(float), x0, y1, n


def fraction(p, XX: np.ndarray, YY: np.ndarray) -> np.ndarray:
    """Part de chaque pixel de 10 m (centres XX, YY) couverte par le rectangle p = (cx, cy, longueur, largeur, angle)."""
    cx, cy, lg, la, th = p; c, s = math.cos(th), math.sin(th)
    o = (np.arange(SOUS) + 0.5) / SOUS * PAS_S2 - PAS_S2 / 2
    dx = XX[..., None, None] + o[None, None, :, None] - cx
    dy = YY[..., None, None] + o[None, None, None, :] - cy
    u, v = dx * c + dy * s, -dx * s + dy * c
    return ((np.abs(u) <= lg / 2) & (np.abs(v) <= la / 2)).mean(axis=(-1, -2))


def ajuster(score: np.ndarray, x0: float, y1: float, p0, marge: float = 30.0) -> tuple[np.ndarray, np.ndarray]:
    """Rectangle orienté ajusté sous le pixel (démélange linéaire : score = fond + contraste × part couverte)."""
    R = max(p0[2], p0[3]) / 2 + marge
    j0, j1 = max(int((p0[0] - R - x0) // PAS_S2), 0), min(int((p0[0] + R - x0) // PAS_S2) + 1, score.shape[1])
    i0, i1 = max(int((y1 - p0[1] - R) // PAS_S2), 0), min(int((y1 - p0[1] + R) // PAS_S2) + 1, score.shape[0])
    jj, ii = np.meshgrid(np.arange(j0, j1), np.arange(i0, i1))
    XX, YY = x0 + (jj + 0.5) * PAS_S2, y1 - (ii + 0.5) * PAS_S2
    S = score[i0:i1, j0:j1].ravel()

    def ecarts(p):
        f = fraction(p, XX, YY).ravel(); A = np.c_[np.ones_like(f), f]
        k = np.linalg.lstsq(A, S, rcond=None)[0]
        return S - A @ k, k

    meilleur = None
    for dth in (-0.06, 0.0, 0.06):                   # plusieurs départs : le coût est en marches d'escalier
        for dl in (-6.0, 0.0, 6.0):
            q = np.array(p0, float); q[2] += dl; q[3] += dl; q[4] += dth
            r = minimize(lambda p: float((ecarts(p)[0] ** 2).sum()), q, method="Nelder-Mead",
                         options={"xatol": 0.05, "fatol": 1.0, "maxiter": 4000})
            if meilleur is None or r.fun < meilleur.fun:
                meilleur = r
    p = meilleur.x.copy()
    if p[2] < p[3]:                                   # la longueur d'abord
        p = np.array([p[0], p[1], p[3], p[2], p[4] + math.pi / 2])
    p[4] %= math.pi
    return p, ecarts(p)[1]


def coins(p) -> Polygon:
    cx, cy, lg, la, th = p; c, s = math.cos(th), math.sin(th)
    return Polygon([(cx + a * c - b * s, cy + a * s + b * c)
                    for a, b in ((-lg / 2, -la / 2), (lg / 2, -la / 2), (lg / 2, la / 2), (-lg / 2, la / 2))])


def depart(P: np.ndarray) -> tuple:
    """Rectangle minimal d'un nuage de points : départ (cx, cy, côté 1, côté 2, angle du côté 1)."""
    r = MultiPoint(P).minimum_rotated_rectangle; q = np.array(r.exterior.coords)[:4]
    return (r.centroid.x, r.centroid.y, float(np.linalg.norm(q[1] - q[0])), float(np.linalg.norm(q[2] - q[1])),
            math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))


def toits(A: np.ndarray, x0: float, y1: float, centre: Point) -> list[tuple[np.ndarray, np.ndarray]]:
    """Les grands toits gris près de la zone : détection par seuil, puis ajustement sous le pixel."""
    B2, B3, B4, B8 = A; score = -(B8 - B2)
    k = int(PAS_S2)                                   # suréchantillonné à 1 m, pixels calés sur la grille native
    up = ndimage.zoom(score, k, order=3, grid_mode=True, mode="nearest")
    ndvi = ndimage.zoom((B8 - B4) / np.maximum(B8 + B4, 1.0), k, order=1, grid_mode=True, mode="nearest")
    lab, n = ndimage.label(up > SEUIL_TOIT)
    sortie = []
    for t in range(1, n + 1):
        ii, jj = np.nonzero(lab == t)
        X, Y = x0 + jj + 0.5, y1 - ii - 0.5
        if len(ii) < AIRE_MIN or centre.distance(Point(X.mean(), Y.mean())) > RAYON or ndvi[ii, jj].mean() > NDVI_MAX:
            continue
        sortie.append(ajuster(score, x0, y1, depart(np.c_[X, Y][::5])))
    return sortie


def carte_cout(A: np.ndarray, x0: float, y1: float, interdits: list[Polygon]) -> np.ndarray:
    """Coût de passage au pas de 2 m : bas sur l'enrobé (gris peu saturé, peu de végétation), interdit sur les toits
    et à moins de RECUL m d'eux."""
    k = int(PAS_S2 / PAS_COUT)
    B2, B3, B4, B8 = (ndimage.zoom(b, k, order=3, grid_mode=True, mode="nearest") for b in A)
    mx, mn = np.maximum.reduce([B2, B3, B4]), np.minimum.reduce([B2, B3, B4])
    sat = (mx - mn) / np.maximum(mx, 1.0); ndvi = (B8 - B4) / np.maximum(B8 + B4, 1.0)
    enrobe = (np.exp(-((sat - 0.29) / 0.06) ** 2) * np.exp(-((B2 - 1650.0) / 320.0) ** 2)
              / (1.0 + np.exp((ndvi - 0.12) / 0.02)))
    cout = 1.0 + 25.0 * (1.0 - enrobe)
    H, W = cout.shape; jj, ii = np.meshgrid(np.arange(W), np.arange(H))
    XX, YY = x0 + (jj + 0.5) * PAS_COUT, y1 - (ii + 0.5) * PAS_COUT
    for t in interdits:
        cout[shapely.contains_xy(t.buffer(RECUL), XX, YY)] = 500.0
    return cout


def chemin(cout: np.ndarray, x0: float, y1: float, points: list[tuple[float, float]]) -> np.ndarray:
    """Plus court chemin (8 voisins) passant par les points donnés, dans l'ordre."""
    H, W = cout.shape; idx = np.arange(H * W).reshape(H, W); R, C, P = [], [], []
    for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
        j0, j1 = max(0, -dj), W - max(0, dj)
        R.append(idx[0:H - di, j0:j1].ravel()); C.append(idx[di:H, j0 + dj:j1 + dj].ravel())
        P.append((0.5 * (cout[0:H - di, j0:j1] + cout[di:H, j0 + dj:j1 + dj]) * math.hypot(di, dj) * PAS_COUT).ravel())
    g = coo_matrix((np.concatenate(P), (np.concatenate(R), np.concatenate(C))), shape=(H * W, H * W)).tocsr()
    noeud = lambda x, y: int((y1 - y) // PAS_COUT) * W + int((x - x0) // PAS_COUT)
    tout: list[tuple[float, float]] = []
    for a, b in zip(points[:-1], points[1:]):
        s, t = noeud(*a), noeud(*b)
        pred = dijkstra(g, directed=False, indices=s, return_predecessors=True)[1]
        q, c = [], t
        while c != s:
            q.append(c); c = pred[c]
        q.append(s)
        xy = [(x0 + (m % W + 0.5) * PAS_COUT, y1 - (m // W + 0.5) * PAS_COUT) for m in q[::-1]]
        tout += xy if not tout else xy[1:]
    tout[0], tout[-1] = points[0], points[-1]
    return np.array(tout)


def caler(cout: np.ndarray, x0: float, y1: float, p: tuple[float, float], rayon: float = 12.0) -> tuple[float, float]:
    """Point de coût le plus bas (lissé) à moins de rayon m de p."""
    lisse = ndimage.gaussian_filter(cout, 1.0); H, W = cout.shape
    jj, ii = np.meshgrid(np.arange(W), np.arange(H))
    XX, YY = x0 + (jj + 0.5) * PAS_COUT, y1 - (ii + 0.5) * PAS_COUT
    m = np.argmin(np.where((XX - p[0]) ** 2 + (YY - p[1]) ** 2 <= rayon ** 2, lisse, np.inf))
    return float(XX.flat[m]), float(YY.flat[m])


def lisser(P: np.ndarray, ecart: float = 2.5, pas: float = 4.0) -> np.ndarray:
    """Spline lissante (écart type ~ecart m) rééchantillonnée tous les pas m ; extrémités fixes."""
    L = LineString(P); n = max(6, int(L.length / 2.0))
    Q = np.array([L.interpolate(d).coords[0] for d in np.linspace(0, L.length, n)])
    w = np.ones(n); w[0] = w[-1] = 100.0
    tck = splprep([Q[:, 0], Q[:, 1]], w=w, s=n * ecart ** 2)[0]
    Z = np.array(splev(np.linspace(0, 1, max(3, int(L.length / pas)) + 1), tck)).T
    Z[0], Z[-1] = Q[0], Q[-1]
    return Z


def ecarter(Z: np.ndarray, toits_: list[Polygon], recul: float = RECUL) -> tuple[np.ndarray, float]:
    """Repousse l'axe d'une voie hors de la bande de recul m autour des toits : les points qui y tombent vont sur
    son bord, puis l'axe est adouci autour d'eux (moyenne glissante sur 20 m), et on recommence ; le dernier tour ne
    fait que repousser. Extrémités fixes. Renvoie aussi le plus grand déplacement (m)."""
    bande = unary_union(toits_).buffer(recul + 0.5); bord = bande.boundary; Z0, Z = Z, Z.copy()   # 0,5 m : cordes entre points
    for tour in range(4):
        dedans = shapely.contains_xy(bande, Z[:, 0], Z[:, 1]); dedans[[0, -1]] = False
        if not dedans.any():
            break
        for k in np.nonzero(dedans)[0]:
            q = nearest_points(bord, Point(Z[k]))[0]; Z[k] = (q.x, q.y)
        if tour < 3:
            autour = ndimage.binary_dilation(dedans, iterations=6); autour[:2] = autour[-2:] = False
            M = Z.copy(); M[2:-2] = (Z[:-4] + Z[1:-3] + Z[2:-2] + Z[3:-1] + Z[4:]) / 5
            Z[autour] = M[autour]
    return Z, float(np.hypot(*(Z - Z0).T).max())


def projeter(g, f):
    """Géométrie shapely passée par une transformation pyproj (tableaux de coordonnées)."""
    return shapely.transform(g, lambda c: np.column_stack(f(c[:, 0], c[:, 1])))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    args = parser.parse_args()
    ee.Initialize(project=args.project)
    vers_utm = Transformer.from_crs(4326, CRS, always_xy=True).transform
    vers_lonlat = Transformer.from_crs(CRS, 4326, always_xy=True).transform

    zones = json.loads(ZONES_GEOJSON.read_text(encoding="utf-8"))["features"]
    d13 = projeter(shape(next(f for f in zones if f["properties"]["zone"] == "Haidara")["geometry"]), vers_utm)
    centre = d13.centroid
    W = overpass()
    ligne = lambda wid: LineString([vers_utm(p["lon"], p["lat"]) for p in W[wid]["geometry"]])
    def noeud(wid: int, nid: int) -> tuple[float, float]:
        p = W[wid]["geometry"][W[wid]["nodes"].index(nid)]
        return vers_utm(p["lon"], p["lat"])
    route_se, voie_auto = ligne(ROUTE_SUD_EST), ligne(VOIE_AUTOROUTE)

    A, x0, y1, n_images = image_s2(centre.x, centre.y)
    print(f"Sentinel-2 : médiane de {n_images} images ({DATES_S2[0]} au {DATES_S2[1]}), {A.shape[2]} × {A.shape[1]} pixels de 10 m")

    # 1. toits, du nord-est au sud-ouest, et contrôle sur le terrain de football d'OSM
    bats = sorted(toits(A, x0, y1, centre), key=lambda r: -(r[0][0] + r[0][1]))
    if len(bats) != 3:
        raise SystemExit(f"{len(bats)} toits détectés au lieu de 3")
    terrain = Polygon(ligne(TERRAIN).coords)
    pt, _ = ajuster(-(A[0] + A[1] + A[2]), x0, y1, depart(np.array(terrain.exterior.coords)[:-1]))
    po = depart(np.array(terrain.minimum_rotated_rectangle.exterior.coords)[:-1])
    lo, la = sorted(po[2:4], reverse=True)
    ang = lambda a, b: abs((math.degrees(a - b) + 90) % 180 - 90)
    th_osm = po[4] if po[2] >= po[3] else po[4] + math.pi / 2
    controle = {"terrain_osm": TERRAIN, "ecart_centre_m": round(float(math.dist(pt[:2], po[:2])), 1),
                "ecart_longueur_m": round(float(pt[2] - lo), 1), "ecart_largeur_m": round(float(pt[3] - la), 1),
                "ecart_angle_deg": round(float(ang(pt[4], th_osm)), 1)}
    print("contrôle (terrain d'OSM) :", controle)

    # 2. voies : ceinture (bout est de la route nord -> nord-ouest -> nœud sud-ouest), diagonale (ceinture -> carrefour)
    rect = [coins(p) for p, _ in bats]
    cout = carte_cout(A, x0, y1, rect)
    a = voie_auto.interpolate(voie_auto.project(Point(vers_utm(*POINT_NORD_EST))))
    ceinture, dc = ecarter(lisser(chemin(cout, x0, y1, [(a.x, a.y), caler(cout, x0, y1, vers_utm(*POINT_NORD_OUEST)),
                                                        noeud(ROUTE_SUD_OUEST, NOEUD_SUD_OUEST)])), rect)
    Lc = LineString(ceinture)
    b = Lc.interpolate(Lc.project(Point(vers_utm(*POINT_DIAGONALE))))
    diagonale, dd = ecarter(lisser(chemin(cout, x0, y1, [(b.x, b.y), noeud(ROUTE_SUD_EST, NOEUD_CARREFOUR)])), rect)
    recul = {"recul_toits_m": RECUL, "deplacement_max_ceinture_m": round(dc, 1), "deplacement_max_diagonale_m": round(dd, 1),
             "distance_min_ceinture_toits_m": round(float(min(Lc.distance(t) for t in rect)), 1)}
    print("voies écartées des toits :", recul)

    # 3. plateforme : fermée par les voies, close au sud-ouest à 10 m du dernier bâtiment, élargie de 5 m
    so = coins(bats[-1][0]); u = np.array(noeud(ROUTE_SUD_EST, NOEUD_CARREFOUR)) - np.array(so.centroid.coords[0])
    u /= np.linalg.norm(u)
    P = np.array(so.exterior.coords)[:4]
    k = int(np.argmin([((P[i] + P[(i + 1) % 4]) / 2 - P.mean(0)) @ u for i in range(4)]))
    d = (P[(k + 1) % 4] - P[k]) / np.linalg.norm(P[(k + 1) % 4] - P[k]); m = (P[k] + P[(k + 1) % 4]) / 2 - u * 10.0
    fermeture = LineString([m - d * 400, m + d * 400])
    e = ceinture[0] + (ceinture[0] - ceinture[1]) / np.linalg.norm(ceinture[0] - ceinture[1]) * 3.0
    bord = LineString(np.vstack([e, ceinture]))      # la ceinture dépasse de 3 m la voie de l'autoroute : les lignes se coupent
    faces = list(polygonize(unary_union([bord, route_se, voie_auto, fermeture])))
    ctr = MultiPoint([coins(p).centroid for p, _ in bats]).centroid
    plateforme = next(f for f in faces if f.contains(ctr)).buffer(5.0)
    print(f"plateforme : {plateforme.area / 1e4:.1f} ha")

    # 4. sortie en WGS84
    ll = lambda g: projeter(g, vers_lonlat)
    arr = lambda g: json.loads(json.dumps(mapping(ll(g))), parse_float=lambda s: round(float(s), 7))
    source_s2 = (f"Sentinel-2 L2A (Copernicus), médiane de {n_images} images du {DATES_S2[0]} au {DATES_S2[1]}, "
                 f"nuages < {NUAGES_MAX} %, bandes de 10 m")
    feats = []
    for nom, (p, kc) in zip(NOMS, bats):
        feats.append({"type": "Feature", "geometry": arr(coins(p)), "properties": {
            "element": "batiment", "nom": nom, "longueur_m": round(p[2], 1), "largeur_m": round(p[3], 1),
            "orientation_deg": round(math.degrees(p[4]), 1), "aire_m2": round(p[2] * p[3]),
            "contraste": round(float(kc[1])), "precision_m": 3, "source": source_s2 + " ; rectangle ajusté sous le pixel"}})
        print(f"{nom} : {p[2]:.1f} × {p[3]:.1f} m, {p[2] * p[3]:.0f} m², orientation {math.degrees(p[4]):.1f}°")
    for nom, Z in (("ceinture", ceinture), ("diagonale", diagonale)):
        feats.append({"type": "Feature", "geometry": arr(LineString(Z)), "properties": {
            "element": "voie", "nom": nom, "longueur_m": round(LineString(Z).length), "precision_m": 5,
            "source": source_s2 + " ; plus court chemin sur une carte de coût « enrobé », entre des nœuds d'OSM ; "
                      f"axe tenu à {RECUL:.0f} m au moins des toits"}})
    feats.append({"type": "Feature", "geometry": arr(plateforme), "properties": {
        "element": "plateforme", "nom": "plateforme", "aire_ha": round(plateforme.area / 1e4, 2), "validee": False,
        "source": f"surface fermée par la ceinture, la route du sud-est (OSM {ROUTE_SUD_EST}) et la voie latérale "
                  f"de l'autoroute (OSM {VOIE_AUTOROUTE}), au {DATE_OSM[:10]} ; affichage seulement"}})
    sortie = {"type": "FeatureCollection", "name": "haidara_plan",
              "controle": controle | {"methode": "même ajustement, score -(B2 + B3 + B4)"} | recul, "features": feats}
    SORTIE.write_text(json.dumps(sortie, ensure_ascii=False), encoding="utf-8")
    print(f"{SORTIE.relative_to(SORTIE.parents[2])} : {len(feats)} objets")


if __name__ == "__main__":
    main()
