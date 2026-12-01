"""L'hôtellerie de Ceuta après la fin des porteurs, face aux 50 provinces espagnoles (D48 ; tâche 19).

Règle fixée avant le calcul : docs/DECISIONS.md, D48 (commit 228eb99).

Phase 2 (test) : g = moyenne, de novembre 2019 à février 2020, de ln(X du mois) − ln(X du même mois
un an plus tôt). Écart de Ceuta = g de Ceuta − moyenne des provinces ; rang unilatéral parmi
Ceuta et les 50 provinces, p = rang ÷ 51. Melilla montrée sans être classée.
Phase 4 (description) : y = ln(X du mois) − ln(X du même mois d'octobre 2018 - septembre 2019),
moyenne de juin 2022 au dernier mois, face aux provinces.

Mesures : nuitées, total (référence) ; nuitées des résidents à l'étranger ; voyageurs, total.
Entrée  : data/raw/ine/ine_hotels_mensuel.csv (src.collect.ine_hotels)
Sorties : reports/tables/sebta_hotels_ecarts.csv, reports/figures/24_sebta_hotels.png.
Usage   : python -m src.causal.sebta_hotels
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import FIGURES_DIR, INE_HOTELS_CSV, TABLES_DIR

MESURES = {"nuitées, total": ("pernoctaciones", "Total"),
           "nuitées des résidents à l'étranger": ("pernoctaciones", "Residentes en el Extranjero"),
           "voyageurs, total": ("viajeros", "Total")}
PHASE2 = ("2019-11", "2020-02")
REFERENCE = ("2018-10", "2019-09")
FIGURE = FIGURES_DIR / "24_sebta_hotels.png"
BLEU, ORANGE, GRIS, TEXTE, TEXTE_2 = "#2a78d6", "#eb6834", "#8a8984", "#0b0b0b", "#52514e"


def panel(df: pd.DataFrame, mesure: str, residence: str) -> pd.DataFrame:
    d = df[(df["mesure"] == mesure) & (df["residence"] == residence)
           & ((df["niveau"] == "province") | df["unite"].isin(["Ceuta", "Melilla"]))]
    large = d.pivot(index="mois", columns="unite", values="valeur")
    large.index = pd.PeriodIndex(large.index, freq="M")
    return large.where(large > 0)


def ecarts(large: pd.DataFrame) -> list[dict]:
    log = np.log(large)
    provinces = [c for c in large.columns if c not in ("Ceuta", "Melilla")]
    lignes = []
    # Phase 2 : glissement annuel.
    gliss = (log - log.shift(12))
    g = gliss[(gliss.index >= pd.Period(PHASE2[0], "M")) & (gliss.index <= pd.Period(PHASE2[1], "M"))].mean()
    # Phase 4 : écart au même mois de l'année de référence.
    ref = log[(log.index >= pd.Period(REFERENCE[0], "M")) & (log.index <= pd.Period(REFERENCE[1], "M"))]
    ref.index = ref.index.month
    apres = log[log.index >= pd.Period("2022-06", "M")]
    base = ref.reindex(apres.index.month)
    base.index = apres.index
    y4 = (apres - base).mean()
    for phase, stat in [("2 (nov. 2019 - févr. 2020, test)", g), ("4 (juin 2022 - fin, description)", y4)]:
        pool = [p for p in provinces if pd.notna(stat.get(p))]
        moyenne = stat[pool].mean()
        valeurs = stat[pool + ["Ceuta"]] - moyenne
        for unite in ["Ceuta", "Melilla"]:
            e = stat[unite] - moyenne
            rang = 1 + int((valeurs.drop("Ceuta") < e).sum()) if unite == "Ceuta" else None
            lignes.append({"phase": phase, "unite": unite, "valeur_log": stat[unite], "moyenne_provinces_log": moyenne,
                           "ecart_log": e, "ecart_pct": 100 * (np.exp(e) - 1), "rang_unilateral": rang,
                           "n_unites": len(pool) + 1 if unite == "Ceuta" else None,
                           "p_unilateral": rang / (len(pool) + 1) if unite == "Ceuta" else None})
    return lignes


def tracer(large: pd.DataFrame) -> None:
    log = np.log(large)
    gliss = 100 * (np.exp(log - log.shift(12)) - 1)
    gliss = gliss[(gliss.index >= pd.Period("2017-01", "M")) & (gliss.index <= pd.Period("2020-02", "M"))]
    provinces = [c for c in large.columns if c not in ("Ceuta", "Melilla")]
    x = gliss.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.09, right=0.8, top=0.79, bottom=0.12)
    q = gliss[provinces].quantile([0.1, 0.9], axis=1).T
    ax.fill_between(x, q[0.1], q[0.9], color=GRIS, alpha=0.25, lw=0, label="50 provinces (10 % - 90 %)")
    ax.plot(x, gliss[provinces].median(axis=1), color=TEXTE_2, lw=1.4, ls=(0, (4, 2)), label="Médiane des provinces")
    ax.plot(x, gliss["Melilla"], color=ORANGE, lw=1.3, label="Melilla")
    ax.plot(x, gliss["Ceuta"], color=BLEU, lw=2.2, label="Ceuta")
    ax.axhline(0, color=TEXTE_2, lw=0.6)
    ax.axvline(pd.Timestamp("2019-10-01"), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)))
    ax.text(pd.Timestamp("2019-10-01"), 1.01, " Fin des porteurs", transform=ax.get_xaxis_transform(), fontsize=7.5,
            color=TEXTE_2, va="bottom")
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.set_ylabel("Nuitées hôtelières, variation sur un an (%)", color=TEXTE_2, fontsize=9)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    fig.text(0.09, 0.93, "L'hôtellerie de Ceuta avant le Covid, face aux provinces espagnoles", fontsize=12,
             fontweight="bold", color=TEXTE)
    fig.text(0.09, 0.865, "Nuitées de chaque mois comparées au même mois un an plus tôt, de 2017 à février 2020.",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.09, 0.02, "Source : INE, Encuesta de Ocupación Hotelera (table 2074) ; calculs de l'équipe (D48).",
             fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    df = pd.read_csv(INE_HOTELS_CSV)
    lignes = []
    for nom, (mesure, residence) in MESURES.items():
        large = panel(df, mesure, residence)
        for l in ecarts(large):
            lignes.append({"mesure": nom, **l})
        if nom == "nuitées, total":
            tracer(large)
            g = large[["Ceuta"]].copy()
            g["glissement_pct"] = 100 * (large["Ceuta"] / large["Ceuta"].shift(12) - 1)
            print(g[(g.index >= pd.Period("2019-07", "M")) & (g.index <= pd.Period("2020-02", "M"))].round(1))
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "sebta_hotels_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
