"""Dater la rupture de la lumière de Fnideq nuit par nuit, avec Black Marble quotidien (D24).

Entrée  : data/raw/blackmarble/blackmarble_quotidien.csv (src.collect.blackmarble_quotidien_gee)
Sorties : reports/tables/rupture_quotidienne_serie.csv, rupture_quotidienne_resultats.csv
          reports/figures/12_rupture_quotidienne_fnideq.png

Méthode (docs/DECISIONS.md, D24, fixée avant le calcul) :
1. Nuit valide : au moins la moitié des pixels de la commune valides.
2. Écart aux années d'avant : ln(radiance) − ln(moyenne des nuits valides à ±7 jours
   de la même date en 2017 et en 2018), au moins 5 nuits de référence.
3. Principale : écart de Fnideq − médiane des écarts des donneuses de D15 valides
   la même nuit (au moins 10). Variante : écart de Fnideq seul.
4. Une rupture de la moyenne, du 1er août 2019 au 12 mars 2020, estimée par les
   moindres carrés sur les dates du 15 août au 31 décembre 2019 (14 nuits valides
   au moins de chaque côté) ; intervalle à 90 % par bootstrap par blocs mobiles de
   7 nuits sur les résidus (999 tirages, graine 42).

Usage (depuis la racine du repo) :
    python -m src.causal.rupture_quotidienne
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.controle_synthetique import BLEU, GRIS, TEXTE, TEXTE_2, ecrire, fr
from src.config import BM_QUOTIDIEN_CSV, FIGURES_DIR, SEED

SEUIL_VALIDE = 0.5
DEMI_FENETRE_J = 7
MIN_REFERENCE = 5
MIN_DONNEUSES = 10
PERIODE = ("2019-08-01", "2020-03-12")
CANDIDATS = ("2019-08-15", "2019-12-31")
MIN_COTE = 14
BLOC = 7
TIRAGES = 999
DATES_SOURCES = {"2019-08-31": "« fin août » (Bladi)", "2019-10-09": "fermeture de Tarajal II",
                 "2019-10-16": "blocage des produits alimentaires"}
STATUT_DONNEUSE = "donneuse_elargie"
FIGURE = FIGURES_DIR / "12_rupture_quotidienne_fnideq.png"
ORANGE = "#eb6834"
FOND = "#fcfcfb"


def ecarts_annees_avant(df: pd.DataFrame) -> pd.DataFrame:
    """Par commune et par nuit de la période : ln(radiance) − ln(référence 2017-2018)."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    valides = df[(df["part_valide"] >= SEUIL_VALIDE) & (df["rad_moy"] > 0)]
    nuits = valides[valides["date"].between(*PERIODE)]
    lignes = []
    for commune, d in valides.groupby("commune"):
        serie = d.set_index("date")["rad_moy"]
        for date, rad in nuits.loc[nuits["commune"] == commune, ["date", "rad_moy"]].itertuples(index=False):
            reference = []
            for annees in (1, 2):
                centre = date - pd.DateOffset(years=annees)
                fenetre = serie[(serie.index >= centre - pd.Timedelta(days=DEMI_FENETRE_J))
                                & (serie.index <= centre + pd.Timedelta(days=DEMI_FENETRE_J))]
                reference.extend(fenetre.tolist())
            if len(reference) >= MIN_REFERENCE:
                lignes.append({"commune": commune, "statut": d["statut"].iloc[0], "date": date,
                               "ecart": np.log(rad) - np.log(np.mean(reference))})
    return pd.DataFrame(lignes)


def serie_principale(ecarts: pd.DataFrame) -> pd.DataFrame:
    fn = ecarts[ecarts["commune"] == "Fnideq"].set_index("date")["ecart"].rename("ecart_fnideq")
    dn = ecarts[ecarts["statut"] == STATUT_DONNEUSE].groupby("date")["ecart"]
    serie = pd.concat([fn, dn.median().rename("mediane_donneuses"), dn.count().rename("n_donneuses")], axis=1, sort=True)
    serie = serie[serie["ecart_fnideq"].notna()].copy()
    serie["n_donneuses"] = serie["n_donneuses"].fillna(0).astype(int)
    serie["principale"] = np.where(serie["n_donneuses"] >= MIN_DONNEUSES,
                                   serie["ecart_fnideq"] - serie["mediane_donneuses"], np.nan)
    return serie.sort_index()


def rupture(y: pd.Series) -> tuple[pd.Timestamp | None, pd.Series]:
    """Date de rupture des moindres carrés et somme des carrés des résidus par date candidate."""
    y = y.dropna()
    candidats = pd.date_range(*CANDIDATS, freq="D")
    valeurs = y.to_numpy()
    ssr = {}
    for tau in candidats:
        avant = valeurs[y.index < tau]
        apres = valeurs[y.index >= tau]
        if len(avant) >= MIN_COTE and len(apres) >= MIN_COTE:
            ssr[tau] = ((avant - avant.mean()) ** 2).sum() + ((apres - apres.mean()) ** 2).sum()
    ssr = pd.Series(ssr, dtype=float)
    return (ssr.idxmin() if len(ssr) else None), ssr


def bootstrap(y: pd.Series, tau: pd.Timestamp, rng: np.random.Generator) -> np.ndarray:
    """Dates de rupture réestimées sur des séries simulées : modèle ajusté + blocs de résidus."""
    y = y.dropna()
    avant = y.index < tau
    ajuste = np.where(avant, y[avant].mean(), y[~avant].mean())
    residus = y.to_numpy() - ajuste
    n = len(residus)
    dates = []
    for _ in range(TIRAGES):
        debuts = rng.integers(0, n - BLOC + 1, size=int(np.ceil(n / BLOC)))
        tirage = np.concatenate([residus[d:d + BLOC] for d in debuts])[:n]
        t_star, _ = rupture(pd.Series(ajuste + tirage, index=y.index))
        dates.append(t_star)
    return np.array(dates, dtype="datetime64[ns]")


def resume(nom: str, y: pd.Series, rng: np.random.Generator) -> dict:
    tau, ssr = rupture(y)
    y = y.dropna()
    tirages = bootstrap(y, tau, rng)
    bas, haut = np.quantile(tirages.astype("int64"), [0.05, 0.95]).astype("datetime64[ns]")
    saut = y[y.index >= tau].mean() - y[y.index < tau].mean()
    ligne = {"specification": nom, "n_nuits": len(y), "date_rupture": tau.date().isoformat(),
             "ic90_debut": pd.Timestamp(bas).date().isoformat(), "ic90_fin": pd.Timestamp(haut).date().isoformat(),
             "moyenne_avant": y[y.index < tau].mean(), "moyenne_apres": y[y.index >= tau].mean(),
             "saut_pct": 100 * (np.exp(saut) - 1), "ssr_min": ssr.min()}
    for date, nom_date in DATES_SOURCES.items():
        ligne[f"ssr_{date}_rel"] = ssr.get(pd.Timestamp(date), np.nan) / ssr.min()
    return ligne


def tracer(serie: pd.DataFrame, resultats: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(10, 7.6), dpi=200, sharex=True)
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.86, bottom=0.12, hspace=0.32)
    for ax, (col, titre) in zip(axes, [("principale", "Fnideq − médiane des 20 donneuses de D15 (principale)"),
                                       ("ecart_fnideq", "Fnideq seule (variante)")]):
        ax.set_facecolor(FOND)
        y = serie[col].dropna()
        r = resultats.set_index("specification").loc[col]
        debut, fin = pd.Timestamp(r["ic90_debut"]), pd.Timestamp(r["ic90_fin"])
        ax.axvspan(debut, fin + pd.Timedelta(days=1), color="#dbe8f8", zorder=0, label="Intervalle à 90 % de la date")
        ax.scatter(y.index, 100 * (np.exp(y) - 1), s=7, color=GRIS, alpha=0.6, zorder=2, label="Une nuit valide")
        lisse = y.rolling("15D", min_periods=5).mean()
        ax.plot(lisse.index, 100 * (np.exp(lisse) - 1), color=TEXTE_2, lw=1.2, zorder=3,
                label="Moyenne mobile sur 15 jours")
        tau = pd.Timestamp(r["date_rupture"])
        for valeur, d0, d1 in [(r["moyenne_avant"], y.index.min(), tau), (r["moyenne_apres"], tau, y.index.max())]:
            ax.plot([d0, d1], [100 * (np.exp(valeur) - 1)] * 2, color=BLEU, lw=2.2, zorder=4)
        ax.plot([], [], color=BLEU, lw=2.2, label="Moyennes avant et après la rupture estimée")
        for date in DATES_SOURCES:
            ax.axvline(pd.Timestamp(date), color=ORANGE, lw=0.9, ls=(0, (3, 3)), zorder=1)
        ax.plot([], [], color=ORANGE, lw=0.9, ls=(0, (3, 3)), label="Dates des sources (31 août, 9 et 16 oct.)")
        ax.axhline(0, color=TEXTE_2, lw=0.6, zorder=1)
        ax.set_title(f"{titre} : rupture estimée le {tau:%d/%m/%Y} (intervalle à 90 % : {debut:%d/%m} – "
                     f"{fin:%d/%m/%Y}), saut de {fr(r['saut_pct'], 0, True)} %",
                     loc="left", fontsize=8.5, color=TEXTE)
        ax.set_ylabel("Écart aux mêmes dates\nde 2017-2018 (%)", color=TEXTE_2, fontsize=8.5)
        ax.tick_params(colors=TEXTE_2, labelsize=8, length=0)
        ax.grid(axis="y", color="#e4e3df", lw=0.6)
        for cote in ("top", "right", "left"):
            ax.spines[cote].set_visible(False)
        ax.spines["bottom"].set_color("#c9c8c3")
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator())
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    poignees, libelles = axes[0].get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.53, 0.01), ncol=3, fontsize=7.5,
               frameon=False)
    fig.text(0.09, 0.955, "Quand la lumière de Fnideq a-t-elle décroché ? Black Marble, nuit par nuit",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.09, 0.925, "Radiance de chaque nuit valide, comparée aux mêmes dates de 2017 et 2018 (±7 jours). "
             "Sources : NASA Black Marble VNP46A2 (Román et al., 2018) ; calculs de l'équipe.",
             fontsize=7.5, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    df = pd.read_csv(BM_QUOTIDIEN_CSV)
    ecarts = ecarts_annees_avant(df)
    serie = serie_principale(ecarts)
    print(f"{serie['principale'].notna().sum()} nuits valides pour la principale, "
          f"{serie['ecart_fnideq'].notna().sum()} pour Fnideq seule, du {PERIODE[0]} au {PERIODE[1]}")
    rng = np.random.default_rng(SEED)
    resultats = pd.DataFrame([resume("principale", serie["principale"], rng),
                              resume("ecart_fnideq", serie["ecart_fnideq"], rng)])
    for col in resultats.select_dtypes("float").columns:
        resultats[col] = resultats[col].round(4)
    sortie = serie.rename_axis("date").reset_index()
    sortie["date"] = sortie["date"].dt.strftime("%Y-%m-%d")
    ecrire(sortie.round(4), "rupture_quotidienne_serie.csv")
    ecrire(resultats, "rupture_quotidienne_resultats.csv")
    tracer(serie, resultats)
    print("\nRupture de la moyenne (moindres carrés), intervalle à 90 % par bootstrap par blocs :")
    print(resultats.to_string(index=False))
    print("\nssr_<date>_rel : somme des carrés des résidus à la date des sources ÷ minimum (1 = la meilleure date).")
    print(f"Figure : {FIGURE}")


if __name__ == "__main__":
    main()
