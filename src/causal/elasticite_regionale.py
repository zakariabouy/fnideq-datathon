"""Élasticité du PIB à la lumière sur les régions du Maroc (D40 ; tâche 31, partie 2).

Règle fixée avant le calcul : docs/DECISIONS.md, D40 (commit 6fb7e5f).

Entrées :
- data/raw/viirs/viirs_annuel_regions.csv (src.collect.viirs_regions_gee)
- data/processed/pib_regions.csv (src.clean.comptes_regionaux)
- reports/tables/equivalent_pib.csv (D29, écarts de lumière de Fnideq)

Modèle principal : Δln(PIB) = β · Δln(lumière) + effet fixe année, 10 régions, 2015-2024.
Inférence : wild cluster bootstrap par région, poids de Rademacher, toutes les 2^G
combinaisons de signes (aucun tirage aléatoire). p-valeur avec l'hypothèse nulle imposée
(WCR) ; intervalle à 95 % par bootstrap-t non contraint (WCU).

Sorties :
- reports/tables/elasticite_regionale.csv : β, écart-type CR1, p-valeur, intervalle, par variante ;
- reports/tables/elasticite_regionale_equivalent_pib.csv : écarts de lumière de Fnideq
  convertis avec notre β (si la lecture de D40 le permet) ;
- reports/tables/elasticite_regionale_panel.csv : le panel utilisé ;
- reports/figures/20_elasticite_regionale.png.

Usage : python -m src.causal.elasticite_regionale
"""
from __future__ import annotations

import itertools

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import FIGURES_DIR, PIB_REGIONS_CSV, TABLES_DIR, VIIRS_REGIONS_ANNUEL_CSV

ANNEES = range(2015, 2025)
TTA = "Tanger-Tétouan-Al Hoceima"
GUELMIM = "Guelmim-Oued Noun"
FIGURE = FIGURES_DIR / "20_elasticite_regionale.png"
BLEU, GRIS, TEXTE, TEXTE_2 = "#2a78d6", "#8a8984", "#0b0b0b", "#52514e"
ELASTICITES_ROBERTS = {"Roberts, ε = 0,262": 0.262, "Roberts, ε = 0,295": 0.295, "Roberts, ε = 0,36": 0.36}


def panel() -> pd.DataFrame:
    lum = pd.read_csv(VIIRS_REGIONS_ANNUEL_CSV).sort_values(["region", "annee"])
    for col in ["sol_masque", "sol_vnl"]:
        lum[f"dln_{col}"] = np.log(lum[col]).groupby(lum["region"]).diff()
    pib = pd.read_csv(PIB_REGIONS_CSV).dropna(subset=["region_geoboundaries"])
    pib["dln_pib"] = np.log1p(pib["croissance_pct"] / 100)
    pib["dln_pib_revise"] = np.log1p(pib["croissance_revisee_pct"] / 100)
    df = pib.merge(lum, left_on=["region_geoboundaries", "annee"], right_on=["region", "annee"],
                   suffixes=("", "_geob"))
    df = df[df["annee"].isin(ANNEES)].drop(columns=["region_geob"])
    assert df["region"].nunique() == 10 and len(df) == 100, "panel incomplet"
    return df.reset_index(drop=True)


def matrice(df: pd.DataFrame, x: str, fe_region: bool, fe_annee: bool = True) -> np.ndarray:
    blocs = [df[[x]].to_numpy(float), np.ones((len(df), 1))]
    if fe_annee:
        blocs.append(pd.get_dummies(df["annee"], drop_first=True, dtype=float).to_numpy())
    if fe_region:
        blocs.append(pd.get_dummies(df["region"], drop_first=True, dtype=float).to_numpy())
    return np.hstack(blocs)


def mco_cr1(X: np.ndarray, y: np.ndarray, groupes: np.ndarray) -> tuple[float, float, np.ndarray]:
    """β du premier régresseur, son écart-type groupé CR1, et les résidus."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    coef = XtX_inv @ X.T @ y
    u = y - X @ coef
    n, k = X.shape
    G = len(np.unique(groupes))
    viande = np.zeros((k, k))
    for g in np.unique(groupes):
        s = X[groupes == g].T @ u[groupes == g]
        viande += np.outer(s, s)
    v = XtX_inv @ viande @ XtX_inv * G / (G - 1) * (n - 1) / (n - k)
    return coef[0], float(np.sqrt(v[0, 0])), u


def wild_cluster(X: np.ndarray, y: np.ndarray, groupes: np.ndarray) -> dict:
    beta, se, u = mco_cr1(X, y, groupes)
    t_obs = beta / se
    ids = np.unique(groupes)
    index = np.searchsorted(ids, groupes)
    # Modèle contraint (β = 0) pour la p-valeur.
    Xr = X[:, 1:]
    coef_r = np.linalg.pinv(Xr.T @ Xr) @ Xr.T @ y
    ajuste_r, u_r = Xr @ coef_r, y - Xr @ coef_r
    ajuste_u = y - u
    t_nul, t_libre = [], []
    for signes in itertools.product([-1.0, 1.0], repeat=len(ids)):
        v = np.asarray(signes)[index]
        b, s, _ = mco_cr1(X, ajuste_r + v * u_r, groupes)
        t_nul.append(b / s)
        b, s, _ = mco_cr1(X, ajuste_u + v * u, groupes)
        t_libre.append((b - beta) / s)
    t_nul, t_libre = np.array(t_nul), np.array(t_libre)
    q_bas, q_haut = np.quantile(t_libre, [0.025, 0.975])
    return {"beta": beta, "se_cr1": se, "t": t_obs, "p_wcr": float(np.mean(np.abs(t_nul) >= abs(t_obs))),
            "ic95_bas": beta - q_haut * se, "ic95_haut": beta - q_bas * se,
            "n_combinaisons": len(t_nul)}


def estimer(df: pd.DataFrame, nom: str, x: str = "dln_sol_masque", y: str = "dln_pib",
            fe_region: bool = False) -> dict:
    d = df.dropna(subset=[x, y])
    X = matrice(d, x, fe_region)
    res = wild_cluster(X, d[y].to_numpy(float), d["region"].to_numpy())
    return {"variante": nom, "n_obs": len(d), "n_regions": d["region"].nunique(),
            "annees": f"{d['annee'].min()}-{d['annee'].max()}", **res}


def difference_longue(df: pd.DataFrame) -> dict:
    """Variante (g) : ln(PIB 2024 / PIB 2014) contre ln(lumière 2024 / lumière 2014), une ligne par région."""
    lum = pd.read_csv(VIIRS_REGIONS_ANNUEL_CSV)
    l14 = lum[lum["annee"] == 2014].set_index("region")["sol_masque"]
    l24 = lum[lum["annee"] == 2024].set_index("region")["sol_masque"]
    d = df.groupby(["region", "region_geoboundaries"]).agg(dln_pib=("dln_pib", "sum")).reset_index()
    geob = d["region_geoboundaries"]
    d["dln_sol_masque"] = np.log(geob.map(l24) / geob.map(l14))
    assert d["dln_sol_masque"].notna().all()
    d["annee"] = 0
    X = matrice(d, "dln_sol_masque", fe_region=False, fe_annee=False)
    res = wild_cluster(X, d["dln_pib"].to_numpy(float), d["region"].to_numpy())
    return {"variante": "(g) différence longue 2014-2024", "n_obs": len(d), "n_regions": len(d),
            "annees": "2014-2024", **res}


def tracer(df: pd.DataFrame, principal: pd.Series) -> None:
    """Graphique de régression partielle : écarts à la moyenne de l'année (effets fixes année retirés)."""
    d = df.copy()
    for col in ["dln_pib", "dln_sol_masque"]:
        d[col + "_r"] = 100 * (d[col] - d.groupby("annee")[col].transform("mean"))
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.1, right=0.97, top=0.79, bottom=0.13)
    autres = d[d["region"] != TTA]
    tta = d[d["region"] == TTA]
    ax.scatter(autres["dln_sol_masque_r"], autres["dln_pib_r"], s=22, color=GRIS, alpha=0.7,
               edgecolor="#fcfcfb", linewidth=0.6, label="9 autres régions (un point par année)")
    ax.scatter(tta["dln_sol_masque_r"], tta["dln_pib_r"], s=30, color=BLEU, edgecolor="#fcfcfb",
               linewidth=0.6, label=TTA)
    x = np.linspace(d["dln_sol_masque_r"].min(), d["dln_sol_masque_r"].max(), 50)
    ax.plot(x, principal["beta"] * x, color=TEXTE, lw=1.6,
            label=f"Pente : β = {principal['beta']:.2f}".replace(".", ","))
    ax.axhline(0, color=TEXTE_2, lw=0.6)
    ax.axvline(0, color=TEXTE_2, lw=0.6)
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.set_xlabel("Croissance de la lumière, écart à la moyenne des régions la même année (%)",
                  color=TEXTE_2, fontsize=9)
    ax.set_ylabel("Croissance du PIB en volume,\nécart à la moyenne de l'année (points)",
                  color=TEXTE_2, fontsize=9)
    ax.grid(color="#e4e3df", lw=0.6)
    for cote in ("top", "right"):
        ax.spines[cote].set_visible(False)
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    fig.text(0.1, 0.93, "Quand la lumière d'une région progresse plus que celle des autres, son PIB aussi",
             fontsize=12, fontweight="bold", color=TEXTE)
    beta, bas, haut = (f"{v:.2f}".replace(".", ",") for v in
                       (principal["beta"], principal["ic95_bas"], principal["ic95_haut"]))
    fig.text(0.1, 0.835, f"10 régions, 2015-2024. Élasticité du PIB à la lumière : {beta} "
             f"(intervalle à 95 % : {bas} à {haut}).\n"
             "La Banque mondiale trouve 0,26 à 0,36 sur le PIB trimestriel national (Roberts, 2021).",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.1, 0.02, "Sources : HCP, comptes régionaux (base 2007 pour 2015-2018, base 2014 ensuite) ; "
             "NOAA VIIRS VCMSLCFG, pixels éclairés (D2) ; calculs de l'équipe (D40).", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def equivalent(ecart_pct: float, eps: float) -> float:
    return 100 * ((1 + ecart_pct / 100) ** eps - 1)


def main() -> None:
    df = panel()
    resultats = [
        estimer(df, "principal : effets fixes année"),
        estimer(df, "(a) + effets fixes région", fe_region=True),
        estimer(df[~df["annee"].isin([2020, 2021])], "(b) sans 2020 et 2021"),
        estimer(df[df["annee"] >= 2019], "(c) base 2014 seulement (2019-2024)"),
        estimer(df[df["region_geoboundaries"] != "Tangier-Tetouan-Al Hoceima"], "(d) sans Tanger-Tétouan-Al Hoceima"),
        estimer(df[df["region"] != GUELMIM], "(e) sans Guelmim-Oued Noun"),
        estimer(df, "(f) lumière des composites annuels NOAA (VNL)", x="dln_sol_vnl"),
        difference_longue(df),
        estimer(df, "contrôle non prévu : croissance révisée (2018-2023)", y="dln_pib_revise"),
    ]
    tab = pd.DataFrame(resultats)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "elasticite_regionale.csv", index=False, encoding="utf-8", lineterminator="\n")
    df.to_csv(TABLES_DIR / "elasticite_regionale_panel.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab[["variante", "n_obs", "beta", "se_cr1", "p_wcr", "ic95_bas", "ic95_haut"]].round(3).to_string(index=False))

    principal = tab.iloc[0]
    tracer(df, principal)
    retenu = principal["ic95_bas"] > 0 and 0 < principal["beta"] <= 1
    print(f"\nLecture de D40 : intervalle [{principal['ic95_bas']:.3f} ; {principal['ic95_haut']:.3f}], "
          f"β = {principal['beta']:.3f} -> {'retenue' if retenu else 'non retenue'}")

    ecarts = pd.read_csv(TABLES_DIR / "equivalent_pib.csv")
    ecarts = ecarts[(ecarts["source"] == "D15 (référence)") & (ecarts["commune"] == "Fnideq")]
    elasticites = dict(ELASTICITES_ROBERTS)
    if retenu:
        elasticites.update({"D40, β": principal["beta"], "D40, borne basse": principal["ic95_bas"],
                            "D40, borne haute": principal["ic95_haut"]})
    lignes = []
    for _, e in ecarts.iterrows():
        for nom, eps in elasticites.items():
            lignes.append({"commune": e["commune"], "periode": e["periode"],
                           "ecart_lumiere_pct": e["ecart_lumiere_pct"], "elasticite": nom,
                           "valeur_elasticite": round(eps, 4),
                           "equivalent_pib_pct": round(equivalent(e["ecart_lumiere_pct"], eps), 2)})
    eq = pd.DataFrame(lignes)
    eq.to_csv(TABLES_DIR / "elasticite_regionale_equivalent_pib.csv", index=False, encoding="utf-8",
              lineterminator="\n")
    print("\n" + eq.to_string(index=False))


if __name__ == "__main__":
    main()
