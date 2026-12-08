"""Vérifications demandées après les remarques d'un relecteur (08/12/2026). Exploratoire.

Tout est décidé après avoir vu les résultats de D15 : aucun de ces calculs n'est
pré-enregistré. Le script ne modifie aucun fichier existant ; il réutilise
src.causal.controle_synthetique (ajuster, rmspe, ecart_moyen, phase) sans y toucher.

Entrées : data/processed/indice_mensuel.csv, indice_mensuel_elargi.csv (lumière NOAA, D15),
          data/processed/selection_donneuses.csv, config/correspondance_hcp_littoral.csv
Sorties : reports/tables/remarques_prof/*.csv

1. Validation hors échantillon : poids ajustés sur 2014T1-2017T3 (puis 2014T1-2016T4),
   prédiction des trimestres suivants jusqu'en 2019T3, que l'ajustement n'a pas vus.
2. Toutes les combinaisons de jumelle : référence, chaque donneuse retirée tour à tour,
   paires et trio des trois villes de la jumelle, sans la périphérie de Casablanca,
   moyenne simple, médiane, Fnideq face à son propre passé.
3. Trajectoire d'Aïn Harrouda, d'Essaouira et de Gueznaia, et des 20 donneuses.
4. Écart trimestriel de 2022T1 à 2026T3.
5. Borne LED : l'indice de Fnideq remonté à partir de 2022T4 du facteur de sous-estimation
   du capteur publié pour Tucson (Barentine et al., 2018), puis écarts et rangs recalculés.

Usage (depuis la racine du dépôt, 15 à 30 minutes) :
    python scripts/remarques_prof.py --processus 11
    python scripts/remarques_prof.py --processus 18 --fils-blas=1   # variante numérique
"""
from __future__ import annotations

import argparse
import itertools
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

# Nombre de fils de calcul de la bibliothèque d'algèbre (BLAS), à fixer avant d'importer numpy.
# Il change les arrondis, et Nelder-Mead s'arrête alors sur des poids un peu différents :
# avec 2 fils ou plus (défaut), la référence retrouve les tables du dépôt (0,5968 / 0,2424 / 0,1609) ;
# avec 1 fil, elle donne 0,566 / 0,264 / 0,170. Les deux jeux de résultats sont gardés.
FILS_BLAS = next((a.split("=")[1] for a in sys.argv if a.startswith("--fils-blas=")), "2")
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = FILS_BLAS

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.causal import controle_synthetique as cs  # noqa: E402

SORTIE = RACINE / "reports" / "tables" / "remarques_prof"
if FILS_BLAS == "1":
    SORTIE = SORTIE / "variante_blas_1_fil"
TRAITEE = "Fnideq"
DEBUT = cs.DEBUT                       # 2019T4
FIN_LED = pd.Period("2022Q3", freq="Q")  # dernier trimestre avant les LED documentées (D20, D32)
JUMELLE = ["Ain Harrouda", "Essaouira", "Gueznaia"]
COUPURES = [pd.Period("2017Q4", freq="Q"), pd.Period("2017Q1", freq="Q")]
# Province du découpage actuel, lue dans le code HCP 2014 de la commune (chiffres 2 à 4).
PROVINCES_HCP = {"111": "Benslimane", "117": "Berrechid", "371": "Mohammedia", "385": "Nouaceur"}
PERIPHERIE_CASA = {"Casablanca", "Mohammedia", "Nouaceur", "Médiouna", "Benslimane", "Berrechid"}

_TRIM = None


def _init() -> None:
    """Charge l'indice trimestriel une fois par processus."""
    global _TRIM
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        _TRIM, _ = cs.charger_elargi()


def _ajuster(tache: tuple) -> tuple:
    """Une tâche = (unité traitée, donneuses, début, fin). Renvoie poids et trajectoire."""
    unite, pool, debut, fin = tache
    if _TRIM is None:
        _init()
    w, traj = cs.ajuster(_TRIM, unite, list(pool), pd.Period(debut, freq="Q"),
                         fin=None if fin is None else pd.Period(fin, freq="Q"))
    return tache, w, traj


def tache(unite: str, pool: list[str], debut: pd.Period = DEBUT, fin: pd.Period | None = None) -> tuple:
    return (unite, tuple(sorted(pool)), str(debut), None if fin is None else str(fin))


def pct(traj: pd.DataFrame, masque) -> float:
    """Écart en % de la synthétique sur une fenêtre : moyenne des écarts ÷ moyenne de la synthétique."""
    t = traj[masque]
    return float(100 * t["ecart"].mean() / t["synthetique"].mean())


def stats(traj: pd.DataFrame, debut: pd.Period = DEBUT, fin: pd.Period | None = None) -> dict:
    """RMSPE avant, ratio, écart moyen et écart standardisé, sur les trimestres jusqu'à `fin`."""
    t = traj if fin is None else traj[traj.index <= fin]
    pre, post, ratio = cs.rmspe(t["ecart"], debut)
    moyen = cs.ecart_moyen(t["ecart"], debut)
    return {"rmspe_avant": pre, "rmspe_apres": post, "ratio": ratio, "ecart_moyen": moyen,
            "standardise": moyen / pre, "ecart_pct": pct(t, t.index >= debut)}


def rangs(traitee: dict, placebos: list[dict]) -> dict:
    """Rangs bilatéral (ratio RMSPE) et unilatéral (écart standardisé), comme src.causal."""
    n = len(placebos) + 1
    rang = 1 + sum(p["ratio"] >= traitee["ratio"] for p in placebos)
    rang_u = 1 + sum(p["standardise"] <= traitee["standardise"] for p in placebos)
    return {"n_unites": n, "rang_bilateral": rang, "p_bilateral": rang / n,
            "rang_unilateral": rang_u, "p_unilateral": rang_u / n}


def trajectoire(observe: pd.Series, synthetique: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"observe": observe, "synthetique": synthetique, "ecart": observe - synthetique})


def ligne_spec(nom: str, famille: str, retirees: list[str], traj: pd.DataFrame, poids: pd.Series | None,
               placebos: list[pd.DataFrame] | None, note: str = "") -> dict:
    """Une ligne du tableau des combinaisons."""
    phases = traj.index.map(cs.phase)
    s, s_led = stats(traj), stats(traj, fin=FIN_LED)
    ligne = {
        "specification": nom, "famille": famille, "donneuses_retirees": " + ".join(retirees),
        "poids_sup_1pct": "" if poids is None else " ; ".join(
            f"{d} {p:.2f}" for d, p in poids[poids > 0.01].sort_values(ascending=False).items()),
        "rmspe_avant": s["rmspe_avant"], "ratio_rmspe": s["ratio"],
        "ecart_pts_depuis_2019T4": s["ecart_moyen"], "ecart_pct_depuis_2019T4": s["ecart_pct"],
        "ecart_pct_2019T4_2020T1": pct(traj, phases.str.startswith("2.")),
        "ecart_pct_2020T2_2022T1": pct(traj, phases.str.startswith("3.")),
        "ecart_pct_depuis_2022T2": pct(traj, phases.str.startswith("4.")),
        "ecart_pct_2019T4_2022T3": s_led["ecart_pct"],
        "ecart_standardise": s["standardise"],
    }
    if placebos is not None:
        r = rangs(s, [stats(p) for p in placebos])
        r_led = rangs(s_led, [stats(p, fin=FIN_LED) for p in placebos])
        ligne |= r | {"rang_bilateral_2022T3": r_led["rang_bilateral"],
                      "rang_unilateral_2022T3": r_led["rang_unilateral"]}
    ligne["note"] = note
    return ligne


def ecrire(df: pd.DataFrame, nom: str, decimales: int = 4) -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    df.round(decimales).to_csv(SORTIE / nom, index=False, encoding="utf-8", lineterminator="\n")
    print(f"  écrit : {(SORTIE / nom).relative_to(RACINE)} ({len(df)} lignes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--processus", type=int, default=min(11, os.cpu_count() or 1))
    parser.add_argument("--cache", type=Path, help="fichier pickle des ajustements déjà faits")
    parser.add_argument("--fils-blas", default="2", help="fils BLAS par processus (forme --fils-blas=1) ; "
                        "1 écrit dans le sous-dossier variante_blas_1_fil")
    args = parser.parse_args()

    trim, donneuses = cs.charger_elargi()
    large = trim.pivot(index="trimestre", columns="commune", values="indice").sort_index()
    fnideq = large[TRAITEE]
    print(f"{len(donneuses)} donneuses, {len(large)} trimestres ({large.index.min()} à {large.index.max()})")

    # --- Donneuses et provinces --------------------------------------------------
    sel = pd.read_csv(RACINE / "data" / "processed" / "selection_donneuses.csv")
    sel = sel[sel["commune"].isin(donneuses)].copy()
    code = sel["code_hcp_2014"].astype("Int64").astype(str)
    sel["province_actuelle_code_hcp"] = code.str[1:4].map(PROVINCES_HCP).fillna("")
    sel["peripherie_casablanca"] = sel["province_actuelle_code_hcp"].isin(PERIPHERIE_CASA)
    casa = sorted(sel.loc[sel["peripherie_casablanca"], "commune"])
    print("Périphérie de Casablanca :", casa)

    # --- Spécifications ----------------------------------------------------------
    specs = [("reference", "a. référence", [])]
    specs += [(f"sans {d}", "b. une donneuse retirée", [d]) for d in donneuses]
    specs += [("sans " + " + ".join(p), "c. paire de la jumelle retirée", list(p))
              for p in itertools.combinations(JUMELLE, 2)]
    specs += [("sans le trio de la jumelle", "c. trio de la jumelle retiré", JUMELLE),
              ("sans la périphérie de Casablanca", "d. périphérie de Casablanca retirée", casa)]

    taches = set()
    for _, _, retirees in specs:
        pool = [d for d in donneuses if d not in retirees]
        taches.add(tache(TRAITEE, pool))
        taches |= {tache(d, [c for c in pool if c != d]) for d in pool}
    for coupure in COUPURES:  # validation hors échantillon, avec ses placebos
        taches.add(tache(TRAITEE, donneuses, coupure, DEBUT - 1))
        taches.add(tache(TRAITEE, donneuses, coupure))  # mêmes poids, prolongés après 2019T4
        taches |= {tache(d, [c for c in donneuses if c != d], coupure, DEBUT - 1) for d in donneuses}

    cache = {}
    if args.cache and args.cache.exists():
        cache = pickle.loads(args.cache.read_bytes())
    a_faire = sorted((t for t in taches if t not in cache), key=str)
    print(f"{len(taches)} ajustements, dont {len(a_faire)} à calculer sur {args.processus} processus")
    t0 = time.time()
    if a_faire:
        with ProcessPoolExecutor(max_workers=args.processus, initializer=_init) as ex:
            futurs = [ex.submit(_ajuster, t) for t in a_faire]
            for i, f in enumerate(as_completed(futurs), 1):
                cle, w, traj = f.result()
                cache[cle] = (w, traj)
                if i % 25 == 0 or i == len(a_faire):
                    print(f"  {i}/{len(a_faire)} ({time.time() - t0:.0f} s)", flush=True)
                    if args.cache:
                        args.cache.write_bytes(pickle.dumps(cache))

    # --- 2. Combinaisons ---------------------------------------------------------
    lignes, poids_long, traj_long = [], [], []
    for nom, famille, retirees in specs:
        pool = [d for d in donneuses if d not in retirees]
        w, traj = cache[tache(TRAITEE, pool)]
        placebos = [cache[tache(d, [c for c in pool if c != d])][1] for d in pool]
        lignes.append(ligne_spec(nom, famille, retirees, traj, w, placebos))
        poids_long.append(w.rename_axis("donneuse").reset_index().assign(specification=nom))
        traj_long.append(traj.rename_axis("trimestre").reset_index().assign(specification=nom))
        if nom == "reference":
            traj_ref, poids_ref = traj, w

    # e. Moyenne simple et médiane des 20 donneuses ; placebos : chaque donneuse face aux 19 autres.
    for nom, agreg in (("moyenne simple des 20 donneuses", "mean"), ("médiane des 20 donneuses", "median")):
        traj = trajectoire(fnideq, large[donneuses].agg(agreg, axis=1))
        placebos = [trajectoire(large[d], large[[c for c in donneuses if c != d]].agg(agreg, axis=1))
                    for d in donneuses]
        lignes.append(ligne_spec(nom, "e. sans optimisation des poids", [], traj, None, placebos,
                                 "poids égaux, aucun ajustement ; RMSPE avant = écart à cette moyenne avant 2019T4"))
        traj_long.append(traj.rename_axis("trimestre").reset_index().assign(specification=nom))

    # f. Fnideq face à son propre passé : le « contrefactuel » est son niveau d'avant, constant.
    niveaux = {"Fnideq seule, niveau moyen 2014T1-2019T3": fnideq[fnideq.index < DEBUT].mean(),
               "Fnideq seule, niveau des 4 derniers trimestres (2018T4-2019T3)":
                   fnideq[(fnideq.index < DEBUT) & (fnideq.index >= DEBUT - 4)].mean()}
    for nom, niveau in niveaux.items():
        traj = trajectoire(fnideq, pd.Series(niveau, index=fnideq.index))
        placebos = [trajectoire(large[d], pd.Series(
            large[d][traj.index < DEBUT].mean() if "moyen" in nom
            else large[d][(large.index < DEBUT) & (large.index >= DEBUT - 4)].mean(), index=large.index))
            for d in donneuses]
        lignes.append(ligne_spec(nom, "f. sans jumelle", [], traj, None, placebos,
                                 f"niveau de référence = {niveau:.2f} ; rangs : même calcul pour chaque donneuse "
                                 "(avant/après, sans groupe de comparaison : le Covid n'est pas retiré)"))
        traj_long.append(traj.rename_axis("trimestre").reset_index().assign(specification=nom))

    combinaisons = pd.DataFrame(lignes)
    ecrire(combinaisons, "combinaisons_jumelle.csv")
    poids_df = pd.concat(poids_long, ignore_index=True)[["specification", "donneuse", "poids"]]
    ecrire(poids_df[poids_df["poids"] > 0.0005], "combinaisons_poids.csv")
    traj_df = pd.concat(traj_long, ignore_index=True)
    traj_df["trimestre"] = traj_df["trimestre"].astype(str)
    ecrire(traj_df[["specification", "trimestre", "observe", "synthetique", "ecart"]],
           "combinaisons_trajectoires.csv")

    sel = sel.merge(poids_ref.rename("poids_reference"), left_on="commune", right_index=True)
    ecrire(sel[["commune", "province_gadm", "region_gadm", "province_actuelle_code_hcp",
                "peripherie_casablanca", "population_2014", "donneuse_d4", "poids_reference"]]
           .sort_values("poids_reference", ascending=False), "donneuses_provinces_poids.csv")

    # --- 1. Validation hors échantillon ------------------------------------------
    resume, poids_v, series_v = [], [], []
    for coupure in COUPURES:
        w, traj = cache[tache(TRAITEE, donneuses, coupure, DEBUT - 1)]
        s = stats(traj, coupure)
        placebos = [stats(cache[tache(d, [c for c in donneuses if c != d], coupure, DEBUT - 1)][1], coupure)
                    for d in donneuses]
        test = traj[traj.index >= coupure]
        # Les poids de référence (ajustés sur 2014T1-2019T3) sur la même fenêtre : en échantillon.
        ref_test = traj_ref[(traj_ref.index >= coupure) & (traj_ref.index < DEBUT)]["ecart"]
        # Les poids appris avant la coupure, laissés prédire aussi l'après-choc.
        _, long = cache[tache(TRAITEE, donneuses, coupure)]
        phases = long.index.map(cs.phase)
        apres_placebos = sorted(p["rmspe_apres"] for p in placebos)
        resume.append({
            "ajustement": f"2014T1-{str(coupure - 1).replace('Q', 'T')}",
            "test_hors_echantillon": f"{str(coupure).replace('Q', 'T')}-2019T3",
            "n_trimestres_ajustement": int((traj.index < coupure).sum()), "n_trimestres_test": len(test),
            "poids_sup_1pct": " ; ".join(f"{d} {p:.2f}" for d, p in w[w > 0.01].sort_values(ascending=False).items()),
            "rmspe_ajustement": s["rmspe_avant"], "rmspe_hors_echantillon": s["rmspe_apres"],
            "ratio": s["ratio"], "ecart_moyen_pts_hors_echantillon": s["ecart_moyen"],
            "ecart_moyen_pct_hors_echantillon": s["ecart_pct"],
            "ecart_max_abs_pts_hors_echantillon": float(test["ecart"].abs().max()),
            "rmspe_meme_fenetre_poids_reference": float(np.sqrt((ref_test ** 2).mean())),
            "rmspe_hors_echantillon_mediane_placebos": float(np.median(apres_placebos)),
            "rang_rmspe_hors_echantillon_sur_21": 1 + sum(a >= s["rmspe_apres"] for a in apres_placebos),
            **{f"{k}_faux_choc": v for k, v in rangs(s, placebos).items()},
            "ecart_pct_depuis_2019T4_memes_poids": pct(long, long.index >= DEBUT),
            "ecart_pct_2019T4_2020T1_memes_poids": pct(long, phases.str.startswith("2.")),
            "ecart_pct_2020T2_2022T1_memes_poids": pct(long, phases.str.startswith("3.")),
            "ecart_pct_depuis_2022T2_memes_poids": pct(long, phases.str.startswith("4.")),
            "ecart_pct_2019T4_2022T3_memes_poids": pct(long, (long.index >= DEBUT) & (long.index <= FIN_LED)),
        })
        etiquette = str(coupure).replace("Q", "T")
        poids_v.append(w[w > 0.0005].rename_axis("donneuse").reset_index().assign(coupure=etiquette))
        serie = long.rename_axis("trimestre").reset_index().assign(coupure=etiquette)
        serie["periode"] = np.where(serie["trimestre"] < coupure, "ajustement",
                                    np.where(serie["trimestre"] < DEBUT, "test hors échantillon", "après le choc"))
        serie["ecart_pct"] = 100 * serie["ecart"] / serie["synthetique"]
        series_v.append(serie)
    ecrire(pd.DataFrame(resume), "validation_hors_echantillon.csv")
    ecrire(pd.concat(poids_v)[["coupure", "donneuse", "poids"]], "validation_hors_echantillon_poids.csv")
    series = pd.concat(series_v)
    series["trimestre"] = series["trimestre"].astype(str).str.replace("Q", "T")
    ecrire(series[["coupure", "trimestre", "periode", "observe", "synthetique", "ecart", "ecart_pct"]],
           "validation_hors_echantillon_series.csv")

    # --- 3. Trajectoires des donneuses -------------------------------------------
    annuel = large[[TRAITEE] + donneuses].groupby(large.index.year).mean()
    annuel["mediane_20_donneuses"] = large[donneuses].groupby(large.index.year).mean().median(axis=1)
    annuel["jumelle_reference"] = traj_ref["synthetique"].groupby(traj_ref.index.year).mean()
    cols = [TRAITEE] + JUMELLE + ["jumelle_reference", "mediane_20_donneuses"]
    ecrire(annuel[cols + [d for d in donneuses if d not in JUMELLE]].rename_axis("annee").reset_index(),
           "trajectoires_annuelles.csv", 2)

    def pente(serie: pd.Series) -> float:
        """Croissance annuelle moyenne en % : pente de ln(indice) sur le temps (4 trimestres = 1 an)."""
        x = np.arange(len(serie)) / 4
        return float(100 * (np.exp(np.polyfit(x, np.log(serie.to_numpy()), 1)[0]) - 1))

    avant, apres = large.index < DEBUT, large.index >= DEBUT
    croissance = []
    for c in [TRAITEE] + donneuses:
        s = large[c]
        croissance.append({
            "commune": c, "poids_reference": float(poids_ref.get(c, np.nan)),
            "niveau_moyen_2014T1_2019T3": s[avant].mean(), "niveau_moyen_2019T4_2026T3": s[apres].mean(),
            "variation_niveau_pct": 100 * (s[apres].mean() / s[avant].mean() - 1),
            "croissance_annuelle_avant_pct": pente(s[avant]), "croissance_annuelle_apres_pct": pente(s[apres]),
            "niveau_2018T4_2019T3": s[avant][-4:].mean(), "niveau_2025T4_2026T3": s[-4:].mean(),
        })
    croissance = pd.DataFrame(croissance)
    croissance["acceleration_pts"] = (croissance["croissance_annuelle_apres_pct"]
                                      - croissance["croissance_annuelle_avant_pct"])
    d = croissance[croissance["commune"] != TRAITEE]
    croissance["rang_acceleration_sur_20"] = croissance["acceleration_pts"].map(
        lambda a: 1 + int((d["acceleration_pts"] > a).sum()))
    croissance["rang_variation_niveau_sur_20"] = croissance["variation_niveau_pct"].map(
        lambda a: 1 + int((d["variation_niveau_pct"] > a).sum()))
    ecrire(croissance, "croissance_avant_apres.csv", 2)

    # --- 4. Écart trimestriel 2022T1-2026T3 --------------------------------------
    led = traj_ref[traj_ref.index >= pd.Period("2022Q1", freq="Q")].copy()
    led["ecart_pct"] = 100 * led["ecart"] / led["synthetique"]
    led["fnideq_pct_niveau_2014T1_2019T3"] = 100 * (led["observe"] / fnideq[avant].mean() - 1)
    led["jumelle_pct_niveau_2014T1_2019T3"] = 100 * (
        led["synthetique"] / traj_ref.loc[traj_ref.index < DEBUT, "synthetique"].mean() - 1)
    led["led_fnideq_documentees"] = np.where(led.index > FIN_LED, "après novembre 2022 (D20)", "avant")
    led = led.rename_axis("trimestre").reset_index()
    led["trimestre"] = led["trimestre"].astype(str).str.replace("Q", "T")
    ecrire(led, "ecart_trimestriel_2022_2026.csv", 2)

    # --- 5. Borne LED ------------------------------------------------------------
    # Barentine et al. (2018, Tucson) : à lumière égale, le capteur VIIRS-DNB sous-estime la
    # lumière après le passage aux LED blanches d'un facteur d'environ 1,16 ; l'éclairage public
    # y faisait 56 % des lumens installés. On remonte l'indice de Fnideq à partir de 2022T4
    # (premier trimestre après les LED documentées, D20) du facteur 1 / (1 − s × (1 − 1/1,16)),
    # où s est la part de la lumière convertie. Rien n'est corrigé chez les donneuses : hypothèse
    # défavorable au résultat. C'est une borne par transposition, pas une mesure.
    facteur_dnb = 1.16
    annuel_fn = fnideq.groupby(fnideq.index.year).mean()
    cas = [("sans correction (référence)", np.nan, 1.0),
           ("part convertie 56 % (éclairage public de Tucson)", 0.56, 1 / (1 - 0.56 * (1 - 1 / facteur_dnb))),
           ("part convertie 100 % (facteur 1,16 sur toute la lumière)", 1.0, facteur_dnb),
           ("borne interne : toute la baisse de Fnideq de 2022 à 2023 attribuée aux LED", np.nan,
            float(annuel_fn[2022] / annuel_fn[2023]))]
    placebos_ref = [cache[tache(d, [c for c in donneuses if c != d])][1] for d in donneuses]
    lignes_led = []
    for nom, part, facteur in cas:
        obs = traj_ref["observe"].where(traj_ref.index <= FIN_LED, traj_ref["observe"] * facteur)
        res = ligne_spec(nom, "borne LED", [], trajectoire(obs, traj_ref["synthetique"]), None, placebos_ref)
        lignes_led.append({"cas": nom, "part_convertie": part, "facteur_applique_depuis_2022T4": facteur,
                           "baisse_apparente_corrigee_pct": 100 * (1 - 1 / facteur),
                           "fnideq_2022": annuel_fn[2022], "fnideq_2023": annuel_fn[2023],
                           **{k: res[k] for k in ("ecart_pct_depuis_2019T4", "ecart_pct_depuis_2022T2",
                                                  "ecart_pct_2019T4_2022T3", "ratio_rmspe", "ecart_standardise",
                                                  "n_unites", "rang_bilateral", "p_bilateral",
                                                  "rang_unilateral", "p_unilateral")}})
    ecrire(pd.DataFrame(lignes_led), "borne_led.csv")

    print(f"\nTerminé en {time.time() - t0:.0f} s.")
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 70)
    print(combinaisons[["specification", "rmspe_avant", "ecart_pct_depuis_2019T4", "ecart_pct_depuis_2022T2",
                        "ecart_pct_2019T4_2022T3", "rang_bilateral", "rang_unilateral", "n_unites"]]
          .round(1).to_string(index=False))


if __name__ == "__main__":
    main()
