"""NO₂ troposphérique (Sentinel-5P) : Fnideq a-t-elle moins de NO₂ qu'avant le choc, par rapport aux donneuses ? (D42)

Règle fixée avant le calcul : docs/DECISIONS.md, D42 (commit 52e8dbd).

- y = ln(NO₂ du mois) − ln(NO₂ du même mois de l'année de référence, octobre 2018 - septembre 2019) ;
- écart de phase d'une commune = moyenne de y sur la phase − moyenne des donneuses ;
- test par permutation : chaque donneuse traitée à tort face aux autres ; unilatéral (moins
  de NO₂) et bilatéral (valeur absolue) ; p = rang ÷ (donneuses + 1).
  Donneuses de D15 (référence) et de D4 (variante b) ; géométrie « commune » (référence)
  et « zone_5km » (variante a).

Sorties : reports/tables/no2_ecarts.csv, no2_series.csv, reports/figures/21_no2_tropomi.png.
Usage : python -m src.causal.no2
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.controle_synthetique import TRAITEES
from src.config import FIGURES_DIR, NO2_CSV, TABLES_DIR

REFERENCE = ("2018-10", "2019-09")
PHASES = {"2. Frontière ouverte, sans contrebande": ("2019-11", "2020-02"),
          "3. Frontière fermée": ("2020-03", "2022-05"),
          "4. Réouverture + zones d'activités": ("2022-06", "2026-10")}
JOURS_MIN = 3
FIGURE = FIGURES_DIR / "21_no2_tropomi.png"
BLEU, ORANGE, VERT, GRIS, TEXTE, TEXTE_2 = "#2a78d6", "#eb6834", "#1f9e74", "#8a8984", "#0b0b0b", "#52514e"


def series(df: pd.DataFrame, communes: list[str]) -> pd.DataFrame:
    d = df[df["commune"].isin(communes)].copy()
    d.loc[d["jours_moy"] < JOURS_MIN, "no2_mol_m2"] = np.nan
    large = d.pivot(index="mois", columns="commune", values="no2_mol_m2")
    large.index = pd.PeriodIndex(large.index, freq="M")
    negatives = [c for c in large.columns if (large[c] <= 0).any()]
    for c in negatives:
        print(f"  {c} retirée (moyenne mensuelle négative ou nulle au moins un mois)")
    large = large.drop(columns=negatives)
    ref = large[(large.index >= pd.Period(REFERENCE[0], "M")) & (large.index <= pd.Period(REFERENCE[1], "M"))]
    ref.index = ref.index.month
    apres = large[large.index >= pd.Period("2019-11", "M")]
    base = ref.reindex(apres.index.month)
    base.index = apres.index
    return np.log(apres) - np.log(base)


def ecarts(y: pd.DataFrame, donneuses: list[str]) -> list[dict]:
    lignes = []
    for phase, (debut, fin) in PHASES.items():
        moy = y[(y.index >= pd.Period(debut, "M")) & (y.index <= pd.Period(fin, "M"))].mean()
        don = [d for d in donneuses if d in moy.index and pd.notna(moy[d])]
        placebos = np.array([moy[d] - moy[[o for o in don if o != d]].mean() for d in don])
        for c in [t for t in TRAITEES if t in moy.index]:
            ecart = moy[c] - moy[don].mean()
            rang_u = 1 + int((placebos <= ecart).sum())
            rang_b = 1 + int((np.abs(placebos) >= abs(ecart)).sum())
            lignes.append({"phase": phase, "commune": c, "type": "traitee", "ecart_log": ecart,
                           "ecart_pct": 100 * (np.exp(ecart) - 1), "rang_unilateral": rang_u,
                           "rang_bilateral": rang_b, "n_unites": len(don) + 1,
                           "p_unilateral": rang_u / (len(don) + 1), "p_bilateral": rang_b / (len(don) + 1)})
        for d, e in zip(don, placebos):
            lignes.append({"phase": phase, "commune": d, "type": "placebo", "ecart_log": e,
                           "ecart_pct": 100 * (np.exp(e) - 1)})
    return lignes


def tracer(y: pd.DataFrame, donneuses: list[str]) -> None:
    lisse = y.rolling(6, min_periods=4).mean()
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.09, right=0.79, top=0.79, bottom=0.12)
    x = lisse.index.to_timestamp()
    don = [d for d in donneuses if d in lisse.columns]
    for i, d in enumerate(don):
        ax.plot(x, 100 * (np.exp(lisse[d]) - 1), color=GRIS, lw=0.8, alpha=0.45,
                label=f"Donneuses de D15 ({len(don)})" if i == 0 else None)
    ax.plot(x, 100 * (np.exp(lisse[don].mean(axis=1)) - 1), color=TEXTE_2, lw=1.8, ls=(0, (4, 2)),
            label="Moyenne des donneuses")
    for c, couleur in zip(TRAITEES, (BLEU, ORANGE, VERT)):
        if c in lisse.columns:
            ax.plot(x, 100 * (np.exp(lisse[c]) - 1), color=couleur, lw=2, label=c)
    ax.axhline(0, color=TEXTE_2, lw=0.6)
    for date, texte in [("2020-03-01", "Frontière\nfermée"), ("2022-06-01", "Réouverture")]:
        ax.axvline(pd.Timestamp(date), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)))
        ax.text(pd.Timestamp(date), 1.01, " " + texte, transform=ax.get_xaxis_transform(),
                fontsize=7.5, color=TEXTE_2, va="bottom")
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.set_ylabel("NO₂ troposphérique, écart au même\nmois de 2018-2019 (%, moyenne sur 6 mois)", color=TEXTE_2,
                  fontsize=9)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    fig.text(0.09, 0.93, "Dioxyde d'azote (Sentinel-5P) par rapport à l'année avant le choc",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.09, 0.865, "Chaque mois comparé au même mois d'octobre 2018 - septembre 2019 ; "
             "moyenne glissante sur 6 mois.\nContour de chaque commune ; donneuses de D15.",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.09, 0.02, "Source : Copernicus Sentinel-5P TROPOMI, NO₂ troposphérique, produit hors ligne de "
             "niveau 3 (Earth Engine) ; calculs de l'équipe (D42).", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    df = pd.read_csv(NO2_CSV)
    groupes = {"D15": sorted(df.loc[df["donneuse_d15"], "commune"].unique()),
               "D4": sorted(df.loc[df["donneuse_d4"], "commune"].unique())}
    lignes, series_ref = [], None
    for geometrie in ["commune", "zone_5km"]:
        g = df[df["geometrie"] == geometrie]
        for groupe, donneuses in groupes.items():
            print(f"{geometrie}, donneuses de {groupe} :")
            y = series(g, TRAITEES + donneuses)
            for l in ecarts(y, donneuses):
                lignes.append({"geometrie": geometrie, "groupe": groupe, **l})
            if geometrie == "commune" and groupe == "D15":
                series_ref = y
                tracer(y, donneuses)
    tab = pd.DataFrame(lignes)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "no2_ecarts.csv", index=False, encoding="utf-8", lineterminator="\n")
    s = series_ref.copy()
    s.index = s.index.astype(str)
    s.rename_axis("mois").reset_index().to_csv(TABLES_DIR / "no2_series.csv", index=False, encoding="utf-8",
                                                lineterminator="\n")
    pd.set_option("display.width", 220)
    t = tab[tab["type"] == "traitee"]
    print(t[["geometrie", "groupe", "phase", "commune", "ecart_pct", "rang_unilateral", "rang_bilateral",
             "n_unites", "p_unilateral", "p_bilateral"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
