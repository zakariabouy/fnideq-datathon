"""Donneuses élargies : application de la règle de sélection fixée en D15.

Pourquoi : avec 15 donneuses, la p-valeur des placebos ne peut pas descendre
sous 1/16 = 0,0625 (D8). Il en faut au moins 20 pour passer sous 0,05.
La règle a été écrite et commitée avant toute extraction de lumière pour les
nouvelles communes (docs/DECISIONS.md, D15). Elle n'utilise que la géographie
(GADM) et le recensement 2014 (HCP), jamais l'indice.

Règle, appliquée aux 1 515 communes de GADM 4.1 :
1. Littorale : à moins de 1 km du trait de côte. Trait de côte = pourtour de
   GADM, de l'embouchure de l'oued Kiss (Saïdia) au point le plus au sud-ouest
   de GADM, ce qui laisse de côté la frontière algérienne et la limite sud.
2. Hors zone du choc et des frontières terrestres : provinces GADM (découpage
   de 2009) de Tétouan (qui inclut M'diq-Fnideq), Fahs-Anjra, Nador (qui
   inclut Driouch) et Berkane-Taourirt exclues.
3. Commune urbaine (municipalité) au RGPH 2014, comme les communes traitées.
4. Population légale 2014 dans la fourchette des 15 donneuses de D4
   (de Mirleft à El Jadida). Un arrondissement ou une ancienne commune
   fusionnée prend la population de sa ville.
5. Série de lumière complète (aucun mois vide de 2014-01 à 2026-09) : vérifié
   plus tard, dans src.causal.controle_synthetique, car il faut la lumière.

Entrées : GADM (src.collect.boundaries), data/raw/hcp/population_legale_rgph2014.xlsx,
          config/correspondance_hcp_littoral.csv (codes HCP des communes littorales),
          data/processed/hcp_communes.csv (fourchette de taille des donneuses de D4)
Sorties : data/processed/selection_donneuses.csv : les communes à moins de 1 km de
          la côte, critère par critère (versionné : pas de géométrie)
          data/processed/communes_elargi.geojson : contours des communes retenues,
          pour Earth Engine (gitignoré : licence GADM)

Usage (depuis la racine du repo) :
    python -m src.collect.donneuses_elargies
"""
from __future__ import annotations

import sys

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from src.collect.boundaries import charger_gadm, telecharger_gadm
from src.collect.hcp import ligne_unique, lire_population_2014
from src.config import (
    COMMUNES_CSV,
    COMMUNES_ELARGI_GEOJSON,
    CORRESPONDANCE_LITTORAL_CSV,
    HCP_CSV,
    SELECTION_CSV,
)

DISTANCE_MAX_KM = 1.0
# Extrémités du trait de côte sur le pourtour de GADM (lon, lat).
EMBOUCHURE_KISS = (-2.2149, 35.0946)   # frontière algérienne, à Saïdia
SUD_OUEST_GADM = (-13.1679, 27.6701)   # point le plus au sud-ouest de GADM
RABAT = (-6.84, 34.02)                 # sert à reconnaître l'arc côtier
PROVINCES_EXCLUES = {
    "Tétouan": "zone du choc (Tétouan et M'diq-Fnideq, frontière de Sebta)",
    "FahsAnjra": "frontière de Sebta",
    "Nador": "frontière de Melilla (inclut Driouch)",
    "BerkaneTaourirt": "frontière algérienne",
}
STATUT = "donneuse_elargie"
UTM = 32630  # UTM 30N : distorsion < 1,5 % jusqu'au sud de GADM, sans effet sur un seuil de 1 km


def trait_de_cote(gadm_utm: gpd.GeoDataFrame) -> LineString:
    """Arc côtier du pourtour national, en UTM 30N."""
    # Le tampon aller-retour de 50 m bouche les micro-trous entre polygones voisins.
    nation = unary_union(gadm_utm.geometry.buffer(50)).buffer(-50)
    continent = max(getattr(nation, "geoms", [nation]), key=lambda p: p.area)
    anneau = np.asarray(continent.exterior.coords)

    def utm(lon_lat: tuple[float, float]) -> Point:
        return gpd.GeoSeries([Point(*lon_lat)], crs=4326).to_crs(UTM).iloc[0]

    def plus_proche(lon_lat: tuple[float, float]) -> int:
        p = np.asarray(utm(lon_lat).coords[0])
        return int(np.argmin(((anneau - p) ** 2).sum(axis=1)))

    i, j = sorted([plus_proche(EMBOUCHURE_KISS), plus_proche(SUD_OUEST_GADM)])
    arcs = [LineString(anneau[i:j + 1]), LineString(np.vstack([anneau[j:], anneau[1:i + 1]]))]
    return min(arcs, key=lambda arc: arc.distance(utm(RABAT)))


def fourchette_d4() -> tuple[int, int]:
    """Population 2014 minimale et maximale des 15 donneuses de D4."""
    hcp = pd.read_csv(HCP_CSV)
    pop = hcp.loc[hcp["statut"] == "donneuse", "population_2014"]
    if len(pop) != 15:
        sys.exit(f"{len(pop)} donneuses dans {HCP_CSV}, 15 attendues (D4).")
    return int(pop.min()), int(pop.max())


def main() -> None:
    telecharger_gadm()
    gadm = charger_gadm().to_crs(UTM)
    gadm["geometry"] = gadm.geometry.buffer(0)
    cote = trait_de_cote(gadm)
    gadm["dist_cote_km"] = gadm.geometry.distance(cote) / 1000

    # Critère 1 : littorale.
    sel = gadm[gadm["dist_cote_km"] <= DISTANCE_MAX_KM].copy()
    # Critère 2 : hors zone du choc et des frontières terrestres.
    sel["c2_hors_zone"] = ~sel["NAME_2"].isin(PROVINCES_EXCLUES)

    # Population et statut au RGPH 2014, par la correspondance vérifiée à la main.
    corr = pd.read_csv(CORRESPONDANCE_LITTORAL_CSV).set_index("gid_4")
    manquantes = set(sel.loc[sel["c2_hors_zone"], "GID_4"]) - set(corr.index)
    if manquantes:
        sys.exit(f"Communes littorales sans code HCP dans {CORRESPONDANCE_LITTORAL_CSV} : "
                 f"{sorted(manquantes)}")
    pop14 = lire_population_2014()
    noms_d4 = pd.read_csv(COMMUNES_CSV).set_index("gid_4")
    donneuses_d4 = set(noms_d4.index[noms_d4["statut"] == "donneuse"])

    lignes = []
    for c in sel.itertuples():
        ligne = {"gid_4": c.GID_4, "nom_gadm": c.NAME_4, "province_gadm": c.NAME_2,
                 "region_gadm": c.NAME_1, "dist_cote_km": round(c.dist_cote_km, 2),
                 "donneuse_d4": c.GID_4 in donneuses_d4, "c2_hors_zone": c.c2_hors_zone}
        if c.GID_4 in corr.index:
            k = corr.loc[c.GID_4]
            hcp = ligne_unique(pop14, int(k["code_pop_2014"]), k["nom_hcp"], "RGPH 2014")
            ville = str(k["verification"]).startswith("partie de la commune")
            ligne |= {"commune": k["commune"], "nom_hcp": k["nom_hcp"],
                      "code_hcp_2014": int(k["code_pop_2014"]),
                      "population_2014": int(hcp["population"]),
                      "c3_urbaine": ville or "(mun.)" in str(hcp["nom"]).lower()}
        else:
            ligne["commune"] = noms_d4["commune"].get(c.GID_4, c.NAME_4)
        lignes.append(ligne)
    t = pd.DataFrame(lignes)

    # Critères 3 et 4.
    mini, maxi = fourchette_d4()
    t["c3_urbaine"] = t["c3_urbaine"].astype("boolean")
    t["c4_taille"] = t["population_2014"].between(mini, maxi).astype("boolean")
    t.loc[t["population_2014"].isna(), "c4_taille"] = pd.NA
    t["retenue"] = (t["c2_hors_zone"] & t["c3_urbaine"].fillna(False)
                    & t["c4_taille"].fillna(False)).astype(bool)
    motifs = np.select(
        [~t["c2_hors_zone"], ~t["c3_urbaine"].fillna(True), ~t["c4_taille"].fillna(True)],
        ["2. province exclue : " + t["province_gadm"].map(PROVINCES_EXCLUES).fillna(""),
         "3. commune rurale au RGPH 2014",
         "4. population 2014 hors de la fourchette"],
        default="",
    )
    t["motif_exclusion"] = motifs
    colonnes = ["gid_4", "commune", "nom_gadm", "province_gadm", "region_gadm", "dist_cote_km",
                "nom_hcp", "code_hcp_2014", "population_2014", "donneuse_d4",
                "c2_hors_zone", "c3_urbaine", "c4_taille", "retenue", "motif_exclusion"]
    t = t[colonnes].sort_values(["retenue", "region_gadm", "province_gadm", "commune"],
                                ascending=[False, True, True, True])
    t["code_hcp_2014"] = t["code_hcp_2014"].astype("Int64")
    t["population_2014"] = t["population_2014"].astype("Int64")

    retenues = t[t["retenue"]]
    if retenues["commune"].duplicated().any():
        sys.exit(f"Noms en double parmi les retenues : {retenues['commune'][retenues['commune'].duplicated()]}")
    SELECTION_CSV.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(SELECTION_CSV, index=False, encoding="utf-8", lineterminator="\n")

    contours = gadm[["GID_4", "geometry"]].merge(
        retenues[["gid_4", "commune"]], left_on="GID_4", right_on="gid_4")
    contours = contours.drop(columns="GID_4").assign(statut=STATUT).to_crs(4326)
    contours[["gid_4", "commune", "statut", "geometry"]].to_file(COMMUNES_ELARGI_GEOJSON, driver="GeoJSON")

    # Résumé console.
    print(f"Critère 1, à moins de {DISTANCE_MAX_KM:g} km de la côte : {len(t)} communes")
    print(f"Critère 2, hors zone du choc et frontières terrestres : {int(t['c2_hors_zone'].sum())}")
    print(f"Critère 3, urbaines au RGPH 2014 : {int((t['c2_hors_zone'] & t['c3_urbaine'].fillna(False)).sum())}")
    fourchette = f"{mini:,} à {maxi:,}".replace(",", " ")
    print(f"Critère 4, population 2014 de {fourchette} (donneuses de D4) : {len(retenues)} retenues")
    print(f"\nDonneuses élargies ({len(retenues)}, avant le critère 5) :")
    print(retenues[["commune", "province_gadm", "population_2014", "donneuse_d4"]]
          .to_string(index=False))
    sorties = t[t["donneuse_d4"] & ~t["retenue"]]
    absentes = donneuses_d4 - set(t["gid_4"])
    print("\nDonneuses de D4 non retenues :")
    for r in sorties.itertuples():
        print(f"  {r.commune} : {r.motif_exclusion}")
    for gid in sorted(absentes):
        print(f"  {noms_d4.loc[gid, 'commune']} : à plus de {DISTANCE_MAX_KM:g} km de la côte")
    print(f"\n-> {SELECTION_CSV}\n-> {COMMUNES_ELARGI_GEOJSON}")


if __name__ == "__main__":
    main()
