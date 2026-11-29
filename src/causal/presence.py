"""Présence mesurée par Ookla : Fnideq a-t-elle moins de monde qu'en 2019, par rapport aux donneuses ? (D37)

Entrée  : data/raw/ookla/ookla_trimestriel_communes.csv (src.collect.ookla)
Sorties : reports/tables/presence_ookla_ecarts.csv, presence_ookla_series.csv
          reports/figures/19_presence_ookla.png

Méthode (docs/DECISIONS.md, D37) :
- trimestres T1 à T3 seulement (pas de 4e trimestre avant le choc) ;
- y = ln(mesure du trimestre) − ln(mesure du même trimestre de 2019), à partir de 2020 ;
  mesure : appareils (devices) ; variante : tests ;
- une commune sans appareil (ou sans test) un trimestre utilisé sort du panel ;
- écart de phase d'une commune = moyenne de y sur la phase − moyenne des donneuses ;
  phase 3 : 2020T2 à 2022T1 ; phase 4 (principale) : 2022T2 à la fin ;
- test par permutation unilatéral : chaque donneuse traitée à tort face aux autres,
  p = rang ÷ (donneuses + 1). Donneuses de D15 (référence) et de D4 (variante).

Usage (depuis la racine du repo) :
    python -m src.causal.presence
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.controle_synthetique import TRAITEES, ecrire
from src.config import FIGURES_DIR, OOKLA_CSV

PHASES = {"3. Frontière fermée": ("2020Q2", "2022Q1"), "4. Réouverture + zone d'activités": ("2022Q2", "2099Q4")}
MESURES = {"devices": "appareils", "tests": "tests"}
FIGURE = FIGURES_DIR / "19_presence_ookla.png"
BLEU, ORANGE, VERT, GRIS, TEXTE, TEXTE_2 = "#2a78d6", "#eb6834", "#1f9e74", "#8a8984", "#0b0b0b", "#52514e"


def series(df: pd.DataFrame, mesure: str, communes: list[str]) -> pd.DataFrame:
    """y par commune et par trimestre (T1 à T3, à partir de 2020) ; communes à zéro retirées."""
    d = df[df["commune"].isin(communes)].copy()
    d["periode"] = pd.PeriodIndex(d["trimestre"], freq="Q")
    d = d[d["periode"].dt.quarter <= 3]
    large = d.pivot(index="periode", columns="commune", values=mesure)
    zero = [c for c in large.columns if (large[c] <= 0).any()]
    for c in zero:
        print(f"  {mesure} : {c} retirée (aucun {MESURES[mesure][:-1]} au moins un trimestre)")
    large = large.drop(columns=zero)
    base = large[large.index.year == 2019]
    base.index = base.index.quarter
    apres = large[large.index.year >= 2020]
    ref = base.reindex(apres.index.quarter)
    ref.index = apres.index
    return np.log(apres) - np.log(ref)


def ecarts(y: pd.DataFrame, donneuses: list[str]) -> list[dict]:
    lignes = []
    for phase, (debut, fin) in PHASES.items():
        moy = y[(y.index >= pd.Period(debut, "Q")) & (y.index <= pd.Period(fin, "Q"))].mean()
        don = [d for d in donneuses if d in moy.index]
        placebos = {d: moy[d] - moy[[o for o in don if o != d]].mean() for d in don}
        valeurs = np.array(list(placebos.values()))
        for c in [t for t in TRAITEES if t in moy.index]:
            ecart = moy[c] - moy[don].mean()
            rang = 1 + int((valeurs <= ecart).sum())
            lignes.append({"phase": phase, "commune": c, "type": "traitee", "ecart_log": ecart,
                           "ecart_pct": 100 * (np.exp(ecart) - 1), "rang": rang,
                           "n_unites": len(don) + 1, "p_unilateral": rang / (len(don) + 1)})
        for d, e in placebos.items():
            lignes.append({"phase": phase, "commune": d, "type": "placebo", "ecart_log": e,
                           "ecart_pct": 100 * (np.exp(e) - 1)})
    return lignes


def tracer(y: pd.DataFrame, donneuses: list[str]) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.09, right=0.79, top=0.79, bottom=0.12)
    x = np.arange(len(y.index))
    don = [d for d in donneuses if d in y.columns]
    for i, d in enumerate(don):
        ax.plot(x, 100 * (np.exp(y[d]) - 1), color=GRIS, lw=0.8, alpha=0.45,
                label=f"Donneuses de D15 ({len(don)})" if i == 0 else None)
    ax.plot(x, 100 * (np.exp(y[don].mean(axis=1)) - 1), color=TEXTE_2, lw=1.8, ls=(0, (4, 2)),
            label="Moyenne des donneuses")
    for c, couleur in zip(TRAITEES, (BLEU, ORANGE, VERT)):
        if c in y.columns:
            ax.plot(x, 100 * (np.exp(y[c]) - 1), color=couleur, lw=2, label=c)
    ax.axhline(0, color=TEXTE_2, lw=0.6)
    reouverture = list(y.index).index(pd.Period("2022Q2", "Q"))
    ax.axvline(reouverture - 0.5, color=TEXTE_2, lw=0.8, ls=(0, (3, 3)))
    ax.text(reouverture - 0.4, 1.01, "Réouverture\n(mai 2022)", transform=ax.get_xaxis_transform(),
            fontsize=7.5, color=TEXTE_2, va="bottom")
    ax.set_xticks(x[::3])
    ax.set_xticklabels([str(p.year) for p in y.index[::3]], fontsize=8.5, color=TEXTE_2)
    ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
    ax.set_ylabel("Appareils Speedtest, écart au même\ntrimestre de 2019 (%)", color=TEXTE_2, fontsize=9)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    fig.text(0.09, 0.93, "Présence mesurée par Ookla : appareils Speedtest par rapport à 2019",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.09, 0.865, "Trimestres 1 à 3 seulement, chacun comparé au même trimestre de 2019 (avant le choc).\n"
             "Creux de 2022T1 : données Ookla presque vides pour la zone ce trimestre-là.",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.09, 0.02, "Source : Speedtest by Ookla Global Fixed and Mobile Network Performance Maps (CC BY-NC-SA 4.0), "
             "tuiles mobiles ; calculs de l'équipe.", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    df = pd.read_csv(OOKLA_CSV)
    groupes = {"D15": sorted(df.loc[df["donneuse_d15"], "commune"].unique()),
               "D4": sorted(df.loc[df["statut"] == "donneuse", "commune"].unique())}
    lignes, toutes_series = [], []
    for mesure in MESURES:
        for groupe, donneuses in groupes.items():
            print(f"{mesure}, donneuses de {groupe} :")
            y = series(df, mesure, TRAITEES + donneuses)
            for l in ecarts(y, donneuses):
                lignes.append({"mesure": mesure, "groupe": groupe, **l})
            if mesure == "devices" and groupe == "D15":
                tracer(y, donneuses)
                toutes_series.append(y.rename_axis("trimestre").reset_index().melt(
                    id_vars="trimestre", var_name="commune", value_name="y"))
    res = pd.DataFrame(lignes)
    for col in ("ecart_log", "ecart_pct", "p_unilateral"):
        res[col] = res[col].round(4)
    for col in ("rang", "n_unites"):
        res[col] = res[col].astype("Int64")
    ecrire(res, "presence_ookla_ecarts.csv")
    s = pd.concat(toutes_series, ignore_index=True)
    s["trimestre"] = s["trimestre"].astype(str)
    s["y"] = s["y"].round(4)
    ecrire(s, "presence_ookla_series.csv")
    print("\nÉcart des traitées aux donneuses (ln, % et rang unilatéral) :")
    print(res[res["type"] == "traitee"].drop(columns="type").round(3).to_string(index=False))
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
