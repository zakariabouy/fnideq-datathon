"""Le choc vu de Sebta : lumière des enclaves et trafic Ro-Ro du port de Ceuta (D31).

Entrées : data/processed/indice_mensuel_enclaves.csv (Ceuta, Melilla), indice_mensuel.csv (Fnideq),
          indice_mensuel_elargi.csv (20 donneuses de D15), data/raw/puertos/puertos_mensuel.csv
Sorties : reports/figures/17_sebta_melilla_fnideq.png, reports/tables/sebta_port_glissements.csv

Descriptif, sans test :
- lumière : indice de D7 (base 2014-2018), moyenne mobile sur 12 mois ;
- port : tonnes Ro-Ro, somme mobile sur 12 mois, en base 100 = moyenne 2014-2018 ;
- table : variation sur un an, mois par mois, pour Ceuta, Melilla et le total des ports,
  autour du choc (octobre 2019 à février 2020, avant la fermeture de mars 2020).

Usage (depuis la racine du repo) :
    python -m src.viz.sebta
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from src.causal.controle_synthetique import BLEU, GRIS, TEXTE, TEXTE_2, ecrire
from src.config import (
    FIGURES_DIR,
    INDICE_CSV,
    INDICE_ELARGI_CSV,
    INDICE_ENCLAVES_CSV,
    PUERTOS_CSV,
)

ORANGE, AQUA = "#eb6834", "#1baf7a"
FOND = "#fcfcfb"
FIGURE = FIGURES_DIR / "17_sebta_melilla_fnideq.png"
DATES = {"2019-10-09": "Fin du portage\nà Sebta", "2020-03-13": "Frontières\nfermées", "2022-05-17": "Réouverture"}
FENETRE_CHOC = ("2019-10", "2020-02")


def lumieres() -> pd.DataFrame:
    e = pd.read_csv(INDICE_ENCLAVES_CSV)
    f = pd.read_csv(INDICE_CSV).query("commune == 'Fnideq'")
    d = pd.read_csv(INDICE_ELARGI_CSV).query("statut == 'donneuse_elargie'")
    large = pd.concat([e, f]).pivot(index="mois", columns="commune", values="indice")
    large["Donneuses de D15 (médiane)"] = d.groupby("mois")["indice"].median()
    large.index = pd.to_datetime(large.index)
    return large.sort_index().rolling(12, min_periods=12).mean()


def port(indicateur: str = "roro_t") -> tuple[pd.DataFrame, pd.DataFrame]:
    p = pd.read_csv(PUERTOS_CSV).query("indicateur == @indicateur")
    large = p.pivot(index="mois", columns="port", values="valeur").sort_index()
    large.index = pd.to_datetime(large.index)
    glissement = 100 * (large / large.shift(12) - 1)          # variation sur un an, mois par mois
    cumul = large.rolling(12, min_periods=12).sum()
    base = cumul.loc["2014-12":"2018-12"].mean()
    return 100 * cumul / base, glissement


def etiquettes(ax, points: list[tuple], ecart: float) -> None:
    """Étiquettes en bout de courbe, écartées d'au moins `ecart` (unités de l'axe y)."""
    points = sorted(points, key=lambda p: p[1])
    for i in range(1, len(points)):
        if points[i][1] - points[i - 1][1] < ecart:
            points[i] = (points[i][0], points[i - 1][1] + ecart, points[i][2])
    for x, y, texte in points:
        ax.annotate(texte, (x, y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8,
                    color=TEXTE, annotation_clip=False)


def contexte(ax) -> None:
    for date, libelle in DATES.items():
        ax.axvline(pd.Timestamp(date), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)), zorder=1)
    ax.tick_params(colors=TEXTE_2, labelsize=8, length=0)
    ax.grid(axis="y", color="#e4e3df", lw=0.6)
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color("#c9c8c3")


def main() -> None:
    lum = lumieres()
    roro, glissement = port()
    fenetre = glissement.loc[FENETRE_CHOC[0]:FENETRE_CHOC[1]]
    tableau = fenetre.round(1).rename_axis("mois").reset_index()
    tableau["mois"] = tableau["mois"].dt.strftime("%Y-%m")
    ecrire(tableau, "sebta_port_glissements.csv")

    fig, (haut, bas) = plt.subplots(2, 1, figsize=(10, 8.2), dpi=200)
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.08, right=0.83, top=0.86, bottom=0.08, hspace=0.3)
    for ax in (haut, bas):
        ax.set_facecolor(FOND)
        contexte(ax)
    styles = {"Fnideq": (BLEU, "-", 2.2), "Ceuta": (ORANGE, "-", 2.0), "Melilla": (AQUA, "-", 1.6),
              "Donneuses de D15 (médiane)": (GRIS, (0, (4, 2)), 1.6)}
    points = []
    for nom, (couleur, style, lw) in styles.items():
        s = lum[nom].dropna()
        haut.plot(s.index, s, color=couleur, ls=style, lw=lw)
        points.append((s.index[-1], s.iloc[-1], nom))
    etiquettes(haut, points, ecart=5)
    haut.set_title("Lumière nocturne (indice de D7, moyenne mobile sur 12 mois, 100 = 2014-2018)",
                   loc="left", fontsize=9, color=TEXTE)
    styles_port = {"Ceuta": (ORANGE, "-", 2.2), "Melilla": (AQUA, "-", 1.6),
                   "Total des ports": (GRIS, (0, (4, 2)), 1.6)}
    points = []
    for nom, (couleur, style, lw) in styles_port.items():
        s = roro[nom].dropna()
        bas.plot(s.index, s, color=couleur, ls=style, lw=lw)
        points.append((s.index[-1], s.iloc[-1], "Ensemble des ports espagnols" if nom == "Total des ports"
                       else f"Port de {nom}"))
    etiquettes(bas, points, ecart=5)
    bas.set_title("Trafic Ro-Ro (camions et remorques, tonnes), somme mobile sur 12 mois, 100 = 2014-2018",
                  loc="left", fontsize=9, color=TEXTE)
    for ax in (haut, bas):
        ax.set_xlim(pd.Timestamp("2014-12-01"), pd.Timestamp("2026-10-01"))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.text(0.08, 0.955, "Le choc vu de Sebta : lumière des deux enclaves et trafic du port de Ceuta",
             fontsize=12, fontweight="bold", color=TEXTE)
    fig.text(0.08, 0.925, "Pointillés : fin du portage à Sebta (9 octobre 2019), frontières fermées "
             "(13 mars 2020), réouverture (17 mai 2022). Descriptif, sans test (D31).", fontsize=8.5,
             color=TEXTE_2)
    fig.text(0.08, 0.012, "Sources : NOAA VIIRS ; geoBoundaries (CC BY 4.0) ; Puertos del Estado, estadística "
             "mensual ; calculs de l'équipe.", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("Ro-Ro, variation sur un an, octobre 2019 à février 2020 (%) :")
    print(tableau.to_string(index=False))
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
