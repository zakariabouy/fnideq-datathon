"""Pourquoi El Jadida est le placebo le plus fort des dépôts (D16) ? Analyse descriptive (D38).

Entrées : data/processed/indice_bam.csv (D16), data/raw/bam/bam_localites_mensuel.csv,
          reports/tables/sc_poids_bam_depots.csv, sc_trajectoires_bam_depots.csv (D16),
          reports/tables/sc_placebos_elargi.csv (lumières, D15)
Sorties : reports/tables/el_jadida_placebo.csv (jumelle d'El Jadida, trimestre par trimestre),
          el_jadida_croissance.csv (croissance des dépôts des donneuses avant et après 2018),
          el_jadida_guichets.csv (guichets d'El Jadida, de ses voisines et du Maroc, chaque juin),
          el_jadida_dar_bouazza.csv (part de Dar Bouazza dans les synthétiques des traitées)

Usage (depuis la racine du repo) :
    python -m src.causal.placebo_el_jadida
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.causal import controle_synthetique as cs
from src.config import BAM_CSV, INDICE_BAM_CSV, TABLES_DIR

VOISINES = ["EL JADIDA", "AZEMMOUR", "BIR JDID", "SIDI BENNOUR", "SIDI SMAIL", "LOUALIDIA", "JORF"]


def main() -> None:
    # 1. La jumelle d'El Jadida, comme dans les placebos de D16 (les 14 autres donneuses).
    trim, donneuses = cs.charger_trimestriel(INDICE_BAM_CSV, statut="donneuse", colonne="indice_depots")
    poids, traj = cs.ajuster(trim, "El Jadida", [d for d in donneuses if d != "El Jadida"], cs.DEBUT)
    pre, _, ratio = cs.rmspe(traj["ecart"], cs.DEBUT)
    traj = traj.assign(ecart_pct=100 * traj["ecart"] / traj["synthetique"]).rename_axis("trimestre").reset_index()
    traj["trimestre"] = traj["trimestre"].astype(str)
    cs.ecrire(traj.round(2), "el_jadida_placebo.csv")
    print("Jumelle d'El Jadida :", poids[poids > 0.01].round(3).to_dict(),
          f"; RMSPE avant {pre:.1f}, ratio {ratio:.1f}")

    # 2. Croissance annuelle moyenne des dépôts (log), 2014-2018 puis 2018-2025.
    b = pd.read_csv(INDICE_BAM_CSV)
    b["annee"] = b["mois"].str[:4].astype(int)
    g = b[b["statut"] == "donneuse"].groupby(["commune", "annee"])["depots_kdh"].mean().unstack()
    croissance = pd.DataFrame({
        "pct_an_2014_2018": 100 * (np.log(g[2018]) - np.log(g[2014])) / 4,
        "pct_an_2018_2025": 100 * (np.log(g[2025]) - np.log(g[2018])) / 7,
    })
    croissance["ralentissement"] = croissance["pct_an_2018_2025"] - croissance["pct_an_2014_2018"]
    cs.ecrire(croissance.round(1).sort_values("ralentissement").rename_axis("commune").reset_index(),
              "el_jadida_croissance.csv")

    # 3. Guichets chaque juin : El Jadida, ses voisines, et le Maroc.
    r = pd.read_csv(BAM_CSV, dtype={"code_localite": str})
    juin = r[r["mois"].str[5:7] == "06"]
    guichets = juin[juin["localite"].isin(VOISINES)].pivot(index="mois", columns="localite", values="guichets")
    guichets["MAROC"] = juin.groupby("mois")["guichets"].sum()
    cs.ecrire(guichets.reset_index(), "el_jadida_guichets.csv")

    # 4. Part de Dar Bouazza dans le niveau des synthétiques des traitées (D16), phase 4.
    w = pd.read_csv(TABLES_DIR / "sc_poids_bam_depots.csv")
    t = pd.read_csv(TABLES_DIR / "sc_trajectoires_bam_depots.csv")
    b["trimestre"] = pd.PeriodIndex(b["mois"], freq="Q").astype(str)
    db = b[b["commune"] == "Dar Bouazza"].groupby("trimestre")["indice_depots"].mean()
    lignes = []
    for c in cs.TRAITEES:
        poids_db = float(w.loc[(w["traitee"] == c) & (w["donneuse"] == "Dar Bouazza"), "poids"].sum())
        p4 = t[(t["commune"] == c) & t["phase"].str.startswith("4")].set_index("trimestre")
        lignes.append({"commune": c, "poids_dar_bouazza": poids_db,
                       "part_dans_synthetique_phase4": 100 * (poids_db * db.reindex(p4.index) / p4["synthetique"]).mean()})
    parts = pd.DataFrame(lignes).round(3)
    cs.ecrire(parts, "el_jadida_dar_bouazza.csv")

    lum = pd.read_csv(TABLES_DIR / "sc_placebos_elargi.csv")
    lum = lum[lum["type"] == "placebo"].assign(rang_unilateral=lambda d: d["ecart_standardise"].rank().astype(int))
    print("Lumière d'El Jadida (D15) :", lum[lum["commune"] == "El Jadida"][
        ["ratio", "ecart_standardise", "rang_unilateral"]].round(2).to_dict("records"))
    print(croissance.round(1).sort_values("ralentissement").head(4).to_string())
    print(guichets.to_string())
    print(parts.to_string(index=False))


if __name__ == "__main__":
    main()
