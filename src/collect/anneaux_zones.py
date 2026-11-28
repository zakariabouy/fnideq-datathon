"""Zones d'activités, anneaux de 0-1 km et 1-2 km, reste de Fnideq -> anneaux_zones.geojson.

Rôle : polygones de l'analyse B de D21 (docs/DECISIONS.md). Dynamic World
(src.collect.dynamicworld_gee --jeu zones) y mesure le bâti, trimestre par
trimestre, pour dater la construction des zones et de leurs abords.

Polygones produits (une ligne par polygone) :
- la zone elle-même (ZAEF, Haidara), contour de D13, non découpé ;
- l'anneau de 0 à 1 km autour de la zone, sans la zone ;
- l'anneau de 1 à 2 km ;
- le reste de Fnideq, à plus de 2 km des deux zones.
Les anneaux et le reste sont découpés dans la commune de Fnideq (GADM) : la mer
et Sebta en sont exclues. Les deux zones sont à 4,6 km l'une de l'autre, donc
leurs anneaux ne se chevauchent pas (vérifié par le script).

Le fichier est gitignoré, comme communes.geojson : il contient des contours GADM,
dont la licence interdit la redistribution.

Entrées : data/processed/communes.geojson, data/processed/zones_activites.geojson
Sortie  : data/processed/anneaux_zones.geojson

Usage (depuis la racine du repo) :
    python -m src.collect.anneaux_zones
"""
from __future__ import annotations

import geopandas as gpd
from shapely.ops import unary_union

from src.config import ANNEAUX_GEOJSON, COMMUNES_GEOJSON, ZONES_GEOJSON

UTM = 32630  # UTM 30 N, en mètres
RAYONS_M = (1000, 2000)


def construire() -> gpd.GeoDataFrame:
    fnideq = gpd.read_file(COMMUNES_GEOJSON).query("commune == 'Fnideq'").to_crs(UTM).geometry.iloc[0]
    zones = gpd.read_file(ZONES_GEOJSON).to_crs(UTM)
    lignes = []
    for _, z in zones.iterrows():
        lignes.append({"gid_4": z["zone"], "commune": f"{z['zone']} : zone", "statut": "zone",
                       "zone": z["zone"], "validee": bool(z["validee"]), "geometry": z.geometry})
        interieur, debut = z.geometry, 0
        for rayon in RAYONS_M:
            anneau = z.geometry.buffer(rayon).difference(interieur).intersection(fnideq)
            nom = f"{debut // 1000}-{rayon // 1000} km"
            lignes.append({"gid_4": f"{z['zone']}_{nom.replace(' ', '')}",
                           "commune": f"{z['zone']} : anneau {nom}", "statut": f"anneau_{rayon // 1000}km",
                           "zone": z["zone"], "validee": bool(z["validee"]), "geometry": anneau})
            interieur, debut = z.geometry.buffer(rayon), rayon
    reste = fnideq.difference(unary_union([g.buffer(RAYONS_M[-1]) for g in zones.geometry]))
    lignes.append({"gid_4": "Fnideq_reste", "commune": "Fnideq : reste (> 2 km des zones)",
                   "statut": "reste", "zone": "", "validee": True, "geometry": reste})
    gdf = gpd.GeoDataFrame(lignes, crs=UTM)

    # Contrôle : les anneaux des deux zones ne se chevauchent pas.
    anneaux = gdf[gdf["statut"].str.startswith("anneau")]
    for z1, z2 in [tuple(zones["zone"])]:
        a1 = unary_union(anneaux.loc[anneaux["zone"] == z1, "geometry"])
        a2 = unary_union(anneaux.loc[anneaux["zone"] == z2, "geometry"])
        if a1.intersection(a2).area > 1:
            raise ValueError(f"Les anneaux de {z1} et {z2} se chevauchent")
    gdf["surface_ha"] = (gdf.geometry.area / 1e4).round(1)
    return gdf.to_crs(4326)


def main() -> None:
    gdf = construire()
    ANNEAUX_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(ANNEAUX_GEOJSON, driver="GeoJSON")
    print(gdf[["gid_4", "commune", "statut", "validee", "surface_ha"]].to_string(index=False))
    print(f"\n{len(gdf)} polygones -> {ANNEAUX_GEOJSON}")


if __name__ == "__main__":
    main()
