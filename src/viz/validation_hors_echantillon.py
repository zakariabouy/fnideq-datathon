"""Figure 26 : la jumelle de Fnideq prédit-elle des trimestres qu'elle n'a pas vus ? (D87, exploratoire)

Entrée : reports/tables/remarques_prof/validation_hors_echantillon_series.csv et
         validation_hors_echantillon.csv (scripts/remarques_prof.py, retiré du dépôt le 08/12/2026, lisible dans l'historique Git au commit 6543535)
Sortie : reports/figures/26_validation_hors_echantillon_fnideq.png

Deux panneaux, un par coupure. Les poids de la jumelle sont ajustés sur les trimestres
d'avant la coupure seulement ; la zone grisée est prédite sans avoir servi à l'ajustement.
Tout s'arrête en 2019T3, avant le vrai choc.

Usage (depuis la racine du dépôt) :
    python -m src.viz.validation_hors_echantillon
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.causal.controle_synthetique import BLEU, GRIS, TEXTE, TEXTE_2, fr
from src.config import FIGURES_DIR, TABLES_DIR

ENTREE = TABLES_DIR / "remarques_prof"
FIGURE = FIGURES_DIR / "26_validation_hors_echantillon_fnideq.png"


def main() -> None:
    series = pd.read_csv(ENTREE / "validation_hors_echantillon_series.csv")
    resume = pd.read_csv(ENTREE / "validation_hors_echantillon.csv")
    series = series[series["periode"] != "après le choc"]
    coupures = list(series["coupure"].unique())

    fig, axes = plt.subplots(1, len(coupures), figsize=(10, 3.7), dpi=200, sharey=True)
    fig.patch.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.07, right=0.985, top=0.76, bottom=0.2, wspace=0.06)
    for ax, coupure, (_, r) in zip(axes, coupures, resume.iterrows()):
        s = series[series["coupure"] == coupure].reset_index(drop=True)
        x = range(len(s))
        debut_test = int((s["periode"] == "ajustement").sum())
        ax.set_facecolor("#fcfcfb")
        ax.axvspan(debut_test - 0.5, len(s) - 0.5, color="#f0efec", zorder=0)
        ax.axhline(100, color=TEXTE_2, lw=0.6, zorder=1)
        ax.plot(x, s["synthetique"], color=GRIS, lw=2, ls=(0, (4, 2)), zorder=3,
                label="Jumelle ajustée avant la coupure")
        ax.plot(x, s["observe"], color=BLEU, lw=2, zorder=4, label="Fnideq observée")
        ax.text((debut_test - 0.5 + len(s) - 0.5) / 2, 0.04, "Hors échantillon", transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=7.5, color=TEXTE_2)
        ticks = [i for i, t in enumerate(s["trimestre"]) if t.endswith("T1")]
        ax.set_xticks(ticks, [s["trimestre"][i][:4] for i in ticks])
        ax.set_xlim(-0.5, len(s) - 0.5)
        ax.tick_params(colors=TEXTE_2, labelsize=8.5, length=0)
        ax.grid(axis="y", color="#e4e3df", lw=0.6)
        for cote in ("top", "right", "left"):
            ax.spines[cote].set_visible(False)
        ax.spines["bottom"].set_color("#c9c8c3")
        ax.set_title(f"Ajustement {r['ajustement']}, test {r['test_hors_echantillon']}\n"
                     f"Erreur (RMSPE) : {fr(r['rmspe_ajustement'], 2)} à l'ajustement, "
                     f"{fr(r['rmspe_hors_echantillon'], 2)} hors échantillon",
                     fontsize=8.5, color=TEXTE, loc="left")
    axes[0].set_ylabel("Indice (100 = 2014-2018)", color=TEXTE_2, fontsize=9)
    poignees, libelles = axes[0].get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", bbox_to_anchor=(0.5, 0.045), ncol=2, fontsize=8,
               frameon=False, handlelength=1.8)
    fig.text(0.07, 0.93, "Avant le choc, la jumelle prédit des trimestres qu'elle n'a pas vus",
             fontsize=11, fontweight="bold", color=TEXTE)
    fig.text(0.07, 0.005, "Indice trimestriel corrigé de la saisonnalité, 2014T1-2019T3. Source : NOAA VIIRS (VCMSLCFG), "
             "GADM 4.1 ; calculs de l'équipe (pysyncon). Exploratoire (D87).", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Figure : {FIGURE}")


if __name__ == "__main__":
    main()
