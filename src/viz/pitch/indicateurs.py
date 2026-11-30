"""Indicateurs de la maquette de nuit (D41) : lus dans les tables du dépôt, jamais recalculés.

Écrit presentation/donnees/prefecture/indicateurs.json, que lit Blender
(src/viz/pitch/blender_lumiere.py). Toutes les coordonnées sont en mètres, UTM 30N, centrées
sur l'origine de src.viz.pitch.ville. Aucun chiffre n'est écrit à la main :

- pixels : chaque pixel VIIRS éclairé de l'emprise (data/raw/viirs/viirs_pixels_maquette.csv,
  src.viz.pitch.lumiere_mesuree), son carré exact de 15″ projeté, et sa radiance moyenne de
  chaque année (moyenne des mois disponibles ; 2026 va jusqu'en septembre) ;
- variation 2018 → 2025 par pixel : rapport des deux moyennes annuelles ; non interprétable
  (« gris ») sous SEUIL_RAD_VARIATION en 2018 ;
- écart à la jumelle : reports/tables/sc_phases_elargi.csv (observé, synthétique, écart, par phase,
  D15), rang et p unilatéraux de reports/tables/carte_ecarts_communes.csv (D25) ;
- indice de Kalman : data/processed/indice_kalman.csv, `indice_activite`, mensuel (D19) ;
- Black Marble nuit par nuit, Fnideq, septembre à décembre 2019 : data/raw/blackmarble/
  blackmarble_quotidien.csv, nuits retenues avec la règle de D24 (SEUIL_VALIDE de
  src.causal.rupture_quotidienne) ; date de rupture et intervalle de
  reports/tables/rupture_quotidienne_resultats.csv (spécification « principale ») ;
- contours des communes (data/processed/communes.geojson), pour poser les indicateurs.

Usage : python -m src.viz.pitch.indicateurs
"""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from src.causal.rupture_quotidienne import SEUIL_VALIDE
from src.config import COMMUNES_GEOJSON, DATA_PROCESSED, DATA_RAW, ROOT
from src.viz.pitch import ville

TABLES = ROOT / "reports" / "tables"
COMMUNES = ["Fnideq", "M'diq", "Martil"]
SEUIL_RAD_VARIATION = 1.0          # nW/cm²/sr : sous ce niveau en 2018, le rapport n'a pas de sens
FENETRE_BM = ("2019-09-01", "2019-12-31")


def local(geom, x0, y0):
    return [[round(x - x0, 1), round(y - y0, 1)] for x, y in geom.exterior.coords[:-1]]


def main() -> None:
    ville.configurer("prefecture")
    x0, y0 = ville.origine_utm()
    out = {"sources": {}}

    # --- Pixels VIIRS ---
    p = pd.read_csv(DATA_RAW / "viirs" / "viirs_pixels_maquette.csv")
    p["avg_rad"] = p["avg_rad"].clip(lower=0)
    p["annee"] = p.mois.str[:4].astype(int)
    an = p.pivot_table(index=["zone", "lon", "lat"], columns="annee", values="avg_rad", aggfunc="mean").reset_index()
    annees = [int(c) for c in an.columns if isinstance(c, (int, np.integer))]
    d = ville.PIXEL_DEG / 2
    carres = gpd.GeoSeries([box(lo - d, la - d, lo + d, la + d) for lo, la in zip(an.lon, an.lat)], crs=4326).to_crs(ville.CRS)
    pixels = []
    for (_, r), g in zip(an.iterrows(), carres):
        rad = [None if pd.isna(r[a]) else round(float(r[a]), 3) for a in annees]
        r18, r25 = r[2018], r[2025]
        var = None if (pd.isna(r18) or pd.isna(r25) or r18 < SEUIL_RAD_VARIATION) else round(float(r25 / r18 - 1), 4)
        pixels.append({"zone": r.zone, "lon": round(float(r.lon), 6), "lat": round(float(r.lat), 6),
                       "carre": local(g, x0, y0), "rad": rad, "var_18_25": var})
    out["pixels"] = {"annees": annees, "liste": pixels, "seuil_variation": SEUIL_RAD_VARIATION,
                     "dernier_mois": p.mois.max()}
    out["sources"]["pixels"] = "data/raw/viirs/viirs_pixels_maquette.csv (NOAA VIIRS DNB VCMSLCFG, masque D2)"

    # --- Contours des communes ---
    co = gpd.read_file(COMMUNES_GEOJSON).to_crs(ville.CRS)
    co = co[co.commune.isin(COMMUNES)]
    contours = {}
    for c, g in zip(co.commune, co.geometry):
        poly = max(g.geoms, key=lambda q: q.area) if g.geom_type == "MultiPolygon" else g
        pt = g.representative_point()
        contours[c] = {"anneau": local(poly.simplify(15), x0, y0), "centre": [round(pt.x - x0, 1), round(pt.y - y0, 1)]}
    out["communes"] = contours

    # --- Écart à la jumelle (D15) ---
    ph = pd.read_csv(TABLES / "sc_phases_elargi.csv")
    rg = pd.read_csv(TABLES / "carte_ecarts_communes.csv")
    rg = rg[rg.mesure == "elargi"].set_index("commune")
    out["ecart"] = {c: {"phases": ph[ph.commune == c][["phase", "observe", "synthetique", "ecart_pct"]].to_dict("records"),
                        "rang": int(rg.loc[c, "rang_unilateral"]), "n": int(rg.loc[c, "n_unites"]),
                        "p": float(rg.loc[c, "p_unilateral"])} for c in COMMUNES}
    out["sources"]["ecart"] = "reports/tables/sc_phases_elargi.csv et carte_ecarts_communes.csv (D15, D25)"

    # --- Indice de Kalman (D19) ---
    k = pd.read_csv(DATA_PROCESSED / "indice_kalman.csv")
    k = k[k.commune.isin(COMMUNES)]
    out["kalman"] = {c: {"mois": g.mois.tolist(), "indice": g.indice_activite.round(2).tolist()} for c, g in k.groupby("commune")}
    out["sources"]["kalman"] = "data/processed/indice_kalman.csv, indice_activite (D19)"

    # --- Black Marble nuit par nuit (D24) ---
    bm = pd.read_csv(DATA_RAW / "blackmarble" / "blackmarble_quotidien.csv")
    bm = bm[(bm.commune == "Fnideq") & bm.date.between(*FENETRE_BM)]
    jours = pd.date_range(*FENETRE_BM, freq="D").strftime("%Y-%m-%d")
    valide = bm[(bm.part_valide >= SEUIL_VALIDE) & (bm.rad_moy > 0)].set_index("date").rad_moy
    ru = pd.read_csv(TABLES / "rupture_quotidienne_resultats.csv").set_index("specification").loc["principale"]
    out["blackmarble"] = {"jours": list(jours), "rad": [round(float(valide[j]), 3) if j in valide.index else None for j in jours],
                          "seuil_valide": SEUIL_VALIDE, "rupture": ru.date_rupture,
                          "ic90": [ru.ic90_debut, ru.ic90_fin]}
    out["sources"]["blackmarble"] = ("data/raw/blackmarble/blackmarble_quotidien.csv (VNP46A2, D24) ; "
                                     "reports/tables/rupture_quotidienne_resultats.csv")

    chemin = ville.SORTIE / "indicateurs.json"
    chemin.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    n_var = sum(x["var_18_25"] is not None for x in pixels)
    print(f"{len(pixels)} pixels ({n_var} avec une variation interprétable), années {annees[0]}–{annees[-1]}")
    print("écart phase 4 :", {c: out["ecart"][c]["phases"][-1]["ecart_pct"] for c in COMMUNES})
    print("Kalman :", {c: len(v["mois"]) for c, v in out["kalman"].items()}, "mois")
    print(f"Black Marble : {sum(v is not None for v in out['blackmarble']['rad'])} nuits valides sur {len(jours)}, "
          f"rupture {ru.date_rupture}")
    print("->", chemin)


if __name__ == "__main__":
    main()
