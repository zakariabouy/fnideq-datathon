"""Dataset final du concours : un panel commune × mois et une table par commune (livrable ; D57).

Rassemble, sans rien recalculer, les séries propres déjà produites par le dépôt :
- lumière NOAA VIIRS (D2, D7), Black Marble masqué (D33), dépôts et crédits de Bank Al-Maghrib (D16, D27),
  activité fusionnée par le filtre de Kalman face aux villes du pays (D34), radar Sentinel-1 (D35),
  bâti Dynamic World (D12, D21), NO₂ Sentinel-5P (D42) ;
- par commune : son rôle, ses groupes de donneuses (D4, D15, D16, D27, D34) et les chiffres du HCP
  (RGPH 2014 et 2024, pauvreté multidimensionnelle ; D9, D23).

Quand une commune figure dans plusieurs fichiers d'une même mesure, le script vérifie que les
valeurs sont les mêmes avant d'en garder une.

Sorties : data/processed/dataset_final_mensuel.csv, data/processed/dataset_final_communes.csv
Usage   : python -m src.clean.dataset_final
"""
from __future__ import annotations

import pandas as pd

from src.config import (DATA_PROCESSED, DW_CSV, DW_ELARGI_CSV, HCP_CSV, HCP_ELARGI_CSV, NO2_CSV, TABLES_DIR,
                        SENTINEL1_CSV, SENTINEL1_ELARGI_CSV)

MENSUEL_CSV = DATA_PROCESSED / "dataset_final_mensuel.csv"
COMMUNES_CSV = DATA_PROCESSED / "dataset_final_communes.csv"
CLES = ["commune", "mois"]


def lire(*fichiers, colonnes: dict[str, str]) -> pd.DataFrame:
    """Empile les fichiers, renomme les colonnes gardées et vérifie les doublons commune × mois."""
    d = pd.concat([pd.read_csv(f) for f in fichiers], ignore_index=True)
    d = d[CLES + list(colonnes)].rename(columns=colonnes)
    valeurs = list(colonnes.values())
    doublons = d[d.duplicated(CLES, keep=False)]
    if not doublons.empty:
        ecart = doublons.groupby(CLES)[valeurs].agg(lambda s: s.max() - s.min()).abs().max().max()
        if ecart > 1e-6:
            raise SystemExit(f"Valeurs différentes pour une même commune et un même mois ({valeurs}) : {ecart}")
    return d.drop_duplicates(CLES)


def groupes(fichier: str, statut: str) -> set[str]:
    d = pd.read_csv(DATA_PROCESSED / fichier)
    return set(d.loc[d["statut"] == statut, "commune"])


def main() -> None:
    p = DATA_PROCESSED
    mesures = [
        lire(p / "indice_mensuel.csv", p / "indice_mensuel_elargi.csv", p / "indice_mensuel_bam.csv",
             colonnes={"sol_masque": "lumiere_noaa", "indice": "indice_lumiere_noaa"}),
        lire(p / "indice_bm_gee.csv", p / "indice_bm_gee_elargi.csv",
             colonnes={"indice": "indice_lumiere_blackmarble"}),
        lire(p / "indice_bam.csv", p / "indice_bam_elargi.csv",
             colonnes={"guichets": "guichets", "depots_kdh": "depots_kdh", "credits_kdh": "credits_kdh",
                       "indice_depots": "indice_depots", "indice_credits": "indice_credits"}),
        lire(p / "indice_kalman_elargi.csv", colonnes={"indice_activite": "indice_activite_kalman"}),
        lire(SENTINEL1_CSV, SENTINEL1_ELARGI_CSV, colonnes={"vv": "radar_vv"}),
        lire(DW_CSV, DW_ELARGI_CSV, colonnes={"part_bati": "part_bati_dw"}),
    ]
    no2 = pd.read_csv(NO2_CSV)
    mesures.append(lire_no2(no2))
    panel = mesures[0]
    for m in mesures[1:]:
        panel = panel.merge(m, on=CLES, how="outer")

    # Table des communes : identifiant, rôle et groupes de donneuses.
    ids = pd.concat([pd.read_csv(f)[["gid_4", "commune", "statut"]] for f in
                     [p / "indice_mensuel.csv", p / "indice_mensuel_elargi.csv", p / "indice_mensuel_bam.csv",
                      p / "indice_bam.csv", p / "indice_bam_elargi.csv"]]).drop_duplicates("commune")
    communes = ids[["gid_4", "commune"]].copy()
    communes["role"] = ids["statut"].where(ids["statut"].isin(["traitee", "voisine", "autre_frontaliere"]),
                                           "comparaison")
    for nom, fichier, statut in [("donneuse_d4", "indice_mensuel.csv", "donneuse"),
                                 ("donneuse_d15", "indice_mensuel_elargi.csv", "donneuse_elargie"),
                                 ("donneuse_d16", "indice_bam.csv", "donneuse"),
                                 ("donneuse_d27", "indice_bam_elargi.csv", "donneuse"),
                                 ("donneuse_d34", "indice_kalman_elargi.csv", "donneuse")]:
        communes[nom] = communes["commune"].isin(groupes(fichier, statut))
    hcp = pd.concat([pd.read_csv(HCP_CSV), pd.read_csv(HCP_ELARGI_CSV)]).drop_duplicates("commune")
    garder = ["commune", "menages_2014", "population_2014", "menages_2024", "population_2024", "var_population_pct",
              "var_menages_pct", "mpi_2014", "mpi_2024", "taux_pauvrete_2014", "taux_pauvrete_2024",
              "taux_vulnerabilite_2014", "taux_vulnerabilite_2024"]
    communes = communes.merge(hcp[garder], on="commune", how="left")
    # Chômage et taux d'emploi de 2024 (D64), chômage de 2014 des municipalités de la région TTA (D62).
    ch24 = pd.read_csv(TABLES_DIR / "chomage_2024_communes.csv")[["commune", "chomage", "taux_emploi"]]
    ch24 = ch24.rename(columns={"chomage": "chomage_2024", "taux_emploi": "taux_emploi_2024"})
    ch14 = pd.read_csv(TABLES_DIR / "emploi_rgph_communes.csv")[["commune", "chomage_2014"]]
    communes = communes.merge(ch24, on="commune", how="left").merge(ch14, on="commune", how="left")
    ordre = {"traitee": 0, "voisine": 1, "autre_frontaliere": 2, "comparaison": 3}
    communes = communes.sort_values(["role", "commune"], key=lambda s: s.map(ordre) if s.name == "role" else s)

    panel = panel[panel["commune"].isin(communes["commune"])]
    panel = communes[["gid_4", "commune"]].merge(panel, on="commune").sort_values(CLES)
    panel = panel[panel["mois"] <= "2026-10"]
    MENSUEL_CSV.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(MENSUEL_CSV, index=False, encoding="utf-8", lineterminator="\n", float_format="%.6g")
    communes.to_csv(COMMUNES_CSV, index=False, encoding="utf-8", lineterminator="\n", float_format="%.6g")
    print(f"{len(panel)} lignes, {panel['commune'].nunique()} communes, {panel['mois'].min()} → "
          f"{panel['mois'].max()} -> {MENSUEL_CSV}")
    print(panel.drop(columns=["gid_4", "commune", "mois"]).notna().sum().to_string())
    print(f"{len(communes)} communes -> {COMMUNES_CSV}")
    print(communes["role"].value_counts().to_string())
    print(communes[[c for c in communes if c.startswith("donneuse_")]].sum().to_string())


def lire_no2(no2: pd.DataFrame) -> pd.DataFrame:
    d = no2[no2["geometrie"] == "commune"]
    return lire_df(d, {"no2_mol_m2": "no2_mol_m2"})


def lire_df(d: pd.DataFrame, colonnes: dict[str, str]) -> pd.DataFrame:
    d = d[CLES + list(colonnes)].rename(columns=colonnes)
    if d.duplicated(CLES).any():
        raise SystemExit("Doublons commune × mois dans le NO₂")
    return d


if __name__ == "__main__":
    main()
