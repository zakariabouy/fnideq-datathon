"""Équivalent PIB de l'écart de lumière, avec l'élasticité publiée par Roberts (2021) (D29).

Entrées : tables déjà publiées du contrôle synthétique des lumières
          reports/tables/sc_trajectoires_elargi*.csv, sc_phases_elargi*.csv (D15, D28)
          reports/tables/halo_effets.csv (D22)
Sortie  : reports/tables/equivalent_pib.csv

Calcul : pour un écart de lumière e (en % de la synthétique), équivalent PIB
= 100 × [(1 + e/100)^ε − 1], avec ε = 0,262 et 0,295 (Roberts 2021, p. 5, 2012T3-2020T1)
et 0,36 (même source, 2014T1-2020T1). Aucune donnée nouvelle, aucun test.

Usage (depuis la racine du repo) :
    python -m src.causal.equivalent_pib
"""
from __future__ import annotations

import pandas as pd

from src.causal.controle_synthetique import DEBUT, ecrire
from src.config import TABLES_DIR

ELASTICITES = {"eps_0262": 0.262, "eps_0295": 0.295, "eps_036": 0.36}
PHASE4 = "4. Réouverture + zone d'activités"
# Source -> suffixe des tables du contrôle synthétique des lumières.
SOURCES_SC = {
    "D15 (référence)": "elargi",
    "D28 sans juin": "elargi_sans-mois-6",
    "D28 sans l'été": "elargi_sans-mois-6-7-8-9",
    "D28 fin en juin 2026": "elargi_fin-2026T2",
}


def equivalent(ecart_pct: float, eps: float) -> float:
    return 100 * ((1 + ecart_pct / 100) ** eps - 1)


def ecarts() -> pd.DataFrame:
    lignes = []
    for source, suffixe in SOURCES_SC.items():
        traj = pd.read_csv(TABLES_DIR / f"sc_trajectoires_{suffixe}.csv")
        traj = traj[traj["trimestre"] >= str(DEBUT)]
        phases = pd.read_csv(TABLES_DIR / f"sc_phases_{suffixe}.csv")
        communes = ["Fnideq", "M'diq", "Martil"] if source.startswith("D15") else ["Fnideq"]
        for commune in communes:
            t = traj[traj["commune"] == commune]
            lignes.append({"source": source, "commune": commune, "periode": f"depuis {DEBUT}",
                           "ecart_lumiere_pct": 100 * t["ecart"].mean() / t["synthetique"].mean()})
            p = phases[(phases["commune"] == commune) & (phases["phase"] == PHASE4)]
            lignes.append({"source": source, "commune": commune, "periode": "phase 4 (depuis mai 2022)",
                           "ecart_lumiere_pct": float(p["ecart_pct"].iloc[0])})
    halo = pd.read_csv(TABLES_DIR / "halo_effets.csv").set_index("variante").loc["Sans la bande de 2 km"]
    lignes.append({"source": "D22 sans la bande de 2 km", "commune": "Fnideq", "periode": f"depuis {DEBUT}",
                   "ecart_lumiere_pct": halo["ecart_apres_pct"]})
    lignes.append({"source": "D22 sans la bande de 2 km", "commune": "Fnideq",
                   "periode": "phase 4 (depuis mai 2022)", "ecart_lumiere_pct": halo["ecart_phase4_pct"]})
    return pd.DataFrame(lignes)


def main() -> None:
    tableau = ecarts()
    for nom, eps in ELASTICITES.items():
        tableau[f"equivalent_pib_{nom}_pct"] = tableau["ecart_lumiere_pct"].map(lambda e: equivalent(e, eps))
    tableau = tableau.round(2)
    ecrire(tableau, "equivalent_pib.csv")
    print("Équivalent PIB de l'écart de lumière (élasticités de Roberts 2021 : 0,262 ; 0,295 ; 0,36) :")
    print(tableau.to_string(index=False))
    fn = tableau[tableau["commune"] == "Fnideq"]
    for periode, g in fn.groupby("periode"):
        bas = g[[c for c in g.columns if c.startswith("equivalent")]].min().min()
        haut = g[[c for c in g.columns if c.startswith("equivalent")]].max().max()
        print(f"\nFnideq, {periode} : lumière {g['ecart_lumiere_pct'].min():.0f} à {g['ecart_lumiere_pct'].max():.0f} %, "
              f"équivalent PIB {bas:.0f} à {haut:.0f} % selon la spécification et l'élasticité")


if __name__ == "__main__":
    main()
