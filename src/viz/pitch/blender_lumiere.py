"""Maquette de nuit « lumière et indicateurs » (D59) : données mesurées seules.

À lancer avec le Python de Blender, après src.viz.pitch.ville --emprise prefecture,
src.viz.pitch.lumiere_mesuree et src.viz.pitch.indicateurs :
    /Applications/Blender.app/Contents/MacOS/Blender -b -P src/viz/pitch/blender_lumiere.py -- [--rendu]

Règle (Adam, 30/11/2026) : rien n'est généré. Chaque élément vient d'une mesure ou d'une table
du dépôt ; aucun tirage au hasard, aucune hauteur ou lumière par défaut.

- Bâtiments : empreintes Overture ; hauteur OSM, sinon GHSL 2018 brut, au moins 3 m.
  Leur lumière est la radiance VIIRS moyenne de leur pixel, année par année (attributs rad_2014
  à rad_2026), sans motif de fenêtres. La propriété de scène « annee » choisit l'année ; entre deux
  années, la lumière passe en ligne droite d'une moyenne mesurée à l'autre.
  Bâtiment sans pixel éclairé (masque de D2) : éteint.
- Collections (une par indicateur, à afficher avec l'œil de l'outliner) :
  1. « Lumière par pixel » : chaque pixel VIIRS, son carré exact, en colonne de hauteur = radiance ;
  2. « Variation 2018 → 2025 » : le carré coloré par le rapport mesuré, gris sous le seuil ;
  3. « Écart à la jumelle » : barres observé / synthétique par phase (D15), rang et p (D25) ;
  4. « Indice de Kalman » : chaque commune monte et descend avec indice_activite (D19), mois par mois ;
  5. « Black Marble, nuit par nuit » : contour de Fnideq qui brille selon la radiance de chaque nuit
     valide de septembre à décembre 2019 (D24) ; nuit sans mesure : éteint.
- Ligne de temps : un segment par indicateur, repéré par des marqueurs.

Le fichier contient aussi le plan-séquence du pitch (caméra animée, chaque indicateur visible
pendant son segment).

Sorties : presentation/blender/fnideq_lumiere.blend ; avec --rendu, les images lumiere_*.png ;
avec --film, l'aperçu pitch_apercu.mp4 (960 × 540) ; avec --film-final, pitch_plan_sequence.mp4 (1920 × 1080).
"""
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("PITCH_DONNEES", "prefecture")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import blender_ville as bv  # noqa: E402  (relief, socle, routes, monde, rendu)

bv.NUIT = True
bv.AMBIANCE = "lumiere"
args = bv.args
IND = bv.charger("indicateurs.json")
ANNEES = IND["pixels"]["annees"]
K_EMISSION = 0.05        # intensité d'émission par nW/cm²/sr (linéaire)
K_COLONNE = 12.0         # m de colonne par nW/cm²/sr
K_BARRE = 25.0           # m de barre par point d'indice (base 100)
K_KALMAN = 15.0          # m de pilier par point d'indice de Kalman
K_NUIT = 40.0            # m de barre par nW/cm²/sr (Black Marble)
COTE_BARRE = 700.0       # m
FPS = 24
DEBUT = {"annuel": 1, "blackmarble": 340, "kalman": 500, "ecart": 690}
IMAGES_PAR_AN = FPS


def collection(nom, visible):
    col = bpy.data.collections.new(nom)
    bpy.context.scene.collection.children.link(col)
    col.hide_render = not visible
    col.hide_viewport = not visible
    return col


def lier(ob, col):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col.objects.link(ob)


def cle_pixel(lon, lat):
    return f"{lon:.6f},{lat:.6f}"


PIXELS = {cle_pixel(p["lon"], p["lat"]): p for p in IND["pixels"]["liste"]}


def radiances(p):
    """Moyennes annuelles mesurées du pixel ; année sans aucune mesure : 0 (comptée)."""
    return [0.0 if v is None else v for v in p["rad"]]


def materiau_radiance(nom, couleur, couleur_ceuta=None, k_emission=K_EMISSION):
    """Émission = radiance mesurée de l'année « annee » (propriété de scène), en ligne droite entre deux années."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.025, 0.025, 0.03, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    annee = N.new("ShaderNodeAttribute")
    annee.attribute_type = "VIEW_LAYER"
    annee.attribute_name = "annee"
    somme = None
    for a in ANNEES:
        attr = N.new("ShaderNodeAttribute")
        attr.attribute_type = "GEOMETRY"
        attr.attribute_name = f"rad_{a}"
        d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"
        L.new(annee.outputs["Fac"], d.inputs[0]); d.inputs[1].default_value = float(a)
        ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(d.outputs[0], ab.inputs[0])
        w = N.new("ShaderNodeMath"); w.operation = "SUBTRACT"; w.inputs[0].default_value = 1.0
        L.new(ab.outputs[0], w.inputs[1])
        wp = N.new("ShaderNodeMath"); wp.operation = "MAXIMUM"; wp.inputs[1].default_value = 0.0
        L.new(w.outputs[0], wp.inputs[0])
        prod = N.new("ShaderNodeMath"); prod.operation = "MULTIPLY"
        L.new(wp.outputs[0], prod.inputs[0]); L.new(attr.outputs["Fac"], prod.inputs[1])
        if somme is None:
            somme = prod
        else:
            s = N.new("ShaderNodeMath"); s.operation = "ADD"
            L.new(somme.outputs[0], s.inputs[0]); L.new(prod.outputs[0], s.inputs[1])
            somme = s
    force = N.new("ShaderNodeMath"); force.operation = "MULTIPLY"; force.inputs[1].default_value = k_emission
    L.new(somme.outputs[0], force.inputs[0])
    L.new(force.outputs[0], bsdf.inputs["Emission Strength"])
    if couleur_ceuta is None:
        bsdf.inputs["Emission Color"].default_value = couleur
    else:
        ce = N.new("ShaderNodeAttribute"); ce.attribute_name = "ceuta"
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = couleur; mix.inputs["B"].default_value = couleur_ceuta
        L.new(ce.outputs["Fac"], mix.inputs["Factor"])
        L.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
    return m


# ---------- Bâtiments, éclairés par leur pixel ----------
def batiments():
    data = bv.charger("batiments.json")
    if not data.get("mesure_seule"):
        raise SystemExit("batiments.json n'est pas en mode « mesure seule » : relancer ville.py --emprise prefecture")
    lonlat = bv.charger("lumiere_pixels.json")["lonlat"]
    bm = bmesh.new()
    couches = [bm.faces.layers.float.new(f"rad_{a}") for a in ANNEES] + [bm.faces.layers.float.new("ceuta")]
    n_lies, n_annees_vides, controle = 0, 0, []
    origines = {}
    for b in data["batiments"]:
        origines[b["o"]] = origines.get(b["o"], 0) + 1
        p = PIXELS.get(cle_pixel(*lonlat[str(b["p"])])) if b["p"] >= 0 else None
        rad = radiances(p) if p else [0.0] * len(ANNEES)
        if p:
            n_lies += 1
            n_annees_vides += sum(v is None for v in p["rad"])
            if len(controle) < 3 and b["z"] == "Fnideq":
                controle.append((p, rad))
        anneau = b["a"]
        cx = sum(q[0] for q in anneau) / len(anneau)
        cy = sum(q[1] for q in anneau) / len(anneau)
        bv.ajouter_prisme(bm, anneau, bv.altitude(cx, cy) - 1.0, b["h"] * bv.EXAG + 1.0, couches,
                          rad + [1.0 if b["z"] == "Ceuta" else 0.0], parapet=False)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("batiments_mesures")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Bâtiments (lumière du pixel)", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(materiau_radiance("Radiance des bâtiments", bv.AMBRE, bv.BLEU_FROID))
    print(f"bâtiments : {len(data['batiments'])}, dont {n_lies} reliés à un pixel éclairé ; "
          f"hauteurs {origines} ; années sans mesure dans leurs pixels : {n_annees_vides}")
    if set(origines) - {"osm_hauteur", "osm_etages", "ghsl_2018"}:
        raise SystemExit(f"origine de hauteur non mesurée : {origines}")
    for p, rad in controle:   # contrôle : l'attribut est la moyenne annuelle du pixel
        print(f"  contrôle pixel ({p['lon']}, {p['lat']}) : 2018 = {rad[ANNEES.index(2018)]}, "
              f"2025 = {rad[ANNEES.index(2025)]} (table : {p['rad'][ANNEES.index(2018)]}, {p['rad'][ANNEES.index(2025)]})")


# ---------- 1. Lumière par pixel : colonnes animées par clés de forme ----------
def colonnes(col):
    bm = bmesh.new()
    couches = [bm.faces.layers.float.new(f"rad_{a}") for a in ANNEES] + [bm.faces.layers.float.new("ceuta")]
    hauts, valeurs = [], []
    for p in IND["pixels"]["liste"]:
        cx = sum(q[0] for q in p["carre"]) / 4
        cy = sum(q[1] for q in p["carre"]) / 4
        z0 = bv.altitude(cx, cy)
        rad = radiances(p)
        bas = [bm.verts.new((x, y, z0)) for x, y in p["carre"]]
        haut = [bm.verts.new((x, y, z0 + 0.5)) for x, y in p["carre"]]
        faces = [bm.faces.new(haut)] + [bm.faces.new((bas[k], bas[(k + 1) % 4], haut[(k + 1) % 4], haut[k])) for k in range(4)]
        for f in faces:
            for c, v in zip(couches, rad + [1.0 if p["zone"] == "Ceuta" else 0.0]):
                f[c] = v
        hauts.append(haut)
        valeurs.append(rad)
    bm.verts.index_update()
    idx = [[v.index for v in h] for h in hauts]
    me = bpy.data.meshes.new("colonnes")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Colonnes VIIRS (hauteur = radiance)", me)
    col.objects.link(ob)
    ob.data.materials.append(materiau_radiance("Radiance des pixels", bv.AMBRE, bv.BLEU_FROID, k_emission=0.012))
    ob.shape_key_add(name="Base")
    for i, a in enumerate(ANNEES):
        k = ob.shape_key_add(name=str(a), from_mix=False)
        for vids, rad in zip(idx, valeurs):
            for vi in vids:
                k.data[vi].co.z += rad[i] * K_COLONNE
        for j, _ in enumerate(ANNEES):   # 1 à son année, 0 aux autres : passage linéaire entre deux mesures
            k.value = 1.0 if j == i else 0.0
            k.keyframe_insert("value", frame=DEBUT["annuel"] + j * IMAGES_PAR_AN)
    print(f"colonnes : {len(valeurs)} pixels")


# ---------- 2. Variation 2018 → 2025 ----------
def variation(col):
    bm = bmesh.new()
    cv = bm.faces.layers.float.new("var")
    cg = bm.faces.layers.float.new("gris")
    n_gris = 0
    for p in IND["pixels"]["liste"]:
        v = p["var_18_25"]
        f = bm.faces.new([bm.verts.new((x, y, bv.altitude(x, y) + 25.0)) for x, y in p["carre"]])
        f[cv] = 0.0 if v is None else v
        f[cg] = 1.0 if v is None else 0.0
        n_gris += v is None
    me = bpy.data.meshes.new("variation")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Variation 2018 → 2025 par pixel", me)
    col.objects.link(ob)
    m = bpy.data.materials.new("Variation")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    av = N.new("ShaderNodeAttribute"); av.attribute_name = "var"
    ag = N.new("ShaderNodeAttribute"); ag.attribute_name = "gris"
    plage = N.new("ShaderNodeMapRange")
    plage.inputs["From Min"].default_value = -0.6; plage.inputs["From Max"].default_value = 0.6
    L.new(av.outputs["Fac"], plage.inputs["Value"])
    rampe = N.new("ShaderNodeValToRGB")
    e = rampe.color_ramp.elements
    e[0].color = (0.85, 0.12, 0.08, 1)        # baisse
    e[1].color = (0.05, 0.65, 0.75, 1)        # hausse
    milieu = e.new(0.5); milieu.color = (0.75, 0.73, 0.68, 1)
    L.new(plage.outputs["Result"], rampe.inputs["Fac"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (0.12, 0.12, 0.13, 1)
    L.new(ag.outputs["Fac"], mix.inputs["Factor"]); L.new(rampe.outputs["Color"], mix.inputs["A"])
    L.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    L.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.6
    ob.data.materials.append(m)
    print(f"variation : {len(IND['pixels']['liste'])} pixels, {n_gris} gris (radiance 2018 < {IND['pixels']['seuil_variation']})")


# ---------- Textes ----------
POLICES = {}
BLANC_CHAUD = (1.0, 0.93, 0.85, 1)
AMBRE_VIF = (1.0, 0.62, 0.25, 1)
FANTOME = (0.62, 0.8, 1.0, 1)
MOIS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def police(nom="titre"):
    """Avenir Next (titres, valeurs), sinon Arial."""
    if nom not in POLICES:
        chemins = ("/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf",
                   "C:/Windows/Fonts/arial.ttf")
        POLICES[nom] = next((bpy.data.fonts.load(c) for c in chemins if os.path.exists(c)), None)
    return POLICES[nom]


def texte(nom, corps, loc, taille, col, couleur=BLANC_CHAUD, force=2.0, aligne="CENTER"):
    cu = bpy.data.curves.new(nom, "FONT")
    cu.body = corps
    cu.size = taille
    cu.align_x = aligne
    cu.space_line = 1.1
    if police():
        cu.font = police()
    ob = bpy.data.objects.new(nom, cu)
    ob.location = loc
    col.objects.link(ob)
    ob.data.materials.append(bv.materiau_simple(f"Texte {nom}", couleur, couleur, force))
    c = ob.constraints.new("TRACK_TO")
    c.target = bpy.data.objects["Caméra"]
    c.track_axis = "TRACK_Z"
    c.up_axis = "UP_Y"
    return ob


def pct(v):
    return f"{v:+.0f} %".replace("-", "−")


def virgule(v, n=3):
    return f"{v:.{n}f}".replace(".", ",")


def date_fr(iso):
    a, m, j = iso.split("-")
    return f"{int(j)} {MOIS_FR[int(m) - 1]} {a}"


def rang_fr(r):
    return f"{r}{'re' if r == 1 else 'e'}"


# ---------- Graphiques 3D : barres biseautées dont la hauteur est une clé de forme ----------
def materiau_barre(nom, couleur, force, attribut=None, plage=None, couleur_haute=None):
    """Barre émissive ; avec `attribut`, la couleur suit la valeur de l'objet (propriété personnalisée)."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.05, 0.04, 0.035, 1)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Emission Strength"].default_value = force
    if attribut is None:
        b.inputs["Emission Color"].default_value = couleur
        return m
    a = N.new("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = attribut
    r = N.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = plage
    L.new(a.outputs["Fac"], r.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = couleur
    ramp.color_ramp.elements[1].color = couleur_haute
    L.new(r.outputs["Result"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    return m


def barre(nom, x, y, z0, cote, h_max, mat, col, biseau=0.06, contour=0.0):
    """Pavé posé en (x, y, z0). Sa hauteur suit la clé de forme « hauteur » : valeur = h / h_max
    (passage linéaire entre deux clés). `contour` > 0 : seulement les arêtes (fil de fer de cette épaisseur)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= cote; v.co.y *= cote; v.co.z = 0.0 if v.co.z < 0 else 1.0
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    ob.location = (x, y, z0)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    ob.shape_key_add(name="Base")
    k = ob.shape_key_add(name="hauteur", from_mix=False)
    for d in k.data:
        if d.co.z > 0.5:
            d.co.z = h_max
    k.slider_max = 1.0
    if contour > 0:
        w = ob.modifiers.new("Contour", "WIREFRAME")
        w.thickness = contour
        w.use_even_offset = True
    elif biseau > 0:
        bv_ = ob.modifiers.new("Biseau", "BEVEL")
        bv_.width = cote * biseau
        bv_.segments = 4
        bv_.limit_method = "ANGLE"
        bv_.harden_normals = False
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob, k


def hauteur(k, h, h_max, image):
    """Hauteur exacte : la base fait 1 m, la clé « hauteur » porte le sommet à h_max."""
    k.value = min(max((h - 1.0) / (h_max - 1.0), 0.0), 1.0)
    k.keyframe_insert("value", frame=image)


def anneau(nom, x, y, z, rayon, epaisseur, mat, col):
    bpy.ops.mesh.primitive_torus_add(major_radius=rayon, minor_radius=epaisseur, major_segments=96,
                                     minor_segments=12, location=(x, y, z))
    ob = bpy.context.object
    ob.name = nom
    ob.data.materials.append(mat)
    lier(ob, col)
    return ob


def socle_commune(c, cx, cy, z0, col, mat_anneau):
    """Disque sombre et anneau lumineux sous les barres d'une commune ; nom de la commune devant."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=COTE_BARRE * 1.7, depth=30, location=(cx, cy, z0 + 15))
    d = bpy.context.object
    d.name = f"Socle {c}"
    d.data.materials.append(bv.materiau_simple(f"Socle {c}", (0.02, 0.02, 0.025, 1), (0, 0, 0, 1), 0.0, rugosite=0.3))
    lier(d, col)
    anneau(f"Anneau {c}", cx, cy, z0 + 32, COTE_BARRE * 1.7, 14, mat_anneau, col)


# ---------- 3. Écart à la jumelle : la barre observée dans le contour de sa jumelle ----------
def ecart(col):
    """Barre pleine = observé ; contour lumineux = synthétique (la jumelle) ; le vide entre les deux = l'écart.
    Une hauteur par phase (D15), marche d'escalier. Étiquettes de la phase 4, avec rang et p (D25)."""
    plein = materiau_barre("Observé", AMBRE_VIF, 3.5)
    fantome = materiau_barre("Synthétique (jumelle)", FANTOME, 6.0)
    mat_anneau = materiau_barre("Anneau", FANTOME, 3.0)
    h_max = max(max(ph["observe"], ph["synthetique"]) for e in IND["ecart"].values() for ph in e["phases"]) * K_BARRE
    for c, e in IND["ecart"].items():
        cx, cy = IND["communes"][c]["centre"]
        z0 = bv.altitude(cx, cy) + 30
        socle_commune(c, cx, cy, z0 - 30, col, mat_anneau)
        _, ko = barre(f"{c} : observé", cx, cy, z0, COTE_BARRE, h_max, plein, col)
        _, ks = barre(f"{c} : synthétique", cx, cy, z0, COTE_BARRE * 1.18, h_max, fantome, col, contour=16.0)
        for i, ph in enumerate(e["phases"]):
            hauteur(ko, ph["observe"] * K_BARRE, h_max, DEBUT["ecart"] + i * FPS)
            hauteur(ks, ph["synthetique"] * K_BARRE, h_max, DEBUT["ecart"] + i * FPS)
        d = e["phases"][-1]
        haut = d["synthetique"] * K_BARRE
        texte(f"Écart {c}", pct(d["ecart_pct"]), (cx, cy, z0 + (d["observe"] + d["synthetique"]) / 2 * K_BARRE),
              520, col, AMBRE_VIF, 4.0)
        texte(f"Nom {c}", c, (cx, cy, z0 + haut + 900), 560, col)
        texte(f"Rang {c}", f"{rang_fr(e['rang'])} sur {e['n']}  ·  p = {virgule(e['p'])}",
              (cx, cy, z0 + haut + 450), 260, col, FANTOME, 2.0)
    print("écart :", {c: e["phases"][-1]["ecart_pct"] for c, e in IND["ecart"].items()})


# ---------- 4. Indice de Kalman ----------
def kalman(col):
    """Un pilier par commune : hauteur = indice_activite du mois (D19), ligne droite d'un mois à l'autre.
    Un anneau marque le niveau 100 ; le contour de la commune est tracé au sol."""
    mat = materiau_barre("Kalman", AMBRE_VIF, 3.0)
    ref = materiau_barre("Kalman : niveau 100", FANTOME, 5.0)
    trait = bv.materiau_simple("Contour de commune", (1, 1, 1, 1), bv.AMBRE, 1.0)
    h_max = max(max(s["indice"]) for s in IND["kalman"].values()) * K_KALMAN
    for c, serie in IND["kalman"].items():
        cx, cy = IND["communes"][c]["centre"]
        z0 = bv.altitude(cx, cy) + 30
        socle_commune(c, cx, cy, z0 - 30, col, ref)
        _, k = barre(f"Kalman : {c}", cx, cy, z0, COTE_BARRE, h_max, mat, col)
        for i, v in enumerate(serie["indice"]):
            hauteur(k, v * K_KALMAN, h_max, DEBUT["kalman"] + i)
        anneau(f"Kalman : {c}, niveau 100", cx, cy, z0 + 100 * K_KALMAN, COTE_BARRE * 0.95, 18, ref, col)
        texte(f"Repère 100 {c}", "100", (cx + COTE_BARRE * 1.4, cy, z0 + 100 * K_KALMAN), 220, col, FANTOME, 2.0)
        a = IND["communes"][c]["anneau"]
        lier(bv.murs(f"Contour {c}", [a + [a[0]]], 6.0, 25.0, trait), col)
        texte(f"Kalman {c}", c, (cx, cy, z0 + max(serie["indice"]) * K_KALMAN + 700), 560, col)
    print("Kalman :", {c: (s["mois"][0], s["mois"][-1]) for c, s in IND["kalman"].items()})


# ---------- 5. Black Marble nuit par nuit ----------
BM_X, BM_Y0, BM_PAS = 3500.0, -9500.0, 70.0   # graphique posé sur la mer, à l'est de Fnideq, du sud au nord


def blackmarble(col):
    """Une barre par nuit de septembre à décembre 2019 : hauteur = radiance moyenne de Fnideq (VNP46A2),
    nuits retenues avec la règle de D24 ; couleur selon la valeur. Nuit sans mesure valide : rien.
    Avant sa nuit, chaque barre n'est qu'un point au sol ; elle se dresse à sa nuit. Axe, mois et mât de rupture."""
    bmq = IND["blackmarble"]
    vals = [v for v in bmq["rad"] if v is not None]
    h_max = max(vals) * K_NUIT
    mat = materiau_barre("Black Marble : nuit", (0.85, 0.35, 0.08, 1), 3.5, "valeur",
                         (min(vals), max(vals)), (1.0, 0.92, 0.75, 1))
    blanc = materiau_barre("Black Marble : rupture", (1, 1, 1, 1), 8.0)
    axe = materiau_barre("Black Marble : axe", FANTOME, 1.5)
    n = len(bmq["jours"])
    for i, v in enumerate(bmq["rad"]):
        if v is None:
            continue
        ob, k = barre(f"Nuit {bmq['jours'][i]}", BM_X, BM_Y0 + i * BM_PAS, 0.5, BM_PAS * 0.72, h_max, mat, col,
                      biseau=0.12)
        ob["valeur"] = v
        hauteur(k, 0.0, h_max, 1)
        hauteur(k, v * K_NUIT, h_max, DEBUT["blackmarble"] + i)
    # axe des nuits et graduations au premier de chaque mois
    ob, k = barre("Axe des nuits", BM_X, BM_Y0 - BM_PAS, 0.5, 1.0, 2.0, axe, col, biseau=0)
    ob.dimensions = (60.0, (n + 2) * BM_PAS, 8.0)
    ob.location = (BM_X, BM_Y0 + (n - 2) * BM_PAS / 2, 0.5)
    for i, j in enumerate(bmq["jours"]):
        if j.endswith("-01"):
            t, tk = barre(f"Graduation {j}", BM_X, BM_Y0 + i * BM_PAS - BM_PAS / 2, 0.5, 24.0, 260.0, axe, col,
                          biseau=0)
            tk.value = 1.0
            texte(f"Mois {j}", f"{MOIS_FR[int(j[5:7]) - 1]} {j[:4]}", (BM_X + 700, BM_Y0 + i * BM_PAS, 120), 200,
                  col, FANTOME, 1.5)
    j = bmq["jours"].index(bmq["rupture"])
    mat_ob, mk = barre("Rupture (D24)", BM_X, BM_Y0 + j * BM_PAS, 0.5, 16.0, h_max * 1.3, blanc, col, biseau=0)
    mk.value = 1.0
    texte("Rupture", f"{date_fr(bmq['rupture'])}", (BM_X, BM_Y0 + j * BM_PAS, h_max * 1.3 + 520), 300, col)
    texte("Rupture, source", "rupture détectée (D24)", (BM_X, BM_Y0 + j * BM_PAS, h_max * 1.3 + 220), 190, col,
          FANTOME, 1.5)
    texte("Unité", "radiance de Fnideq, nuit par nuit (nW/cm²/sr)", (BM_X, BM_Y0 - 900, 200), 170, col, FANTOME, 1.2)
    bpy.context.scene.timeline_markers.new(f"Rupture {bmq['rupture']} (D24)", frame=DEBUT["blackmarble"] + j)
    print(f"Black Marble : {len(vals)} nuits valides, rupture {bmq['rupture']}")


# ---------- Réseau : routes et frontière, sans lumière ni hauteur inventées ----------
def reseau():
    """Routes OSM en rubans sombres (aucune émission : la seule lumière est celle de VIIRS) ;
    frontière Overture en trait au sol de 2 m ; ni miradors, ni postes, ni clôtures en hauteur."""
    exclus = {"footway", "track", "path", "steps", "cycleway", "pedestrian", "bridleway"}
    routes = [r for r in bv.charger("routes.json")["routes"] if r["c"] not in exclus]
    gris = bv.materiau_simple("Route (sans lumière)", (0.2, 0.2, 0.2, 1))
    bv.rubans("Routes (OSM)", [r["pts"] for r in routes], [bv.LARGEUR.get(r["c"], 5) for r in routes], gris, hausse=1.0)
    trait = bv.materiau_simple("Frontière (trait)", (0.8, 0.8, 0.8, 1), (0.85, 0.9, 1.0, 1), 1.5)
    bv.murs("Frontière Ceuta (Overture)", bv.charger("frontiere.json")["lignes"], 2.0, 3.0, trait)


def interpolation(genre):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = genre


def courbes(id_):
    """F-curves d'un bloc de données animé (API des actions en couches de Blender 4.4+, ou ancienne)."""
    ad = getattr(id_, "animation_data", None)
    if ad is None or ad.action is None:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
    return list(cb.fcurves) if cb else []


def fixer_interpolations():
    """Ligne droite entre deux mesures (années, mois) ; marche d'escalier pour les nuits et les phases."""
    compte = {"LINEAR": 0, "CONSTANT": 0}

    def fixer(id_, genre):
        for fc in courbes(id_):
            for kp in fc.keyframe_points:
                kp.interpolation = genre
                compte[genre] += 1

    fixer(bpy.context.scene, "LINEAR")
    for ob in bpy.data.objects:
        if ob.name in ("Caméra", "Cible"):     # mouvement de caméra : courbes douces, ce ne sont pas des données
            continue
        if ob.name.startswith(("Nuit ", "Fnideq : ", "M'diq : ", "Martil : ")):
            fixer(ob, "CONSTANT")
        else:
            fixer(ob, "LINEAR")
        if ob.type == "MESH" and ob.data.shape_keys:
            marche = ob.name.startswith(("Nuit ", "Fnideq : ", "M'diq : ", "Martil : "))
            fixer(ob.data.shape_keys, "CONSTANT" if marche else "LINEAR")
    print("interpolations :", compte)


# ---------- Mouvements de caméra du pitch ----------
def plans():
    """Positions (caméra, cible) des plans du récit, en mètres de scène."""
    x0, x1, y0, y1 = bv.EMPRISE_MAQUETTE
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return {
        "ensemble": ((cx + 20000, cy - 34000, 22000), (cx, cy, 0)),
        "approche": ((cx + 9000, -17000, 9000), (-1500, -5000, 0)),
        "ville": ((3200, -6500, 2600), (-1200, -2500, 0)),
        "ville_proche": ((2400, -5200, 1900), (-1400, -2000, 0)),
        "nuits": ((BM_X + 10500, BM_Y0 + 400, 2800), (BM_X - 1500, BM_Y0 + 4000, 700)),
        "nuits_fin": ((BM_X + 8000, BM_Y0 + 5000, 2400), (BM_X - 1500, BM_Y0 + 5500, 700)),
        "communes": ((27000, -17000, 12000), (500, -12200, 600)),
        "communes_orbite": ((27000, -7000, 11500), (500, -12200, 600)),
        "verdict": ((25000, -12200, 8500), (300, -12200, 1300)),
    }


def camera_pitch():
    """Le récit en un plan-séquence : lumière annuelle, rupture nuit par nuit, Kalman, verdict.
    Chaque indicateur n'est visible que pendant son segment (clés hide_render / hide_viewport)."""
    sc = bpy.context.scene
    cam, cible = bpy.data.objects["Caméra"], bpy.data.objects["Caméra"].constraints[0].target
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = 30, 20.0, 200000.0
    P = plans()
    fin_an = DEBUT["annuel"] + (len(ANNEES) - 1) * IMAGES_PAR_AN
    fin_bm = DEBUT["blackmarble"] + len(IND["blackmarble"]["jours"]) - 1
    fin_k = DEBUT["kalman"] + len(IND["kalman"]["Fnideq"]["mois"]) - 1
    cles = [(1, "ensemble"), (110, "approche"), (230, "ville"), (fin_an, "ville_proche"),
            (DEBUT["blackmarble"], "nuits"), (fin_bm, "nuits_fin"),
            (DEBUT["kalman"], "communes"), (fin_k, "communes_orbite"),
            (DEBUT["ecart"], "communes"), (sc.frame_end, "verdict")]
    for image, nom in cles:
        cam.location, cible.location = P[nom]
        cam.keyframe_insert("location", frame=image)
        cible.keyframe_insert("location", frame=image)
    fenetres = {"5. Black Marble, nuit par nuit": (fin_an + 15, fin_bm + 20),
                "4. Indice de Kalman": (fin_bm + 21, fin_k + 15),
                "3. Écart à la jumelle": (fin_k + 16, sc.frame_end)}
    # Visibilité par segment : chaque objet de l'indicateur est rattaché à un interrupteur (empty) posé
    # sous le socle. Échelle 1 : tout est en place ; échelle ~0 : tout se replie sous le socle, invisible.
    # (Les clés hide_render ne sont pas suivies au rendu par Blender 5.)
    for nom, (a, b) in fenetres.items():
        col = bpy.data.collections[nom]
        col.hide_render = col.hide_viewport = False
        inter = bpy.data.objects.new(f"Interrupteur : {nom}", None)
        inter.location = (0.0, 0.0, bv.FOND - 2000.0)
        col.objects.link(inter)
        bpy.context.view_layer.update()
        for ob in list(col.all_objects):
            if ob is inter or ob.parent is not None:
                continue
            ob.parent = inter
            ob.matrix_parent_inverse = inter.matrix_world.inverted()
        for image, echelle in ((1, 1e-4), (a, 1.0), (b + 1, 1e-4)):
            inter.scale = (echelle,) * 3
            inter.keyframe_insert("scale", frame=image)
        for fc in courbes(inter):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    sc.frame_set(1)
    print("caméra :", [(i, n) for i, n in cles])


SEGMENTS = {   # clips du deck : (première image, dernière image), maintien compris
    "B_lumiere": (1, 300), "C_nuits": (325, 478), "D_kalman": (488, 668), "E_verdict": (676, 810),
}


def qualite(apercu):
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y = 1920, 1080
    r.resolution_percentage = 50 if apercu else 100
    try:
        sc.eevee.taa_render_samples = 8 if apercu else 64
        sc.eevee.use_shadows = True
        sc.eevee.shadow_resolution_scale = 1.0
    except AttributeError:
        pass
    r.film_transparent = False
    try:
        r.image_settings.media_type = "VIDEO"
    except (AttributeError, TypeError):
        pass
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "MEDIUM" if apercu else "PERC_LOSSLESS"
    r.ffmpeg.ffmpeg_preset = "GOOD" if apercu else "BEST"
    r.ffmpeg.gopsize = 12


def film(apercu=True):
    """Vidéo du plan-séquence. Aperçu : 960 × 540, 8 échantillons ; final : 1920 × 1080, 64 échantillons,
    compression quasi sans perte."""
    qualite(apercu)
    r = bpy.context.scene.render
    r.filepath = str(bv.SORTIE / ("pitch_apercu.mp4" if apercu else "pitch_plan_sequence.mp4"))
    bpy.ops.render.render(animation=True)
    print("film :", r.filepath)


def clips():
    """Un clip par diapositive du deck, qualité finale, dans presentation/deck/medias/."""
    qualite(False)
    sc = bpy.context.scene
    dossier = bv.ROOT / "presentation" / "deck" / "medias"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, (a, b) in SEGMENTS.items():
        sc.frame_start, sc.frame_end = a, b
        sc.render.filepath = str(dossier / f"{nom}.mp4")
        bpy.ops.render.render(animation=True)
        print("clip :", nom, a, b)


def ligne_de_temps():
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc["annee"] = float(ANNEES[0])
    for i, a in enumerate(ANNEES):
        sc["annee"] = float(a)
        sc.keyframe_insert('["annee"]', frame=DEBUT["annuel"] + i * IMAGES_PAR_AN)
    M = sc.timeline_markers
    M.new(f"Lumière {ANNEES[0]}–{ANNEES[-1]} (moyennes annuelles)", frame=DEBUT["annuel"])
    M.new("Black Marble, sept.–déc. 2019", frame=DEBUT["blackmarble"])
    M.new("Indice de Kalman, mensuel", frame=DEBUT["kalman"])
    for i, ph in enumerate(IND["ecart"]["Fnideq"]["phases"]):
        M.new(f"Écart : {ph['phase']}", frame=DEBUT["ecart"] + i * FPS)
    sc.frame_start = 1
    sc.frame_end = DEBUT["ecart"] + 5 * FPS
    sc.frame_set(DEBUT["annuel"] + ANNEES.index(2018) * IMAGES_PAR_AN)


def cadrer(cam, cible, pos, vise, lens=35):
    cam.location, cible.location = pos, vise
    cam.data.lens = lens


def rendus():
    sc = bpy.context.scene
    cam, cible = bpy.data.objects["Caméra"], bpy.data.objects["Caméra"].constraints[0].target
    cam.data.clip_start, cam.data.clip_end = 20.0, 200000.0
    cols = {c.name: c for c in bpy.data.collections}

    def seules(*noms):
        for n, c in cols.items():
            if n.startswith(("1.", "2.", "3.", "4.", "5.")):
                c.hide_render = n not in noms

    def rendre(nom, image):
        sc.frame_set(image)
        sc.render.filepath = str(bv.SORTIE / f"lumiere_{nom}.png")
        bpy.ops.render.render(write_still=True)
        print("rendu :", nom)

    ville = ((3200, -6500, 2600), (-1200, -2500, 0))
    x0, x1, y0, y1 = bv.EMPRISE_MAQUETTE
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ensemble = ((cx + 20000, cy - 34000, 22000), (cx, cy, 0))
    an = lambda a: DEBUT["annuel"] + ANNEES.index(a) * IMAGES_PAR_AN
    seules()
    cadrer(cam, cible, *ville, lens=32)
    rendre("batiments_2018", an(2018))
    rendre("batiments_2025", an(2025))
    seules("1. Lumière par pixel")
    cadrer(cam, cible, *ensemble)
    rendre("colonnes_2018", an(2018))
    rendre("colonnes_2025", an(2025))
    seules("2. Variation 2018 → 2025")
    rendre("variation", an(2025))
    communes = ((cx + 17000, -34000, 11000), (500, -12000, 1200))
    cadrer(cam, cible, *communes, lens=35)
    seules("3. Écart à la jumelle")
    rendre("ecart_phase4", DEBUT["ecart"] + 3 * FPS)
    seules("4. Indice de Kalman")
    rendre("kalman_fin", DEBUT["kalman"] + len(IND["kalman"]["Fnideq"]["mois"]) - 1)
    seules("5. Black Marble, nuit par nuit")
    bmq = IND["blackmarble"]
    j = bmq["jours"].index(bmq["rupture"])
    avant = max(i for i, v in enumerate(bmq["rad"][:j]) if v is not None)
    apres = min(i + j + 1 for i, v in enumerate(bmq["rad"][j + 1:]) if v is not None)
    cadrer(cam, cible, (BM_X + 9000, BM_Y0 + 1500, 2600), (BM_X - 1500, BM_Y0 + 4500, 700), lens=35)
    rendre(f"blackmarble_{bmq['jours'][avant]}", DEBUT["blackmarble"] + avant)
    rendre(f"blackmarble_{bmq['jours'][apres]}", DEBUT["blackmarble"] + apres)


def main():
    bv.SORTIE.mkdir(parents=True, exist_ok=True)
    bv.vider()
    interpolation("LINEAR")                   # entre deux mesures : ligne droite
    bv.terrain()
    batiments()
    reseau()
    bv.monde()
    bv.camera()
    colonnes(collection("1. Lumière par pixel", False))
    variation(collection("2. Variation 2018 → 2025", False))
    ecart(collection("3. Écart à la jumelle", False))
    kalman(collection("4. Indice de Kalman", False))
    blackmarble(collection("5. Black Marble, nuit par nuit", False))
    ligne_de_temps()
    fixer_interpolations()
    bv.reglages_rendu()
    bv.cadrer_vue()
    for ob in bpy.data.objects:
        ob.select_set(False)
    if "--rendu" in args:
        rendus()
    camera_pitch()
    bpy.ops.wm.save_as_mainfile(filepath=str(bv.SORTIE / "fnideq_lumiere.blend"))
    if "--film" in args or "--film-final" in args:
        film(apercu="--film-final" not in args)
    if "--clips" in args:
        clips()


main()
