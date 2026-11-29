"""Trafic mensuel des ports de Ceuta et de Melilla, bulletins de Puertos del Estado (D31).

Source : Puertos del Estado, « Estadística mensual » (https://www.puertos.es/datos/estadisticas/mensuales),
un classeur Excel par mois. Chaque feuille est un indicateur, avec une ligne par Autorité
portuaire : le mois de l'année précédente, le mois de l'année en cours, puis les cumuls
depuis janvier.

Étapes :
1. relever, pour chaque année demandée, les liens des 12 bulletins (page filtrée par
   ?date_value=AAAA) et garder le lien du classeur Excel (vérifié par son en-tête) ;
2. télécharger chaque classeur une seule fois dans data/raw/puertos/xlsx/ (gitignoré) et
   noter son adresse, son nom d'origine, sa taille et son empreinte SHA-256 ;
3. lire, dans chaque classeur, la valeur du mois de l'année en cours pour Ceuta, Melilla
   et le total des ports, pour les indicateurs de INDICATEURS.

Sorties : data/raw/puertos/puertos_fichiers.csv, data/raw/puertos/puertos_mensuel.csv

Usage (depuis la racine du repo) :
    python -m src.collect.puertos --debut 2014 --fin 2022
"""
from __future__ import annotations

import argparse
import hashlib
import html
import re
import time
import unicodedata
import urllib.request

import openpyxl
import pandas as pd

from src.config import PUERTOS_CSV, PUERTOS_FICHIERS_CSV, PUERTOS_XLSX_DIR

PAGE = "https://www.puertos.es/datos/estadisticas/mensuales?date_value={annee}"
BASE = "https://www.puertos.es"
MOIS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
        "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
# Indicateur -> mots qui doivent apparaître dans le titre de la feuille (sans accents, majuscules).
INDICATEURS = {
    "trafic_total_t": ["1.", "TRAFICO PORTUARIO"],
    "marchandise_generale_t": ["MERCANCIA GENERAL"],
    "roro_t": ["RO-RO", "TONELADAS"],
    "roro_remorques_u": ["RO-RO", "REMOLQUES"],
    "passagers_n": ["PASAJEROS EN REGIMEN DE TRANSPORTE"],
    "vehicules_passage_u": ["REGIMEN DE PASAJE"],
    "vehicules_marchandise_u": ["REGIMEN DE MERCANCIA"],
}
EXCLUS = {"marchandise_generale_t": ["CONTENEDORES", "TRANSITO"], "roro_t": ["REMOLQUES"],
          "passagers_n": ["PASAJEROS DE CRUCERO"]}
PORTS = {"CEUTA": "Ceuta", "MELILLA": "Melilla", "TOTAL": "Total des ports"}
AGENT = {"User-Agent": "Mozilla/5.0 (fnideq-datathon)"}


def norm(texte) -> str:
    t = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", t).strip()


def lire(url: str, essais: int = 4) -> bytes:
    for essai in range(1, essais + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r:
                return r.read()
        except OSError:
            if essai == essais:
                raise
            time.sleep(10 * essai)
    return b""


def nom_fichier(url: str) -> str:
    """Nom d'origine du fichier, lu dans l'en-tête Content-Disposition (requête HEAD)."""
    req = urllib.request.Request(url, headers=AGENT, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        m = re.search(r'filename="([^"]+)"', r.headers.get("Content-Disposition", ""))
    return m.group(1) if m else ""


def liens_annee(annee: int) -> list[dict]:
    page = lire(PAGE.format(annee=annee)).decode("utf-8", "ignore")
    lignes = []
    for bloc in re.split(r"<h[23][^>]*>", page)[1:]:
        titre = html.unescape(re.sub(r"<[^>]+>", "", bloc.split("</h")[0])).strip()
        m = re.fullmatch(r"(\w+)\s+(\d{4})", titre)
        if not m or m.group(1).lower() not in MOIS or int(m.group(2)) != annee:
            continue
        for href in re.findall(r'href="(/file-download/download/(?:public|private)/\d+)"', bloc):
            nom = nom_fichier(BASE + href)
            if nom.lower().endswith((".xlsx", ".xls")):
                lignes.append({"annee": annee, "mois": MOIS[m.group(1).lower()], "titre": titre,
                               "url": BASE + href, "nom_origine": nom})
                break
    return lignes


def feuille(wb, indicateur: str):
    for ws in wb.worksheets:
        titre = " ".join(norm(v) for row in ws.iter_rows(max_row=4, values_only=True) for v in row if v)
        if all(m in titre for m in INDICATEURS[indicateur]) and \
                not any(m in titre for m in EXCLUS.get(indicateur, [])):
            return ws
    return None


def extraire(chemin, annee: int) -> list[dict]:
    wb = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
    lignes = []
    for indicateur in INDICATEURS:
        ws = feuille(wb, indicateur)
        if ws is None:
            continue
        rangees = list(ws.iter_rows(values_only=True))
        # Ligne des années : la première qui contient l'année en cours ; sa première occurrence
        # est la colonne « mois de l'année en cours ».
        col, entete = None, None
        for i, r in enumerate(rangees[:12]):
            valeurs = [str(v).strip() if v is not None else "" for v in r]
            if str(annee) in valeurs and str(annee - 1) in valeurs:
                col, entete = valeurs.index(str(annee)), i
                break
        if col is None:
            continue
        # Seulement le tableau principal : de l'en-tête jusqu'à la ligne « Total » incluse.
        # Plus bas, certaines feuilles ont un petit tableau caché (cumuls reclassés pour le
        # graphique) qui répète la ligne CEUTA avec d'autres chiffres.
        trouves = set()
        for r in rangees[entete + 1:]:
            nom = norm(r[0]) if r and r[0] is not None else ""
            for cle, port in PORTS.items():
                if nom == cle and port not in trouves and isinstance(r[col], (int, float)):
                    lignes.append({"port": port, "indicateur": indicateur, "valeur": float(r[col])})
                    trouves.add(port)
            if nom == "TOTAL":
                break
    wb.close()
    return lignes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--debut", type=int, default=2014)
    parser.add_argument("--fin", type=int, default=2022)
    args = parser.parse_args()
    PUERTOS_XLSX_DIR.mkdir(parents=True, exist_ok=True)

    fichiers, donnees = [], []
    for annee in range(args.debut, args.fin + 1):
        liens = liens_annee(annee)
        print(f"{annee} : {len(liens)} bulletins Excel trouvés")
        for l in sorted(liens, key=lambda x: x["mois"]):
            chemin = PUERTOS_XLSX_DIR / f"{annee}_{l['mois']:02d}.xlsx"
            if not chemin.exists():
                chemin.write_bytes(lire(l["url"]))
            contenu = chemin.read_bytes()
            fichiers.append({**l, "fichier": chemin.name, "taille_octets": len(contenu),
                             "sha256": hashlib.sha256(contenu).hexdigest()})
            for d in extraire(chemin, annee):
                donnees.append({"mois": f"{annee}-{l['mois']:02d}", **d})

    pd.DataFrame(fichiers).to_csv(PUERTOS_FICHIERS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    df = pd.DataFrame(donnees).sort_values(["port", "indicateur", "mois"]).reset_index(drop=True)
    df.to_csv(PUERTOS_CSV, index=False, encoding="utf-8", lineterminator="\n")
    couverture = df.groupby(["port", "indicateur"])["mois"].nunique().unstack("port")
    print(f"\n{len(fichiers)} classeurs, {len(df)} valeurs  ->  {PUERTOS_CSV}")
    print("Mois couverts par indicateur et par port :")
    print(couverture.to_string())


if __name__ == "__main__":
    main()
