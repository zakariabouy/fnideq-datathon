"""Réplication à la frontière de Melilla : Nador et Beni Ansar (D26).

Entrées : data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv (lumières, D7 et D15)
          data/processed/indice_bam.csv (dépôts des donneuses de D16)
          data/raw/bam/bam_localites_mensuel.csv (dépôts de Nador, 500, et de Beni Ansar, 511)
Sorties : reports/tables/melilla_effets.csv, melilla_trajectoires.csv, melilla_placebos.csv
          reports/figures/15_melilla_nador_beni_ansar.png

Méthode (docs/DECISIONS.md, D26, fixée avant le calcul) : contrôle synthétique de
D15 et D16 (`ajuster`), début du traitement en 2018T3 (fermeture de la douane
commerciale de Beni Ensar, août 2018) ; variante en 2020T2 (fin du portage le
11 mars 2020). Placebos recalculés pour chaque date ; deux tests (ratio RMSPE,
bilatéral ; écart moyen ÷ RMSPE avant, unilatéral).

Usage (depuis la racine du repo) :
    python -m src.causal.melilla
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.controle_synthetique import (
    BLEU,
    GRIS,
    TEXTE,
    TEXTE_2,
    ajuster,
    charger_elargi,
    charger_trimestriel,
    ecart_moyen,
    ecrire,
    fr,
    milieu_trimestre,
    rmspe,
)
from src.config import BAM_CSV, FIGURES_DIR, INDICE_BAM_CSV
from src.indicator.indice_bam import indice

COMMUNES = {"Nador": "500", "Beni Ansar": "511"}  # commune -> code de localité BAM
DATES = {"principale": pd.Period("2018Q3", freq="Q"), "variante_2020T2": pd.Period("2020Q2", freq="Q")}
INDICATEURS = {"lumieres": "Lumières nocturnes (20 donneuses de D15)",
               "depots": "Dépôts bancaires (15 donneuses de D16)"}
# Phases de Melilla, d'après le mois du milieu du trimestre.
DOUANE, FIN_PORTAGE, REOUVERTURE = (pd.Period(m, freq="M") for m in ("2018-08", "2020-03", "2022-05"))
ORANGE = "#eb6834"
FOND = "#fcfcfb"
FIGURE = FIGURES_DIR / "15_melilla_nador_beni_ansar.png"


def phase_melilla(trimestre: pd.Period) -> str:
    milieu = trimestre.asfreq("M", how="start") + 1
    if milieu < DOUANE:
        return "1. Avant"
    if milieu < FIN_PORTAGE:
        return "2. Douane fermée, portage actif"
    if milieu < REOUVERTURE:
        return "3. Frontière fermée, fin du portage"
    return "4. Réouverture"


def panel_lumieres() -> tuple[pd.DataFrame, list[str]]:
    trim, donneuses = charger_elargi()
    base, _ = charger_trimestriel()
    melilla = base[base["commune"].isin(COMMUNES) & base["trimestre"].isin(set(trim["trimestre"]))]
    for commune in COMMUNES:
        if melilla.loc[melilla["commune"] == commune, "trimestre"].nunique() != trim["trimestre"].nunique():
            raise ValueError(f"Lumières de {commune} : trimestres manquants face aux donneuses de D15")
    return pd.concat([trim, melilla], ignore_index=True), donneuses


def panel_depots() -> tuple[pd.DataFrame, list[str]]:
    trim, donneuses = charger_trimestriel(INDICE_BAM_CSV, statut="donneuse", colonne="indice_depots")
    bam = pd.read_csv(BAM_CSV, dtype={"code_localite": str})
    bam = bam[bam["code_localite"].isin(COMMUNES.values())].dropna(subset=["depots_kdh"])
    bam["commune"] = bam["code_localite"].map({v: k for k, v in COMMUNES.items()})
    bam["mois"] = pd.to_datetime(bam["mois"])
    large = bam.pivot(index="mois", columns="commune", values="depots_kdh").astype(float)
    long = indice(large).stack().rename("indice").reset_index()  # formule et années de base de D16
    long["trimestre"] = long["mois"].dt.to_period("Q")
    melilla = long.groupby(["commune", "trimestre"], as_index=False).agg(
        indice=("indice", "mean"), n_mois=("indice", "count"))
    melilla = melilla[melilla["n_mois"] == 3].drop(columns="n_mois").assign(statut="autre_frontaliere")
    trimestres = set(trim["trimestre"])
    melilla = melilla[melilla["trimestre"].isin(trimestres)]
    for commune in COMMUNES:
        if melilla.loc[melilla["commune"] == commune, "trimestre"].nunique() != len(trimestres):
            raise ValueError(f"Dépôts de {commune} : trimestres manquants face aux donneuses de D16")
    return pd.concat([trim, melilla], ignore_index=True), donneuses


def analyser(indicateur: str, trim: pd.DataFrame, donneuses: list[str], nom_date: str,
             debut: pd.Period) -> tuple[list[dict], list[pd.DataFrame], list[dict]]:
    placebos = []
    for d in donneuses:
        _, traj = ajuster(trim, d, [c for c in donneuses if c != d], debut)
        pre, post, ratio = rmspe(traj["ecart"], debut)
        placebos.append({"indicateur": indicateur, "date": nom_date, "commune": d, "ratio": ratio,
                         "ecart_standardise": ecart_moyen(traj["ecart"], debut) / pre})
    ratios = np.array([p["ratio"] for p in placebos])
    standardises = np.array([p["ecart_standardise"] for p in placebos])
    n_unites = len(donneuses) + 1
    effets, trajectoires = [], []
    for commune in COMMUNES:
        _, traj = ajuster(trim, commune, donneuses, debut)
        pre, post, ratio = rmspe(traj["ecart"], debut)
        moyen = ecart_moyen(traj["ecart"], debut)
        apres = traj[traj.index >= debut]
        ligne = {"indicateur": indicateur, "date": nom_date, "debut": str(debut), "commune": commune,
                 "rmspe_avant": pre, "ratio": ratio, "rang": 1 + int((ratios >= ratio).sum()),
                 "ecart_standardise": moyen / pre,
                 "rang_unilateral": 1 + int((standardises <= moyen / pre).sum()), "n_unites": n_unites,
                 "ecart_apres_pct": 100 * apres["ecart"].mean() / apres["synthetique"].mean()}
        ligne["p_valeur"] = ligne["rang"] / n_unites
        ligne["p_unilateral"] = ligne["rang_unilateral"] / n_unites
        par_phase = traj.assign(phase=traj.index.map(phase_melilla)).groupby("phase")[["ecart", "synthetique"]].mean()
        for p, v in par_phase.iterrows():
            if not p.startswith("1."):
                ligne[f"ecart_phase{p[0]}_pct"] = 100 * v["ecart"] / v["synthetique"]
        effets.append(ligne)
        trajectoires.append(traj.rename_axis("trimestre").reset_index().assign(
            indicateur=indicateur, date=nom_date, commune=commune))
    return effets, trajectoires, placebos


def tracer(trajectoires: pd.DataFrame, effets: pd.DataFrame) -> None:
    t = trajectoires[trajectoires["date"] == "principale"]
    e = effets[effets["date"] == "principale"].set_index(["indicateur", "commune"])
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.6), dpi=200, sharex=True)
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.12, hspace=0.35, wspace=0.18)
    for i, indicateur in enumerate(INDICATEURS):
        for j, commune in enumerate(COMMUNES):
            ax = axes[i, j]
            ax.set_facecolor(FOND)
            s = t[(t["indicateur"] == indicateur) & (t["commune"] == commune)]
            x = milieu_trimestre(pd.PeriodIndex(s["trimestre"], freq="Q"))
            ax.axvspan(pd.Timestamp("2020-03-11"), pd.Timestamp("2022-05-17"), color="#f0efec", zorder=0)
            for date in ("2018-08-01", "2020-03-11"):
                ax.axvline(pd.Timestamp(date), color=TEXTE_2, lw=0.8, ls=(0, (3, 3)), zorder=1)
            ax.plot(x, s["synthetique"], color=GRIS, lw=1.8, ls=(0, (4, 2)), label=f"{commune} synthétique")
            ax.plot(x, s["observe"], color=BLEU, lw=2, label=f"{commune} observée")
            r = e.loc[(indicateur, commune)]
            ax.set_title(f"{commune}, {INDICATEURS[indicateur].split(' (')[0].lower()} : "
                         f"{fr(r['ecart_apres_pct'], 0, True)} % depuis 2018T3\nrangs {int(r['rang'])} et "
                         f"{int(r['rang_unilateral'])} sur {int(r['n_unites'])} (p unilatéral = "
                         f"{fr(r['p_unilateral'], 3)})", loc="left", fontsize=8.5, color=TEXTE)
            ax.tick_params(colors=TEXTE_2, labelsize=8, length=0)
            ax.grid(axis="y", color="#e4e3df", lw=0.6)
            for cote in ("top", "right", "left"):
                ax.spines[cote].set_visible(False)
            ax.spines["bottom"].set_color("#c9c8c3")
            if j == 0:
                ax.set_ylabel("Indice (base 100)", color=TEXTE_2, fontsize=8.5)
    axes[-1, 0].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[-1, 0].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.legend([plt.Line2D([], [], color=BLEU, lw=2), plt.Line2D([], [], color=GRIS, lw=1.8, ls=(0, (4, 2)))],
               ["Commune observée", "Commune synthétique (sans le choc)"], loc="lower center",
               bbox_to_anchor=(0.5, 0.03), ncol=2, fontsize=8, frameon=False)
    fig.text(0.07, 0.955, "Réplication à la frontière de Melilla : Nador et Beni Ansar", fontsize=12,
             fontweight="bold", color=TEXTE)
    fig.text(0.07, 0.925, "Contrôle synthétique de D15 et D16, début en 2018T3 (douane de Beni Ensar fermée en "
             "août 2018). Pointillés : août 2018 et 11 mars 2020 ; gris : frontière fermée.",
             fontsize=8, color=TEXTE_2)
    fig.text(0.07, 0.01, "Sources : NOAA VIIRS ; Bank Al-Maghrib ; El Faro de Melilla, Bladi, Público ; "
             "calculs de l'équipe (pysyncon).", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    panels = {"lumieres": panel_lumieres(), "depots": panel_depots()}
    effets, trajectoires, placebos = [], [], []
    for indicateur, (trim, donneuses) in panels.items():
        for nom_date, debut in DATES.items():
            e, t, p = analyser(indicateur, trim, donneuses, nom_date, debut)
            effets += e
            trajectoires += t
            placebos += p
            print(f"{indicateur}, début {debut} : {len(donneuses)} donneuses, ajusté")
    effets = pd.DataFrame(effets)
    trajectoires = pd.concat(trajectoires, ignore_index=True)
    trajectoires["trimestre"] = trajectoires["trimestre"].astype(str)
    placebos = pd.DataFrame(placebos)
    ecrire(effets.round(4), "melilla_effets.csv")
    ecrire(trajectoires[["indicateur", "date", "commune", "trimestre", "observe", "synthetique", "ecart"]].round(4),
           "melilla_trajectoires.csv")
    ecrire(placebos.round(4), "melilla_placebos.csv")
    tracer(trajectoires, effets)
    colonnes = ["indicateur", "date", "commune", "ecart_apres_pct", "ecart_phase2_pct", "ecart_phase3_pct",
                "ecart_phase4_pct", "rmspe_avant", "rang", "p_valeur", "rang_unilateral", "p_unilateral"]
    print("\nNador et Beni Ansar face aux donneuses (écarts en % de la synthétique) :")
    print(effets[[c for c in colonnes if c in effets.columns]].round(3).to_string(index=False))
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
