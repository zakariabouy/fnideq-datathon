"""Données des scènes d'aide à la lecture du pitch (D71), lues dans le dépôt, jamais inventées.

Quatre pages de presentation/ (grille.html, donneuses.html, confiance.html, limites.html) lisent
ce fichier, en plus de presentation/donnees/recit/recit.json :

- grille    : l'indice mensuel de lumière de Fnideq (D7) et la médiane, mois par mois, des 20 villes
              côtières de D15 (data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv) ;
- jumelle   : les 20 villes de comparaison, leur poids dans la jumelle de Fnideq
              (reports/tables/sc_poids_elargi.csv) et un point par commune
              (data/processed/communes_centroides.csv) ;
- chiffres  : les chiffres des slides, relus par src.viz.slides.chiffres() dans reports/tables/.

Sortie : presentation/donnees/scenes/scenes.json. Usage : python -m src.viz.pitch.scenes
"""
from __future__ import annotations

import json

import pandas as pd

from src.config import DATA_PROCESSED, INDICE_CSV, INDICE_ELARGI_CSV, ROOT
from src.viz import slides

TABLES = ROOT / "reports" / "tables"
SORTIE = ROOT / "presentation" / "donnees" / "scenes" / "scenes.json"
COMMUNE = "Fnideq"
REPLICATION = ["Nador", "Beni Ansar"]   # frontière de Melilla (D26), jamais donneuses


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
    scenes = {"grille": grille(), "jumelle": jumelle(), "chiffres": chiffres(),
              "sources": {"grille": "data/processed/indice_mensuel.csv, indice_mensuel_elargi.csv (D7, D15)",
                          "jumelle": "reports/tables/sc_poids_elargi.csv (D15) ; data/processed/communes_centroides.csv (D71)",
                          "chiffres": "reports/tables/, relus par src.viz.slides.chiffres() (D67)"}}
    SORTIE.write_text(json.dumps(scenes, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{SORTIE} : {SORTIE.stat().st_size} octets")
    print(json.dumps(scenes["chiffres"], ensure_ascii=False))


if __name__ == "__main__":
    main()
