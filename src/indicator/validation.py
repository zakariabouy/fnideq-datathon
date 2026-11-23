"""Validation de l'indicateur : les lumières suivent-elles le recensement ?

Entrées : data/raw/viirs/viirs_mensuel_communes.csv (src.collect.viirs_gee)
          data/processed/hcp_communes.csv (src.collect.hcp)
Sorties : reports/tables/validation_rgph.csv (une ligne par commune HCP)
          reports/tables/validation_rgph_stats.csv (corrélations et régression)
          reports/figures/03_validation_lumieres_rgph.png

Méthode (docs/DECISIONS.md, D10) :
- Unité : la commune du HCP. Les deux unités GADM de Tétouan sont additionnées.
  On obtient 22 communes.
- Lumières : moyenne annuelle de sol_masque en 2014 et en 2024 (années civiles,
  les deux RGPH ayant eu lieu en septembre).
- Variations en logarithme : ln(2024 / 2014), pour les lumières, la population
  et les ménages.
- Statistiques : corrélations de Pearson et de Spearman, et une régression MCO
  Δln(lumières) = a + b × Δln(ménages), avec écarts-types robustes (HC1).
  b est l'élasticité des lumières aux ménages. Avec n = 22, les p-valeurs sont
  indicatives.
- Contrôle de cohérence en niveau : ln(lumières 2024) contre ln(population 2024).

Usage (depuis la racine du repo) :
    python -m src.indicator.validation
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from matplotlib.text import Text
from matplotlib.ticker import FixedLocator, FuncFormatter
from matplotlib.transforms import Bbox
from scipy import stats

from src.config import FIGURES_DIR, HCP_CSV, TABLES_DIR, VIIRS_CSV

ANNEES = (2014, 2024)
FIGURE = FIGURES_DIR / "03_validation_lumieres_rgph.png"

# Couleurs par statut (palette validée de la figure 01) ; les donneuses en gris.
COULEURS = {"traitee": "#2a78d6", "voisine": "#eb6834", "autre_frontaliere": "#1baf7a",
            "donneuse": "#8a8984"}
LIBELLES = {"traitee": "Communes traitées", "voisine": "Tétouan (voisine)",
            "autre_frontaliere": "Frontière de Melilla", "donneuse": "Donneuses"}
TEXTE, TEXTE_2 = "#0b0b0b", "#52514e"


def tableau() -> pd.DataFrame:
    """Une ligne par commune HCP : lumières et recensement en 2014 et 2024."""
    hcp = pd.read_csv(HCP_CSV)
    viirs = pd.read_csv(VIIRS_CSV)
    viirs = viirs.merge(hcp[["gid_4", "code_hcp_2024"]], on="gid_4")
    viirs["annee"] = viirs["mois"].str[:4].astype(int)
    # Somme des unités GADM d'une même commune HCP, mois par mois, puis moyenne annuelle.
    mensuel = viirs.groupby(["code_hcp_2024", "annee", "mois"])["sol_masque"].sum()
    annuel = mensuel.groupby(["code_hcp_2024", "annee"]).mean().unstack()

    communes = hcp.drop_duplicates("code_hcp_2024").set_index("code_hcp_2024")
    nom = np.where(communes["unite_hcp_partagee"], communes["nom_hcp"], communes["commune"])
    t = pd.DataFrame({
        "commune": nom,
        "statut": communes["statut"],
        "lumieres_2014": annuel[ANNEES[0]],
        "lumieres_2024": annuel[ANNEES[1]],
        "population_2014": communes["population_2014"],
        "population_2024": communes["population_2024"],
        "menages_2014": communes["menages_2014"],
        "menages_2024": communes["menages_2024"],
    }, index=communes.index)
    for var in ("lumieres", "population", "menages"):
        t[f"dlog_{var}"] = np.log(t[f"{var}_2024"] / t[f"{var}_2014"])
        t[f"var_{var}_pct"] = 100 * (np.exp(t[f"dlog_{var}"]) - 1)
    return t.reset_index()


def statistiques(t: pd.DataFrame) -> tuple[pd.DataFrame, sm.regression.linear_model.RegressionResults]:
    lignes = []
    donneuses = t[t["statut"] == "donneuse"]
    for donnees, x, y, libelle in [
        (t, "dlog_menages", "dlog_lumieres", "Variation 2014-2024 : lumières et ménages"),
        (t, "dlog_population", "dlog_lumieres", "Variation 2014-2024 : lumières et population"),
        (donneuses, "dlog_menages", "dlog_lumieres",
         "Variation 2014-2024 : lumières et ménages, donneuses seules"),
    ]:
        r, p = stats.pearsonr(donnees[x], donnees[y])
        rho, p_rho = stats.spearmanr(donnees[x], donnees[y])
        lignes.append({"comparaison": libelle, "n": len(donnees), "pearson": r, "p_pearson": p,
                       "spearman": rho, "p_spearman": p_rho})
    niveau_x, niveau_y = np.log(t["population_2024"]), np.log(t["lumieres_2024"])
    r, p = stats.pearsonr(niveau_x, niveau_y)
    rho, p_rho = stats.spearmanr(niveau_x, niveau_y)
    lignes.append({"comparaison": "Niveau 2024 : ln(lumières) et ln(population)", "n": len(t),
                   "pearson": r, "p_pearson": p, "spearman": rho, "p_spearman": p_rho})

    modele = sm.OLS(t["dlog_lumieres"], sm.add_constant(t["dlog_menages"])).fit(cov_type="HC1")
    lignes.append({"comparaison": "MCO Δln(lumières) = a + b Δln(ménages), b (HC1)",
                   "n": len(t), "pearson": np.nan, "p_pearson": np.nan, "spearman": np.nan,
                   "p_spearman": np.nan, "coef_b": modele.params["dlog_menages"],
                   "se_b": modele.bse["dlog_menages"], "p_b": modele.pvalues["dlog_menages"],
                   "r2": modele.rsquared})
    return pd.DataFrame(lignes), modele


def placer_etiquettes(ax, t: pd.DataFrame) -> None:
    """Étiquette chaque point, en évitant les chevauchements (essais successifs)."""
    rendu = ax.figure.canvas.get_renderer()
    # Les points eux-mêmes sont des obstacles : une étiquette ne doit pas en cacher un.
    points = ax.transData.transform(t[["dlog_menages", "dlog_lumieres"]].to_numpy())
    occupes = [Bbox.from_bounds(x - 9, y - 9, 18, 18) for x, y in points]
    # Positions candidates (décalages en points), de la plus proche à la plus lointaine.
    essais = [(dx, dy, "left" if dx > 0 else "right")
              for dy in (3, -11, 14, -22, 25, -33, 36, -44) for dx in (6, -6)]
    essais += [(dx, dy, "left" if dx > 0 else "right")
               for dy in (3, -11, 20, -28) for dx in (30, -30)]
    # Un trait fin relie chaque étiquette à son point : utile quand deux points sont proches.
    trait = dict(arrowstyle="-", color="#b5b4ae", lw=0.6, shrinkA=0, shrinkB=4)

    def boite_texte(txt) -> Bbox:
        # Boîte du texte seul, sans le trait de rappel. update_positions place d'abord le
        # texte à son décalage : sans lui, la boîte serait calculée au mauvais endroit.
        txt.update_positions(rendu)
        return Text.get_window_extent(txt, renderer=rendu).expanded(1.06, 1.2)

    def chevauchement(boite: Bbox) -> float:
        total = 0.0
        for autre in occupes:
            inter = Bbox.intersection(boite, autre)
            if inter is not None:
                total += inter.width * inter.height
        return total

    for ligne in t.sort_values("dlog_menages").itertuples():
        meilleur = None
        for dx, dy, ha in essais:
            txt = ax.annotate(ligne.commune, (ligne.dlog_menages, ligne.dlog_lumieres),
                              xytext=(dx, dy), textcoords="offset points", ha=ha,
                              fontsize=7.5, color=TEXTE, zorder=5, arrowprops=dict(trait),
                              bbox=dict(boxstyle="round,pad=0.1", fc="#fcfcfb", ec="none",
                                        alpha=0.85))
            boite = boite_texte(txt)
            cout = chevauchement(boite)
            if meilleur is None or cout < meilleur[0]:
                if meilleur is not None:
                    meilleur[1].remove()
                meilleur = (cout, txt, boite)
            else:
                txt.remove()
            if cout == 0:
                break
        occupes.append(meilleur[2])


def tracer(t: pd.DataFrame, stats_df: pd.DataFrame, modele) -> None:
    fig, ax = plt.subplots(figsize=(10, 6.6), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.1, right=0.97, top=0.84, bottom=0.17)

    ax.axhline(0, color=TEXTE_2, lw=0.6, zorder=1)
    ax.axvline(0, color=TEXTE_2, lw=0.6, zorder=1)
    xs = np.linspace(t["dlog_menages"].min() - 0.05, t["dlog_menages"].max() + 0.05, 50)
    a, b = modele.params["const"], modele.params["dlog_menages"]
    ax.plot(xs, a + b * xs, color=TEXTE_2, lw=1.2, ls=(0, (4, 3)), zorder=2,
            label="Droite des moindres carrés")
    for statut in ["donneuse", "traitee", "voisine", "autre_frontaliere"]:
        sous = t[t["statut"] == statut]
        ax.scatter(sous["dlog_menages"], sous["dlog_lumieres"], s=46, color=COULEURS[statut],
                   edgecolor="#fcfcfb", linewidth=1.2, zorder=4, label=LIBELLES[statut])
    # Limites fixées et figure dessinée AVANT de placer les étiquettes : sinon matplotlib
    # n'a pas encore calculé l'échelle et le test de chevauchement se trompe.
    ax.set_xlim(t["dlog_menages"].min() - 0.08, t["dlog_menages"].max() + 0.12)
    ax.set_ylim(t["dlog_lumieres"].min() - 0.1, t["dlog_lumieres"].max() + 0.1)
    fig.canvas.draw()
    placer_etiquettes(ax, t)

    def en_pourcent(v, _):
        p = 100 * (np.exp(v) - 1)
        return "0 %" if abs(p) < 0.5 else f"{p:+.0f} %".replace("-", "−")

    pourcent = FuncFormatter(en_pourcent)
    ax.xaxis.set_major_locator(FixedLocator(np.log1p(np.array([0, 25, 50, 100, 150]) / 100)))
    ax.yaxis.set_major_locator(FixedLocator(np.log1p(np.array([-40, -20, 0, 25, 50, 100, 150]) / 100)))
    ax.xaxis.set_major_formatter(pourcent)
    ax.yaxis.set_major_formatter(pourcent)
    ax.set_xlabel("Variation du nombre de ménages, RGPH 2014 → 2024", color=TEXTE_2, fontsize=9)
    ax.set_ylabel("Variation des lumières nocturnes, 2014 → 2024", color=TEXTE_2, fontsize=9)
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.grid(color="#e4e3df", lw=0.6)
    for cote in ("top", "right"):
        ax.spines[cote].set_visible(False)
    for cote in ("left", "bottom"):
        ax.spines[cote].set_color("#c9c8c3")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=5, fontsize=8,
              frameon=False, handlelength=1.6, columnspacing=1.4)

    ligne = stats_df.iloc[0]
    fr = lambda v, d=2: f"{v:.{d}f}".replace(".", ",").replace("-", "−")
    fig.text(0.1, 0.94, "Validation : les lumières nocturnes suivent-elles le recensement ?",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.1, 0.9,
             f"22 communes. Corrélation des variations 2014-2024 entre lumières et ménages : "
             f"Pearson {fr(ligne['pearson'])} (p = {fr(ligne['p_pearson'], 3)}), "
             f"Spearman {fr(ligne['spearman'])} (p = {fr(ligne['p_spearman'], 3)}).",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.1, 0.02, "Lumières : moyenne annuelle de la somme des radiances (NOAA VIIRS VCMSLCFG). "
             "Ménages : HCP, population légale RGPH 2014 et 2024. Calculs de l'équipe.",
             fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    t = tableau()
    stats_df, modele = statistiques(t)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    t.round(4).to_csv(TABLES_DIR / "validation_rgph.csv", index=False, encoding="utf-8",
                      lineterminator="\n")
    stats_df.round(4).to_csv(TABLES_DIR / "validation_rgph_stats.csv", index=False,
                             encoding="utf-8", lineterminator="\n")
    tracer(t, stats_df, modele)

    print(t[["commune", "statut", "var_lumieres_pct", "var_menages_pct", "var_population_pct"]]
          .sort_values("var_lumieres_pct").round(1).to_string(index=False))
    print()
    print(stats_df.round(3).to_string(index=False))
    print(f"\nFigure : {FIGURE}\nTables : {TABLES_DIR}")


if __name__ == "__main__":
    main()
