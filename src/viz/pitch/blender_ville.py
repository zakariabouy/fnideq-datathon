"""Construit Fnideq en 3D dans Blender à partir des couches de src/viz/pitch/ville.py.

À lancer avec le Python de Blender (pas avec celui du projet) :
    /Applications/Blender.app/Contents/MacOS/Blender -b -P src/viz/pitch/blender_ville.py -- [--nuit] [--rendu]

Deux ambiances :
- jour (par défaut) : image Sentinel-2 drapée sur le relief, murs clairs, ciel et soleil.
  C'est le fichier de travail, pour vérifier et retoucher la ville ;
- nuit (--nuit) : la ville du récit, fenêtres allumées selon la lumière VIIRS.

Construit :
- le relief (Copernicus DEM 2024) et la mer ;
- les bâtiments extrudés à leur hauteur, en pierre sombre, avec des fenêtres éclairées.
  La part de fenêtres allumées suit la radiance VIIRS du pixel du bâtiment (D21) :
  attribut `l18` (moyenne 2018) et `l25` (moyenne 2025), mélangés par la valeur
  « periode » du matériau (0 = 2018, 1 = 2025). Ceuta, sans pixel, reste en bleu froid ;
- les routes, en filets de lumière ;
- la frontière terrestre de Ceuta.

Sorties :
    presentation/blender/fnideq_jour.blend (ou fnideq_nuit.blend)
    presentation/blender/rendu_jour.png, ou rendu_2018.png et rendu_2025.png la nuit (avec --rendu)
"""
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DONNEES = ROOT / "presentation" / "donnees" / os.environ.get("PITCH_DONNEES", "ville")
SORTIE = ROOT / "presentation" / "blender"
EXAG = 1.3                      # exagération du relief
EMPRISE_MAQUETTE = (0.0, 0.0, 0.0, 0.0)
LUM_PLEINE = 160.0              # radiance (nW/cm²/sr) à laquelle toutes les fenêtres sont allumées (≈ p99 de 2018 à Fnideq)
AMBRE = (1.0, 0.55, 0.18, 1)
BLEU_FROID = (0.45, 0.7, 1.0, 1)

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NUIT = "--nuit" in args
# Éléments illustratifs (bâti complété, édicules de toit, parapets, teintes au hasard) : désactivés
# par défaut depuis D59, car ils ne viennent d'aucune mesure.
ILLUSTRATIF = "--illustratif" in args
AMBIANCE = "nuit" if NUIT else "jour"


def vider():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def charger(nom):
    return json.loads((DONNEES / nom).read_text(encoding="utf-8"))


# ---------- Relief ----------
z = np.load(DONNEES / "relief.npy")
meta = charger("relief.json")
PAS = meta["pas_m"]


def altitude(x, y):
    """Altitude interpolée (bilinéaire) au point (x, y), en mètres de scène."""
    fj = min(max((x - meta["x_min"]) / PAS - 0.5, 0), z.shape[1] - 1.001)
    fi = min(max((meta["y_max"] - y) / PAS - 0.5, 0), z.shape[0] - 1.001)
    i, j = int(fi), int(fj)
    di, dj = fi - i, fj - j
    v = (z[i, j] * (1 - di) * (1 - dj) + z[i, j + 1] * (1 - di) * dj
         + z[i + 1, j] * di * (1 - dj) + z[i + 1, j + 1] * di * dj)
    return float(v) * EXAG


def terrain(pas_grille=1):
    zz = z[::pas_grille, ::pas_grille] * EXAG
    zz = np.where(zz <= 0.6, -30.0, zz)  # fond marin bien sous la surface : pas de conflit de profondeur au loin
    n_i, n_j = zz.shape
    xs = meta["x_min"] + (np.arange(n_j) * pas_grille + 0.5) * PAS
    ys = meta["y_max"] - (np.arange(n_i) * pas_grille + 0.5) * PAS
    X, Y = np.meshgrid(xs, ys)
    verts = np.column_stack([X.ravel(), Y.ravel(), zz.ravel()]).astype("float32")
    a = np.arange(n_i * n_j).reshape(n_i, n_j)
    quads = np.column_stack([a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()])
    me = bpy.data.meshes.new("relief")
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel().astype("int32"))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", (np.arange(len(quads)) * 4).astype("int32"))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), dtype=bool))
    # coordonnées de texture : position dans l'image Sentinel-2 (sol.json)
    sol = charger("sol.json")
    u = (verts[:, 0] - sol["x_min"]) / (sol["largeur"] * sol["pas_m"])
    v = 1 - (sol["y_max"] - verts[:, 1]) / (sol["hauteur"] * sol["pas_m"])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.column_stack([u, v])[quads.ravel()].ravel().astype("float32"))
    ob = bpy.data.objects.new("Relief", me)
    bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.new("Sol Sentinel-2")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    tex = N.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(DONNEES / "sol.png"))
    tex.extension = "EXTEND"
    teinte = N.new("ShaderNodeMix"); teinte.data_type = "RGBA"; teinte.blend_type = "MULTIPLY"
    teinte.inputs["Factor"].default_value = 1.0 if NUIT else 0.0
    teinte.inputs["B"].default_value = (0.05, 0.07, 0.13, 1)
    L.new(tex.outputs["Color"], teinte.inputs["A"])
    L.new(teinte.outputs["Result"], bsdf.inputs["Base Color"])
    ob.data.materials.append(m)
    socle(zz, xs, ys)


# ---------- Maquette : socle plein, mer en bloc, base ----------
NIVEAU_MER = 0.5        # m
FOND = -420.0           # m : bas du bloc de terre et d'eau
EPAISSEUR_BASE = 60.0   # m : plinthe sombre sous la maquette
DEBORD_BASE = 120.0     # m : débord de la plinthe autour du bloc


def materiau_coupe_terre():
    """Coupe du sol sur les flancs de la maquette : strates brunes, plus claires en profondeur."""
    m = bpy.data.materials.new("Coupe terre")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    coord = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(coord.outputs["Object"], sep.inputs[0])
    bruit = N.new("ShaderNodeTexNoise"); bruit.inputs["Scale"].default_value = 0.004
    L.new(coord.outputs["Object"], bruit.inputs["Vector"])
    ondule = N.new("ShaderNodeMath"); ondule.operation = "MULTIPLY_ADD"
    L.new(bruit.outputs["Fac"], ondule.inputs[0]); ondule.inputs[1].default_value = 60.0
    L.new(sep.outputs["Z"], ondule.inputs[2])
    norme = N.new("ShaderNodeMapRange")
    norme.inputs["From Min"].default_value = FOND; norme.inputs["From Max"].default_value = 300.0
    L.new(ondule.outputs[0], norme.inputs["Value"])
    rampe = N.new("ShaderNodeValToRGB")
    els = rampe.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.42, 0.33, 0.24, 1)
    els[1].position, els[1].color = 1.0, (0.20, 0.13, 0.08, 1)
    for pos, col in ((0.25, (0.55, 0.45, 0.33, 1)), (0.45, (0.33, 0.24, 0.16, 1)), (0.62, (0.47, 0.37, 0.26, 1)),
                     (0.80, (0.26, 0.18, 0.11, 1))):
        e = els.new(pos); e.color = col
    rampe.color_ramp.interpolation = "CONSTANT"
    L.new(norme.outputs["Result"], rampe.inputs["Fac"])
    sombre = N.new("ShaderNodeMix"); sombre.data_type = "RGBA"; sombre.blend_type = "MULTIPLY"
    sombre.inputs["Factor"].default_value = 1.0 if NUIT else 0.0
    sombre.inputs["B"].default_value = (0.12, 0.12, 0.16, 1)
    L.new(rampe.outputs["Color"], sombre.inputs["A"])
    L.new(sombre.outputs["Result"], bsdf.inputs["Base Color"])
    return m


def materiau_coupe_eau():
    """Coupe de la mer : bleu clair en surface, profond vers le bas."""
    m = bpy.data.materials.new("Coupe eau")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.15
    coord = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(coord.outputs["Object"], sep.inputs[0])
    norme = N.new("ShaderNodeMapRange")
    norme.inputs["From Min"].default_value = FOND; norme.inputs["From Max"].default_value = NIVEAU_MER
    L.new(sep.outputs["Z"], norme.inputs["Value"])
    rampe = N.new("ShaderNodeValToRGB")
    rampe.color_ramp.elements[0].color = (0.003, 0.02, 0.05, 1) if not NUIT else (0.001, 0.004, 0.012, 1)
    rampe.color_ramp.elements[1].color = (0.03, 0.22, 0.36, 1) if not NUIT else (0.006, 0.02, 0.05, 1)
    L.new(norme.outputs["Result"], rampe.inputs["Fac"])
    L.new(rampe.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def socle(zz, xs, ys):
    """Ferme la maquette : flancs (terre ou eau), fond, surface de la mer découpée au même rectangle, plinthe."""
    n_i, n_j = zz.shape
    bord = ([(0, j) for j in range(n_j)] + [(i, n_j - 1) for i in range(1, n_i)]
            + [(n_i - 1, j) for j in range(n_j - 2, -1, -1)] + [(i, 0) for i in range(n_i - 2, 0, -1)])
    bm = bmesh.new()
    haut, bas, mer_ici = [], [], []
    for i, j in bord:
        est_mer = zz[i, j] <= NIVEAU_MER
        zt = NIVEAU_MER if est_mer else float(zz[i, j])
        haut.append(bm.verts.new((xs[j], ys[i], zt)))
        bas.append(bm.verts.new((xs[j], ys[i], FOND)))
        mer_ici.append(est_mer)
    n = len(bord)
    for k in range(n):
        k2 = (k + 1) % n
        f = bm.faces.new((bas[k], bas[k2], haut[k2], haut[k]))
        f.material_index = 1 if (mer_ici[k] and mer_ici[k2]) else 0
    fond = bm.faces.new(list(reversed(bas)))
    fond.material_index = 0
    bm.normal_update()
    me = bpy.data.meshes.new("socle")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Socle (coupe)", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(materiau_coupe_terre())
    ob.data.materials.append(materiau_coupe_eau())

    # surface de la mer, au même rectangle que le relief
    x0, x1, y0, y1 = float(xs[0]), float(xs[-1]), float(ys[-1]), float(ys[0])
    me = bpy.data.meshes.new("mer")
    me.from_pydata([(x0, y0, NIVEAU_MER), (x1, y0, NIVEAU_MER), (x1, y1, NIVEAU_MER), (x0, y1, NIVEAU_MER)], [],
                   [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Mer", me)
    ob.visible_shadow = False          # évite les bandes d'ombre sur une surface de 15 km
    bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.new("Mer")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.004, 0.008, 0.02, 1) if NUIT else (0.02, 0.12, 0.2, 1)
    bsdf.inputs["Roughness"].default_value = 0.3
    ob.data.materials.append(m)

    # plinthe sombre sous la maquette
    d = DEBORD_BASE
    bpy.ops.mesh.primitive_cube_add(location=((x0 + x1) / 2, (y0 + y1) / 2, FOND - EPAISSEUR_BASE / 2))
    pl = bpy.context.object
    pl.name = "Plinthe"
    pl.scale = ((x1 - x0) / 2 + d, (y1 - y0) / 2 + d, EPAISSEUR_BASE / 2)
    pl.data.materials.append(materiau_simple("Plinthe", (0.035, 0.035, 0.04, 1), rugosite=0.4))
    biseau = pl.modifiers.new("Biseau", "BEVEL")
    biseau.width = 12.0
    biseau.segments = 3
    global EMPRISE_MAQUETTE
    EMPRISE_MAQUETTE = (x0, x1, y0, y1)
    print(f"maquette : {(x1 - x0) / 1000:.1f} x {(y1 - y0) / 1000:.1f} km, fond à {FOND:.0f} m")


# ---------- Bâtiments ----------
def materiau_batiments():
    m = bpy.data.materials.new("Bâti nocturne")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.06, 1) if NUIT else (0.78, 0.75, 0.68, 1)
    bsdf.inputs["Roughness"].default_value = 0.85

    def attr(nom):
        a = N.new("ShaderNodeAttribute")
        a.attribute_name = nom
        a.attribute_type = "GEOMETRY"
        return a

    l18, l25, ceuta, hors, teinte_b = attr("l18"), attr("l25"), attr("ceuta"), attr("hors"), attr("teinte")
    if not NUIT:  # murs blancs à beiges, au hasard d'un bâtiment à l'autre
        rampe = N.new("ShaderNodeValToRGB")
        rampe.color_ramp.elements[0].color = (0.88, 0.87, 0.83, 1)
        rampe.color_ramp.elements[1].color = (0.80, 0.71, 0.58, 1)
        L.new(teinte_b.outputs["Fac"], rampe.inputs["Fac"])
        L.new(rampe.outputs["Color"], bsdf.inputs["Base Color"])
    periode = N.new("ShaderNodeValue")
    periode.name = periode.label = "periode"
    periode.outputs[0].default_value = 0.0
    mix = N.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    L.new(periode.outputs[0], mix.inputs["Factor"])
    L.new(l18.outputs["Fac"], mix.inputs["A"])
    L.new(l25.outputs["Fac"], mix.inputs["B"])
    # part de fenêtres allumées = radiance / LUM_PLEINE, bornée
    part = N.new("ShaderNodeMath"); part.operation = "DIVIDE"; part.use_clamp = True
    L.new(mix.outputs["Result"], part.inputs[0]); part.inputs[1].default_value = LUM_PLEINE
    # Ceuta : part fixe
    part_c = N.new("ShaderNodeMix"); part_c.data_type = "FLOAT"
    L.new(ceuta.outputs["Fac"], part_c.inputs["Factor"])
    L.new(part.outputs[0], part_c.inputs["A"]); part_c.inputs["B"].default_value = 0.35
    # hors des pixels mesurés (Belyounech, bâti complété) : part fixe et faible, illustrative
    part_h = N.new("ShaderNodeMix"); part_h.data_type = "FLOAT"
    L.new(hors.outputs["Fac"], part_h.inputs["Factor"])
    L.new(part_c.outputs["Result"], part_h.inputs["A"]); part_h.inputs["B"].default_value = 0.12
    # grille de fenêtres : cellules de 3,2 m
    coord = N.new("ShaderNodeTexCoord")
    echelle = N.new("ShaderNodeVectorMath"); echelle.operation = "DIVIDE"
    echelle.inputs[1].default_value = (3.2, 3.2, 3.0)
    L.new(coord.outputs["Object"], echelle.inputs[0])
    cellule = N.new("ShaderNodeVectorMath"); cellule.operation = "FLOOR"
    L.new(echelle.outputs[0], cellule.inputs[0])
    hasard = N.new("ShaderNodeTexWhiteNoise"); hasard.noise_dimensions = "3D"
    L.new(cellule.outputs[0], hasard.inputs["Vector"])
    allume = N.new("ShaderNodeMath"); allume.operation = "LESS_THAN"
    L.new(hasard.outputs["Value"], allume.inputs[0]); L.new(part_h.outputs["Result"], allume.inputs[1])
    # forme de la fenêtre dans la cellule
    frac = N.new("ShaderNodeVectorMath"); frac.operation = "FRACTION"
    L.new(echelle.outputs[0], frac.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(frac.outputs[0], sep.inputs[0])

    def bande(sortie, bas, haut):
        a = N.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; L.new(sortie, a.inputs[0]); a.inputs[1].default_value = bas
        b = N.new("ShaderNodeMath"); b.operation = "LESS_THAN"; L.new(sortie, b.inputs[0]); b.inputs[1].default_value = haut
        c = N.new("ShaderNodeMath"); c.operation = "MULTIPLY"; L.new(a.outputs[0], c.inputs[0]); L.new(b.outputs[0], c.inputs[1])
        return c.outputs[0]

    fx, fy, fz = bande(sep.outputs["X"], 0.25, 0.75), bande(sep.outputs["Y"], 0.25, 0.75), bande(sep.outputs["Z"], 0.3, 0.8)
    m1 = N.new("ShaderNodeMath"); m1.operation = "MAXIMUM"; L.new(fx, m1.inputs[0]); L.new(fy, m1.inputs[1])
    forme = N.new("ShaderNodeMath"); forme.operation = "MULTIPLY"; L.new(m1.outputs[0], forme.inputs[0]); L.new(fz, forme.inputs[1])
    # les toits (normale vers le haut) n'ont pas de fenêtres
    geo = N.new("ShaderNodeNewGeometry")
    sepn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sepn.inputs[0])
    mur = N.new("ShaderNodeMath"); mur.operation = "LESS_THAN"; L.new(sepn.outputs["Z"], mur.inputs[0]); mur.inputs[1].default_value = 0.5
    f1 = N.new("ShaderNodeMath"); f1.operation = "MULTIPLY"; L.new(allume.outputs[0], f1.inputs[0]); L.new(forme.outputs[0], f1.inputs[1])
    fen = N.new("ShaderNodeMath"); fen.operation = "MULTIPLY"; L.new(f1.outputs[0], fen.inputs[0]); L.new(mur.outputs[0], fen.inputs[1])
    # couleur : ambre à Fnideq, bleu froid à Ceuta
    teinte = N.new("ShaderNodeMix"); teinte.data_type = "RGBA"
    L.new(ceuta.outputs["Fac"], teinte.inputs["Factor"])
    teinte.inputs["A"].default_value = AMBRE; teinte.inputs["B"].default_value = BLEU_FROID
    L.new(teinte.outputs["Result"], bsdf.inputs["Emission Color"])
    force = N.new("ShaderNodeMath"); force.operation = "MULTIPLY"
    L.new(fen.outputs[0], force.inputs[0]); force.inputs[1].default_value = 12.0 if NUIT else 0.0
    L.new(force.outputs[0], bsdf.inputs["Emission Strength"])
    return m


def materiau_simple(nom, couleur_jour, couleur_nuit=(0, 0, 0, 1), force_nuit=0.0, rugosite=0.8):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.03, 0.03, 0.04, 1) if NUIT else couleur_jour
    b.inputs["Roughness"].default_value = rugosite
    b.inputs["Emission Color"].default_value = couleur_nuit
    b.inputs["Emission Strength"].default_value = force_nuit if NUIT else 0.0
    return m


def ajouter_prisme(bm, anneau, z0, h, couches, valeurs, parapet=True):
    """Bâtiment extrudé ; toit-terrasse creusé derrière un parapet de 1 m (style marocain)."""
    bas = [bm.verts.new((x, y, z0)) for x, y in anneau]
    haut = [bm.verts.new((x, y, z0 + h)) for x, y in anneau]
    faces = []
    try:
        toit = bm.faces.new(haut)
    except ValueError:
        return False
    faces.append(toit)
    n = len(anneau)
    for k in range(n):
        try:
            faces.append(bm.faces.new((bas[k], bas[(k + 1) % n], haut[(k + 1) % n], haut[k])))
        except ValueError:
            pass
    if parapet and h > 4:
        res = bmesh.ops.inset_region(bm, faces=[toit], thickness=0.35, depth=0.0)
        for v in toit.verts:
            v.co.z -= 1.0
        faces += res["faces"]
    for f in faces:
        for couche, val in zip(couches, valeurs):
            f[couche] = val
    return True


def batiments():
    data = charger("batiments.json")["batiments"]
    rng = np.random.default_rng(3)
    bm = bmesh.new()
    noms = ("l18", "l25", "ceuta", "hors", "teinte")
    couches = [bm.faces.layers.float.new(n) for n in noms]
    toits = []
    for b in data:
        anneau = b["a"]
        cx = sum(p[0] for p in anneau) / len(anneau)
        cy = sum(p[1] for p in anneau) / len(anneau)
        z0 = altitude(cx, cy) - 1.0
        h = b["h"] * EXAG + 1.0
        valeurs = (b["l18"], b["l25"], 1.0 if b["z"] == "Ceuta" else 0.0, 1.0 if b["z"] == "Maroc" else 0.0,
                   float(rng.random()) if ILLUSTRATIF else 0.5)
        if (ajouter_prisme(bm, anneau, z0, h, couches, valeurs, parapet=ILLUSTRATIF) and ILLUSTRATIF
                and b["h"] >= 6 and rng.random() < 0.3):
            toits.append((cx, cy, z0 + h - 1.0))
    # édicules de toit (cage d'escalier, réservoir) sur 30 % des bâtiments d'au moins deux étages
    for cx, cy, zt in toits:
        cote = float(rng.uniform(2.2, 3.4))
        carre = [(cx - cote / 2, cy - cote / 2), (cx + cote / 2, cy - cote / 2), (cx + cote / 2, cy + cote / 2), (cx - cote / 2, cy + cote / 2)]
        ajouter_prisme(bm, carre, zt, 2.6, couches[4:], (0.5,), parapet=False)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("batiments")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Bâtiments", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(materiau_batiments())
    print(f"bâtiments : {len(data)} + {len(toits)} édicules, {len(me.polygons)} faces")


def batiments_completes():
    """Bâtiments ajoutés là où Dynamic World 2025 voit du bâti sans empreinte (src/viz/pitch/lacunes.py)."""
    chemin = DONNEES / "lacunes.json"
    if not ILLUSTRATIF or not chemin.exists():
        return
    data = json.loads(chemin.read_text(encoding="utf-8"))["complets"]
    col = bpy.data.collections.new("Bâti complété (Dynamic World 2025, illustratif)")
    bpy.context.scene.collection.children.link(col)
    bm = bmesh.new()
    noms = ("l18", "l25", "ceuta", "hors", "teinte")
    couches = [bm.faces.layers.float.new(n) for n in noms]
    rng = np.random.default_rng(5)
    for b in data:
        cx = sum(p[0] for p in b["a"]) / len(b["a"])
        cy = sum(p[1] for p in b["a"]) / len(b["a"])
        ajouter_prisme(bm, b["a"], altitude(cx, cy) - 1.0, b["h"] * EXAG + 1.0, couches,
                       (0.0, 0.0, 0.0, 1.0, float(rng.random())), parapet=not b["zone"])
    me = bpy.data.meshes.new("bati_complete")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Bâti complété", me)
    col.objects.link(ob)
    ob.data.materials.append(bpy.data.materials["Bâti nocturne"])
    print(f"bâti complété : {len(data)} bâtiments")


# ---------- Routes en rubans, frontière, repères ----------
LARGEUR = {"motorway": 14, "trunk": 11, "primary": 10, "secondary": 9, "tertiary": 8, "residential": 6,
           "service": 4, "unclassified": 5, "living_street": 5, "unknown": 5}


def densifier(pts, pas=20.0):
    out = [tuple(pts[0])]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / pas))
        out += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(1, n + 1)]
    return out


def rubans(nom, polylignes, largeurs, materiau, hausse=0.6):
    """Bandes plates posées sur le relief (une route = un ruban de sa largeur)."""
    bm = bmesh.new()
    x0, x1, y0, y1 = EMPRISE_MAQUETTE
    for pts, larg in zip(polylignes, largeurs):
        pts = [p for p in densifier(pts, 10.0) if x0 + larg < p[0] < x1 - larg and y0 + larg < p[1] < y1 - larg]
        if len(pts) < 2:
            continue
        gauche, droite = [], []
        for i, (x, y) in enumerate(pts):
            xa, ya = pts[max(i - 1, 0)]
            xb, yb = pts[min(i + 1, len(pts) - 1)]
            dx, dy = xb - xa, yb - ya
            n = math.hypot(dx, dy) or 1.0
            ox, oy = -dy / n * larg / 2, dx / n * larg / 2
            z = altitude(x, y) + hausse
            gauche.append(bm.verts.new((x + ox, y + oy, z)))
            droite.append(bm.verts.new((x - ox, y - oy, z)))
        for i in range(len(pts) - 1):
            try:
                bm.faces.new((gauche[i], droite[i], droite[i + 1], gauche[i + 1]))
            except ValueError:
                pass
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(materiau)
    return ob


def murs(nom, polylignes, hauteur, epaisseur, materiau):
    """Clôtures et murs : une paroi verticale le long de chaque ligne."""
    bm = bmesh.new()
    for pts in polylignes:
        pts = densifier(pts, 10.0)
        bas = [bm.verts.new((x, y, altitude(x, y) - 0.5)) for x, y in pts]
        haut = [bm.verts.new((x, y, altitude(x, y) + hauteur)) for x, y in pts]
        for i in range(len(pts) - 1):
            try:
                bm.faces.new((bas[i], bas[i + 1], haut[i + 1], haut[i]))
            except ValueError:
                pass
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    bpy.context.collection.objects.link(ob)
    mod = ob.modifiers.new("Épaisseur", "SOLIDIFY")
    mod.thickness = epaisseur
    ob.data.materials.append(materiau)
    return ob


def tours(nom, points, cote, hauteur, materiau, sommet=0.0):
    bm = bmesh.new()
    for x, y in points:
        z0 = altitude(x, y) - 0.5
        c = cote / 2
        carre = [(x - c, y - c), (x + c, y - c), (x + c, y + c), (x - c, y + c)]
        ajouter_prisme(bm, carre, z0, hauteur, [], (), parapet=False)
        if sommet:
            s = c * 0.6
            ajouter_prisme(bm, [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], z0 + hauteur, sommet, [], (),
                           parapet=False)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(materiau)
    return ob


def routes_et_frontiere():
    routes = [r for r in charger("routes.json")["routes"] if r["c"] not in {"footway", "track", "path", "steps", "cycleway",
                                                                              "pedestrian", "bridleway"}]
    grandes = {"motorway", "trunk", "primary", "secondary", "tertiary"}
    asphalte = materiau_simple("Asphalte", (0.16, 0.16, 0.17, 1), AMBRE, 1.6, rugosite=0.9)
    rue = materiau_simple("Rue", (0.26, 0.25, 0.24, 1), AMBRE, 0.5, rugosite=0.95)
    gr = [r for r in routes if r["c"] in grandes]
    pe = [r for r in routes if r["c"] not in grandes]
    rubans("Routes principales", [r["pts"] for r in gr], [LARGEUR.get(r["c"], 8) for r in gr], asphalte, hausse=1.2)
    rubans("Rues", [r["pts"] for r in pe], [LARGEUR.get(r["c"], 5) for r in pe], rue, hausse=1.0)

    rep = charger("reperes.json")
    front = charger("frontiere.json")["lignes"]
    cloture = materiau_simple("Clôture frontalière", (0.75, 0.76, 0.78, 1), (0.9, 0.95, 1.0, 1), 10.0, rugosite=0.5)
    # double clôture : la ligne frontière et une seconde à 6 m côté Ceuta n'est pas connue ; on trace la ligne
    # Overture et les clôtures et murs OSM proches de la frontière
    murs("Frontière (ligne)", front, 6.0, 0.4, cloture)
    if rep["clotures"]:
        murs("Clôtures et murs frontaliers (OSM)", rep["clotures"], 6.0, 0.3, cloture)
    beton = materiau_simple("Béton", (0.7, 0.68, 0.64, 1), (0.9, 0.95, 1.0, 1), 3.0)
    if rep["miradors"]:
        tours("Miradors", rep["miradors"], 3.0, 9.0, beton, sommet=2.5)
    if rep["postes"]:
        tours("Postes frontière", rep["postes"], 14.0, 7.0, beton)
    blanc = materiau_simple("Minaret", (0.92, 0.9, 0.85, 1), AMBRE, 4.0)
    if rep["minarets"] and ILLUSTRATIF:   # hauteur de 26 m non mesurée
        tours("Minarets", rep["minarets"], 4.0, 26.0, blanc, sommet=4.0)
    print("repères :", {k: len(v) for k, v in rep.items() if isinstance(v, list)})


# ---------- Monde, caméra, rendu ----------
def monde():
    if not NUIT:
        w = bpy.data.worlds.new("Jour")
        bpy.context.scene.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.45, 0.62, 0.92, 1)
        bg.inputs["Strength"].default_value = 0.55
        soleil = bpy.data.lights.new("Soleil", "SUN")
        soleil.energy = 5.0
        soleil.angle = math.radians(2)
        ob = bpy.data.objects.new("Soleil", soleil)
        ob.rotation_euler = (math.radians(48), 0, math.radians(40))  # soleil du sud-est, éclaire les façades vues de la mer
        bpy.context.collection.objects.link(ob)
        return
    w = bpy.data.worlds.new("Nuit")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.004, 0.006, 0.015, 1)
    bg.inputs["Strength"].default_value = 1.0
    lune = bpy.data.lights.new("Lune", "SUN")
    lune.energy = 0.08
    lune.color = (0.6, 0.7, 1.0)
    ob = bpy.data.objects.new("Lune", lune)
    ob.rotation_euler = (math.radians(55), 0, math.radians(-120))
    bpy.context.collection.objects.link(ob)


def camera():
    cam = bpy.data.cameras.new("Caméra")
    cam.lens = 32
    cam.clip_start = 2.0
    cam.clip_end = 80000
    ob = bpy.data.objects.new("Caméra", cam)
    bpy.context.collection.objects.link(ob)
    ob.location = (2300, -2600, 650)
    cible = bpy.data.objects.new("Cible", None)
    cible.location = (-700, 500, 40)
    bpy.context.collection.objects.link(cible)
    c = ob.constraints.new("TRACK_TO")
    c.target = cible
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    bpy.context.scene.camera = ob


def reglages_rendu():
    sc = bpy.context.scene
    for moteur in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = moteur
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    voulu = "AgX - High Contrast" if NUIT else "AgX - Medium High Contrast"
    sc.view_settings.look = voulu if voulu in looks else "None"
    sc.view_settings.exposure = 0.0 if NUIT else -0.35
    try:
        sc.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    # halo lumineux (bloom) par le compositeur, la nuit seulement
    if not NUIT:
        return
    try:
        arbre = bpy.data.node_groups.new("Compositeur", "CompositorNodeTree")
        sc.compositing_node_group = arbre
        N, L = arbre.nodes, arbre.links
        entree = N.new("CompositorNodeRLayers")
        glare = N.new("CompositorNodeGlare")
        sortie = N.new("NodeGroupOutput")
        arbre.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        for nom, val in (("Type", "Bloom"), ("Quality", "High")):
            if nom in glare.inputs:
                try:
                    glare.inputs[nom].default_value = val
                except Exception:
                    pass
        if hasattr(glare, "glare_type"):
            glare.glare_type = "BLOOM"
        for nom, val in (("Threshold", 0.6), ("Strength", 0.7), ("Size", 0.6)):
            if nom in glare.inputs:
                glare.inputs[nom].default_value = val
        L.new(entree.outputs["Image"], glare.inputs["Image"])
        L.new(glare.outputs["Image"], sortie.inputs[0])
    except Exception as e:  # compositeur différent selon la version : on rend sans halo
        print("compositeur non configuré :", e)


def cadrer_vue():
    """Ouvre le fichier cadré sur Fnideq, avec une distance d'affichage assez grande pour la ville."""
    from mathutils import Euler
    for ecran in bpy.data.screens:
        for zone in ecran.areas:
            if zone.type != "VIEW_3D":
                continue
            for esp in zone.spaces:
                if esp.type == "VIEW_3D":
                    esp.clip_start = 10.0
                    esp.clip_end = 100000.0
                    esp.shading.type = "MATERIAL"
                    r3d = esp.region_3d
                    x0, x1, y0, y1 = EMPRISE_MAQUETTE
                    r3d.view_location = ((x0 + x1) / 2, (y0 + y1) / 2, 0)
                    r3d.view_distance = 26000
                    r3d.view_rotation = Euler((math.radians(62), 0, math.radians(32))).to_quaternion()
                    r3d.view_perspective = "PERSP"


def rendre(periode, nom):
    m = bpy.data.materials["Bâti nocturne"]
    m.node_tree.nodes["periode"].outputs[0].default_value = periode
    bpy.context.scene.render.filepath = str(SORTIE / nom)
    bpy.ops.render.render(write_still=True)
    print("rendu :", SORTIE / nom)


VUES = {  # (position caméra, cible), en mètres depuis le centre de Fnideq
    "centre": ((1100, -1500, 650), (-350, 350, 0)),
    "zaef": ((-300, 1000, 230), (-820, 1700, 60)),
    "frontiere": ((900, 1650, 330), (140, 2450, 10)),
    "haidara": ((-1700, -2600, 240), (-2340, -3330, 60)),
}


def rendre_maquette():
    """Vue d'ensemble de la maquette, de trois quarts."""
    x0, x1, y0, y1 = EMPRISE_MAQUETTE
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cam = bpy.data.objects["Caméra"]
    cible = bpy.data.objects["Cible"]
    cam.data.lens = 50
    cam.data.clip_start = 50.0         # vue lointaine : précision de profondeur suffisante
    cam.data.clip_end = 200000
    cible.location = (cx, cy, -250)
    # vue lointaine : les ombres du soleil, à cette distance, dessinent des bandes sur la mer
    soleils = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]
    for o in soleils:
        o.data.use_shadow = False
    for nom, pos in (("sud_est", (cx + 17000, cy - 17500, 8500)), ("sud_ouest", (cx - 17000, cy - 15000, 7000))):
        cam.location = pos
        bpy.context.scene.render.filepath = str(SORTIE / f"maquette_{nom}_{AMBIANCE}.png")
        bpy.ops.render.render(write_still=True)
    for o in soleils:
        o.data.use_shadow = True
    print("rendu : maquette")


def rendre_vues():
    cam = bpy.data.objects["Caméra"]
    cible = bpy.data.objects["Cible"]
    cam.data.lens = 28
    cam.data.clip_start = 2.0
    for nom, (pos, vise) in VUES.items():
        cam.location, cible.location = pos, vise
        bpy.context.scene.render.filepath = str(SORTIE / f"vue_{nom}_{AMBIANCE}.png")
        bpy.ops.render.render(write_still=True)
        print("rendu :", nom)


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    vider()
    terrain()
    batiments()
    batiments_completes()
    routes_et_frontiere()
    monde()
    camera()
    reglages_rendu()
    cadrer_vue()
    for ob in bpy.data.objects:
        ob.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=str(SORTIE / f"fnideq_{AMBIANCE}.blend"))
    if "--rendu" in args:
        if NUIT:
            rendre(0.0, "rendu_2018.png")
            rendre(1.0, "rendu_2025.png")
        else:
            rendre(0.0, "rendu_jour.png")
    if "--vues" in args:
        rendre_vues()
    if "--maquette" in args:
        rendre_maquette()


if __name__ == "__main__":
    main()
