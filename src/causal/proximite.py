"""Zones d'activités de Fnideq : bâti des zones et lumière selon la distance aux zones (D21, B et C).

Entrées : data/raw/dynamicworld/dynamicworld_mensuel_zones.csv (src.collect.dynamicworld_gee --jeu zones)
          data/raw/viirs/viirs_pixels_traitees.csv (src.collect.viirs_pixels_gee)
          data/processed/zones_activites.geojson (D13)
Sorties : reports/tables/proximite_bati_zones.csv          (B)
          reports/tables/proximite_effets.csv              (C, vraies zones)
          reports/tables/proximite_placebos.csv            (C, fausses zones)
          reports/tables/proximite_ecarts_annuels.csv      (C, pour la figure et le tableau de bord)
          reports/figures/08_bati_zones_fnideq.png
          reports/figures/09_lumiere_distance_zones.png

B (descriptif) : part du bâti par trimestre dans chaque zone, ses anneaux de
0-1 km et 1-2 km et le reste de Fnideq. Mois avec part_observee < 0,5 mis à vide.

C (test, règle fixée dans docs/DECISIONS.md, D21, avant le calcul) :
- pixels VIIRS éclairés (D2), avg_rad négatif mis à 0 ;
- bande « proche » d'une zone : pixels de sa commune à 1 km ou moins du contour ;
  bande « loin » : pixels de sa commune à plus de 2 km, sans ceux à 1 km ou moins
  de l'autre zone ;
- série d'une bande : somme des radiances, mois vide si plus de la moitié de ses
  pixels n'ont aucune observation, puis indice de D7 (base 2014-2018) ;
- G = [moyenne de ln(indice proche) − ln(indice loin)] après − [même] avant ;
- placebos : chaque pixel des quatre communes traitées, à plus de 3 km des deux
  zones, devient le centre d'un disque de 11 ha (rayon 187 m) ; pixels à 1 km ou
  moins des vraies zones retirés de ses bandes ; au moins 5 pixels proches et
  10 pixels loin dans la même commune ;
- p unilatéral (H3 prédit G > 0) = rang de G en partant du plus grand ÷ (placebos + 1).

Usage (depuis la racine du repo) :
    python -m src.causal.proximite
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from shapely.geometry import box

from src.causal.controle_synthetique import BLEU, GRIS, TEXTE, TEXTE_2, contexte, ecrire, fr
from src.config import (
    COMMUNES_GEOJSON,
    DATE_FIN_CONTREBANDE,
    DATE_REOUVERTURE,
    DW_ZONES_CSV,
    FIGURES_DIR,
    VIIRS_PIXELS_CSV,
    ZONES_GEOJSON,
)

UTM = 32630
PIXEL_DEG = 15 / 3600
PROCHE_M, LOIN_M = 1000, 2000
RAYON_FAUSSE_ZONE_M = 187       # disque de 11 ha, la surface de la ZAEF
EXCLUSION_CENTRE_M = 3000
MIN_PROCHE, MIN_LOIN = 5, 10
SEUIL_SANS_OBS = 0.5
BASE_INDICE = ("2014-01", "2018-12")
SEUIL_OBSERVEE_DW = 0.5
PERIODE_DW = ("2017-01", "2026-09")
# Fenêtres (avant, après) fixées par D21. « base » est la spécification principale.
FENETRES = {
    "base": (("2019-10", "2022-03"), ("2022-05", "2026-09")),
    "avant_2014_2019": (("2014-01", "2019-09"), ("2022-05", "2026-09")),
    "apres_avant_led": (("2019-10", "2022-03"), ("2022-05", "2022-10")),
}
ZONE_PRINCIPALE = "Haidara"  # à 6,2 km de Sebta ; la ZAEF est à 0,95 km (D21)

ORANGE, AQUA = "#eb6834", "#1baf7a"  # emplacements 2 et 3 de la palette catégorielle
FOND = "#fcfcfb"
FIGURE_BATI = FIGURES_DIR / "08_bati_zones_fnideq.png"
FIGURE_LUMIERE = FIGURES_DIR / "09_lumiere_distance_zones.png"


# --- B : bâti des zones ----------------------------------------------------------

def bati_zones() -> pd.DataFrame:
    df = pd.read_csv(DW_ZONES_CSV)
    df = df[df["mois"].between(*PERIODE_DW)].copy()
    df.loc[df["part_observee"] < SEUIL_OBSERVEE_DW, "part_bati"] = np.nan
    df["trimestre"] = pd.PeriodIndex(df["mois"], freq="Q")
    trim = (df.groupby(["gid_4", "commune", "statut", "trimestre"], as_index=False)
              .agg(part_bati=("part_bati", "mean"), n_mois=("part_bati", "count")))
    trim["trimestre"] = trim["trimestre"].astype(str)
    return trim


def tracer_bati(trim: pd.DataFrame) -> None:
    zones = gpd.read_file(ZONES_GEOJSON)
    fig, axes = plt.subplots(2, 1, figsize=(10, 8.4), dpi=200, sharex=True, sharey=True)
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.09, right=0.84, top=0.87, bottom=0.11, hspace=0.3)
    reste = trim[trim["statut"] == "reste"]
    for ax, (_, z) in zip(axes, zones.iterrows()):
        ax.set_facecolor(FOND)
        contexte(ax)
        series = [(trim[trim["gid_4"] == z["zone"]], BLEU, "-", "Zone"),
                  (trim[trim["gid_4"] == f"{z['zone']}_0-1km"], ORANGE, "-", "Anneau 0-1 km"),
                  (trim[trim["gid_4"] == f"{z['zone']}_1-2km"], AQUA, "-", "Anneau 1-2 km"),
                  (reste, GRIS, (0, (4, 2)), "Reste de Fnideq")]
        etiquettes = []
        for s, couleur, style, nom in series:
            x = pd.PeriodIndex(s["trimestre"], freq="Q").to_timestamp(how="start") + pd.Timedelta(days=45)
            y = 100 * s["part_bati"].to_numpy()
            ax.plot(x, y, color=couleur, lw=2 if nom == "Zone" else 1.5, ls=style, zorder=3, label=nom)
            dernier = np.flatnonzero(~np.isnan(y))
            if len(dernier):
                etiquettes.append([y[dernier[-1]], nom, x[dernier[-1]]])
        # Étiquettes en bout de ligne, écartées d'au moins 6 points pour ne pas se chevaucher.
        etiquettes.sort()
        for j in range(1, len(etiquettes)):
            etiquettes[j][0] = max(etiquettes[j][0], etiquettes[j - 1][0] + 6)
        fin = max(e[2] for e in etiquettes) + pd.Timedelta(days=60)
        for y, nom, _ in etiquettes:
            ax.annotate(nom, (fin, y), va="center", fontsize=8, color=TEXTE, annotation_clip=False)
        statut = "contour validé" if z["validee"] else "contour à confirmer"
        ax.set_title(f"{z['nom']} ({fr(z['surface_ha'], 1)} ha, {statut})", loc="left",
                     fontsize=9.5, color=TEXTE)
        ax.set_ylabel("Surface bâtie (%)", color=TEXTE_2, fontsize=9)
        ax.set_ylim(bottom=0)
    poignees, libelles = axes[0].get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.47, 0.035), ncol=4,
               fontsize=8, frameon=False)
    fig.text(0.09, 0.955, "Bâti des zones d'activités de Fnideq et de leurs abords",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.09, 0.925, "Part de la surface où la probabilité « bâti » de Dynamic World est d'au moins 0,5, "
             "moyenne par trimestre.", fontsize=8.5, color=TEXTE_2)
    fig.text(0.09, 0.008, "Mois vus à moins de 50 % sans nuage écartés. Le creux de 2022 est commun à toutes "
             "les communes (D12).\nSources : Dynamic World (Google, Sentinel-2) ; ZAEF © contributeurs "
             "OpenStreetMap ; Haidara : contour de D13 ; calculs de l'équipe.", fontsize=6.5, color=TEXTE_2)
    FIGURE_BATI.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE_BATI, facecolor=fig.get_facecolor())
    plt.close(fig)


# --- C : lumière selon la distance aux zones --------------------------------------

def charger_pixels() -> tuple[gpd.GeoDataFrame, pd.DataFrame, pd.DataFrame]:
    """Pixels (géométrie UTM), radiance (mois × pixel) et absence d'observation (mois × pixel)."""
    df = pd.read_csv(VIIRS_PIXELS_CSV)
    pixels = df[["commune", "lon", "lat"]].drop_duplicates().reset_index(drop=True)
    pixels["pid"] = np.arange(len(pixels))
    df = df.merge(pixels, on=["commune", "lon", "lat"])
    rad = df.pivot(index="mois", columns="pid", values="avg_rad").sort_index()
    cvg = df.pivot(index="mois", columns="pid", values="cf_cvg").sort_index()
    sans_obs = cvg.eq(0) | cvg.isna() | rad.isna()
    rad = rad.clip(lower=0).fillna(0)
    pts = gpd.GeoDataFrame(pixels, geometry=gpd.points_from_xy(pixels["lon"], pixels["lat"]),
                           crs=4326).to_crs(UTM)
    return pts, rad, sans_obs


def ln_indice(masque: np.ndarray, rad: pd.DataFrame, sans_obs: pd.DataFrame) -> pd.Series:
    """ln de l'indice de D7 de la somme des radiances d'une bande de pixels."""
    somme = rad.loc[:, masque].sum(axis=1)
    somme[sans_obs.loc[:, masque].mean(axis=1) > SEUIL_SANS_OBS] = np.nan
    mois_cal = somme.index.str[5:7]
    dans_base = (somme.index >= BASE_INDICE[0]) & (somme.index <= BASE_INDICE[1])
    reference = somme[dans_base].groupby(mois_cal[dans_base]).mean()
    with np.errstate(divide="ignore", invalid="ignore"):
        y = np.log(100 * somme / reference.reindex(mois_cal).to_numpy())
    return y.replace([np.inf, -np.inf], np.nan)


def statistique(ecart: pd.Series, fenetre: tuple[tuple[str, str], tuple[str, str]]) -> float:
    (a0, a1), (p0, p1) = fenetre
    avant = ecart[(ecart.index >= a0) & (ecart.index <= a1)]
    apres = ecart[(ecart.index >= p0) & (ecart.index <= p1)]
    return float(apres.mean() - avant.mean())


def bandes_vraies_zones(pts: gpd.GeoDataFrame, zones: gpd.GeoDataFrame
                        ) -> tuple[dict[str, tuple[np.ndarray, np.ndarray]], dict[str, np.ndarray]]:
    """Bandes proche et loin de chaque vraie zone, et distance de chaque pixel aux zones (m)."""
    distances = {z["zone"]: pts.distance(z.geometry).to_numpy() for _, z in zones.iterrows()}
    bandes = {}
    for _, z in zones.iterrows():
        autre = next(n for n in distances if n != z["zone"])
        meme = (pts["commune"] == z["commune"]).to_numpy()
        proche = meme & (distances[z["zone"]] <= PROCHE_M)
        loin = meme & (distances[z["zone"]] > LOIN_M) & (distances[autre] > PROCHE_M)
        bandes[z["zone"]] = (proche, loin)
    return bandes, distances


def bandes_placebos(pts: gpd.GeoDataFrame, distances: dict[str, np.ndarray]) -> list[dict]:
    d_min = np.minimum(*distances.values())
    pres_vraies = d_min <= PROCHE_M
    xy = np.column_stack([pts.geometry.x, pts.geometry.y])
    communes = pts["commune"].to_numpy()
    placebos = []
    for i in np.flatnonzero(d_min > EXCLUSION_CENTRE_M):
        d = np.clip(np.hypot(*(xy - xy[i]).T) - RAYON_FAUSSE_ZONE_M, 0, None)
        meme = communes == communes[i]
        proche = meme & (d <= PROCHE_M) & ~pres_vraies
        loin = meme & (d > LOIN_M) & ~pres_vraies
        if proche.sum() >= MIN_PROCHE and loin.sum() >= MIN_LOIN:
            placebos.append({"pid": int(pts["pid"].iloc[i]), "commune": communes[i],
                             "lon": pts["lon"].iloc[i], "lat": pts["lat"].iloc[i],
                             "proche": proche, "loin": loin})
    return placebos


def ecart_annuel(ecart: pd.Series) -> pd.Series:
    """Moyenne annuelle de l'écart, moins sa moyenne sur la fenêtre « avant » de base."""
    (a0, a1), _ = FENETRES["base"]
    reference = ecart[(ecart.index >= a0) & (ecart.index <= a1)].mean()
    return (ecart - reference).groupby(ecart.index.str[:4]).mean()


def analyser_lumiere() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, gpd.GeoDataFrame, pd.DataFrame]:
    pts, rad, sans_obs = charger_pixels()
    zones = gpd.read_file(ZONES_GEOJSON).to_crs(UTM)
    bandes, distances = bandes_vraies_zones(pts, zones)
    placebos = bandes_placebos(pts, distances)
    print(f"{len(pts)} pixels éclairés, {len(placebos)} fausses zones retenues")

    lignes_plac, annuels_plac = [], []
    for p in placebos:
        ecart = ln_indice(p["proche"], rad, sans_obs) - ln_indice(p["loin"], rad, sans_obs)
        ligne = {k: p[k] for k in ("commune", "lon", "lat")}
        ligne.update(n_proche=int(p["proche"].sum()), n_loin=int(p["loin"].sum()))
        ligne.update({f"G_{f}": statistique(ecart, fen) for f, fen in FENETRES.items()})
        lignes_plac.append(ligne)
        annuels_plac.append(ecart_annuel(ecart))
    plac = pd.DataFrame(lignes_plac)
    annuels_plac = pd.DataFrame(annuels_plac)

    effets, annuels = [], []
    for zone, (proche, loin) in bandes.items():
        ecart = ln_indice(proche, rad, sans_obs) - ln_indice(loin, rad, sans_obs)
        for f, fen in FENETRES.items():
            g = statistique(ecart, fen)
            valides = plac[f"G_{f}"].dropna()
            rang = 1 + int((valides >= g).sum())
            effets.append({"zone": zone, "fenetre": f, "avant": " à ".join(fen[0]), "apres": " à ".join(fen[1]),
                           "G_log": g, "effet_pct": 100 * (np.exp(g) - 1),
                           "n_proche": int(proche.sum()), "n_loin": int(loin.sum()),
                           "rang": rang, "n_placebos": len(valides), "p_unilateral": rang / (len(valides) + 1)})
        annuels.append(ecart_annuel(ecart).rename(zone))
    annuels = pd.DataFrame(annuels).T
    quantiles = annuels_plac.quantile([0.05, 0.5, 0.95]).T
    quantiles.columns = ["placebos_p05", "placebos_p50", "placebos_p95"]
    tableau_annuel = annuels.join(quantiles).rename_axis("annee").reset_index()

    # Carte : variation de la lumière de chaque pixel de Fnideq, fenêtres de base.
    (a0, a1), (p0, p1) = FENETRES["base"]
    avant = rad[(rad.index >= a0) & (rad.index <= a1)].where(~sans_obs).mean()
    apres = rad[(rad.index >= p0) & (rad.index <= p1)].where(~sans_obs).mean()
    with np.errstate(divide="ignore", invalid="ignore"):
        pts["variation_log"] = np.log(apres / avant).replace([np.inf, -np.inf], np.nan).to_numpy()
    pts["bande_ZAEF"] = np.select([bandes["ZAEF"][0], bandes["ZAEF"][1]], ["proche", "loin"], "")
    pts["bande_Haidara"] = np.select([bandes["Haidara"][0], bandes["Haidara"][1]], ["proche", "loin"], "")
    return pd.DataFrame(effets), plac, tableau_annuel, pts, zones


def tracer_lumiere(effets: pd.DataFrame, annuels: pd.DataFrame, pts: gpd.GeoDataFrame,
                   zones: gpd.GeoDataFrame) -> None:
    fig = plt.figure(figsize=(11, 7.6), dpi=200)
    fig.patch.set_facecolor(FOND)
    grille = fig.add_gridspec(2, 2, width_ratios=[0.9, 1.25], left=0.04, right=0.97, top=0.86,
                              bottom=0.12, wspace=0.18, hspace=0.38)

    # Gauche : carte des pixels de Fnideq.
    carte = fig.add_subplot(grille[:, 0])
    carte.set_facecolor(FOND)
    fn = pts[pts["commune"] == "Fnideq"].to_crs(4326)
    carres = gpd.GeoDataFrame(fn.drop(columns="geometry"), crs=4326, geometry=[
        box(x - PIXEL_DEG / 2, y - PIXEL_DEG / 2, x + PIXEL_DEG / 2, y + PIXEL_DEG / 2)
        for x, y in zip(fn["lon"], fn["lat"])])
    v = 100 * (np.exp(carres["variation_log"]) - 1)
    borne = float(np.nanpercentile(np.abs(v), 95)) if v.notna().any() else 1.0
    cmap = LinearSegmentedColormap.from_list("divergente", [ORANGE, "#e4e3df", BLEU])
    carres.assign(v=v).plot(column="v", ax=carte, cmap=cmap, edgecolor=FOND, linewidth=0.4,
                            norm=TwoSlopeNorm(0, -borne, borne), missing_kwds={"color": "#ffffff"})
    commune = gpd.read_file(COMMUNES_GEOJSON).query("commune == 'Fnideq'")
    commune.boundary.plot(ax=carte, color=TEXTE_2, lw=0.6)
    zones.to_crs(4326).boundary.plot(ax=carte, color=TEXTE, lw=1.2)
    for _, z in zones.to_crs(4326).iterrows():
        for r in (PROCHE_M, LOIN_M):
            gpd.GeoSeries([zones.loc[zones["zone"] == z["zone"]].geometry.iloc[0].buffer(r)],
                          crs=UTM).to_crs(4326).boundary.plot(ax=carte, color=TEXTE, lw=0.6, ls=":")
        c = z.geometry.centroid
        carte.annotate(z["zone"], (c.x, c.y), xytext=(8, 0), textcoords="offset points",
                       fontsize=8, color=TEXTE, fontweight="bold")
    xmin, ymin, xmax, ymax = commune.total_bounds
    carte.set_xlim(xmin - 0.004, xmax + 0.004)
    carte.set_ylim(ymin - 0.004, ymax + 0.004)
    carte.set_axis_off()
    carte.set_title("Variation de la lumière de chaque pixel de Fnideq\n"
                    "(mai 2022-sept. 2026 face à oct. 2019-mars 2022, %)", loc="left", fontsize=8.5,
                    color=TEXTE)
    barre = fig.colorbar(plt.cm.ScalarMappable(norm=TwoSlopeNorm(0, -borne, borne), cmap=cmap), ax=carte,
                         orientation="horizontal", fraction=0.035, pad=0.02)
    barre.ax.tick_params(labelsize=7, colors=TEXTE_2, length=0)
    barre.outline.set_visible(False)

    # Droite : écart proche − loin, par an, face aux fausses zones.
    annees = pd.to_datetime(annuels["annee"].astype(str) + "-07-01")
    for i, zone in enumerate(["Haidara", "ZAEF"]):
        ax = fig.add_subplot(grille[i, 1])
        ax.set_facecolor(FOND)
        contexte(ax)
        ax.fill_between(annees, 100 * (np.exp(annuels["placebos_p05"]) - 1),
                        100 * (np.exp(annuels["placebos_p95"]) - 1), color=GRIS, alpha=0.25, lw=0,
                        label="Fausses zones : 90 % central")
        ax.plot(annees, 100 * (np.exp(annuels[zone]) - 1), color=BLEU, lw=2, marker="o", ms=3,
                zorder=4, label="Vraie zone")
        ax.axhline(0, color=TEXTE_2, lw=0.6, zorder=1)
        e = effets[(effets["zone"] == zone) & (effets["fenetre"] == "base")].iloc[0]
        role = ("test principal, à 6,2 km de Sebta" if zone == ZONE_PRINCIPALE
                else "à 0,95 km de Sebta : mêlée à la réouverture de Bab Sebta")
        ax.set_title(f"{zone} ({role})\nG = {fr(e['effet_pct'], 0, True)} %, rang {int(e['rang'])} "
                     f"sur {int(e['n_placebos']) + 1} (p = {fr(e['p_unilateral'], 3)})",
                     loc="left", fontsize=8.5, color=TEXTE)
        ax.set_ylabel("Lumière proche − loin,\nface à oct. 2019-mars 2022 (%)", color=TEXTE_2, fontsize=8)
    poignees, libelles = ax.get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.62, 0.035), ncol=2,
               fontsize=8, frameon=False)
    fig.text(0.04, 0.955, "La lumière a-t-elle progressé autour des zones d'activités ?",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.04, 0.925, "Proche : pixels à 1 km ou moins de la zone ; loin : pixels de Fnideq à plus de 2 km "
             "(cercles en pointillé). Indices corrigés de la saisonnalité.", fontsize=8.5, color=TEXTE_2)
    fig.text(0.04, 0.01, "Fausses zones : pixels de Fnideq, M'diq, Martil et Alliyene à plus de 3 km des "
             "vraies zones (D21). Sources : NOAA VIIRS ; ZAEF © contributeurs OpenStreetMap ; "
             "calculs de l'équipe.", fontsize=6.5, color=TEXTE_2)
    FIGURE_LUMIERE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE_LUMIERE, facecolor=fig.get_facecolor())
    plt.close(fig)


# --- Programme principal -----------------------------------------------------------

def main() -> None:
    trim = bati_zones()
    ecrire(trim.round(4), "proximite_bati_zones.csv")
    tracer_bati(trim)
    print("Bâti par polygone, moyenne annuelle (%) :")
    annuel = trim.assign(annee=trim["trimestre"].str[:4]).pivot_table(
        index="commune", columns="annee", values="part_bati")
    print((100 * annuel).round(1).to_string())

    effets, plac, annuels, pts, zones = analyser_lumiere()
    for df in (effets, plac, annuels):
        for col in df.select_dtypes("float").columns:
            df[col] = df[col].round(4 if col not in ("lon", "lat") else 6)
    ecrire(effets, "proximite_effets.csv")
    ecrire(plac, "proximite_placebos.csv")
    ecrire(annuels, "proximite_ecarts_annuels.csv")
    tracer_lumiere(effets, annuels, pts, zones)
    print("\nLumière proche − loin, après − avant (G en %, rang parmi les fausses zones) :")
    print(effets[["zone", "fenetre", "effet_pct", "n_proche", "n_loin", "rang", "n_placebos",
                  "p_unilateral"]].round(3).to_string(index=False))
    print(f"\nFigures : {FIGURE_BATI}, {FIGURE_LUMIERE}")


if __name__ == "__main__":
    main()
