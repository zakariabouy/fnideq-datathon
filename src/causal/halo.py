"""Test du halo de Sebta : Fnideq sans ses pixels proches de la frontière (D22).

Entrées : data/raw/viirs/viirs_pixels_traitees.csv (src.collect.viirs_pixels_gee, D21)
          data/processed/communes.geojson, indices de D15 (charger_elargi)
          reports/tables/sc_placebos_elargi.csv (placebos de D15)
Sorties : reports/tables/halo_effets.csv, halo_trajectoires.csv
          reports/figures/10_halo_sebta.png

Méthode (docs/DECISIONS.md, D22, fixée avant le calcul) :
1. Frontière avec Sebta : le segment GADM de 3,4 km entre deux sommets du contour
   de Fnideq, recalés sur le contour (tolérance 150 m).
2. Variantes de Fnideq : somme des radiances (négatifs à 0) d'un sous-ensemble de
   ses 159 pixels éclairés ; mois vide si plus de la moitié des pixels n'ont aucune
   observation ; indice de D7 (base 2014-2018) ; trimestres complets.
3. Contrôle synthétique de D15 (mêmes 20 donneuses, 2019T4). Les placebos de D15
   ne dépendent pas de Fnideq : ils sont relus, après avoir vérifié que la Fnideq
   de D15, réajustée ici, retrouve exactement son ratio RMSPE.

Usage (depuis la racine du repo) :
    python -m src.causal.halo
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from shapely.geometry import LineString, Point, box

from src.causal.controle_synthetique import (
    BLEU,
    DEBUT,
    GRIS,
    TEXTE,
    TEXTE_2,
    ajuster,
    charger_elargi,
    contexte,
    ecart_moyen,
    ecrire,
    fr,
    milieu_trimestre,
    phase,
    rmspe,
)
from src.causal.proximite import UTM, charger_pixels
from src.config import COMMUNES_GEOJSON, FIGURES_DIR, TABLES_DIR, ZONES_GEOJSON
from src.indicator.indice import indice_large

FRONTIERE_APPROX = [(-5.3764, 35.8833), (-5.3412, 35.8743)]  # extrémités du segment GADM
TOLERANCE_M = 150
SEUIL_SANS_OBS = 0.5
PIXEL_DEG = 15 / 3600
REFERENCE = "Fnideq (D15, contour pondéré)"
PRINCIPALE = "Sans la bande de 2 km"
# Variante -> pixels gardés, d'après la distance du centre du pixel à la frontière (m).
VARIANTES = {
    "Toute la commune (pixels)": lambda d: np.ones(len(d), dtype=bool),
    PRINCIPALE: lambda d: d > 2000,
    "Sans la bande de 1 km": lambda d: d > 1000,
    "Sans la bande de 3 km": lambda d: d > 3000,
    "Bande de 2 km seule": lambda d: d <= 2000,
}
PLACEBOS_D15 = TABLES_DIR / "sc_placebos_elargi.csv"
ECARTS_PLACEBOS_D15 = TABLES_DIR / "sc_placebos_ecarts_elargi.csv"
FIGURE = FIGURES_DIR / "10_halo_sebta.png"
ORANGE = "#eb6834"
FOND = "#fcfcfb"


def frontiere(fnideq: gpd.GeoSeries) -> LineString:
    """Segment GADM Fnideq-Sebta, extrémités recalées sur les sommets du contour (UTM)."""
    poly = fnideq.iloc[0]
    sommets = np.vstack([np.asarray(p.exterior.coords) for p in getattr(poly, "geoms", [poly])])
    points = gpd.GeoSeries([Point(xy) for xy in FRONTIERE_APPROX], crs=4326).to_crs(UTM)
    extremites = []
    for p in points:
        d = np.hypot(*(sommets - [p.x, p.y]).T)
        i = int(d.argmin())
        if d[i] > TOLERANCE_M:
            raise ValueError(f"Aucun sommet GADM à moins de {TOLERANCE_M} m de ({p.x:.0f}, {p.y:.0f})")
        print(f"Extrémité de la frontière recalée de {d[i]:.0f} m sur le contour GADM")
        extremites.append(sommets[i])
    ligne = LineString(extremites)
    print(f"Frontière Fnideq-Sebta (GADM) : {ligne.length / 1000:.2f} km")
    return ligne


def series_variantes(pts: gpd.GeoDataFrame, rad: pd.DataFrame, sans_obs: pd.DataFrame,
                     distance: np.ndarray) -> tuple[pd.DataFrame, dict[str, int]]:
    """Indice trimestriel (trimestres complets) de chaque variante, et son nombre de pixels."""
    lignes, n_pixels = [], {}
    for nom, selection in VARIANTES.items():
        pids = pts.loc[selection(distance), "pid"].to_numpy()
        n_pixels[nom] = len(pids)
        df = pd.DataFrame({"mois": pd.to_datetime(rad.index), "commune": nom,
                           "sol_masque": rad[pids].sum(axis=1).to_numpy(),
                           "part_sans_obs": sans_obs[pids].mean(axis=1).to_numpy()})
        df.loc[df["part_sans_obs"] > SEUIL_SANS_OBS, "sol_masque"] = np.nan
        lignes.append(df)
    large = indice_large(pd.concat(lignes, ignore_index=True))
    long = large.reset_index().melt(id_vars="mois", var_name="commune", value_name="indice")
    long["trimestre"] = long["mois"].dt.to_period("Q")
    trim = long.groupby(["commune", "trimestre"], as_index=False).agg(
        indice=("indice", "mean"), n_mois=("indice", "count"))
    trim = trim[trim["n_mois"] == 3].drop(columns="n_mois").assign(statut="variante_halo")
    return trim, n_pixels


def resultat(nom: str, traj: pd.DataFrame, plac: pd.DataFrame, n_pixels: int | None) -> dict:
    pre, post, ratio = rmspe(traj["ecart"], DEBUT)
    moyen = ecart_moyen(traj["ecart"], DEBUT)
    standardise = moyen / pre
    n_unites = len(plac) + 1
    rang = 1 + int((plac["ratio"] >= ratio).sum())
    rang_u = 1 + int((plac["ecart_standardise"] <= standardise).sum())
    apres = traj[traj.index >= DEBUT]
    ligne = {"variante": nom, "n_pixels": n_pixels, "rmspe_avant": pre, "ratio": ratio,
             "rang": rang, "p_valeur": rang / n_unites, "ecart_standardise": standardise,
             "rang_unilateral": rang_u, "p_unilateral": rang_u / n_unites, "n_unites": n_unites,
             "ecart_apres_pct": 100 * apres["ecart"].mean() / apres["synthetique"].mean()}
    par_phase = traj.assign(phase=traj.index.map(phase)).groupby("phase")[["ecart", "synthetique"]].mean()
    for i, (p, v) in enumerate(par_phase.iloc[1:].iterrows(), 2):
        ligne[f"ecart_phase{i}_pct"] = 100 * v["ecart"] / v["synthetique"]
    return ligne


def tracer(effets: pd.DataFrame, trajs: dict[str, pd.DataFrame], pts: gpd.GeoDataFrame,
           distance: np.ndarray, ligne_frontiere: LineString) -> None:
    fig = plt.figure(figsize=(11, 7.6), dpi=200)
    fig.patch.set_facecolor(FOND)
    grille = fig.add_gridspec(1, 2, width_ratios=[0.75, 1.45], left=0.03, right=0.97, top=0.86,
                              bottom=0.25, wspace=0.12)

    # Gauche : pixels de Fnideq selon leur distance à la frontière.
    carte = fig.add_subplot(grille[0])
    carte.set_facecolor(FOND)
    p4326 = pts.to_crs(4326)
    classes = np.select([distance <= 1000, distance <= 2000, distance <= 3000],
                        ["#0b4a8f", BLEU, "#8fb8ea"], "#e4e3df")
    carres = gpd.GeoSeries([box(x - PIXEL_DEG / 2, y - PIXEL_DEG / 2, x + PIXEL_DEG / 2, y + PIXEL_DEG / 2)
                            for x, y in zip(p4326["lon"], p4326["lat"])], crs=4326)
    carres.plot(ax=carte, color=classes, edgecolor=FOND, linewidth=0.4)
    gpd.read_file(COMMUNES_GEOJSON).query("commune == 'Fnideq'").boundary.plot(ax=carte, color=TEXTE_2, lw=0.6)
    gpd.GeoSeries([ligne_frontiere], crs=UTM).to_crs(4326).plot(ax=carte, color=ORANGE, lw=2.2)
    zaef = gpd.read_file(ZONES_GEOJSON).query("zone == 'ZAEF'")
    zaef.boundary.plot(ax=carte, color=TEXTE, lw=1)
    c = zaef.to_crs(UTM).centroid.to_crs(4326).iloc[0]
    carte.annotate("ZAEF", (c.x, c.y), xytext=(6, -2), textcoords="offset points", fontsize=7.5, color=TEXTE)
    carte.set_axis_off()
    carte.legend(handles=[Patch(color="#0b4a8f", label="1 km ou moins"), Patch(color=BLEU, label="1 à 2 km"),
                          Patch(color="#8fb8ea", label="2 à 3 km"), Patch(color="#e4e3df", label="Plus de 3 km"),
                          Patch(color=ORANGE, label="Frontière (GADM)")],
                 loc="lower left", bbox_to_anchor=(0, -0.16), fontsize=7, frameon=False, ncol=2)
    carte.set_title("Pixels de Fnideq selon leur distance\nà la frontière de Sebta", loc="left",
                    fontsize=8.5, color=TEXTE)

    # Droite : écart à la synthétique, variantes face aux placebos de D15.
    ax = fig.add_subplot(grille[1])
    ax.set_facecolor(FOND)
    contexte(ax)
    placebos = pd.read_csv(ECARTS_PLACEBOS_D15)
    x_p = milieu_trimestre(pd.PeriodIndex(placebos["trimestre"], freq="Q"))
    for i, col in enumerate(c for c in placebos.columns if c != "trimestre"):
        ax.plot(x_p, placebos[col], color=GRIS, lw=0.7, alpha=0.45, zorder=2,
                label="Placebos de D15 (20 donneuses)" if i == 0 else None)
    styles = {"Toute la commune (pixels)": (TEXTE_2, (0, (4, 2)), 1.6),
              PRINCIPALE: (BLEU, "-", 2.2), "Bande de 2 km seule": (ORANGE, "-", 1.6)}
    for nom, (couleur, style, lw) in styles.items():
        t = trajs[nom]
        x = milieu_trimestre(t.index)
        e = effets.set_index("variante").loc[nom]
        ax.plot(x, t["ecart"], color=couleur, ls=style, lw=lw, zorder=4,
                label=f"{nom} : {fr(e['ecart_apres_pct'], 0, True)} % après 2019T4, "
                      f"rangs {int(e['rang'])} et {int(e['rang_unilateral'])} sur {int(e['n_unites'])}")
    ax.axhline(0, color=TEXTE_2, lw=0.6, zorder=1)
    ax.set_ylabel("Observé − synthétique (points d'indice)", color=TEXTE_2, fontsize=8.5)
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.08), fontsize=7.5, frameon=False)
    fig.text(0.03, 0.955, "Halo de Sebta : le décrochage de Fnideq tient-il sans les pixels proches de la frontière ?",
             fontsize=11.5, fontweight="bold", color=TEXTE)
    fig.text(0.03, 0.925, "Contrôle synthétique de D15 (20 donneuses, début en 2019T4), refait sur des sous-ensembles "
             "des pixels de Fnideq. Rangs : ratio RMSPE, puis écart standardisé.", fontsize=8, color=TEXTE_2)
    fig.text(0.03, 0.01, "Sources : NOAA VIIRS (VCMSLCFG) ; frontière : GADM 4.1 ; ZAEF © contributeurs "
             "OpenStreetMap ; calculs de l'équipe (pysyncon).", fontsize=6.5, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    pts, rad, sans_obs = charger_pixels()
    fnideq = gpd.read_file(COMMUNES_GEOJSON).query("commune == 'Fnideq'").to_crs(UTM).geometry
    ligne_frontiere = frontiere(fnideq)
    pts = pts[pts["commune"] == "Fnideq"].reset_index(drop=True)
    distance = pts.distance(ligne_frontiere).to_numpy()
    variantes, n_pixels = series_variantes(pts, rad, sans_obs, distance)

    trim, donneuses = charger_elargi()
    plac = pd.read_csv(PLACEBOS_D15)
    officielle = plac[(plac["commune"] == "Fnideq") & (plac["type"] == "traitee")].iloc[0]
    plac = plac[plac["type"] == "placebo"]
    if sorted(plac["commune"]) != sorted(donneuses):
        raise ValueError("Les placebos de D15 ne correspondent pas aux donneuses chargées")

    # Contrôle : la Fnideq de D15, réajustée ici, retrouve son ratio publié.
    _, traj = ajuster(trim, "Fnideq", donneuses, DEBUT)
    trajs = {REFERENCE: traj}
    lignes = [resultat(REFERENCE, traj, plac, None)]
    if abs(lignes[0]["ratio"] - officielle["ratio"]) > 1e-3:
        raise AssertionError(f"Ratio de Fnideq {lignes[0]['ratio']:.4f} ≠ D15 {officielle['ratio']:.4f}")
    print(f"Contrôle : Fnideq de D15 réajustée, ratio {lignes[0]['ratio']:.4f} = D15 ({officielle['ratio']:.4f})")

    tout = pd.concat([trim, variantes], ignore_index=True)
    for nom in VARIANTES:
        if variantes.loc[variantes["commune"] == nom, "trimestre"].nunique() != trim["trimestre"].nunique():
            raise ValueError(f"{nom} : trimestres manquants")
        _, traj = ajuster(tout, nom, donneuses, DEBUT)
        trajs[nom] = traj
        lignes.append(resultat(nom, traj, plac, n_pixels[nom]))
        print(f"{nom} : ajusté ({n_pixels[nom]} pixels)")

    effets = pd.DataFrame(lignes)
    effets["n_pixels"] = effets["n_pixels"].astype("Int64")
    ecrire(effets.round(4), "halo_effets.csv")
    trajectoires = pd.concat([t.assign(variante=n).rename_axis("trimestre").reset_index()
                              for n, t in trajs.items()], ignore_index=True)
    trajectoires["trimestre"] = trajectoires["trimestre"].astype(str)
    ecrire(trajectoires[["variante", "trimestre", "observe", "synthetique", "ecart"]].round(4),
           "halo_trajectoires.csv")
    tracer(effets, trajs, pts, distance, ligne_frontiere)

    print("\nHalo de Sebta : contrôle synthétique de D15 sur des sous-ensembles des pixels de Fnideq")
    print(effets[["variante", "n_pixels", "ecart_apres_pct", "ecart_phase2_pct", "ecart_phase3_pct",
                  "ecart_phase4_pct", "rang", "p_valeur", "rang_unilateral", "p_unilateral"]]
          .round(3).to_string(index=False))
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
