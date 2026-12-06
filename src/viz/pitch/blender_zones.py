"""Maquettes détaillées de la ZAEF et de Haidara dans Blender, exportées en .glb pour le récit 3D (D80, D81).

À lancer avec le Python de Blender, après src/viz/pitch/zones_3d.py :
    /Applications/Blender.app/Contents/MacOS/Blender -b -P src/viz/pitch/blender_zones.py

Rendu « maquette d'architecte » (D80) : bâtiments blancs, sol clair avec courbes de niveau, routes grises,
contour de la zone en vert (en pointillé pour Haidara, contour non validé, D13, D50).
La ZAEF est détaillée (D81), en couleur au milieu du contexte blanc, comme un projet sur une maquette :
entrepôts au bardage bleu et blanc sur leur plateforme en gradins, toitures, acrotères et lanterneaux,
portes de quai et entrées vitrées, voies en enrobé avec leur marquage, parking, pelouse plantée de palmiers,
lampadaires, clôture, administration, loges et auvent du portail.
Haidara est détaillée de la même façon (D82) : plateforme en terre, cours bétonnées, voies et marquage, trois grands
bâtiments au bardage gris clair (convention), gare routière, places de car, lampadaires et clôtures.

Pour chaque zone, Blender :
1. construit le relief (8 m), les bâtiments extrudés (murs jusqu'au point le plus bas de l'empreinte − 1 m,
   toit à la hauteur mesurée au-dessus du point le plus haut ; ×1,3 comme le relief), les routes, les courbes de niveau et le contour ;
   pour la ZAEF, la maquette détaillée (entrepôts en vraies proportions, posés sur le relief ×1,3) ;
2. rend une vue de dessus orthographique (Cycles) : sol, courbes, routes, emprise et ombre des bâtiments au
   soleil du récit. Cette image devient la texture du sol ; pour la ZAEF, une seconde vue, à 0,18 m par
   pixel, devient la texture d'un calque posé sur le sol de la zone ;
3. exporte le sol texturé et les bâtiments en .glb (repère du récit : mètres centrés sur la zone ;
   la page les met à l'échelle du kilomètre) ;
4. rend un aperçu en perspective.

Pour ne refaire qu'une zone : ... -P src/viz/pitch/blender_zones.py -- haidara

Sorties :
    presentation/donnees/zones3d/<zone>.glb       (versionné : lu par presentation/principal.html)
    presentation/blender/zones_<zone>_apercu.jpg  (aperçu)
    presentation/blender/zones_<zone>.blend       (fichier de travail, non versionné)
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
ENTREE = ROOT / "data" / "raw" / "pitch" / "_zones3d"
GLB = ROOT / "presentation" / "donnees" / "zones3d"
BLEND = ROOT / "presentation" / "blender"
EXAG = 1.3
TEXTURE_PX = 2048              # 1 600 m / 2 048 px : 0,78 m par pixel
SOLEIL = (30.0, -25.0, 40.0)   # direction du soleil du récit (three.js (30, 40, 25), repère Blender z en haut)

C = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
PAPIER, COURBE, MAITRESSE = C("#e6dfd1"), C("#c4b8a2"), C("#a39379")
ROUTE, ROUTE_GRANDE, MER, ZONE_FOND, ZONE_TRAIT = C("#b4b8bd"), C("#959aa1"), C("#b9cfd9"), C("#cfeadb"), C("#1f9f73")
BLANC, BLANC_ZONE = C("#f7f4ee"), C("#dcf2e6")
EMPRISE, EMPRISE_ZONE = C("#d6cdbd"), C("#a9dcc2")     # emprise au sol des bâtiments, vue de dessus
# ZAEF détaillée (D81) : sol vu de dessus
PAVE, ENROBE, PELOUSE, MARQUAGE, JAUNE, ILOT, DALLE = (C("#cbccc8"), C("#575b60"), C("#9cb07a"), C("#f3f3ee"),
                                                     C("#e5c140"), C("#cfc9bd"), C("#c9c3b7"))
TERRE = C("#d2c09f")           # Haidara (D82) : terre nue de la plateforme


def lin(c):
    """sRGB -> linéaire (les couleurs des matériaux Blender sont linéaires)."""
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


def materiau(nom, couleur, rugosite=0.9, metal=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = lin(couleur); p.inputs["Roughness"].default_value = rugosite
    p.inputs["Metallic"].default_value = metal
    return m


def materiau_image(nom, chemin, rugosite=0.7):
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(chemin)); im.extension = "REPEAT"
    nt.links.new(im.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = rugosite
    return m


def emission(nom, couleur):
    m = bpy.data.materials.new(nom); m.use_nodes = True; t = m.node_tree
    t.nodes.remove(t.nodes["Principled BSDF"]); e = t.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = lin(couleur)
    t.links.new(e.outputs["Emission"], t.nodes["Material Output"].inputs["Surface"])
    return m


def objet(nom, data, mat=None, ombre=True, camera=True):
    o = bpy.data.objects.new(nom, data); bpy.context.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    o.visible_shadow = ombre; o.visible_camera = camera
    return o


def fabrique_z_sol(relief, n, pas, cote):
    def z_sol(x, y):                                    # altitude de scène (m, relief exagéré), bilinéaire
        fj = min(max((x + cote / 2) / pas, 0), n - 1.001); fi = min(max((y + cote / 2) / pas, 0), n - 1.001)
        i, j = int(fi), int(fj); di, dj = fi - i, fj - j
        a = (relief[i, j] * (1 - di) * (1 - dj) + relief[i, j + 1] * (1 - di) * dj
             + relief[i + 1, j] * di * (1 - dj) + relief[i + 1, j + 1] * di * dj)
        return a * EXAG
    return z_sol


def ruban(nom, lignes, mat, dz, z_sol, tirets=None):
    """Rubans drapés sur le relief (routes, marquage) : [(points, largeur)], tirets = (plein, vide) en mètres."""
    bm = bmesh.new()
    for pts, w in lignes:
        dense = []
        for k in range(len(pts) - 1):
            (xa, ya), (xb, yb) = pts[k], pts[k + 1]; m = max(1, int(math.hypot(xb - xa, yb - ya) / 3))
            dense += [(xa + (xb - xa) * t / m, ya + (yb - ya) * t / m) for t in range(m)]
        dense.append(tuple(pts[-1]))
        prec, cumul = None, 0.0
        for k in range(len(dense)):
            xa, ya = dense[max(k - 1, 0)]; xb, yb = dense[min(k + 1, len(dense) - 1)]
            dx, dy = xb - xa, yb - ya; l = math.hypot(dx, dy) or 1
            nx, ny = -dy / l * w / 2, dx / l * w / 2; x, y = dense[k]
            if k: cumul += math.hypot(x - dense[k - 1][0], y - dense[k - 1][1])
            z = z_sol(x, y) + dz
            g, d = bm.verts.new((x + nx, y + ny, z)), bm.verts.new((x - nx, y - ny, z))
            plein = tirets is None or (cumul % sum(tirets)) < tirets[0]
            if prec and plein: bm.faces.new((prec[0], prec[1], d, g))
            prec = (g, d)
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    return objet(nom, me, mat, ombre=False)


def dalles(nom, morceaux, mat, dz, z_sol):
    """Surfaces drapées sur le relief, données en morceaux de 10 m au plus (zones_3d.grille)."""
    bm = bmesh.new()
    for P in morceaux:
        if len(P) < 3: continue
        try:
            bm.faces.new([bm.verts.new((x, y, z_sol(x, y) + dz)) for x, y in P])
        except ValueError:
            continue
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    return objet(nom, me, mat, ombre=False)


def rectangle(c, d, lu, lv):
    """Rectangle direct de centre c, d'axe d (unitaire), de demi-longueurs lu (selon d) et lv (en travers)."""
    c, d = np.asarray(c, float), np.asarray(d, float); e = np.array([-d[1], d[0]])
    return [c - lu * d - lv * e, c + lu * d - lv * e, c + lu * d + lv * e, c - lu * d + lv * e]


def construire(info, relief):
    n, pas, cote = info["n"], info["pas"], info["cote"]
    mer = np.array(info["mer"], dtype=bool)
    xs = -cote / 2 + np.arange(n) * pas
    z_sol = fabrique_z_sol(relief, n, pas, cote)

    # --- sol : grille, mer à −4 m, attributs « mer » et « zone » pour les couleurs (teinte : site de la zone détaillée)
    anneau = info["anneau"]; teinte = info.get("teinte", anneau)

    def dedans(x, y):
        d = False
        for k in range(len(teinte)):
            (xa, ya), (xb, yb) = teinte[k], teinte[k - 1]
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa: d = not d
        return d

    me = bpy.data.meshes.new("sol")
    verts = [(xs[j], xs[i], -4.0 if mer[i, j] else relief[i, j] * EXAG) for i in range(n) for j in range(n)]
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    me.from_pydata(verts, [], faces); me.update()
    for f in me.polygons: f.use_smooth = True
    uv = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        x, y, _ = me.vertices[l.vertex_index].co; uv.data[l.index].uv = ((x + cote / 2) / cote, (y + cote / 2) / cote)
    att = me.color_attributes.new("teinte", "FLOAT_COLOR", "POINT")
    for k, v in enumerate(me.vertices):
        i, j = divmod(k, n)
        c = MER if mer[i, j] else (ZONE_FOND if dedans(v.co.x, v.co.y) else PAPIER)
        att.data[k].color = lin(c)
    m_sol = bpy.data.materials.new("sol_maquette"); m_sol.use_nodes = True
    nt = m_sol.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 0.95
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "teinte"
    nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    sol = objet("sol", me, m_sol)

    # --- courbes de niveau : filets posés sur le relief (texture seulement)
    m_c, m_cm = materiau("courbe", COURBE), materiau("maitresse", MAITRESSE)
    for maitresse, mat, larg in ((False, m_c, 0.55), (True, m_cm, 0.95)):
        cu = bpy.data.curves.new(f"courbes_{maitresse}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = larg
        for c in info["courbes"]:
            if c["maitresse"] != maitresse: continue
            s = cu.splines.new("POLY"); s.points.add(len(c["pts"]) - 1)
            for k, (x, y) in enumerate(c["pts"]): s.points[k].co = (x, y, c["z"] * EXAG + 0.3, 1)
        objet(cu.name, cu, mat, ombre=False)

    # --- routes : rubans drapés (texture seulement)
    grandes = {"motorway", "trunk", "primary"}
    ruban("routes", [(r["pts"], r["l"]) for r in info["routes"] if r["c"] not in grandes], materiau("route", ROUTE), 0.6, z_sol)
    ruban("routes_grandes", [(r["pts"], r["l"]) for r in info["routes"] if r["c"] in grandes], materiau("route_grande", ROUTE_GRANDE), 0.8, z_sol)
    if not info.get("detail"):                          # la ZAEF détaillée n'a plus besoin de contour : son site est dessiné
        ruban("contour_zone", [(anneau + [anneau[0]], 4.0)], materiau("contour", ZONE_TRAIT, 0.6), 1.2, z_sol,
              tirets=None if info["validee"] else (14.0, 9.0))

    # --- bâtiments : deux objets (hors zone, dans la zone) ; invisibles à la caméra de la texture, mais ils font de l'ombre
    objs = {}
    for dans, nom, coul in ((False, "batiments", BLANC), (True, "batiments_zone", BLANC_ZONE)):
        if dans and info.get("detail"): continue        # ZAEF : remplacés par la maquette détaillée
        bm = bmesh.new()
        for b in info["batiments"]:
            if b["zone"] != dans: continue
            pts = b["p"][:-1] if b["p"][0] == b["p"][-1] else b["p"]
            if len(pts) < 3: continue
            z0, z1 = (b["bas"] - 1) * EXAG, (b["haut"] + b["h"]) * EXAG   # posé sur la pente comme sur une terrasse
            bas = [bm.verts.new((x, y, z0)) for x, y in pts]
            try:
                f = bm.faces.new(bas)
            except ValueError:
                continue
            r = bmesh.ops.extrude_face_region(bm, geom=[f])
            haut = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
            bmesh.ops.translate(bm, verts=haut, vec=(0, 0, z1 - z0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
        objs[nom] = objet(nom, me, materiau(nom, coul, 0.85))
    return sol, objs, z_sol


def sol_detail(D, z_sol):
    """Zones détaillées (D81, D82) : sol du site pour les vues de dessus (terre, dallage, pelouse, enrobé, marquage, parking, cales)."""
    m = {k: materiau("zsol_" + k, c, 0.95) for k, c in
         (("pave", PAVE), ("pelouse", PELOUSE), ("enrobe", ENROBE), ("ilot", ILOT), ("marquage", MARQUAGE), ("jaune", JAUNE),
          ("terre", TERRE))}
    if D.get("terre"):
        dalles("zsol_terre", D["terre"], m["terre"], 0.80, z_sol)
    dalles("zsol_pave", D["pave"], m["pave"], 0.85, z_sol)
    dalles("zsol_pelouse", D["pelouse"], m["pelouse"], 0.86, z_sol)
    dalles("zsol_parking", D["parking"], m["enrobe"], 0.90, z_sol)
    for cl in ("principale", "secondaire", "allee", "giratoire"):
        ruban("zsol_voie_" + cl, [(r["pts"], r["l"]) for r in D["voies"] if r["c"] == cl], m["enrobe"], 0.95, z_sol)
    if D["ilot"]:
        dalles("zsol_ilot", [D["ilot"]], m["ilot"], 0.98, z_sol)
    ruban("zsol_axes", [(p, 0.22) for p in D["axes"]], m["marquage"], 1.02, z_sol, tirets=(3.0, 3.0))
    ruban("zsol_rives", [(p, 0.16) for p in D["rives"]], m["marquage"], 1.02, z_sol)
    ruban("zsol_places", [(p, 0.13) for p in D["places"]], m["marquage"], 1.02, z_sol)
    bandes = []
    for zb in D["zebras"]:                              # bandes de 0,5 m dans le sens de la voie, tous les 1 m
        d = np.array(zb["d"]); e = np.array([-d[1], d[0]])
        for o in np.arange(-zb["w"] / 2 + 0.9, zb["w"] / 2 - 0.6, 1.0):
            bandes.append([q.tolist() for q in rectangle(np.array(zb["p"]) + e * o, d, 1.5, 0.25)])
    dalles("zsol_zebras", bandes, m["marquage"], 1.03, z_sol)
    dalles("zsol_cales", [[q.tolist() for q in rectangle(c["p"], c["d"], 0.6, 0.13)] for c in D.get("cales", [])], m["jaune"], 1.03, z_sol)


def construire_detail(D, z_sol):
    """Zones détaillées (D81, D82) : entrepôts, petits bâtiments et auvent (« batiments_zone »), lampadaires, palmiers et
    clôture (« decor »). Les matériaux portent le préfixe de la zone (zaef_, haidara_) ; la page les reconnaît à leur nom."""
    K = D["constantes"]; HM, HA, MOT, MOTF = K["h_mur"], K["h_acrotere"], K["motif"], K["motif_fen"]
    pre = D.get("prefixe", "zaef"); tx = D.get("textures", {"bardage": "zaef_facade.png", "administration": "zaef_fenetres.png"})
    mats = {
        "bardage": materiau_image(f"{pre}_bardage", ENTREE / tx["bardage"], 0.55),
        "coupe_feu": materiau(f"{pre}_coupe_feu", C("#b9bfc4"), 0.6),
        "toiture": materiau(f"{pre}_toiture", C("#8f959b"), 0.8),
        "acrotere": materiau(f"{pre}_acrotere", C("#ecebe6"), 0.6),
        "lanterneau": materiau(f"{pre}_lanterneau", C("#eef1f3"), 0.3),
        "porte": materiau(f"{pre}_porte_quai", C("#3a3f45"), 0.5),
        "vitrage": materiau(f"{pre}_vitrage", C("#2a4651"), 0.15, 0.3),
        "auvent": materiau(f"{pre}_auvent", C("#d8dbde"), 0.5),
        "administration": materiau_image(f"{pre}_administration", ENTREE / tx["administration"], 0.7),
        "loge": materiau(f"{pre}_loge", C("#f1f0eb"), 0.8),
        "toit_clair": materiau(f"{pre}_toit_clair", C("#cdd0d2"), 0.8),
        "auvent_bleu": materiau(f"{pre}_auvent_bleu", C("#2445b5"), 0.4),
        "poteau": materiau(f"{pre}_poteau", C("#e9e9e6"), 0.6),
    }
    cles = list(mats); idx = {k: i for i, k in enumerate(cles)}
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")

    def face(pts, cle, uvs=None):
        f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = idx[cle]
        if uvs:
            for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
        return f

    def mur(a, b, zb, zt, cle, u0=0.0, u1=1.0):         # normale vers la droite de a -> b (extérieur d'un polygone direct)
        face([(a[0], a[1], zb), (b[0], b[1], zb), (b[0], b[1], zt), (a[0], a[1], zt)], cle, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])

    def dessus(P, z, cle):
        face([(x, y, z) for x, y in P], cle)

    def boite(c, d, lu, lv, zb, zt, cle):
        P = rectangle(c, d, lu, lv)
        for k in range(4): mur(P[k], P[(k + 1) % 4], zb, zt, cle)
        dessus(P, zt, cle)

    u = np.array(D["u"]); v = np.array(D["v"])
    # entrepôts : murs (bardage dehors, coupe-feu entre bâtiments), toiture, acrotère, lanterneaux
    for s in D["sections"]:
        g = s["g"] * EXAG; zb, zt = g - 1.0, g + HM
        for m in s["murs"]:
            if m["c"] == "interne":
                mur(m["a"], m["b"], zb, zt + HA, "coupe_feu")
            else:
                L = math.dist(m["a"], m["b"]); mur(m["a"], m["b"], zb, zt, "bardage", m["u"] / MOT, (m["u"] + L) / MOT)
        dessus(s["p"], zt, "toiture")
        P = s["p"]
        for k in range(len(P)):
            a, b = np.array(P[k]), np.array(P[(k + 1) % len(P)]); L = float(np.linalg.norm(b - a))
            if L < 0.3: continue
            d = (b - a) / L; e_in = np.array([-d[1], d[0]])
            boite((a + b) / 2 + e_in * 0.175, d, L / 2, 0.175, zt - 0.05, zt + HA, "acrotere")
    for l in D["lanterneaux"]:
        g = l["g"] * EXAG; boite(l["p"], u, 1.2, 0.7, g + HM - 0.05, g + HM + 0.35, "lanterneau")
    for o in D["portes"]:                               # porte sectionnelle au niveau du quai
        g = o["g"] * EXAG; p = np.array(o["p"]) + np.array(o["n"]) * 0.05
        boite(p, o["d"], 1.6, 0.05, g + 1.0, g + 4.8, "porte")
    for o in D.get("entrees", []):                      # entrée vitrée et son auvent
        g = o["g"] * EXAG; p = np.array(o["p"]); n_ = np.array(o["n"])
        boite(p + n_ * 0.05, o["d"], 1.3, 0.05, g + 0.1, g + 2.9, "vitrage")
        boite(p + n_ * 0.9, o["d"], 2.2, 0.85, g + 3.15, g + 3.42, "auvent")
    # administration (deux niveaux) et loges (un niveau)
    for o in D["petits"]:
        g = o["g"] * EXAG; zt = g + o["h"]; P = o["p"]; adm = o["type"] == "administration"; per = 0.0
        for k in range(len(P)):
            a, b = P[k], P[(k + 1) % len(P)]; L = math.dist(a, b)
            if L < 0.2: continue
            mur(a, b, g - 1.0, zt, "administration" if adm else "loge", per / MOTF, (per + L) / MOTF); per += L
            if o.get("socle"):                          # socle de béton, sur un sol en pente (gare de Haidara)
                mur(a, b, g - 1.0 - o["socle"] * EXAG, g - 1.0, "coupe_feu")
        try:
            dessus(P, zt, o.get("toit", "toit_clair"))
        except ValueError:
            pass
    # auvent bleu du portail, sur ses poteaux (ZAEF)
    a = D.get("auvent")
    if a:
        g = a["g"] * EXAG; c = np.array(a["p"])
        boite(c, v, a["longueur"] / 2, a["profondeur"] / 2, g + 5.6, g + 6.1, "auvent_bleu")
        for o in np.arange(-a["longueur"] / 2 + 1.0, a["longueur"] / 2 - 0.5, 8.0):
            for s_ in (1, -1):
                boite(c + v * o + u * s_ * (a["profondeur"] / 2 - 0.5), u, 0.15, 0.15, g - 0.5, g + 5.6, "poteau")
    me = bpy.data.meshes.new("batiments_zone"); bm.to_mesh(me); bm.free()
    for k in cles: me.materials.append(mats[k])
    bz = objet("batiments_zone", me)

    # décor : lampadaires, mât du giratoire, palmiers, clôture
    md = {"lampadaire": materiau(f"{pre}_lampadaire", C("#6c7278"), 0.5, 0.4), "tronc": materiau(f"{pre}_tronc", C("#8a6f52"), 0.9),
          "palme": materiau(f"{pre}_palme", C("#5c8a3c"), 0.8), "cloture": materiau(f"{pre}_cloture", C("#8e959b"), 0.6, 0.5)}
    cles = list(md); idx = {k: i for i, k in enumerate(cles)}
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    for l in D["lampes"]:
        g = l["g"] * EXAG; p = np.array(l["p"]); w = np.array(l["vers"])
        boite(p, w, 0.11, 0.11, g - 0.3, g + 10.0, "lampadaire")
        boite(p + w * 0.9, w, 0.9, 0.05, g + 9.8, g + 9.95, "lampadaire")
        boite(p + w * 1.75, w, 0.4, 0.17, g + 9.62, g + 9.86, "lampadaire")
    for l in D.get("mats", []):
        g = l["g"] * EXAG; p = np.array(l["p"])
        boite(p, (1.0, 0.0), 0.25, 0.25, g - 0.3, g + 18.0, "lampadaire")
        for k in range(3):
            w = np.array([math.cos(k * 2.094), math.sin(k * 2.094)])
            boite(p + w * 0.8, w, 0.6, 0.25, g + 17.4, g + 17.8, "lampadaire")
    for k, l in enumerate(D.get("palmiers", [])):
        g = l["g"] * EXAG; p = np.array(l["p"]); top = (p[0], p[1], g + 7.5)
        boite(p, (1.0, 0.0), 0.2, 0.2, g - 0.3, g + 7.5, "tronc")
        for j in range(8):
            t = j * math.pi / 4 + k * 0.37; w = np.array([math.cos(t), math.sin(t)]); e = np.array([-w[1], w[0]])
            mi = p + w * 1.6; tip = p + w * 3.3
            face([top, (*(mi + e * 0.45), g + 7.7), (*tip, g + 6.3)], "palme")
            face([top, (*tip, g + 6.3), (*(mi - e * 0.45), g + 7.7)], "palme")
    for ligne in D["cloture"]:
        dense = []
        for k in range(len(ligne) - 1):
            (xa, ya), (xb, yb) = ligne[k], ligne[k + 1]; m = max(1, int(math.hypot(xb - xa, yb - ya) / 3))
            dense += [(xa + (xb - xa) * t / m, ya + (yb - ya) * t / m) for t in range(m)]
        dense.append(tuple(ligne[-1]))
        for k in range(len(dense) - 1):
            a, b = dense[k], dense[k + 1]; za, zb_ = z_sol(*a), z_sol(*b)
            face([(a[0], a[1], za - 0.2), (b[0], b[1], zb_ - 0.2), (b[0], b[1], zb_ + 2.2), (a[0], a[1], za + 2.2)], "cloture")
    me = bpy.data.meshes.new("decor"); bm.to_mesh(me); bm.free()
    for k in cles: me.materials.append(md[k])
    decor = objet("decor", me)
    return bz, decor


def calque_zone(info, relief, D, image):
    """ZAEF : calque du sol de la zone, sur les mailles du relief (mêmes triangles que le sol), texture haute définition."""
    n, pas, cote = info["n"], info["pas"], info["cote"]
    mer = np.array(info["mer"], dtype=bool)
    xs = -cote / 2 + np.arange(n) * pas
    u = np.array(D["u"]); v = np.array(D["v"]); (s0, s1), (t0, t1) = D["cadre"]["s"], D["cadre"]["t"]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); cache = {}

    def vert(i, j):
        if (i, j) not in cache:
            cache[(i, j)] = bm.verts.new((xs[j], xs[i], -4.0 if mer[i, j] else relief[i, j] * EXAG))
        return cache[(i, j)]

    for i in range(n - 1):
        for j in range(n - 1):
            xc, yc = xs[j] + pas / 2, xs[i] + pas / 2
            s, t = xc * u[0] + yc * u[1], xc * v[0] + yc * v[1]
            if s0 - pas <= s <= s1 + pas and t0 - pas <= t <= t1 + pas:
                f = bm.faces.new((vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j))); f.smooth = True
                for l in f.loops:
                    x, y = l.vert.co.x, l.vert.co.y
                    l[uvl].uv = ((x * u[0] + y * u[1] - s0) / (s1 - s0), (t1 - (x * v[0] + y * v[1])) / (t1 - t0))
    me = bpy.data.meshes.new("sol_zone"); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new("sol_zone_texture"); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(image)); im.extension = "EXTEND"
    nt.links.new(im.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 1.0
    o = objet("sol_zone", me, m, ombre=False)
    o["cadre"] = [round(s1 - s0, 3), round(t1 - t0, 3)]       # dimensions du calque (m) : la page fond ses bords
    return o, nt, im


def eclairage():
    w = bpy.data.worlds.new("ciel"); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = lin(C("#c9d6e4"))
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    s = bpy.data.lights.new("soleil", "SUN"); s.energy = 2.2; s.angle = math.radians(2.0)
    o = bpy.data.objects.new("soleil", s); bpy.context.collection.objects.link(o)
    o.rotation_euler = Vector(SOLEIL).normalized().to_track_quat("Z", "Y").to_euler()


def rendu(chemin, camera, px, py, echantillons=64):
    sc = bpy.context.scene; sc.camera = camera
    sc.render.engine = "CYCLES"; sc.cycles.samples = echantillons; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = px, py, 100
    sc.render.film_transparent = False; sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG" if chemin.suffix == ".png" else "JPEG"
    if chemin.suffix != ".png": sc.render.image_settings.quality = 90
    sc.render.filepath = str(chemin); bpy.ops.render.render(write_still=True)


def camera_dessus(nom, centre, largeur, angle=0.0):
    cam = bpy.data.cameras.new(nom); cam.type = "ORTHO"; cam.ortho_scale = largeur; cam.clip_end = 5000
    oc = bpy.data.objects.new(nom, cam); bpy.context.collection.objects.link(oc)
    oc.location = (centre[0], centre[1], 2000); oc.rotation_euler = (0, 0, angle)
    return oc


def main():
    GLB.mkdir(parents=True, exist_ok=True)
    choix = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []     # zones à refaire (toutes par défaut)
    for f in sorted(ENTREE.glob("*.json")):
        if f.name.startswith("osm_"): continue
        info = json.loads(f.read_text(encoding="utf-8")); nom = info["zone"].lower(); D = info.get("detail")
        if choix and nom not in choix: continue
        relief = np.load(ENTREE / f"{nom}_relief.npy")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sol, objs, z_sol = construire(info, relief); eclairage()
        decor = None
        if D:
            sol_detail(D, z_sol)
            objs["batiments_zone"], decor = construire_detail(D, z_sol)
            decor.visible_camera = False                # dans les vues de dessus, le décor ne laisse que son ombre

        # 1. textures du sol : vues de dessus orthographiques ; les bâtiments y laissent leur ombre et leur emprise,
        #    en aplat clair (la parcelle sur laquelle ils tombent dans le récit)
        sauve = {cle: list(o.data.materials) for cle, o in objs.items()}
        for cle, o in objs.items():
            em = emission(cle + "_emprise", DALLE if (D and cle == "batiments_zone") else (EMPRISE_ZONE if cle == "batiments_zone" else EMPRISE))
            for k in range(len(o.data.materials)): o.data.materials[k] = em
        tex = ENTREE / f"{nom}_sol.png"
        rendu(tex, camera_dessus("dessus", (0, 0), info["cote"]), TEXTURE_PX, TEXTURE_PX)
        if D:
            u = np.array(D["u"]); v = np.array(D["v"]); (s0, s1), (t0, t1) = D["cadre"]["s"], D["cadre"]["t"]
            cz = u * (s0 + s1) / 2 + v * (t0 + t1) / 2
            tex_z = ENTREE / f"{nom}_sol_zone.png"
            rendu(tex_z, camera_dessus("dessus_zone", cz, s1 - s0, math.atan2(u[1], u[0])), *D["cadre"]["px"], 96)
        for cle, o in objs.items():
            for k, mat in enumerate(sauve[cle]): o.data.materials[k] = mat

        # 2. le sol reçoit sa texture ; les filets (courbes, routes, contour, sol de la ZAEF) ne sont plus que dans l'image
        m = bpy.data.materials.new("sol_texture"); m.use_nodes = True
        nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(tex)); im.image.name = f"{nom}_sol"
        im.extension = "EXTEND"; nt.links.new(im.outputs["Color"], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = 1.0
        # l'éclairage est déjà dans l'image : pour l'aperçu, le sol est rendu tel quel (émission), comme dans la page
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(im.outputs["Color"], em.inputs["Color"])
        sortie = nt.nodes["Material Output"]
        sol.data.materials.clear(); sol.data.materials.append(m)
        if "teinte" in sol.data.color_attributes: sol.data.color_attributes.remove(sol.data.color_attributes["teinte"])
        for o in list(bpy.data.objects):
            if o.name.startswith(("courbes_", "routes", "contour_zone", "zsol_")): bpy.data.objects.remove(o)
        a_exporter = [sol, *objs.values()]
        calque = None
        if D:
            calque, nt_z, im_z = calque_zone(info, relief, D, tex_z)
            em_z = nt_z.nodes.new("ShaderNodeEmission"); nt_z.links.new(im_z.outputs["Color"], em_z.inputs["Color"])
            decor.visible_camera = True
            a_exporter += [calque, decor]

        # 3. export .glb (y en haut, comme three.js) : le sol porte sa texture en couleur de base
        nt.links.new(p.outputs["BSDF"], sortie.inputs["Surface"])
        bpy.ops.object.select_all(action="DESELECT")
        for o in a_exporter: o.select_set(True)
        bpy.context.view_layer.objects.active = sol
        sol["centre"] = info["centre"]                   # centre de la zone (m, repère du récit) : la page y pose la maquette
        bpy.ops.export_scene.gltf(filepath=str(GLB / f"{nom}.glb"), export_format="GLB", use_selection=True,
                                  export_image_format="JPEG", export_jpeg_quality=88, export_yup=True,
                                  export_apply=True, export_extras=True)

        # 4. aperçu en perspective : pour la ZAEF, depuis le sud-est comme la photo aérienne ; sinon du sud-est, le soleil dans le dos
        cp = bpy.data.cameras.new("apercu"); cp.lens = 35; cp.clip_end = 20000
        op = bpy.data.objects.new("apercu", cp); bpy.context.collection.objects.link(op)
        zc = float(relief[info["n"] // 2, info["n"] // 2]) * EXAG
        if D:
            u = np.array(D["u"]); v = np.array(D["v"]); cp.lens = 50
            ap = D.get("apercu", {"u": -420.0, "v": 330.0, "h": 330.0, "cible_u": -20.0})
            cible = Vector((*(u * ap["cible_u"] + v * ap.get("cible_v", 0.0)), zc))
            op.location = Vector((*(u * ap["u"] + v * ap["v"]), zc + ap["h"]))
        else:
            cible = Vector((0, 0, zc)); op.location = (520, -760, zc + 620)
        op.rotation_euler = (cible - Vector(op.location)).to_track_quat("-Z", "Y").to_euler()
        nt.links.new(em.outputs["Emission"], sortie.inputs["Surface"])
        if calque:
            sz = calque.data.materials[0].node_tree.nodes["Material Output"]; calque.data.materials[0].node_tree.links.new(em_z.outputs["Emission"], sz.inputs["Surface"])
            sol.location.z = -0.05                       # sous le calque
        rendu(BLEND / f"zones_{nom}_apercu.jpg", op, 1600, 900, 48)
        for ecran in bpy.data.screens:                  # à l'ouverture dans Blender : vue de la caméra d'aperçu, matériaux visibles
            for zone in ecran.areas:
                for e in zone.spaces:
                    if e.type == "VIEW_3D":
                        e.shading.type = "MATERIAL"; e.clip_end = 20000; e.region_3d.view_perspective = "CAMERA"
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND / f"zones_{nom}.blend"))
        print(f"{info['zone']} : {GLB / (nom + '.glb')} ({(GLB / (nom + '.glb')).stat().st_size / 1e6:.1f} Mo)")


main()
