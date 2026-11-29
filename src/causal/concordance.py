"""Concordance des retournements de la lumière et des dépôts, commune par commune (D30).

Entrées : data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv (lumières, D7, D15)
          data/processed/indice_bam.csv (dépôts, D16)
Sorties : reports/tables/concordance_communes.csv, concordance_test.csv
          reports/figures/16_concordance_lumiere_depots.png

Méthode (docs/DECISIONS.md, D30, fixée avant le calcul), d'après Roberts (2021, p. 5) :
- écart à la tendance de ln(indice trimestriel), série par série et commune par commune :
  résidu sur une tendance linéaire (principale) ou sur des effets d'année (variante) ;
- C : part des trimestres où la lumière et les dépôts sont du même côté de leur tendance ;
- S0 (S1) : part des passages des dépôts d'un côté à l'autre de leur tendance accompagnés
  d'un passage de la lumière le même trimestre (à un trimestre près) ;
- test : la lumière d'une donneuse appariée aux dépôts d'une autre (permutation sans point
  fixe), 999 tirages, graine 42 ; p = part des tirages au moins aussi concordants.

Usage (depuis la racine du repo) :
    python -m src.causal.concordance
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.causal.controle_synthetique import (
    BLEU,
    GRIS,
    STATUT_ELARGI,
    TEXTE,
    TEXTE_2,
    TRAITEES,
    charger_trimestriel,
    ecrire,
    fr,
    milieu_trimestre,
)
from src.config import FIGURES_DIR, INDICE_BAM_CSV, INDICE_CSV, INDICE_ELARGI_CSV, SEED

TIRAGES = 999
TENDANCES = ("lineaire", "annee")
ORANGE = "#eb6834"
FOND = "#fcfcfb"
FIGURE = FIGURES_DIR / "16_concordance_lumiere_depots.png"


def charger() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """ln des indices trimestriels, une colonne par commune : lumières, dépôts, donneuses."""
    l_base, _ = charger_trimestriel(INDICE_CSV)
    l_elargi, _ = charger_trimestriel(INDICE_ELARGI_CSV, statut=STATUT_ELARGI)
    depots, donneuses = charger_trimestriel(INDICE_BAM_CSV, statut="donneuse", colonne="indice_depots")
    lumieres = pd.concat([l_base[l_base["commune"].isin(TRAITEES)],
                          l_elargi[l_elargi["commune"].isin(donneuses)]], ignore_index=True)
    manquantes = set(donneuses) - set(lumieres["commune"])
    if manquantes:
        raise ValueError(f"Donneuses de D16 sans lumières : {sorted(manquantes)}")
    large = lambda d: np.log(d.pivot(index="trimestre", columns="commune", values="indice").sort_index())
    return large(lumieres), large(depots[depots["commune"].isin(TRAITEES + donneuses)]), donneuses


def ecart_tendance(y: pd.Series, tendance: str) -> pd.Series:
    """Résidu de y sur une tendance linéaire du temps, ou sur des effets d'année."""
    if tendance == "annee":
        return y - y.groupby(y.index.year).transform("mean")
    t = np.array([p.year + (p.quarter - 1) / 4 for p in y.index])
    pente, constante = np.polyfit(t, y.to_numpy(), 1)
    return y - (constante + pente * t)


def bascules(signes: pd.Series) -> set:
    """Trimestres où le signe change par rapport au trimestre précédent (s'il est disponible)."""
    rang = pd.Series(signes.index.year * 4 + signes.index.quarter, index=signes.index)
    consecutifs = rang.diff().eq(1)
    return set(signes.index[consecutifs & (signes != signes.shift(1))])


def mesures(lum: pd.Series, dep: pd.Series, tendance: str) -> dict:
    """C, S0 et S1 pour une paire de séries (lumière, dépôts), sur leurs trimestres communs."""
    commun = pd.concat([lum, dep], axis=1, keys=["l", "d"]).dropna()
    if len(commun) < 8:
        return {"n_trimestres": len(commun), "accords": 0, "n_bascules_depots": 0, "s0": 0, "s1": 0}
    signe_l = np.sign(ecart_tendance(commun["l"], tendance))
    signe_d = np.sign(ecart_tendance(commun["d"], tendance))
    b_l, b_d = bascules(signe_l), bascules(signe_d)
    s0 = sum(q in b_l for q in b_d)
    s1 = sum(any(q + k in b_l for k in (-1, 0, 1)) for q in b_d)
    return {"n_trimestres": len(commun), "accords": int((signe_l == signe_d).sum()),
            "n_bascules_depots": len(b_d), "s0": s0, "s1": s1}


def regroupees(lignes: list[dict]) -> dict:
    n = sum(l["n_trimestres"] for l in lignes)
    nb = sum(l["n_bascules_depots"] for l in lignes)
    return {"C": sum(l["accords"] for l in lignes) / n, "S0": sum(l["s0"] for l in lignes) / nb,
            "S1": sum(l["s1"] for l in lignes) / nb}


def derangement(n: int, rng: np.random.Generator) -> np.ndarray:
    while True:
        p = rng.permutation(n)
        if not (p == np.arange(n)).any():
            return p


def analyser(lum: pd.DataFrame, dep: pd.DataFrame, donneuses: list[str], traitees: list[str],
             rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    communes, tests = [], []
    for tendance in TENDANCES:
        par_commune = {}
        for c in donneuses + traitees:
            m = mesures(lum[c], dep[c], tendance)
            par_commune[c] = m
            communes.append({"tendance": tendance, "commune": c,
                             "type": "traitee" if c in traitees else "donneuse", **m,
                             "C": m["accords"] / m["n_trimestres"],
                             "S0": m["s0"] / m["n_bascules_depots"] if m["n_bascules_depots"] else np.nan,
                             "S1": m["s1"] / m["n_bascules_depots"] if m["n_bascules_depots"] else np.nan})
        observe = regroupees([par_commune[c] for c in donneuses])
        hasard = {k: [] for k in observe}
        for _ in range(TIRAGES):
            p = derangement(len(donneuses), rng)
            r = regroupees([mesures(lum[donneuses[i]], dep[donneuses[p[i]]], tendance)
                            for i in range(len(donneuses))])
            for k in hasard:
                hasard[k].append(r[k])
        for k, v in observe.items():
            h = np.array(hasard[k])
            tests.append({"tendance": tendance, "mesure": k, "observe": v, "moyenne_hasard": h.mean(),
                          "p95_hasard": np.quantile(h, 0.95), "p": float((h >= v).mean()),
                          "tirages": TIRAGES, "valeurs_hasard": h})
    return pd.DataFrame(communes), pd.DataFrame(tests)


def tracer(lum: pd.DataFrame, dep: pd.DataFrame, tests: pd.DataFrame, communes: pd.DataFrame) -> None:
    fig, (haut, bas) = plt.subplots(2, 1, figsize=(10, 8), dpi=200, gridspec_kw={"height_ratios": [1.2, 1]})
    fig.patch.set_facecolor(FOND)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.87, bottom=0.08, hspace=0.42)
    haut.set_facecolor(FOND)
    commun = pd.concat([lum["Fnideq"], dep["Fnideq"]], axis=1, keys=["l", "d"]).dropna()
    # Trimestres manquants (2015, fin 2020) remis à vide : la courbe s'interrompt au lieu de les enjamber.
    tous = pd.period_range(commun.index.min(), commun.index.max(), freq="Q")
    x = milieu_trimestre(tous)
    for col, couleur, nom in (("l", BLEU, "Lumière"), ("d", ORANGE, "Dépôts")):
        r = ecart_tendance(commun[col], "lineaire").reindex(tous)
        haut.plot(x, 100 * (np.exp(r) - 1), color=couleur, lw=2, marker="o", ms=2.5, label=nom)
    haut.axhline(0, color=TEXTE_2, lw=0.6)
    c_fn = communes[(communes["tendance"] == "lineaire") & (communes["commune"] == "Fnideq")].iloc[0]
    haut.set_title(f"Fnideq : écart à la tendance linéaire, du même côté {fr(100 * c_fn['C'], 0)} % des trimestres "
                   "(la rupture de 2019 touche les deux séries)", loc="left", fontsize=9, color=TEXTE)
    haut.set_ylabel("Écart à la tendance (%)", color=TEXTE_2, fontsize=8.5)
    haut.legend(fontsize=8, frameon=False, loc="upper right", ncol=2)
    bas.set_facecolor(FOND)
    t = tests[(tests["tendance"] == "lineaire") & (tests["mesure"] == "C")].iloc[0]
    bas.hist(100 * t["valeurs_hasard"], bins=30, color=GRIS, alpha=0.7, label="Lumière et dépôts de communes différentes")
    bas.axvline(100 * t["observe"], color=BLEU, lw=2.2, label="Même commune (observé)")
    bas.set_title(f"15 donneuses : lumière et dépôts du même côté de leur tendance {fr(100 * t['observe'], 0)} % "
                  f"des trimestres, contre {fr(100 * t['moyenne_hasard'], 0)} % au hasard "
                  f"({'p < 0,001' if t['p'] == 0 else 'p = ' + fr(t['p'], 3)})",
                  loc="left", fontsize=9, color=TEXTE)
    bas.set_xlabel("Concordance des signes (% des trimestres)", color=TEXTE_2, fontsize=8.5)
    bas.legend(fontsize=8, frameon=False)
    for ax in (haut, bas):
        ax.tick_params(colors=TEXTE_2, labelsize=8, length=0)
        ax.grid(axis="y", color="#e4e3df", lw=0.6)
        for cote in ("top", "right", "left"):
            ax.spines[cote].set_visible(False)
        ax.spines["bottom"].set_color("#c9c8c3")
    fig.text(0.09, 0.955, "La lumière et les dépôts vont-ils dans le même sens ?", fontsize=12, fontweight="bold",
             color=TEXTE)
    fig.text(0.09, 0.925, "Indices trimestriels corrigés de la saisonnalité, écart à leur tendance linéaire. "
             "Méthode de Roberts (2021). Sources : NOAA VIIRS, Bank Al-Maghrib.", fontsize=8, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    lum, dep, donneuses = charger()
    communes, tests = analyser(lum, dep, donneuses, TRAITEES, np.random.default_rng(SEED))
    tracer(lum, dep, tests, communes)
    sortie = tests.drop(columns="valeurs_hasard")
    for df in (communes, sortie):
        for col in df.select_dtypes("float").columns:
            df[col] = df[col].round(4)
    ecrire(communes, "concordance_communes.csv")
    ecrire(sortie, "concordance_test.csv")
    print(f"{len(donneuses)} donneuses ; comparaison de Roberts (2021) : S0 = 43,5 % (masque EOG), 30,4 % (cluster)")
    print(sortie.to_string(index=False))
    print("\nPar commune (tendance linéaire) :")
    print(communes[communes["tendance"] == "lineaire"][["commune", "type", "n_trimestres", "C",
                                                         "n_bascules_depots", "S0", "S1"]].round(2).to_string(index=False))
    print(f"\nFigure : {FIGURE}")


if __name__ == "__main__":
    main()
