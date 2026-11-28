"""Données officielles du HCP pour nos communes : population 2014 et 2024, pauvreté.

Entrées : data/raw/hcp/ (trois fichiers Excel du HCP, voir data/raw/hcp/SOURCE.md)
          config/correspondance_hcp.csv (codes géographiques HCP de chaque commune)
Sortie  : data/processed/hcp_communes.csv, une ligne par commune (gid_4)

Jointure (docs/DECISIONS.md, D9) :
- Par code géographique du HCP, avec un contrôle : le nom HCP attendu doit
  apparaître dans le libellé de la ligne trouvée. Sinon, le script s'arrête.
- Les codes de certaines communes rurales diffèrent d'un fichier à l'autre
  (Allyene, Loualidia, Mirleft), d'où trois colonnes de codes dans la
  correspondance.
- Tétouan : le HCP a une seule commune, GADM deux unités (Tétouan Al Azhar et
  Tétouan Sidi Al Mandri). Les deux lignes reçoivent les chiffres de toute la
  commune, avec unite_hcp_partagee = True : ne pas les additionner.

Avec --jeu elargi (docs/DECISIONS.md, D23) : les 20 donneuses retenues par D15
(data/processed/selection_donneuses.csv), avec leur code HCP 2014, qui est le même
dans les trois fichiers pour ces communes urbaines (le contrôle du nom le vérifie)
-> data/processed/hcp_communes_elargi.csv, statut « donneuse_elargie ».

Usage (depuis la racine du repo) :
    python -m src.collect.hcp
    python -m src.collect.hcp --jeu elargi
"""
from __future__ import annotations

import argparse

import pandas as pd

from src.config import COMMUNES_CSV, CORRESPONDANCE_HCP_CSV, HCP_CSV, HCP_DIR, HCP_ELARGI_CSV, SELECTION_CSV

POP_2014 = HCP_DIR / "population_legale_rgph2014.xlsx"
POP_2024 = HCP_DIR / "population_legale_rgph2024.xlsx"
PAUVRETE = HCP_DIR / "pauvrete_multidimensionnelle_2014_2024.xls"


def lire_population_2014() -> pd.DataFrame:
    """Codes « 01.573.01.01. » ramenés au format numérique de 2024 (15730101)."""
    d = pd.read_excel(POP_2014, header=None, skiprows=5, usecols=[0, 1, 2, 3])
    d.columns = ["code", "nom", "menages", "population"]
    d["code"] = d["code"].astype(str).str.replace(".", "", regex=False).str.strip()
    d = d[d["code"].str.fullmatch(r"\d+")].copy()
    d["code"] = d["code"].astype("int64")
    return d


def lire_population_2024() -> pd.DataFrame:
    d = pd.read_excel(POP_2024, header=None, skiprows=7, usecols=[0, 3, 4, 6])
    d.columns = ["nom", "population", "menages", "code"]
    d = d.dropna(subset=["code"]).copy()
    d["code"] = d["code"].astype("int64")
    return d


def lire_pauvrete() -> pd.DataFrame:
    """Feuille « Ensemble », niveau « commune » seulement, années 2014 et 2024."""
    d = pd.read_excel(PAUVRETE, sheet_name="Ensemble", header=None, skiprows=6,
                      usecols=[0, 1, 2, 3, 4, 5, 7])
    d.columns = ["nom", "code", "niveau", "annee", "mpi", "taux_pauvrete", "taux_vulnerabilite"]
    d = d[d["niveau"] == "commune"].dropna(subset=["code", "annee"]).copy()
    d["code"] = d["code"].astype("int64")
    d["annee"] = d["annee"].astype(int)
    return d


def ligne_unique(df: pd.DataFrame, code: int, nom_hcp: str, source: str) -> pd.Series:
    """La ligne du code demandé ; s'arrête si elle manque, est en double ou porte un autre nom."""
    lignes = df[df["code"] == code]
    if len(lignes) != 1:
        raise ValueError(f"{source} : {len(lignes)} ligne(s) pour le code {code} ({nom_hcp}).")
    ligne = lignes.iloc[0]
    if nom_hcp.lower() not in str(ligne["nom"]).lower():
        raise ValueError(f"{source} : le code {code} désigne « {ligne['nom']} », pas {nom_hcp}.")
    return ligne


def correspondance_elargie() -> tuple[pd.DataFrame, pd.Series]:
    """Les 20 donneuses de D15 : même code HCP dans les trois fichiers (communes urbaines)."""
    selection = pd.read_csv(SELECTION_CSV)
    retenues = selection[selection["retenue"]].copy()
    for col in ("code_pop_2014", "code_pop_2024", "code_pauvrete"):
        retenues[col] = retenues["code_hcp_2014"].astype("int64")
    statuts = pd.Series("donneuse_elargie", index=retenues["gid_4"])
    return retenues[["gid_4", "commune", "nom_hcp", "code_pop_2014", "code_pop_2024", "code_pauvrete"]], statuts


def main() -> None:
    parser = argparse.ArgumentParser(description="Données officielles du HCP pour nos communes")
    parser.add_argument("--jeu", choices=["base", "elargi"], default="base",
                        help="base : les 23 communes de D4 ; elargi : les 20 donneuses de D15 (D23)")
    jeu = parser.parse_args().jeu
    if jeu == "base":
        correspondance = pd.read_csv(CORRESPONDANCE_HCP_CSV)
        statuts = pd.read_csv(COMMUNES_CSV).set_index("gid_4")["statut"]
        chemin = HCP_CSV
    else:
        correspondance, statuts = correspondance_elargie()
        chemin = HCP_ELARGI_CSV
    pop14, pop24, pauvrete = lire_population_2014(), lire_population_2024(), lire_pauvrete()
    pauv14 = pauvrete[pauvrete["annee"] == 2014]
    pauv24 = pauvrete[pauvrete["annee"] == 2024]
    partages = correspondance["code_pop_2024"].duplicated(keep=False)

    lignes = []
    for c, partage in zip(correspondance.itertuples(), partages):
        p14 = ligne_unique(pop14, c.code_pop_2014, c.nom_hcp, "RGPH 2014")
        p24 = ligne_unique(pop24, c.code_pop_2024, c.nom_hcp, "RGPH 2024")
        v14 = ligne_unique(pauv14, c.code_pauvrete, c.nom_hcp, "Pauvreté 2014")
        v24 = ligne_unique(pauv24, c.code_pauvrete, c.nom_hcp, "Pauvreté 2024")
        lignes.append({
            "gid_4": c.gid_4,
            "commune": c.commune,
            "statut": statuts[c.gid_4],
            "nom_hcp": c.nom_hcp,
            "code_hcp_2024": c.code_pop_2024,
            "unite_hcp_partagee": bool(partage),
            "menages_2014": int(p14["menages"]),
            "population_2014": int(p14["population"]),
            "menages_2024": int(p24["menages"]),
            "population_2024": int(p24["population"]),
            "mpi_2014": v14["mpi"],
            "mpi_2024": v24["mpi"],
            "taux_pauvrete_2014": v14["taux_pauvrete"],
            "taux_pauvrete_2024": v24["taux_pauvrete"],
            "taux_vulnerabilite_2014": v14["taux_vulnerabilite"],
            "taux_vulnerabilite_2024": v24["taux_vulnerabilite"],
        })

    sortie = pd.DataFrame(lignes)
    sortie["var_population_pct"] = 100 * (sortie["population_2024"] / sortie["population_2014"] - 1)
    sortie["var_menages_pct"] = 100 * (sortie["menages_2024"] / sortie["menages_2014"] - 1)
    for col in sortie.select_dtypes("float").columns:
        sortie[col] = sortie[col].round(4)

    chemin.parent.mkdir(parents=True, exist_ok=True)
    sortie.to_csv(chemin, index=False, encoding="utf-8", lineterminator="\n")
    print(f"{len(sortie)} communes, toutes retrouvées dans les trois fichiers  ->  {chemin}\n")
    apercu = sortie[["commune", "statut", "population_2014", "population_2024",
                     "var_population_pct", "taux_pauvrete_2014", "taux_pauvrete_2024"]]
    print(apercu.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
