"""Données du récit 3D du pitch (presentation/index.html), lues dans le dépôt, jamais inventées (D59, D61).

Prépare, pour le navigateur, à partir des couches mesurées de la maquette de nuit
(src.viz.pitch.ville --emprise prefecture, src.viz.pitch.lumiere_mesuree, src.viz.pitch.indicateurs)
et des tables de résultats (reports/tables) :

- relief.bin : altitudes Copernicus DEM 2024 (D58), une maille sur PAS_RELIEF, en décimètres (Int16) ;
- batiments.json : chaque empreinte Overture, sa hauteur (OSM ou GHSL brut, D59), sa zone et l'indice
  de son pixel VIIRS éclairé dans indicateurs.json (−1 : hors des pixels éclairés, éteint) ;
- recit.json : tout le reste. Pixels VIIRS (centre, taille, radiance annuelle), écart à la jumelle,
  Kalman, Black Marble, trajectoires et placebos du contrôle synthétique, spécifications de robustesse,
  chiffres du récit, contours (frontière, communes, zones d'activités) et sources.

Sortie : presentation/donnees/recit/. Usage : python -m src.viz.pitch.recit
"""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd

from src.config import DATA_PROCESSED, ROOT
from src.viz.pitch import ville

TABLES = ROOT / "reports" / "tables"
SORTIE = ROOT / "presentation" / "donnees" / "recit"
PAS_RELIEF = 2                      # une maille sur deux : 40 m
ZONES = {"Ceuta": 1}                # code de zone pour le navigateur ; 0 = Maroc
SPECS = [  # fichier sc_phases_<suffixe>, libellé, décision
    ("elargi", "Principal : 20 donneuses côtières", "D15"),
    ("elargi_sans-mois-6", "Sans les mois de juin", "D28"),
    ("elargi_sans-mois-6-7-8-9", "Sans l'été", "D28"),
    ("elargi_fin-2026T2", "Arrêté en juin 2026", "D28"),
    ("elargi_fin-2022T3", "Arrêté avant les LED (2022T3)", "D32"),
    ("bm_gee_elargi", "Black Marble masqué (NASA)", "D33"),
    ("kalman_elargi", "Kalman, donneuses de tout le pays", "D34"),
    ("bam_depots", "Dépôts bancaires, villes côtières", "D16"),
    ("bam_depots_elargi", "Dépôts bancaires, tout le pays", "D27"),
]


def phase4(fichier: str, commune: str = "Fnideq") -> float:
    t = pd.read_csv(TABLES / fichier)
    return float(t[(t.commune == commune) & t.phase.str.startswith("4")].ecart_pct.iloc[0])


def traitee(fichier: str, commune: str = "Fnideq") -> pd.Series:
    t = pd.read_csv(TABLES / fichier)
    return t[(t.commune == commune) & (t.type == "traitee")].iloc[0]


def chiffres() -> dict:
    halo = pd.read_csv(TABLES / "halo_effets.csv")
    pib = pd.read_csv(TABLES / "equivalent_pib.csv")
    ru = pd.read_csv(TABLES / "rupture_quotidienne_resultats.csv").set_index("specification").loc["principale"]
    h4 = pd.read_csv(TABLES / "h4_pauvrete_population.csv")
    ook = pd.read_csv(TABLES / "presence_ookla_ecarts.csv")
    ce = pd.read_csv(TABLES / "carte_ecarts_communes.csv")
    c = {"communes": {}}
    for com in ("Fnideq", "M'diq", "Martil"):
        r = traitee("sc_placebos_elargi.csv", com)
        c["communes"][com] = {"phase4": phase4("sc_phases_elargi.csv", com), "rang": int(r.rang_unilateral),
                              "p": float(r.p_unilateral)}
    c["n_unites"] = int(ce[ce.mesure == "elargi"].n_unites.iloc[0])
    noms = {"elargi": "Lumière (D15)", "bam_depots": "Dépôts bancaires (D16)", "kalman": "Kalman (D19)"}
    c["mesures"] = {com: [{"mesure": lib, "ecart": float(r.ecart_phase4_pct), "rang": int(r.rang_unilateral),
                           "n": int(r.n_unites), "p": float(r.p_unilateral)}
                          for m, lib in noms.items() for r in ce[(ce.mesure == m) & (ce.commune == com)].itertuples()]
                    for com in ("Fnideq", "M'diq", "Martil")}
    c["depuis_2019"] = float(halo.iloc[0].ecart_apres_pct)
    c["sans_halo"] = float(halo[halo.variante.str.contains("2 km")].ecart_apres_pct.iloc[0])
    led = pd.read_csv(TABLES / "sc_placebos_elargi_fin-2022T3.csv")
    r = led[(led.commune == "Fnideq") & (led.type == "traitee")].iloc[0]
    c["avant_led"] = {"rang": int(r.rang_unilateral), "n": int((led.type == "placebo").sum()) + 1}
    c["kalman_national"] = phase4("sc_phases_kalman_elargi.csv")
    c["depots"] = [phase4("sc_phases_bam_depots_elargi.csv"), phase4("sc_phases_bam_depots.csv")]
    f = pib[(pib.commune == "Fnideq") & pib.periode.str.startswith("depuis 2019")].iloc[0]
    c["pib"] = [float(f.equivalent_pib_eps_0262_pct), float(f.equivalent_pib_eps_036_pct)]
    c["rupture"] = {"date": ru.date_rupture, "ic90": [ru.ic90_debut, ru.ic90_fin]}
    pv = h4[(h4.groupe == "elargi") & (h4.variable == "var_pauvrete_pct") & (h4.commune == "Fnideq")].iloc[0]
    c["pauvrete"] = {"valeur": float(pv.valeur), "rang": int(pv.rang), "n": int(pv.n_unites)}
    o = ook[(ook.mesure == "devices") & (ook.commune == "Fnideq") & ook.phase.str.startswith("4")].iloc[0]
    c["ookla"] = {"valeur": float(o.ecart_pct), "rang": int(o.rang), "n": int(o.n_unites)}
    m = pd.read_csv(TABLES / "melilla_effets.csv")
    m = m[(m.indicateur == "lumieres") & (m.date == "principale")]
    c["melilla"] = {r.commune: {"ecart": float(r.ecart_apres_pct), "rang": int(r.rang_unilateral),
                                "n": int(r.n_unites)} for r in m.itertuples()}
    return c


def trajectoires() -> dict:
    tr = pd.read_csv(TABLES / "sc_trajectoires_elargi.csv")
    out = {"trimestres": tr[tr.commune == "Fnideq"].trimestre.tolist(), "communes": {}}
    for c, g in tr.groupby("commune"):
        out["communes"][c] = {"observe": g.observe.round(2).tolist(), "synthetique": g.synthetique.round(2).tolist(),
                              "ecart": g.ecart.round(2).tolist()}
    f = tr[tr.commune == "Fnideq"]
    out["debut_phases"] = f.groupby(f.phase.str[0]).trimestre.min().to_dict()
    out["noms_phases"] = f.groupby(f.phase.str[0]).phase.first().to_dict()
    pe = pd.read_csv(TABLES / "sc_placebos_ecarts_elargi.csv")
    out["placebos"] = {c: pe[c].round(2).tolist() for c in pe.columns if c != "trimestre"}
    pl = pd.read_csv(TABLES / "sc_placebos_elargi.csv")
    pl = pl[pl.type.isin(["traitee", "placebo"])]
    out["ratios"] = {r.commune: round(float(r.ratio), 2) for r in pl.itertuples()}
    return out


def robustesse() -> list[dict]:
    lignes = []
    for suffixe, libelle, d in SPECS:
        ph = pd.read_csv(TABLES / f"sc_phases_{suffixe}.csv")
        f = ph[(ph.commune == "Fnideq") & ph.phase.str.startswith("4")]
        if f.empty:
            f = ph[ph.commune == "Fnideq"].tail(1)
        pl = pd.read_csv(TABLES / f"sc_placebos_{suffixe}.csv")
        r = pl[(pl.commune == "Fnideq") & (pl.type == "traitee")].iloc[0]
        lignes.append({"spec": libelle, "decision": d, "ecart": round(float(f.ecart_pct.iloc[0]), 2),
                       "phase": f.phase.iloc[0], "rang": int(r.rang_unilateral),
                       "n": int((pl.type == "placebo").sum()) + 1, "p": round(float(r.p_unilateral), 4),
                       "source": f"reports/tables/sc_phases_{suffixe}.csv"})
    return lignes


def main() -> None:
    ville.configurer("prefecture")
    SORTIE.mkdir(parents=True, exist_ok=True)
    x0, y0 = ville.origine_utm()
    ind = json.loads((ville.SORTIE / "indicateurs.json").read_text(encoding="utf-8"))

    # --- Relief ---
    z = np.load(ville.SORTIE / "relief.npy")[::PAS_RELIEF, ::PAS_RELIEF]
    meta_r = json.loads((ville.SORTIE / "relief.json").read_text(encoding="utf-8"))
    (SORTIE / "relief.bin").write_bytes(np.round(z * 10).astype("<i2").tobytes())
    relief = {"colonnes": int(z.shape[1]), "lignes": int(z.shape[0]), "pas_m": meta_r["pas_m"] * PAS_RELIEF,
              "x_min": meta_r["x_min"], "y_max": meta_r["y_max"], "unite": "décimètres", "source": meta_r["source"]}
    sol = json.loads((ville.SORTIE / "sol.json").read_text(encoding="utf-8"))

    # --- Pixels VIIRS : centre et taille en mètres locaux ---
    pixels = []
    for p in ind["pixels"]["liste"]:
        xs, ys = [q[0] for q in p["carre"]], [q[1] for q in p["carre"]]
        pixels.append({"x": round(sum(xs) / 4, 1), "y": round(sum(ys) / 4, 1),
                       "l": round(max(xs) - min(xs), 1), "h": round(max(ys) - min(ys), 1),
                       "z": p["zone"], "rad": p["rad"], "var": p["var_18_25"]})
    index_pixel = {f"{p['lon']:.6f},{p['lat']:.6f}": i for i, p in enumerate(ind["pixels"]["liste"])}

    # --- Bâtiments : anneau en décimètres, hauteur en décimètres, pixel, zone ---
    bat = json.loads((ville.SORTIE / "batiments.json").read_text(encoding="utf-8"))
    if not bat.get("mesure_seule"):
        raise SystemExit("batiments.json doit venir de ville.py --emprise prefecture (D59)")
    lonlat = json.loads((ville.SORTIE / "lumiere_pixels.json").read_text(encoding="utf-8"))["lonlat"]
    sortie, eteints = [], 0
    for b in bat["batiments"]:
        k = index_pixel.get("{:.6f},{:.6f}".format(*lonlat[str(b["p"])])) if b["p"] >= 0 else None
        eteints += k is None
        anneau = [int(round(v * 10)) for q in b["a"] for v in q]
        sortie.append([ZONES.get(b["z"], 0), int(round(b["h"] * 10)), -1 if k is None else k, anneau])
    (SORTIE / "batiments.json").write_text(json.dumps({"b": sortie, "source": bat["source"]}, separators=(",", ":")),
                                           encoding="utf-8")

    # --- Contours : frontière, zones d'activités ---
    front = json.loads((ville.SORTIE / "frontiere.json").read_text(encoding="utf-8"))
    za = gpd.read_file(DATA_PROCESSED / "zones_activites.geojson").to_crs(ville.CRS)
    zones = []
    for _, r in za.iterrows():
        g = r.geometry
        poly = max(g.geoms, key=lambda q: q.area) if g.geom_type == "MultiPolygon" else g
        zones.append({"nom": r["zone"], "nom_long": r["nom"], "validee": bool(r["validee"]),
                      "anneau": [[round(x - x0, 1), round(y - y0, 1)] for x, y in poly.exterior.coords[:-1]]})

    recit = {
        "relief": relief, "sol": {k: sol[k] for k in ("largeur", "hauteur", "pas_m", "x_min", "y_max")},
        "annees": ind["pixels"]["annees"], "pixels": pixels, "seuil_variation": ind["pixels"]["seuil_variation"],
        "communes": ind["communes"], "ecart": ind["ecart"], "kalman": ind["kalman"], "blackmarble": ind["blackmarble"],
        "frontiere": front["lignes"], "zones": zones,
        "trajectoires": trajectoires(), "robustesse": robustesse(), "chiffres": chiffres(),
        "sources": {**ind["sources"], "batiments": bat["source"], "relief": relief["source"],
                    "trajectoires": "reports/tables/sc_trajectoires_elargi.csv, sc_placebos_ecarts_elargi.csv (D15)"},
    }
    (SORTIE / "recit.json").write_text(json.dumps(recit, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"relief {z.shape[1]} x {z.shape[0]} ; {len(sortie)} bâtiments ({eteints} hors des pixels éclairés) ; "
          f"{len(pixels)} pixels ; zones {[z['nom'] for z in zones]}")
    print("chiffres :", json.dumps(recit["chiffres"], ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
