"""H4 : pauvreté et population 2014 → 2024, Fnideq face aux donneuses (D23).

Entrées : data/processed/hcp_communes.csv (traitées, Tétouan, 15 donneuses de D4)
          data/processed/hcp_communes_elargi.csv (20 donneuses de D15, src.collect.hcp --jeu elargi)
Sorties : reports/tables/h4_pauvrete_population.csv
          reports/figures/11_h4_pauvrete_population.png

Méthode (docs/DECISIONS.md, D23, fixée avant le calcul) :
- variations de 2014 à 2024 : taux de pauvreté multidimensionnelle en % (principale)
  et en points, vulnérabilité et MPI en %, population et ménages en % ;
- rang de chaque commune traitée parmi elle-même et les donneuses, dans le sens
  prédit par H4 (pauvreté : la plus forte hausse ou la plus faible baisse ;
  population : la plus faible croissance) ; p unilatéral = rang ÷ nombre d'unités ;
- 20 donneuses de D15 (référence), 15 donneuses de D4 (variante).

Usage (depuis la racine du repo) :
    python -m src.causal.h4
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.controle_synthetique import BLEU, GRIS, TEXTE, TEXTE_2, TRAITEES, ecrire, fr
from src.config import FIGURES_DIR, HCP_CSV, HCP_ELARGI_CSV

# Variable -> (libellé, unité, sens : +1 si une grande valeur va dans le sens de H4, -1 sinon).
VARIABLES = {
    "var_pauvrete_pct": ("Taux de pauvreté multidimensionnelle (principale)", "%", +1),
    "var_pauvrete_pts": ("Taux de pauvreté multidimensionnelle", "points", +1),
    "var_vulnerabilite_pct": ("Taux de vulnérabilité", "%", +1),
    "var_mpi_pct": ("Indice de pauvreté multidimensionnelle (MPI)", "%", +1),
    "var_population_pct": ("Population", "%", -1),
    "var_menages_pct": ("Ménages", "%", -1),
}
GROUPES = {"elargi": "20 donneuses de D15", "base": "15 donneuses de D4"}
COULEURS = {"Fnideq": BLEU, "M'diq": "#eb6834", "Martil": "#1baf7a"}
# Hauteur fixe de chaque commune traitée dans les bandes : deux valeurs proches restent visibles.
HAUTEURS = {"Fnideq": 0.2, "M'diq": 0.0, "Martil": -0.2}
FOND = "#fcfcfb"
FIGURE = FIGURES_DIR / "11_h4_pauvrete_population.png"


def variations(df: pd.DataFrame) -> pd.DataFrame:
    sortie = df[["commune", "statut"]].copy()
    sortie["var_pauvrete_pct"] = 100 * (df["taux_pauvrete_2024"] / df["taux_pauvrete_2014"] - 1)
    sortie["var_pauvrete_pts"] = df["taux_pauvrete_2024"] - df["taux_pauvrete_2014"]
    sortie["var_vulnerabilite_pct"] = 100 * (df["taux_vulnerabilite_2024"] / df["taux_vulnerabilite_2014"] - 1)
    sortie["var_mpi_pct"] = 100 * (df["mpi_2024"] / df["mpi_2014"] - 1)
    sortie["var_population_pct"] = 100 * (df["population_2024"] / df["population_2014"] - 1)
    sortie["var_menages_pct"] = 100 * (df["menages_2024"] / df["menages_2014"] - 1)
    if not np.isfinite(sortie[list(VARIABLES)].to_numpy()).all():
        raise ValueError("Variation infinie ou vide : un taux de 2014 vaut 0 ou manque")
    return sortie


def charger() -> tuple[pd.DataFrame, dict[str, pd.DataFrame], pd.DataFrame]:
    base = variations(pd.read_csv(HCP_CSV))
    traitees = base[base["commune"].isin(TRAITEES)]
    donneuses = {"elargi": variations(pd.read_csv(HCP_ELARGI_CSV)),
                 "base": base[base["statut"] == "donneuse"]}
    # Tétouan : deux unités GADM, mêmes chiffres HCP (unite_hcp_partagee) ; une seule ligne.
    tetouan = base[base["statut"] == "voisine"].head(1).assign(commune="Tétouan")
    return traitees, donneuses, tetouan


def classer(traitees: pd.DataFrame, donneuses: dict[str, pd.DataFrame], tetouan: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for groupe, d in donneuses.items():
        n_unites = len(d) + 1
        for var, (_, _, sens) in VARIABLES.items():
            valeurs_d = sens * d[var].to_numpy()
            mediane = float(d[var].median())
            for _, t in traitees.iterrows():
                rang = 1 + int((valeurs_d >= sens * t[var]).sum())
                lignes.append({"groupe": groupe, "variable": var, "commune": t["commune"], "type": "traitee",
                               "valeur": t[var], "mediane_donneuses": mediane, "ecart_mediane": t[var] - mediane,
                               "rang": rang, "n_unites": n_unites, "p_unilateral": rang / n_unites})
            for _, x in d.iterrows():
                lignes.append({"groupe": groupe, "variable": var, "commune": x["commune"], "type": "donneuse",
                               "valeur": x[var]})
            for _, x in tetouan.iterrows():
                lignes.append({"groupe": groupe, "variable": var, "commune": x["commune"], "type": "voisine",
                               "valeur": x[var]})
    tableau = pd.DataFrame(lignes)
    for col in ("rang", "n_unites"):
        tableau[col] = tableau[col].astype("Int64")
    return tableau


def tracer(tableau: pd.DataFrame) -> None:
    t = tableau[tableau["groupe"] == "elargi"]
    fig, axes = plt.subplots(3, 2, figsize=(11, 7.8), dpi=200)
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.05, right=0.97, top=0.85, bottom=0.12, hspace=0.75, wspace=0.12)
    rng = np.random.default_rng(42)  # léger décalage vertical des points, pour la lisibilité
    for ax, (var, (libelle, unite, sens)) in zip(axes.ravel(), VARIABLES.items()):
        ax.set_facecolor(FOND)
        v = t[t["variable"] == var]
        dn = v[v["type"] == "donneuse"]
        ax.scatter(dn["valeur"], rng.uniform(-0.25, 0.25, len(dn)), s=28, color=GRIS, alpha=0.7,
                   edgecolor=FOND, linewidth=0.6, zorder=2, label="Donneuses de D15")
        tet = v[v["type"] == "voisine"]
        ax.scatter(tet["valeur"], [-0.42] * len(tet), s=60, facecolor="none", edgecolor=TEXTE, linewidth=1.2,
                   marker="D", zorder=3, label="Tétouan (voisine, sans rang)")
        for commune, couleur in COULEURS.items():
            c = v[v["commune"] == commune]
            ax.scatter(c["valeur"], [HAUTEURS[commune]] * len(c), s=95, color=couleur, edgecolor=FOND, linewidth=1.2,
                       zorder=4, label=commune)
        ax.axvline(float(dn["valeur"].median()), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)), zorder=1)
        fn = v[v["commune"] == "Fnideq"].iloc[0]
        sens_txt = "plus forte hausse" if sens > 0 else "plus faible croissance"
        ax.set_title(f"{libelle}, variation en {unite}\nFnideq : {fr(fn['valeur'], 1, True)}, rang "
                     f"{int(fn['rang'])} sur {int(fn['n_unites'])} (1 = {sens_txt}, p = {fr(fn['p_unilateral'], 3)})",
                     loc="left", fontsize=8, color=TEXTE)
        ax.set_yticks([])
        ax.set_ylim(-0.55, 0.45)
        ax.tick_params(colors=TEXTE_2, labelsize=8, length=0)
        ax.grid(axis="x", color="#e4e3df", lw=0.6)
        for cote in ("top", "right", "left"):
            ax.spines[cote].set_visible(False)
        ax.spines["bottom"].set_color("#c9c8c3")
    poignees, libelles = axes[0, 0].get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.5, 0.035), ncol=5, fontsize=8,
               frameon=False)
    fig.text(0.05, 0.955, "H4 : la pauvreté et la population de Fnideq de 2014 à 2024, face aux donneuses",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.05, 0.925, "Chaque point : la variation d'une commune entre les recensements de 2014 et de 2024. "
             "Pointillé : médiane des 20 donneuses de D15.", fontsize=8.5, color=TEXTE_2)
    fig.text(0.05, 0.01, "Sources : HCP, RGPH 2014 et 2024 (population légale), cartographie de la pauvreté "
             "multidimensionnelle 2014-2024 (mai 2025) ; calculs de l'équipe.", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    traitees, donneuses, tetouan = charger()
    tableau = classer(traitees, donneuses, tetouan)
    for col in tableau.select_dtypes("float").columns:
        tableau[col] = tableau[col].round(4)
    ecrire(tableau, "h4_pauvrete_population.csv")
    tracer(tableau)

    tr = tableau[tableau["type"] == "traitee"]
    for groupe, nom in GROUPES.items():
        print(f"\nVariations 2014 → 2024 et rang dans le sens de H4, face aux {nom} :")
        g = tr[tr["groupe"] == groupe]
        print(g.pivot(index="variable", columns="commune", values="valeur").loc[list(VARIABLES)].round(2).to_string())
        print("Médiane des donneuses :")
        print(g.groupby("variable")["mediane_donneuses"].first().loc[list(VARIABLES)].round(2).to_string())
        print("Rang (p unilatéral) :")
        g = g.assign(rang_p=g["rang"].astype(str) + "/" + g["n_unites"].astype(str)
                     + " (" + g["p_unilateral"].round(3).astype(str) + ")")
        print(g.pivot(index="variable", columns="commune", values="rang_p").loc[list(VARIABLES)].to_string())
    tet = tableau[(tableau["type"] == "voisine") & (tableau["groupe"] == "elargi")]
    print("\nTétouan (sans rang) :")
    print(tet.set_index("variable")["valeur"].loc[list(VARIABLES)].round(2).to_string())
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
