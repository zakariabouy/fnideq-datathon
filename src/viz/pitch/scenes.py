"""Données des scènes d'aide à la lecture du pitch (D71), lues dans le dépôt, jamais inventées.

Six pages de presentation/ (grille.html, donneuses.html, confiance.html, limites.html, puis
instrument.html et filtres.html, D72) lisent ce fichier, en plus de presentation/donnees/recit/recit.json :

- grille    : l'indice mensuel de lumière de Fnideq (D7) et la médiane, mois par mois, des 20 villes
              côtières de D15 (data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv) ;
- jumelle   : les 20 villes de comparaison, leur poids dans la jumelle de Fnideq
              (reports/tables/sc_poids_elargi.csv) et un point par commune
              (data/processed/communes_centroides.csv) ;
- instrument : la période et le nombre de pixels de Fnideq (data/raw/viirs/viirs_mensuel_communes.csv),
              et trois faits sur le satellite déjà écrits dans le dépôt (docs/GUIDE_PROJET.md, D21, D59) ;
- filtres   : le nord de l'emprise de la maquette (Fnideq et Sebta), pixel par pixel, pour le dernier mois
              mesuré : radiance, nuits sans nuage, pixels gardés par le masque de D2
              (data/raw/viirs/viirs_pixels_maquette.csv), puis la somme et l'indice de Fnideq ce mois-là
              (data/processed/indice_mensuel.csv, D7) ; « coins » place la grille sur la maquette (D84) :
              les coins des pixels en mètres locaux, même projection et même origine que ville.py ;
- chiffres  : les chiffres des slides, relus par src.viz.slides.chiffres() dans reports/tables/.

Sortie : presentation/donnees/scenes/scenes.json. Usage : python -m src.viz.pitch.scenes
"""
from __future__ import annotations

import json

import pandas as pd
from pyproj import Transformer

from src.config import DATA_PROCESSED, DATA_RAW, INDICE_CSV, INDICE_ELARGI_CSV, ROOT, VIIRS_CSV
from src.viz import slides

TABLES = ROOT / "reports" / "tables"
SORTIE = ROOT / "presentation" / "donnees" / "scenes" / "scenes.json"
COMMUNE = "Fnideq"
REPLICATION = ["Nador", "Beni Ansar"]   # frontière de Melilla (D26), jamais donneuses
VIIRS_MAQUETTE = DATA_RAW / "viirs" / "viirs_pixels_maquette.csv"
# Faits sur le satellite déjà écrits dans le dépôt : docs/GUIDE_PROJET.md (« Le satellite et l'instrument ») et D21, D59 (pixel).
SATELLITE = {"nom": "Suomi NPP", "capteur": "VIIRS", "lancement": "fin 2011", "passage": "1 h 30", "pixel_m": [375, 463]}
REFERENCE = (2014, 2018)   # années de la base 100 (D7)
LAT_NORD = 35.79           # la scène des filtres montre le nord de l'emprise : Fnideq et Sebta
PAS = 15 / 3600            # un pixel VIIRS = 15 secondes d'arc (D1)
CRS, ORIGINE_LONLAT = "EPSG:32630", (-5.345, 35.85)   # repère de la maquette, comme src/viz/pitch/ville.py


def grille() -> dict:
    base = pd.read_csv(INDICE_CSV)
    f = base[base["commune"] == COMMUNE].sort_values("mois")
    don = pd.read_csv(INDICE_ELARGI_CSV)
    don = don[don["statut"] == "donneuse_elargie"]
    med = don.groupby("mois")["indice"].median().reindex(f["mois"])
    return {"mois": f["mois"].tolist(), "commune": [round(v, 1) for v in f["indice"]],
            "mediane": [round(v, 1) for v in med], "n_villes": int(don["commune"].nunique())}


def jumelle() -> dict:
    poids = pd.read_csv(TABLES / "sc_poids_elargi.csv")
    poids = poids[poids["traitee"] == COMMUNE]
    centres = pd.read_csv(DATA_PROCESSED / "communes_centroides.csv").set_index("commune")
    point = lambda nom: {"nom": nom, "lon": float(centres.loc[nom, "lon"]), "lat": float(centres.loc[nom, "lat"])}  # noqa: E731
    return {"villes": [point(r.donneuse) | {"poids": round(float(r.poids), 4)} for r in poids.itertuples()],
            "commune": point(COMMUNE), "replication": [point(n) for n in REPLICATION]}


def instrument() -> dict:
    f = pd.read_csv(VIIRS_CSV)
    f = f[f["commune"] == COMMUNE].sort_values("mois")
    return SATELLITE | {"mois_debut": f["mois"].iloc[0], "mois_fin": f["mois"].iloc[-1], "n_mois": int(f["mois"].nunique()),
                        "n_pixels": int(round(f["n_pix_total"].iloc[-1]))}


def filtres() -> dict:
    """Le dernier mois mesuré, pixel par pixel, sur le nord de l'emprise, et ce que D2 puis D7 en font pour Fnideq."""
    p = pd.read_csv(VIIRS_MAQUETTE)
    mois = p["mois"].max()
    lon0, lat0 = p["lon"].min(), p["lat"].min()
    n_col = int(round((p["lon"].max() - lon0) / PAS)) + 1
    p = p[(p["mois"] == mois) & (p["lat"] >= LAT_NORD)]
    ligne0 = int(round((p["lat"].min() - lat0) / PAS))
    col = ((p["lon"] - lon0) / PAS).round().astype(int)
    lig = ((p["lat"] - lat0) / PAS).round().astype(int) - ligne0   # 0 = sud
    zone = p["zone"].map({COMMUNE: 1, "Ceuta": 2}).fillna(0).astype(int)
    pixels = [[int(c), int(l), round(float(r), 2), int(n), int(z)]
              for c, l, r, n, z in zip(col, lig, p["avg_rad"], p["cf_cvg"], zone)]
    # Coins de la grille en mètres de la maquette (D84) : (n_lig + 1) lignes du sud au nord, (n_col + 1) points d'ouest en est.
    # Le pixel (colonne c, ligne l) a pour coins coins[l][c], coins[l][c + 1], coins[l + 1][c + 1], coins[l + 1][c].
    n_lig = int(lig.max()) + 1
    vers_utm = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    x0, y0 = vers_utm.transform(*ORIGINE_LONLAT)
    coins = []
    for i in range(n_lig + 1):
        xs, ys = vers_utm.transform([lon0 + (j - 0.5) * PAS for j in range(n_col + 1)], [lat0 + (ligne0 + i - 0.5) * PAS] * (n_col + 1))
        coins.append([[int(round(x - x0)), int(round(y - y0))] for x, y in zip(xs, ys)])

    v = pd.read_csv(VIIRS_CSV)
    v = v[v["commune"] == COMMUNE]
    ind = pd.read_csv(INDICE_CSV)
    ind = ind[ind["commune"] == COMMUNE].set_index("mois")
    ref = ind.loc[[f"{a}-{mois[5:]}" for a in range(REFERENCE[0], REFERENCE[1] + 1)], "sol_masque"]
    return {"mois": mois, "n_col": n_col, "n_lig": n_lig, "pixels": pixels, "coins": coins,
            "colonnes": ["colonne", "ligne (0 = sud)", "avg_rad", "cf_cvg", "zone (1 = Fnideq, 2 = Sebta, 0 = autre)"],
            "nuits": [int(p["cf_cvg"].min()), int(p["cf_cvg"].max())],
            "masque_sans_effet": bool((v["sol_brut"] - v["sol_masque"]).abs().max() < 1e-9),
            "part_sans_obs_max": round(float(v["part_sans_obs"].max()), 4),
            "somme": round(float(ind.loc[mois, "sol_masque"]), 1), "reference": round(float(ref.mean()), 1),
            "n_ref": int(len(ref)), "annees_ref": list(REFERENCE), "indice": round(float(ind.loc[mois, "indice"]), 1)}


def chiffres() -> dict:
    c = slides.chiffres()
    led_rb, led_ru, led_p, led_n = slides.rangs("elargi_fin-2022T3")
    nasa_rb, nasa_ru, nasa_p, nasa_n = slides.rangs("bm_gee_elargi")
    arrondi = lambda x: round(float(x), 4)  # noqa: E731
    return {
        "depuis_2019": arrondi(c["depuis_2019"]), "rang": c["rang_bi"], "n": c["n"], "p": c["p"],
        "avant_led": {"ecart": arrondi(slides.ecart_depuis_2019("elargi_fin-2022T3")), "rang": led_rb, "n": led_n},
        "nasa": {"ecart": arrondi(slides.ecart_depuis_2019("bm_gee_elargi")), "rang": nasa_rb, "n": nasa_n},
        "rupture": c["rupture"],
        "pib": c["pib_2019"],
        "depots": sorted(c["depots"], reverse=True),
        "activite": [c["kalman_pays"][COMMUNE], c["kalman_cote"]],
        "chomage": {"v2014": c["chom_2014"], "v2024": c["chom_2024"], "rang_2024": c["c24_rang"], "n_2024": c["c24_n"],
                    "rang_evolution": c["chom_rang"], "n_evolution": c["chom_n"]},
        "melilla": {k: v["ecart"] for k, v in c["melilla"].items()},
    }


def main() -> None:
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    scenes = {"grille": grille(), "jumelle": jumelle(), "instrument": instrument(), "filtres": filtres(), "chiffres": chiffres(),
              "sources": {"grille": "data/processed/indice_mensuel.csv, indice_mensuel_elargi.csv (D7, D15)",
                          "jumelle": "reports/tables/sc_poids_elargi.csv (D15) ; data/processed/communes_centroides.csv (D71)",
                          "instrument": "data/raw/viirs/viirs_mensuel_communes.csv (D1) ; docs/GUIDE_PROJET.md, D21, D59",
                          "filtres": "data/raw/viirs/viirs_pixels_maquette.csv (D1, D2, D59) ; data/processed/indice_mensuel.csv (D7) ; coins : grille de 15 secondes d'arc en UTM 30N, origine de la maquette (D84)",
                          "chiffres": "reports/tables/, relus par src.viz.slides.chiffres() (D67)"}}
    SORTIE.write_text(json.dumps(scenes, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{SORTIE} : {SORTIE.stat().st_size} octets")
    print(json.dumps(scenes["chiffres"], ensure_ascii=False))


if __name__ == "__main__":
    main()
