"""Maquettes détaillées des deux zones d'activités (ZAEF et Haidara) : préparation des couches pour Blender (D80, D81).

Pour chaque zone, un carré de 1 600 m centré sur la zone, en mètres UTM 30N centrés sur ORIGINE,
comme le récit 3D (presentation/donnees/recit/). Rien n'est inventé ; chaque couche dit d'où elle vient :

- relief : Copernicus DEM GLO-30 2024 à 20 m (presentation/donnees/prefecture/relief.npy), affiné à 8 m
  par une spline cubique puis lissé (gaussienne de 16 m). L'affinage n'ajoute aucun détail mesuré ;
- mer : la règle de D76 (maille basse au DEM, eau sur Sentinel-2, reliée à la pleine mer), recalculée
  sur la grille de 40 m du récit, à l'identique de presentation/index.html ;
- bâtiments : empreintes Overture et hauteurs du récit (OSM, sinon GHSL 2018 brut, au moins 3 m : D59),
  lues dans presentation/donnees/recit/batiments.json. Un bâtiment est « de la zone » si son centre
  est dans le contour de la zone (D13) ;
- routes : segments Overture (presentation/donnees/prefecture/routes.json), largeur selon la classe ;
- courbes de niveau : tous les 10 m, tirées du relief affiné ;
- contour de la zone : recit.json (ZAEF : OpenStreetMap ; Haidara : détecté, non validé, D13, D50).

La ZAEF est en plus détaillée (D81) :
- plan : OpenStreetMap figé au 6 décembre 2026 (requête Overpass datée, mise en cache) : les 7 blocs
  d'entrepôts, les voies de service et le parking ;
- bâtiments : chaque bloc est coupé le long de son axe aux redents de son empreinte (têtes de bloc), puis en
  travées égales : 6, 6, 5, 6, 6, 2 et 2 bâtiments, comptés sur la photo aérienne de la brochure Tanger Med
  (2024). Cela fait 33, comme les « 33 entrepôts de 365 à 1 000 m² » annoncés en 2021 (Bladi.net) ;
- plateforme : le site a été terrassé après le DEM (relevé de 2011-2015). Son niveau suit le profil du DEM
  le long de l'axe de la zone (médiane par tranche de 10 m, lissée sur 30 m) ; chaque bâtiment est posé
  au niveau de son centre, d'où les gradins entre bâtiments voisins ;
- portes et entrées : 76 entrepôts (brochure), chacun avec une porte de quai côté voie centrale (flux
  logistiques) et une entrée vitrée côté voie extérieure (flux visiteurs). Le plan des lots n'est pas publié :
  2 par travée courante, 3 par tête de bloc, 2 par bâtiment des petits blocs (19 × 2 + 10 × 3 + 4 × 2 = 76) ;
- hauteurs : façade de 8,4 m et acrotère de 0,6 m, soit 9 m hors tout, pour la hauteur libre de 6 m de la
  brochure (quai, charpente et acrotère en plus). Les entrepôts gardent leurs proportions réelles ;
- petits bâtiments (administration, loges) : empreintes Overture ; deux niveaux pour l'administration,
  un pour les loges, d'après les photos ;
- décor d'après les photos : bardage bleu et blanc, lanterneaux (« Skydome » de la brochure), lampadaires,
  palmiers, clôture, auvent bleu du portail (position relevée sur l'image satellite, approximative).

Haidara est détaillée à son tour (D82), à partir de sources ouvertes seulement :
- plan : les trois grands bâtiments, la route de ceinture, la route diagonale et la plateforme mesurés sur
  Sentinel-2 (data/processed/haidara_plan.geojson, src/collect/haidara_plan.py) ; la gare routière, ses voies,
  la route du sud-est, la voie latérale de l'autoroute et le pont d'OpenStreetMap au 6 décembre 2026 ; les
  petits bâtiments d'Overture ;
- plateforme terrassée (profil du DEM le long de son grand axe, comme la ZAEF), raccordée au relief sur 60 m ;
- terrasses (conventions : le DEM date d'avant le terrassement) : les deux bâtiments voisins, dont la cour touche
  une voie, partagent un palier plat, voies comprises, à mi-hauteur du profil ; le bâtiment isolé du nord-est a
  une terrasse locale, bordée d'un talus qui s'arrête avant les voies ; la gare suit son parvis, sur un socle ;
- autres conventions, faute de source : 9 m hors tout pour les grands bâtiments (comme la ZAEF), 8 m pour la gare,
  3,5 m pour les petits ; façades gris clair ; lanterneaux en rangées (aspect des toits sur Sentinel-2 : gris
  uniforme, rien de plus) ; portes de quai, une tous les 12 m, sur la façade la plus proche d'une voie parmi
  celles qui gardent 8 m de cour ; cours bétonnées de 10 m autour des bâtiments, clôturées ; places de car le
  long des voies de la gare ; largeur et marquage des voies, lampadaires tous les 36 m (éclairage public annoncé
  avec la viabilisation, MAP 2021).

Sortie (non versionnée, entrée de Blender) : data/raw/pitch/_zones3d/<zone>.json et <zone>_relief.npy ;
pour la ZAEF aussi zaef_facade.png, zaef_fenetres.png et le cache osm_zaef.json ; pour Haidara,
haidara_facade.png, haidara_fenetres.png et osm_haidara.json.
Usage : python3 -m src.viz.pitch.zones_3d
Puis : /Applications/Blender.app/Contents/MacOS/Blender -b -P src/viz/pitch/blender_zones.py
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import shapely.affinity
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy import ndimage
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[3]
RECIT = ROOT / "presentation" / "donnees" / "recit"
PREF = ROOT / "presentation" / "donnees" / "prefecture"
SORTIE = ROOT / "data" / "raw" / "pitch" / "_zones3d"
COTE = 1600.0                 # côté du carré de chaque maquette (m)
PAS = 8.0                     # pas du relief affiné (m)
EQUIDISTANCE = 10.0           # courbes de niveau (m) ; une maîtresse tous les 50 m
LARGEUR_ROUTE = {"motorway": 16, "trunk": 14, "primary": 11, "secondary": 9, "tertiary": 8,
                 "residential": 6, "living_street": 5, "unclassified": 5, "service": 4,
                 "track": 3, "path": 1.5, "footway": 1.5, "steps": 1.5, "cycleway": 2}

# --- ZAEF détaillée (D81) ---------------------------------------------------------------------------------
CRS, ORIGINE_LONLAT = "EPSG:32630", (-5.345, 35.85)          # comme src/viz/pitch/ville.py
SERVEURS_OVERPASS = ("https://overpass-api.de/api/interpreter", "https://z.overpass-api.de/api/interpreter")
DATE_OSM = "2026-12-06T00:00:00Z"                             # état d'OpenStreetMap utilisé (reproductible)
BBOX_ZAEF = (35.8600, -5.3600, 35.8710, -5.3480)              # sud, ouest, nord, est
BLOCS_ZAEF = {1136596378: ("A", 6), 1136596377: ("B", 6), 1136596379: ("C", 5),    # way OSM : (bloc, bâtiments)
              1136596383: ("D", 6), 1136596380: ("E", 6), 1136596381: ("F", 2), 1136596382: ("G", 2)}
PARKING_ZAEF = 1136596376
UNITES = {"tete": 3, "travee": 2, "petit": 2}                 # entrepôts par bâtiment : 76 en tout
H_MUR, H_ACROTERE = 8.4, 0.6                                   # façade et acrotère (m) : 9 m hors tout
MOTIF = 24.0                                                   # longueur du motif de bardage (m)
MOTIF_FEN = 13.0                                               # longueur du motif des fenêtres (m)
H_ADMIN, H_LOGE = 7.5, 3.5                                     # deux niveaux, un niveau (photos)
LARGEUR_VOIE = {"principale": 9.0, "secondaire": 8.0, "allee": 6.5, "giratoire": 7.0}
AUVENT_BLEU = (190.0, 0.0, 40.0, 6.0)                          # (s, t) du centre, longueur, profondeur (m)

# --- Haidara détaillée (D82) ------------------------------------------------------------------------------
HAIDARA_PLAN = ROOT / "data" / "processed" / "haidara_plan.geojson"   # src/collect/haidara_plan.py (Sentinel-2)
BBOX_HAIDARA = (35.8150, -5.3770, 35.8260, -5.3630)            # sud, ouest, nord, est
GARE_HAIDARA = 1223330255                                       # gare routière (bâtiment OSM)
SERVICE_HAIDARA = (1149227805, 1149227806, 1149227807)          # voies de la gare (OSM)
ROUTES_HAIDARA = (184791662, 691845719, 93494811)               # route du sud-est, voie de l'autoroute, pont (OSM)
CLASSE_HAIDARA = {"ceinture": "principale", "diagonale": "secondaire"}   # les routes OSM sont « secondaires »
H_GARE, H_PETIT = 8.0, 3.5                                       # hauteurs conventionnelles (m)
COUR, PAS_PORTE, QUAI_BUS = 10.0, 12.0, (4.0, 12.0)             # cours (m), une porte tous les 12 m, place de car (m)
TALUS, RACCORD, AIRE_QUAI = 16.0, 30.0, 8.0                     # talus d'une terrasse, raccord d'un palier, cour devant les portes (m)
RACCORD_SITE = 60.0                                             # Haidara : raccord de la plateforme au relief (32 m pour la ZAEF)
SOCLE_GARE = 2.5                                                # socle de béton sous la gare, posée sur un parvis en pente (m)


def mer_d76(R: dict) -> tuple[np.ndarray, dict]:
    """Masque de la mer de D76 sur la grille de 40 m du récit (même règle que presentation/index.html)."""
    RL, S = R["relief"], R["sol"]
    nc, nl = RL["colonnes"], RL["lignes"]
    Z = np.fromfile(RECIT / "relief.bin", dtype="<i2").reshape(nl, nc)
    im = np.asarray(Image.open(PREF / "sol.png").convert("RGB")).astype(int)
    jj, ii = np.meshgrid(np.arange(nc), np.arange(nl))
    x = RL["x_min"] + (jj + 0.5) * RL["pas_m"]; y = RL["y_max"] - (ii + 0.5) * RL["pas_m"]
    sj = np.clip(np.floor((x - S["x_min"]) / S["pas_m"]).astype(int), 0, im.shape[1] - 1)
    si = np.clip(np.floor((S["y_max"] - y) / S["pas_m"]).astype(int), 0, im.shape[0] - 1)
    r, g, b = im[si, sj, 0], im[si, sj, 1], im[si, sj, 2]
    bas = Z <= 6
    eau = (b > r + 8) & ((r + g + b) / 3 < 110)
    taches, n = ndimage.label(bas & ~eau, structure=np.ones((3, 3)))
    tailles = ndimage.sum(np.ones_like(taches), taches, index=np.arange(n + 1))
    passe = bas & ~((taches > 0) & (tailles[taches] >= 8))
    zones, _ = ndimage.label(passe, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    bord = np.zeros_like(passe); bord[0, :] = bord[-1, :] = bord[:, 0] = bord[:, -1] = True
    graines = np.unique(zones[bord & eau & passe]); graines = graines[graines > 0]
    mer = np.isin(zones, graines)
    return mer, RL


# --- ZAEF détaillée (D81) ---------------------------------------------------------------------------------

def osm_zone(nom: str, bbox: tuple) -> dict:
    """Voies, bâtiments et surfaces OpenStreetMap autour d'une zone, à la date DATE_OSM (cache local)."""
    cache = SORTIE / f"osm_{nom}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    s, w, n, e = bbox
    q = f'[out:json][timeout:90][date:"{DATE_OSM}"];way({s},{w},{n},{e});out tags geom;'
    for url in SERVEURS_OVERPASS:                     # le serveur principal est parfois saturé
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "zones3d-script/1.0"})
            d = json.loads(urllib.request.urlopen(req, timeout=180).read())
            break
        except Exception as err:
            print(f"Overpass {url} : {err}")
    else:
        raise SystemExit("Overpass indisponible")
    cache.write_text(json.dumps(d), encoding="utf-8")
    return d


def axe(P: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Axe long d'une empreinte (orienté vers le nord) et son normal vers l'est."""
    rr = np.array(Polygon(P).minimum_rotated_rectangle.exterior.coords)[:4]
    lg = [np.linalg.norm(rr[(i + 1) % 4] - rr[i]) for i in range(4)]
    i = int(np.argmax(lg)); u = (rr[(i + 1) % 4] - rr[i]) / lg[i]
    if u[1] < 0:
        u = -u
    return u, np.array([u[1], -u[0]])


def profil_plateforme(zone: Polygon, c, u, v, dem, meta):
    """Niveau du terrain terrassé le long de l'axe de la zone : médiane du DEM par tranche de 10 m, lissée (30 m)."""
    S, T = np.meshgrid(np.arange(-450, 450, 5.0), np.arange(-250, 250, 5.0))
    X = c[0] + S * u[0] + T * v[0]; Y = c[1] + S * u[1] + T * v[1]
    dedans = shapely.contains_xy(zone, X, Y)
    fj = (X - meta["x_min"]) / meta["pas_m"] - 0.5; fi = (meta["y_max"] - Y) / meta["pas_m"] - 0.5
    Z = ndimage.map_coordinates(dem, [fi, fj], order=1, mode="nearest")
    bornes = np.arange(-450, 451, 10.0); centres = (bornes[:-1] + bornes[1:]) / 2
    med = np.full(len(centres), np.nan)
    for k, (a, b) in enumerate(zip(bornes[:-1], bornes[1:])):
        m = dedans & (S >= a) & (S < b)
        if m.sum() >= 10:
            med[k] = np.median(Z[m])
    ok = ~np.isnan(med)
    med = ndimage.gaussian_filter1d(np.interp(centres, centres[ok], med[ok]), sigma=3.0, mode="nearest")
    return lambda s: np.interp(s, centres, med)


def decouper(P: np.ndarray, n: int) -> list[tuple[Polygon, str]]:
    """Coupe un bloc en n bâtiments : têtes aux redents de l'empreinte, travées égales entre elles."""
    poly = orient(Polygon(P), 1.0); ub, vb = axe(P); c = np.array(poly.centroid.coords[0])
    S = np.sort((np.array(poly.exterior.coords)[:-1] - c) @ ub)
    grappes: list[list[float]] = []
    for s in S:
        if grappes and s - grappes[-1][-1] < 1.5:
            grappes[-1].append(s)
        else:
            grappes.append([s])
    smin, smax = S[0], S[-1]
    coupes = [float(np.mean(g)) for g in grappes if np.mean(g) - smin > 10 and smax - np.mean(g) > 10]
    if len(coupes) == 2:
        lo, hi = coupes
        bornes = [smin - 1, lo] + [lo + (hi - lo) * k / (n - 2) for k in range(1, n - 2)] + [hi, smax + 1]
        types = ["tete"] + ["travee"] * (n - 2) + ["tete"]
    else:
        bornes = list(np.linspace(smin, smax, n + 1)); bornes[0] -= 1; bornes[-1] += 1
        types = ["petit"] * n
    secs = []
    for k in range(n):
        a, b = bornes[k], bornes[k + 1]
        bande = Polygon([c + a * ub - 300 * vb, c + b * ub - 300 * vb, c + b * ub + 300 * vb, c + a * ub + 300 * vb])
        g = poly.intersection(bande)
        if g.geom_type != "Polygon":
            g = max(g.geoms, key=lambda q: q.area)
        secs.append((orient(g.simplify(0.05), 1.0), types[k]))
    return secs


def murs_section(sec: Polygon, voisins: list[Polygon], ouest: bool, uz) -> list[dict]:
    """Côtés d'un bâtiment, en tronçons classés : interne (mur coupe-feu partagé), pignon, logistique, visiteurs."""
    P = np.array(sec.exterior.coords); sortie, perim = [], 0.0
    for k in range(len(P) - 1):
        a, b = P[k], P[k + 1]; L = float(np.linalg.norm(b - a))
        if L < 0.2:
            continue
        d = (b - a) / L; no = np.array([d[1], -d[0]])                 # normale extérieure (polygone direct)
        m = max(1, math.ceil(L)); classes = []
        for j in range(m):
            q = a + d * (j + 0.5) * L / m + no * 0.4
            if any(v.contains(Point(*q)) for v in voisins):
                classes.append("interne")
            elif abs(no @ uz) > 0.8:
                classes.append("pignon")
            else:
                vers_centre = (no @ np.array([uz[1], -uz[0]]) > 0) == ouest   # vers la voie centrale ?
                classes.append("logistique" if vers_centre else "visiteurs")
        j0 = 0
        for j in range(1, m + 1):
            if j == m or classes[j] != classes[j0]:
                p0, p1 = a + d * j0 * L / m, a + d * j * L / m
                sortie.append({"a": p0.round(3).tolist(), "b": p1.round(3).tolist(), "c": classes[j0],
                               "u": round(perim + j0 * L / m, 3)})
                j0 = j
        perim += L
    return sortie


def repartir(murs: list[dict], classe: str, k: int) -> list[dict]:
    """k ouvertures réparties sur le plus long tronçon d'une classe : centre, direction du mur, normale extérieure."""
    tr = [m for m in murs if m["c"] == classe]
    if not tr:
        return []
    m = max(tr, key=lambda m: math.dist(m["a"], m["b"])); a, b = np.array(m["a"]), np.array(m["b"])
    L = float(np.linalg.norm(b - a)); d = (b - a) / L
    if L < 4.5:
        return []
    k = min(k, max(1, int(L // 4.5)))
    return [{"p": (a + d * L * (j + 0.5) / k).round(3).tolist(), "d": d.round(4).tolist(),
             "n": [round(d[1], 4), round(-d[0], 4)]} for j in range(k)]


def grille(geom, pas: float = 10.0) -> list[list[list[float]]]:
    """Découpe une surface en morceaux d'au plus pas × pas m (pour la draper sur le relief dans Blender)."""
    sortie = []
    if geom.is_empty:
        return sortie
    x0, y0, x1, y1 = geom.bounds
    for x in np.arange(math.floor(x0 / pas) * pas, x1, pas):
        for y in np.arange(math.floor(y0 / pas) * pas, y1, pas):
            g = geom.intersection(box(x, y, x + pas, y + pas))
            for p in getattr(g, "geoms", [g]):
                if p.geom_type == "Polygon" and p.area > 0.05:
                    p = orient(p, 1.0)
                    sortie.append(np.round(np.array(p.exterior.coords)[:-1], 2).tolist())
    return sortie


def lignes(g) -> list[list[list[float]]]:
    """Coordonnées des lignes d'une géométrie (LineString ou MultiLineString)."""
    return [np.round(np.array(q.coords), 2).tolist() for q in getattr(g, "geoms", [g])
            if q.geom_type == "LineString" and q.length > 1]


def passages_pietons(roulantes: list, loc) -> list[dict]:
    """Passages piétons de part et d'autre de chaque carrefour entre voies roulantes (convention de D81)."""
    zebras = []
    for i, (cl1, L1) in enumerate(roulantes):
        for cl2, L2 in roulantes[i + 1:]:
            x = L1.intersection(L2)
            for q in getattr(x, "geoms", [x]):
                if q.geom_type != "Point":
                    continue
                for (cla, La), (clb, _) in (((cl1, L1), (cl2, L2)), ((cl2, L2), (cl1, L1))):
                    p0 = La.project(q)
                    for sgn in (1, -1):
                        dd = p0 + sgn * (LARGEUR_VOIE[clb] / 2 + 3.5)
                        if 2 < dd < La.length - 2:
                            a_, b_ = La.interpolate(dd - 0.5), La.interpolate(dd + 0.5)
                            dv = np.array([b_.x - a_.x, b_.y - a_.y]); dv /= np.linalg.norm(dv)
                            zebras.append({"p": loc([La.interpolate(dd).x, La.interpolate(dd).y]).round(2).tolist(),
                                           "d": dv.round(4).tolist(), "w": LARGEUR_VOIE[cla]})
    return zebras


def lampadaires(roulantes: list, obstacle, zone: Polygon, niveau, loc, pas_l: float = 36.0) -> list[dict]:
    """Lampadaires le long des voies roulantes, tous les pas_l m (des deux côtés des voies principales), hors des
    bâtiments (obstacle), dans la zone, et pas sur une autre voie (convention de D81)."""
    lampes = []
    for cl, L in roulantes:
        w = LARGEUR_VOIE[cl]
        for s in ((1, -1) if cl == "principale" else (1,)):
            for dd in np.arange(10.0 + (pas_l / 2 if s < 0 else 0), L.length - 8, pas_l):
                a_, b_ = L.interpolate(max(dd - 0.5, 0)), L.interpolate(min(dd + 0.5, L.length))
                dv = np.array([b_.x - a_.x, b_.y - a_.y]); dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
                p = np.array([L.interpolate(dd).x, L.interpolate(dd).y]) + s * nv * (w / 2 + 1.2)
                if obstacle.contains(Point(*p)) or not zone.buffer(2).contains(Point(*p)):
                    continue
                if any(Lx.distance(Point(*p)) < LARGEUR_VOIE[clx] / 2 + 0.5 for clx, Lx in roulantes):
                    continue
                lampes.append({"p": loc(p).round(2).tolist(), "vers": (-s * nv).round(4).tolist(), "g": round(niveau(p), 3)})
    return lampes


def textures_zaef() -> None:
    """Bardage bleu et blanc (photos, brochure) et façade à fenêtres de l'administration, en PNG répétables."""
    # bardage : 24 m × 9,4 m (de 1 m sous le sol au haut de la façade) ; socle béton jusqu'à 3,2 m au-dessus du sol
    W, H = 2048, 512; px = W / MOTIF; py = H / (H_MUR + 1.0)
    im = Image.new("RGB", (W, H)); dr = ImageDraw.Draw(im)
    rng = np.random.default_rng(80)
    bleu, blanc = (36, 69, 181), (238, 238, 233)
    x, bleu_tour, bandes = 0.0, True, []
    while x < MOTIF:
        w = float(rng.choice([0.35, 0.6, 0.9, 1.3] if bleu_tour else [0.3, 0.45, 0.7, 1.0]))
        bandes.append((x, min(x + w, MOTIF), bleu_tour)); x += w; bleu_tour = not bleu_tour
    z_px = lambda z: H - (z + 1.0) * py                          # z : hauteur au-dessus du sol (m)
    for a, b, est_bleu in bandes:
        dr.rectangle((a * px, z_px(H_MUR - 0.3), b * px, z_px(3.2)), fill=bleu if est_bleu else blanc)
    dr.rectangle((0, z_px(H_MUR), W, z_px(H_MUR - 0.3)), fill=(245, 245, 241))          # bandeau haut
    dr.rectangle((0, z_px(3.2), W, H), fill=(141, 146, 150))                            # socle béton
    for zj in (0.8, 2.0):                                                               # joints des panneaux
        dr.line((0, z_px(zj), W, z_px(zj)), fill=(125, 130, 134), width=2)
    for xj in np.arange(0, MOTIF, 6.0):
        dr.line((xj * px, z_px(3.2), xj * px, H), fill=(125, 130, 134), width=2)
    dr.line((0, z_px(3.2), W, z_px(3.2)), fill=(92, 96, 100), width=3)                  # ombre sous le bardage
    im.save(SORTIE / "zaef_facade.png")
    # administration : 13 m × 8,5 m, deux rangées de fenêtres
    W, H = 1024, 640; px = W / MOTIF_FEN; py = H / (H_ADMIN + 1.0)
    im = Image.new("RGB", (W, H), (242, 241, 236)); dr = ImageDraw.Draw(im)
    z_px = lambda z: H - (z + 1.0) * py
    for z0 in (1.0, 4.4):
        for x0 in np.arange(0.6, MOTIF_FEN, 2.6):
            dr.rectangle((x0 * px, z_px(z0 + 1.45), (x0 + 1.3) * px, z_px(z0)), fill=(61, 77, 90))
    dr.rectangle((0, z_px(0.3), W, H), fill=(170, 172, 170))
    im.save(SORTIE / "zaef_fenetres.png")


def detail_zaef(zone: Polygon, cx: float, cy: float, dem, meta, B: list) -> dict:
    """Plan détaillé de la ZAEF (D81), en mètres centrés sur (cx, cy). Renvoie aussi le profil de la plateforme."""
    d = osm_zone("zaef", BBOX_ZAEF)
    tr = Transformer.from_crs(4326, CRS, always_xy=True); ox, oy = tr.transform(*ORIGINE_LONLAT)
    ways = {}
    for e in d["elements"]:
        if e["type"] == "way" and "geometry" in e:
            xy = np.array([tr.transform(p["lon"], p["lat"]) for p in e["geometry"]]) - (ox, oy)
            ways[e["id"]] = (e.get("tags", {}), xy)
    manque = [k for k in [*BLOCS_ZAEF, PARKING_ZAEF] if k not in ways]
    if manque:
        raise SystemExit(f"ways OpenStreetMap introuvables à la date {DATE_OSM} : {manque}")
    c = np.array([cx, cy])
    axes = [axe(ways[k][1][:-1])[0] for k in BLOCS_ZAEF]
    u = np.mean(axes, axis=0); u /= np.linalg.norm(u); v = np.array([u[1], -u[0]])
    prof = profil_plateforme(zone, c, u, v, dem, meta)
    loc = lambda P: np.asarray(P) - c                            # repère de la maquette
    st = lambda P: np.c_[(np.asarray(P) - c) @ u, (np.asarray(P) - c) @ v]
    niveau = lambda P: float(prof(st(np.atleast_2d(P))[:, 0])[0])

    # bâtiments des blocs
    sections, portes, entrees, lanterneaux, toutes = [], [], [], [], []
    for wid, (nom, n) in BLOCS_ZAEF.items():
        P = ways[wid][1][:-1]
        secs = decouper(P, n)
        ouest = st(Polygon(P).centroid.coords)[0, 1] < 0
        ub, vb = axe(P)
        for k, (sp, typ) in enumerate(secs):
            murs = murs_section(sp, [q for j, (q, _) in enumerate(secs) if j != k], ouest, u)
            g = niveau(sp.centroid.coords)
            po = repartir(murs, "logistique", UNITES[typ]); en = repartir(murs, "visiteurs", UNITES[typ])
            for o in po: o["g"] = g
            for o in en: o["g"] = g
            portes += po; entrees += en
            # lanterneaux : deux rangées le long de l'axe, un tous les 10 m environ en travers
            Q = np.array(sp.exterior.coords)[:-1]; cc = np.array(sp.centroid.coords[0])
            s_ = (Q - cc) @ ub; t_ = (Q - cc) @ vb
            nt = max(2, round((t_.max() - t_.min()) / 10))
            for fs in (0.27, 0.73):
                for j in range(nt):
                    q = cc + ub * (s_.min() + (s_.max() - s_.min()) * fs) + vb * (t_.min() + (t_.max() - t_.min()) * (j + 0.5) / nt)
                    if sp.buffer(-2.0).contains(Point(*q)):
                        lanterneaux.append({"p": loc(q).round(2).tolist(), "g": g})
            sections.append({"bloc": nom, "type": typ, "g": round(g, 3), "aire": round(sp.area, 1),
                             "p": loc(np.array(sp.exterior.coords)[:-1]).round(3).tolist(),
                             "murs": [{**m, "a": loc(m["a"]).round(3).tolist(), "b": loc(m["b"]).round(3).tolist()} for m in murs],
                             "axe": ub.round(5).tolist()})
            toutes.append(sp)
    for o in portes + entrees:
        o["p"] = loc(o["p"]).round(3).tolist()
    blocs = shapely.unary_union([Polygon(ways[k][1][:-1]) for k in BLOCS_ZAEF])

    # petits bâtiments de la zone (Overture) : administration (deux niveaux) et loges (un niveau)
    petits = []
    for zz, hdm, _k, a in B:
        pts = np.array(a, dtype=float).reshape(-1, 2) / 10; p = Polygon(pts)
        if zz != 0 or not zone.contains(p.centroid) or blocs.buffer(2).contains(p.centroid) or p.area > 1500:
            continue
        p = orient(p, 1.0); adm = p.area > 300
        petits.append({"p": loc(np.array(p.exterior.coords)[:-1]).round(3).tolist(), "g": round(niveau(p.centroid.coords), 3),
                       "h": H_ADMIN if adm else H_LOGE, "type": "administration" if adm else "loge"})

    # voies de service OpenStreetMap
    parking = Polygon(ways[PARKING_ZAEF][1][:-1])
    voies = []
    for wid, (tg, xy) in ways.items():
        if tg.get("highway") != "service" or len(xy) < 2:
            continue
        L = LineString(xy)
        if L.intersection(zone.buffer(15)).length < 0.5 * L.length:
            continue
        if tg.get("junction") == "roundabout":
            cl = "giratoire"
        elif parking.buffer(3).contains(L.interpolate(0.5, normalized=True)):
            cl = "allee"
        else:
            cl = "principale" if L.length > 250 else "secondaire"
        voies.append((cl, L))
    # marquage : axe en tirets et lignes de rive (voies principales et secondaires), passages piétons aux carrefours
    axes_m, rives, zebras = [], [], []
    roulantes = [(cl, L) for cl, L in voies if cl in ("principale", "secondaire")]
    rel = lambda g: shapely.affinity.translate(g, -cx, -cy)       # repère de la maquette
    for cl, L in roulantes:
        w = LARGEUR_VOIE[cl]
        axes_m += lignes(rel(L))
        for s in (1, -1):
            rives += lignes(rel(L.offset_curve(s * (w / 2 - 0.4))))
    zebras += passages_pietons(roulantes, loc)
    # places du parking, de part et d'autre de chaque allée
    places = []
    for cl, L in voies:
        if cl != "allee":
            continue
        for dd in np.arange(2.0, L.length - 2.0, 2.5):
            a_, b_ = L.interpolate(dd - 0.5), L.interpolate(dd + 0.5)
            dv = np.array([b_.x - a_.x, b_.y - a_.y]); dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
            p = np.array([L.interpolate(dd).x, L.interpolate(dd).y])
            for s in (1, -1):
                q0 = p + s * nv * (LARGEUR_VOIE["allee"] / 2); q1 = q0 + s * nv * 5.0
                if parking.buffer(0.5).contains(Point(*q1)) and parking.buffer(0.5).contains(Point(*q0)):
                    places.append(loc(np.array([q0, q1])).round(2).tolist())
    # cales jaunes devant chaque porte de quai (photo aérienne)
    cales = [{"p": (np.array(o["p"]) + np.array(o["n"]) * 6.5 + np.array(o["d"]) * s * 1.1).round(2).tolist(), "d": o["d"]}
             for o in portes for s in (1, -1)]

    # surfaces : enrobé (voies), dallage béton (cours et trottoirs), pelouse plantée de palmiers à l'ouest
    def bande_st(s0, s1, t0, t1):
        return Polygon([c + s0 * u + t0 * v, c + s1 * u + t0 * v, c + s1 * u + t1 * v, c + s0 * u + t1 * v])
    pelouse = zone.intersection(bande_st(-400, 205, -200, -77))
    pave = zone.difference(pelouse)
    gir = [L for cl, L in voies if cl == "giratoire"]
    ilot = Polygon(gir[0].coords).buffer(-LARGEUR_VOIE["giratoire"] / 2) if gir else Polygon()

    # décor d'après les photos : lampadaires le long des voies (et mât d'un giratoire s'il y en a un dans la zone), palmiers, clôture, auvent du portail
    lampes = lampadaires(roulantes, blocs.buffer(1.5), zone, niveau, loc)
    mats = [{"p": loc(np.array(ilot.centroid.coords[0])).round(2).tolist(), "g": round(niveau(ilot.centroid.coords), 3)}] if gir else []
    palmiers = []
    for s in np.arange(-268.0, 170.0, 10.0):
        p = c + s * u - 86.0 * v
        if zone.buffer(-3).contains(Point(*p)) and not any(Lx.distance(Point(*p)) < 6 for _, Lx in voies):
            palmiers.append({"p": loc(p).round(2).tolist(), "g": round(niveau(p), 3)})
    bord = LineString(np.array(zone.exterior.coords))
    cloture = bord.intersection(bande_st(-400, 205, -300, 300))
    sa, ta, la, pa = AUVENT_BLEU; ca = c + sa * u + ta * v
    auvent = {"p": loc(ca).round(2).tolist(), "u": u.round(5).tolist(), "longueur": la, "profondeur": pa, "g": round(niveau(ca), 3)}

    # cadre de la texture haute définition du sol de la zone (axes u, v ; marges de 25 m)
    ZS = st(np.array(zone.exterior.coords))
    s0, s1 = ZS[:, 0].min() - 25, ZS[:, 0].max() + 25; t0, t1 = ZS[:, 1].min() - 25, ZS[:, 1].max() + 25
    W = 4096; Hpx = int(math.ceil(W * (t1 - t0) / (s1 - s0) / 16) * 16); tc = (t0 + t1) / 2
    t0, t1 = tc - (s1 - s0) * Hpx / W / 2, tc + (s1 - s0) * Hpx / W / 2

    detail = {
        "u": u.round(6).tolist(), "v": v.round(6).tolist(),
        "sections": sections, "portes": portes, "entrees": entrees, "lanterneaux": lanterneaux, "petits": petits,
        "voies": [{"c": cl, "l": LARGEUR_VOIE[cl], "pts": lignes(rel(L))[0]} for cl, L in voies],
        "axes": axes_m, "rives": rives, "zebras": zebras, "places": places, "cales": cales,
        "pave": grille(shapely.affinity.translate(pave, -cx, -cy)),
        "pelouse": grille(shapely.affinity.translate(pelouse, -cx, -cy)),
        "parking": grille(shapely.affinity.translate(parking, -cx, -cy)),
        "ilot": np.round(np.array(orient(ilot, 1.0).exterior.coords)[:-1] - c, 2).tolist() if gir else [],
        "lampes": lampes, "mats": mats, "palmiers": palmiers,
        "cloture": [loc(np.array(q)).round(2).tolist() for q in lignes(cloture)],
        "auvent": auvent,
        "cadre": {"s": [round(s0, 2), round(s1, 2)], "t": [round(t0, 3), round(t1, 3)], "px": [W, Hpx]},
        "constantes": {"h_mur": H_MUR, "h_acrotere": H_ACROTERE, "motif": MOTIF, "motif_fen": MOTIF_FEN},
        "source": f"OpenStreetMap au {DATE_OSM[:10]} (ODbL) : blocs, voies, parking ; Overture Maps : petits bâtiments ; "
                  "découpage et décor d'après la brochure Tanger Med (2024) et les photos aériennes (D81)",
    }
    n_ent = len(portes)
    print(f"ZAEF détaillée : {len(sections)} bâtiments, {n_ent} portes de quai, {len(entrees)} entrées, "
          f"{len(lanterneaux)} lanterneaux, {len(petits)} petits bâtiments, {len(voies)} voies, {len(zebras)} passages piétons, "
          f"{len(places)} places, {len(lampes)} lampadaires, {len(palmiers)} palmiers ; "
          f"plateforme de {min(s['g'] for s in sections):.1f} à {max(s['g'] for s in sections):.1f} m ; "
          f"texture du sol {W} × {Hpx} px ({(s1 - s0) / W:.3f} m/px)")
    return detail, prof, u, v


# --- Haidara détaillée (D82) ------------------------------------------------------------------------------

def textures_haidara() -> None:
    """Façades conventionnelles (D82) : bardage nervuré gris clair sur socle béton, et façade de la gare (deux niveaux)."""
    W, H = 2048, 512; px = W / MOTIF; py = H / (H_MUR + 1.0)
    im = Image.new("RGB", (W, H), (214, 217, 219)); dr = ImageDraw.Draw(im)
    z_px = lambda z: H - (z + 1.0) * py
    for x in np.arange(0, MOTIF, 0.25):                                                 # nervures du bardage
        dr.rectangle((x * px, z_px(H_MUR - 0.3), x * px + 3, z_px(1.2)), fill=(196, 200, 203))
    for zj in (4.2, 7.0):                                                               # joints des panneaux
        dr.line((0, z_px(zj), W, z_px(zj)), fill=(184, 188, 191), width=2)
    dr.rectangle((0, z_px(H_MUR), W, z_px(H_MUR - 0.3)), fill=(240, 240, 237))          # bandeau haut
    dr.rectangle((0, z_px(1.2), W, H), fill=(150, 154, 157))                            # socle béton
    dr.line((0, z_px(1.2), W, z_px(1.2)), fill=(104, 108, 112), width=3)
    im.save(SORTIE / "haidara_facade.png")
    W, H = 1024, 704; px = W / MOTIF_FEN; py = H / (H_GARE + 1.0)
    im = Image.new("RGB", (W, H), (243, 242, 238)); dr = ImageDraw.Draw(im)
    z_px = lambda z: H - (z + 1.0) * py
    for x0 in np.arange(0.4, MOTIF_FEN, 3.25):                                          # rez-de-chaussée vitré, étage à fenêtres
        dr.rectangle((x0 * px, z_px(3.4), (x0 + 2.6) * px, z_px(0.2)), fill=(58, 80, 94))
        dr.rectangle(((x0 + 0.5) * px, z_px(6.6), (x0 + 2.1) * px, z_px(4.9)), fill=(61, 77, 90))
    dr.rectangle((0, z_px(H_GARE), W, z_px(H_GARE - 0.4)), fill=(222, 222, 218))
    dr.rectangle((0, z_px(0.2), W, H), fill=(170, 172, 170))
    im.save(SORTIE / "haidara_fenetres.png")


def detail_haidara(cx: float, cy: float, dem, meta, B: list):
    """Plan détaillé de Haidara (D82), en mètres centrés sur (cx, cy) : bâtiments, voies et plateforme mesurés sur
    Sentinel-2 (haidara_plan.geojson), gare routière et voies d'OpenStreetMap, petits bâtiments d'Overture.
    Renvoie aussi le profil de la plateforme, ses axes et son contour (repère du récit)."""
    plan = json.loads(HAIDARA_PLAN.read_text(encoding="utf-8"))["features"]
    tr = Transformer.from_crs(4326, CRS, always_xy=True); ox, oy = tr.transform(*ORIGINE_LONLAT)
    rec = lambda q: np.array([tr.transform(lo, la) for lo, la in q]) - (ox, oy)       # repère du récit
    grands = [(f["properties"]["nom"], orient(Polygon(rec(f["geometry"]["coordinates"][0])[:-1]), 1.0))
              for f in plan if f["properties"]["element"] == "batiment"]
    mesurees = {f["properties"]["nom"]: LineString(rec(f["geometry"]["coordinates"]))
                for f in plan if f["properties"]["element"] == "voie"}
    plateforme = Polygon(rec(next(f for f in plan if f["properties"]["element"] == "plateforme")["geometry"]["coordinates"][0]))
    d = osm_zone("haidara", BBOX_HAIDARA)
    ways = {e["id"]: (e.get("tags", {}), np.array([tr.transform(q["lon"], q["lat"]) for q in e["geometry"]]) - (ox, oy))
            for e in d["elements"] if e["type"] == "way" and "geometry" in e}
    manque = [k for k in (GARE_HAIDARA, *SERVICE_HAIDARA, *ROUTES_HAIDARA) if k not in ways]
    if manque:
        raise SystemExit(f"ways OpenStreetMap introuvables à la date {DATE_OSM} : {manque}")
    c = np.array([cx, cy])
    u, v = axe(np.array(plateforme.exterior.coords)[:-1])
    prof = profil_plateforme(plateforme, c, u, v, dem, meta)
    loc = lambda P: np.asarray(P) - c
    st = lambda P: np.c_[(np.asarray(P) - c) @ u, (np.asarray(P) - c) @ v]
    niveau = lambda P: float(prof(st(np.atleast_2d(P))[:, 0])[0])
    rel = lambda g: shapely.affinity.translate(g, -cx, -cy)

    # voies : ceinture et diagonale (Sentinel-2) entières ; routes d'OSM coupées aux abords ; voies de la gare
    voies = [(CLASSE_HAIDARA[k], L) for k, L in mesurees.items()]
    abords = plateforme.buffer(40)
    for k in ROUTES_HAIDARA:
        g = LineString(ways[k][1]).intersection(abords)
        voies += [("secondaire", q) for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > 5]
    voies += [("allee", LineString(ways[k][1])) for k in SERVICE_HAIDARA]
    roulantes = [(cl, L) for cl, L in voies if cl in ("principale", "secondaire")]
    axes_m, rives = [], []
    for cl, L in roulantes:
        axes_m += lignes(rel(L))
        for sg in (1, -1):
            rives += lignes(rel(L.offset_curve(sg * (LARGEUR_VOIE[cl] / 2 - 0.4))))
    zebras = passages_pietons(roulantes, loc)
    couloirs = unary_union([L.buffer(LARGEUR_VOIE[cl] / 2 + 1.0) for cl, L in voies])

    # paliers (convention) : le DEM date d'avant le terrassement. Les grands bâtiments dont la cour touche une voie
    # (riverains) sont posés, voies comprises, sur un palier plat : sur leur étendue le long de l'axe (cour comprise),
    # le profil se met à mi-hauteur entre son point haut et son point bas (rampes égales aux deux bouts), puis rejoint
    # le profil du DEM sur RACCORD m. Deux étendues qui se touchent font un seul palier. Les autres bâtiments ont une
    # terrasse locale (voir main).
    bord_voie = lambda g: min(L.distance(g) - LARGEUR_VOIE[cl] / 2 for cl, L in voies)
    s_axe = np.arange(-450.0, 450.5, 1.0); z_axe = prof(s_axe); paliers: list[list[float]] = []
    for a, b in sorted((float(q.min()) - COUR, float(q.max()) + COUR) for q in
                       (st(np.array(sp.exterior.coords))[:, 0] for _, sp in grands if bord_voie(sp) < COUR)):
        if paliers and a <= paliers[-1][1]:
            paliers[-1][1] = max(b, paliers[-1][1])
        else:
            paliers.append([a, b])
    for a, b in paliers:
        t = np.clip(np.maximum(a - s_axe, s_axe - b) / RACCORD, 0.0, 1.0)
        zp = prof(s_axe[(s_axe >= a) & (s_axe <= b)])
        z_axe = t * z_axe + (1 - t) * float(zp.min() + zp.max()) / 2
    prof = lambda s_: np.interp(s_, s_axe, z_axe)                      # « niveau » lit désormais le profil en paliers

    # grands bâtiments : façades, portes de quai, lanterneaux en rangées (conventions). Les portes sont sur la façade
    # la plus proche d'une voie, parmi celles qui gardent AIRE_QUAI m de cour devant elles
    sections, portes, lanterneaux = [], [], []
    for nom, sp in grands:
        P = np.array(sp.exterior.coords)[:-1]; g = niveau(sp.centroid.coords)
        murs, per, prox = [], 0.0, []
        for k in range(len(P)):
            a, b = P[k], P[(k + 1) % len(P)]; L = float(np.linalg.norm(b - a))
            murs.append({"a": a, "b": b, "c": "facade", "u": round(per, 3)}); per += L
            prox.append(bord_voie(Point(*((a + b) / 2))))
        k = min([i for i in range(len(P)) if prox[i] >= AIRE_QUAI] or range(len(P)), key=lambda i: prox[i])
        murs[k]["c"] = "logistique"
        po = repartir(murs, "logistique", max(1, int(math.dist(murs[k]["a"], murs[k]["b"]) // PAS_PORTE)))
        for o in po:
            o["g"] = g; o["p"] = loc(o["p"]).round(3).tolist()
        portes += po
        ub, vb = axe(P); cc = np.array(sp.centroid.coords[0]); s_, t_ = (P - cc) @ ub, (P - cc) @ vb
        ns = max(2, round((s_.max() - s_.min() - 10) / 12)); nt = max(2, round((t_.max() - t_.min() - 10) / 10))
        for i in range(ns):
            for j in range(nt):
                q = (cc + ub * (s_.min() + 5 + (s_.max() - s_.min() - 10) * (i + 0.5) / ns)
                     + vb * (t_.min() + 5 + (t_.max() - t_.min() - 10) * (j + 0.5) / nt))
                lanterneaux.append({"p": loc(q).round(2).tolist(), "g": g})
        sections.append({"bloc": nom, "type": "grand", "g": round(g, 3), "aire": round(sp.area, 1),
                         "p": loc(P).round(3).tolist(),
                         "murs": [{**m, "a": loc(m["a"]).round(3).tolist(), "b": loc(m["b"]).round(3).tolist()} for m in murs],
                         "axe": ub.round(5).tolist()})
    toits = unary_union([sp for _, sp in grands])

    # gare routière (OSM, deux niveaux) et petits bâtiments d'Overture sur la plateforme
    gare = orient(Polygon(ways[GARE_HAIDARA][1][:-1]), 1.0)
    petits = [{"p": loc(np.array(gare.exterior.coords)[:-1]).round(3).tolist(), "g": round(niveau(gare.centroid.coords), 3),
               "h": H_GARE, "type": "administration", "toit": "toiture", "socle": SOCLE_GARE}]   # toit gris : se détache du parvis
    for zz, hdm, _k, a in B:
        q = Polygon(np.array(a, dtype=float).reshape(-1, 2) / 10)
        if zz != 0 or q.area > 300 or not plateforme.contains(q.centroid) or toits.buffer(3).contains(q.centroid) \
                or gare.buffer(3).contains(q.centroid):
            continue
        q = orient(q, 1.0)
        petits.append({"p": loc(np.array(q.exterior.coords)[:-1]).round(3).tolist(), "g": round(niveau(q.centroid.coords), 3),
                       "h": H_PETIT, "type": "loge"})

    # surfaces : terre de la plateforme ; cours bétonnées autour des bâtiments ; parvis de la gare
    cours = unary_union([sp.buffer(COUR, join_style="mitre") for _, sp in grands]).intersection(plateforme)
    lot_gare = MultiPoint(np.vstack([ways[k][1] for k in SERVICE_HAIDARA])).convex_hull.buffer(COUR, join_style="mitre")
    pave = unary_union([cours, lot_gare.intersection(plateforme)])
    # places des cars : le long des voies de la gare, sur le parvis, hors du bâtiment et des voies ; une ligne qui passe
    # à moins de 1 m d'une ligne déjà tracée (dans les virages) est omise (convention)
    places, tracees = [], []
    autres = unary_union([L.buffer(LARGEUR_VOIE[cl] / 2 + 0.3) for cl, L in voies])
    for cl, L in voies:
        if cl != "allee":
            continue
        for dd in np.arange(QUAI_BUS[0], L.length - QUAI_BUS[0], QUAI_BUS[0]):
            a_, b_ = L.interpolate(dd - 0.5), L.interpolate(dd + 0.5)
            dv = np.array([b_.x - a_.x, b_.y - a_.y]); dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
            p = np.array([L.interpolate(dd).x, L.interpolate(dd).y])
            for sg in (1, -1):
                q0 = p + sg * nv * (LARGEUR_VOIE["allee"] / 2); q1 = q0 + sg * nv * QUAI_BUS[1]
                seg = LineString([q0 + sg * nv * 0.4, q1])
                if lot_gare.buffer(-0.5).contains(seg) and not seg.intersects(gare.buffer(1.0)) and not seg.intersects(
                        autres.difference(L.buffer(LARGEUR_VOIE["allee"] / 2 + 0.3))) and all(seg.distance(o) > 1.0 for o in tracees):
                    tracees.append(seg); places.append(loc(np.array([q0, q1])).round(2).tolist())

    # décor : lampadaires (éclairage public de la viabilisation, MAP 2021 ; pas de 36 m : convention) ; clôture des cours
    lampes = lampadaires(roulantes, unary_union([toits, gare]).buffer(1.5), plateforme, niveau, loc)
    cloture = LineString(np.array(cours.exterior.coords)) if cours.geom_type == "Polygon" else \
        shapely.MultiLineString([np.array(q.exterior.coords) for q in cours.geoms])
    cloture = cloture.difference(couloirs).difference(lot_gare)

    # cadre de la texture haute définition du sol de la zone (axes u, v ; marges de 25 m)
    ZS = st(np.array(plateforme.exterior.coords))
    s0, s1 = ZS[:, 0].min() - 25, ZS[:, 0].max() + 25; t0, t1 = ZS[:, 1].min() - 25, ZS[:, 1].max() + 25
    W = 4096; Hpx = int(math.ceil(W * (t1 - t0) / (s1 - s0) / 16) * 16); tc = (t0 + t1) / 2
    t0, t1 = tc - (s1 - s0) * Hpx / W / 2, tc + (s1 - s0) * Hpx / W / 2

    detail = {
        "type": "haidara", "prefixe": "haidara",
        "textures": {"bardage": "haidara_facade.png", "administration": "haidara_fenetres.png"},
        "u": u.round(6).tolist(), "v": v.round(6).tolist(),
        "sections": sections, "portes": portes, "entrees": [], "lanterneaux": lanterneaux, "petits": petits,
        "voies": [{"c": cl, "l": LARGEUR_VOIE[cl], "pts": lignes(rel(L))[0]} for cl, L in voies],
        "axes": axes_m, "rives": rives, "zebras": zebras, "places": places, "cales": [],
        "terre": grille(rel(plateforme)), "pave": grille(rel(pave)), "pelouse": [], "parking": [], "ilot": [],
        "lampes": lampes, "mats": [], "palmiers": [],
        "cloture": [loc(np.array(q)).round(2).tolist() for q in lignes(cloture)],
        "auvent": None,
        "cadre": {"s": [round(s0, 2), round(s1, 2)], "t": [round(t0, 3), round(t1, 3)], "px": [W, Hpx]},
        "constantes": {"h_mur": H_MUR, "h_acrotere": H_ACROTERE, "motif": MOTIF, "motif_fen": MOTIF_FEN},
        "apercu": {"u": 138.0, "v": 725.0, "h": 470.0, "cible_u": 98.0, "cible_v": 25.0},     # du sud-est, toute la plateforme
        "raccord_site": RACCORD_SITE,
        "terrasse": {"cour": COUR, "talus": TALUS, "paliers": [[round(a, 1), round(b, 1), round(float(prof((a + b) / 2)), 2)]
                                                               for a, b in paliers]},
        "source": f"Sentinel-2 (Copernicus) : bâtiments, ceinture, diagonale, plateforme (haidara_plan.geojson) ; "
                  f"OpenStreetMap au {DATE_OSM[:10]} (ODbL) : gare routière, voies de la gare, routes ; Overture Maps : "
                  "petits bâtiments ; hauteurs, façades, portes, lanterneaux, cours, quais et décor : conventions (D82)",
    }
    aires = ", ".join(f"{s_['aire']:.0f} m²" for s_ in sections)
    print(f"Haidara détaillée : {len(sections)} grands bâtiments ({aires}), "
          f"gare et {len(petits) - 1} petits bâtiments, {len(portes)} portes, {len(lanterneaux)} lanterneaux, {len(voies)} voies, "
          f"{len(zebras)} passages piétons, {len(places)} lignes de places de car, {len(lampes)} lampadaires ; plateforme de "
          f"{plateforme.area / 1e4:.1f} ha, de {min(s_['g'] for s_ in sections):.1f} à {max(s_['g'] for s_ in sections):.1f} m ; "
          f"texture du sol {W} × {Hpx} px ({(s1 - s0) / W:.3f} m/px)")
    return detail, prof, u, v, plateforme


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    R = json.loads((RECIT / "recit.json").read_text(encoding="utf-8"))
    B = json.loads((RECIT / "batiments.json").read_text(encoding="utf-8"))["b"]
    routes = json.loads((PREF / "routes.json").read_text(encoding="utf-8"))["routes"]
    meta = json.loads((PREF / "relief.json").read_text(encoding="utf-8"))
    dem = np.load(PREF / "relief.npy").astype("float64")
    mer40, RL = mer_d76(R)
    print(f"mer (D76) : {int(mer40.sum())} mailles de 40 m")

    # bâtiments : empreinte (m), hauteur (m), centre
    bats = []
    for zone, hdm, _k, a in B:
        pts = np.array(a, dtype=float).reshape(-1, 2) / 10
        bats.append((zone, hdm / 10, pts, pts.mean(axis=0)))

    for z in R["zones"]:
        nom = z["nom"]
        anneau = Polygon(z["anneau"])
        cx, cy = anneau.centroid.x, anneau.centroid.y
        x0, y0 = cx - COTE / 2, cy - COTE / 2
        carre = box(x0, y0, x0 + COTE, y0 + COTE)

        # relief affiné : spline cubique sur la grille de 20 m (les mailles sont au centre des cellules)
        n = int(COTE / PAS) + 1
        xs = x0 + np.arange(n) * PAS; ys = y0 + np.arange(n) * PAS        # ys croissant (sud -> nord)
        XX, YY = np.meshgrid(xs, ys)
        fj = (XX - meta["x_min"]) / meta["pas_m"] - 0.5; fi = (meta["y_max"] - YY) / meta["pas_m"] - 0.5
        alt = ndimage.map_coordinates(dem, [fi, fj], order=3, mode="nearest")
        # lissage gaussien de 16 m : le Copernicus DEM est un modèle de surface (arbres et toits compris),
        # dont les bosses salissent la maquette ; le relief reste celui du DEM à l'échelle de la zone
        alt = np.maximum(ndimage.gaussian_filter(alt, sigma=2.0), 0.0)

        # zones détaillées : ZAEF (D81, site = contour OSM), Haidara (D82, site = plateforme mesurée sur Sentinel-2) ;
        # plateforme terrassée, raccordée au relief sur 32 m autour du site (60 m à Haidara)
        detail, site = None, anneau
        if nom == "ZAEF":
            textures_zaef()
            detail, prof, u, v = detail_zaef(anneau, cx, cy, dem, meta, B)
        elif nom == "Haidara" and HAIDARA_PLAN.exists():
            textures_haidara()
            detail, prof, u, v, site = detail_haidara(cx, cy, dem, meta, B)
        if detail is not None:
            dedans = shapely.contains_xy(site, XX, YY)
            dist = ndimage.distance_transform_edt(~dedans) * PAS
            rac = detail.get("raccord_site", 32.0)
            w = np.clip((8.0 + rac - dist) / rac, 0.0, 1.0)
            S_ = (XX - cx) * u[0] + (YY - cy) * u[1]
            alt = w * prof(S_) + (1 - w) * alt
            if "terrasse" in detail:
                # Haidara (D82) : terrasses locales. Sous chaque grand bâtiment, cour comprise, le sol est aplani au niveau
                # du bâtiment, puis rejoint la plateforme par un talus ; un point suit le bâtiment le plus proche. Les voies
                # gardent le profil : le talus s'arrête à 1 m de leur bord (plein effet à 7 m). Sans effet sur les bâtiments
                # riverains, déjà sur leur palier (convention : le profil varie de 10 m sous les 80 m du bâtiment isolé).
                # La gare n'a pas de terrasse : son parvis suit le profil, elle a un socle
                poses = [(Polygon(o["p"]), o["g"]) for o in detail["sections"]]
                dk = np.array([shapely.distance(q, shapely.points(XX - cx, YY - cy)) for q, _ in poses])
                wt = np.clip((detail["terrasse"]["cour"] + detail["terrasse"]["talus"] - dk.min(axis=0)) / detail["terrasse"]["talus"], 0.0, 1.0)
                dv = np.min([shapely.distance(LineString(o["pts"]), shapely.points(XX - cx, YY - cy)) - o["l"] / 2
                             for o in detail["voies"]], axis=0)
                wt *= np.clip((dv - 1.0) / 6.0, 0.0, 1.0)
                alt = wt * np.array([g for _, g in poses])[dk.argmin(axis=0)] + (1 - wt) * alt

        # mer : maille de 40 m la plus proche
        mj = np.clip(np.floor((XX - RL["x_min"]) / RL["pas_m"]).astype(int), 0, RL["colonnes"] - 1)
        mi = np.clip(np.floor((RL["y_max"] - YY) / RL["pas_m"]).astype(int), 0, RL["lignes"] - 1)
        mer = mer40[mi, mj]
        np.save(SORTIE / f"{nom.lower()}_relief.npy", alt.astype("float32"))

        def alt_en(x, y):
            return float(ndimage.map_coordinates(alt, [[(y - y0) / PAS], [(x - x0) / PAS]], order=1, mode="nearest")[0])

        if detail is not None and "terrasse" in detail:        # lampadaires, gare et petits bâtiments : posés sur le sol terrassé
            for o in detail["lampes"] + detail["petits"]:
                q = np.atleast_2d(o["p"]).mean(axis=0); o["g"] = round(alt_en(q[0] + cx, q[1] + cy), 3)

        # bâtiments du carré (Maroc seulement : zone 0) ; ceux du site d'une zone détaillée sont dans « detail »
        sortie_b = []
        for zone, h, pts, c in bats:
            if zone != 0 or not carre.contains(Point(*c)):
                continue
            if detail is not None and site.contains(Point(*c)):
                continue
            dans = detail is None and bool(anneau.contains(Point(*c)))
            alts = [alt_en(x, y) for x, y in pts]          # sur une pente : murs jusqu'au point le plus bas, toit à h
            sortie_b.append({"p": [[round(x - cx, 2), round(y - cy, 2)] for x, y in pts], "h": round(h, 1),   # au-dessus du plus haut
                             "bas": round(min(alts), 2), "haut": round(max(alts), 2), "zone": dans})

        # routes coupées au carré
        sortie_r = []
        for r in routes:
            if len(r["pts"]) < 2:
                continue
            l = LineString(r["pts"]).intersection(carre)
            for g in getattr(l, "geoms", [l]):
                if g.is_empty or g.geom_type != "LineString" or g.length < 1:
                    continue
                sortie_r.append({"c": r["c"], "l": LARGEUR_ROUTE.get(r["c"], 4),
                                 "pts": [[round(x - cx, 2), round(y - cy, 2)] for x, y in g.coords]})

        # courbes de niveau (hors mer ; hors plateforme d'une zone détaillée)
        alt_c = np.where(mer, np.nan, alt)
        fig = plt.figure(); cs = plt.contour(xs - cx, ys - cy, alt_c, levels=np.arange(EQUIDISTANCE, alt.max() + 1, EQUIDISTANCE))
        exclu = shapely.affinity.translate(site, -cx, -cy).buffer(8) if detail is not None else None
        courbes = []
        for niveau, segs in zip(cs.levels, cs.allsegs):
            for s in segs:
                if len(s) < 3:
                    continue
                morceaux = [np.asarray(s)] if exclu is None else [np.array(q) for q in lignes(LineString(s).difference(exclu))]
                for q in morceaux:
                    if len(q) >= 3:
                        courbes.append({"z": float(niveau), "maitresse": bool(round(niveau) % 50 == 0),
                                        "pts": np.round(q, 1).tolist()})
        plt.close(fig)

        info = {"zone": nom, "nom_long": z.get("nom_long", nom), "validee": z["validee"],
                "centre": [round(cx, 2), round(cy, 2)], "cote": COTE, "pas": PAS, "n": n,
                "mer": mer.astype(int).tolist(), "anneau": [[round(x - cx, 2), round(y - cy, 2)] for x, y in z["anneau"]],
                # teinte verte du sol dans la zone ; aucune si la plateforme a sa propre surface (« terre », Haidara)
                "teinte": [] if detail is not None and detail.get("terre") else
                          [[round(x - cx, 2), round(y - cy, 2)] for x, y in np.array(site.exterior.coords)[:-1]],
                "batiments": sortie_b, "routes": sortie_r, "courbes": courbes, "detail": detail,
                "source": "Copernicus DEM GLO-30 2024 (20 m, affiné à 8 m) ; Overture Maps (bâtiments, routes) ; "
                          "hauteurs OSM sinon GHSL 2018 (D59) ; contour D13 ; mer D76"
                          + (f"; {nom} détaillée : " + detail["source"] if detail else "")}
        (SORTIE / f"{nom.lower()}.json").write_text(json.dumps(info), encoding="utf-8")
        print(f"{nom} : centre ({cx:.0f}, {cy:.0f}) m, {len(sortie_b)} bâtiments dont {sum(b['zone'] for b in sortie_b)} dans la zone, "
              f"{len(sortie_r)} routes, {len(courbes)} courbes, altitude {alt.min():.0f}-{alt.max():.0f} m, {int(mer.sum())} mailles de mer")


if __name__ == "__main__":
    main()
