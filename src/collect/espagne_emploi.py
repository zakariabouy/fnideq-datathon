"""Chômage inscrit (SEPE) et affiliés à la Sécurité sociale par province espagnole, mensuels (D53 ; tâche 19).

Téléchargement accepté par Zakariae le 30/11/2026.
- SEPE, « Paro registrado por municipio », un CSV par année de 2014 à 2026 (sede.sepe.gob.es) :
  chômeurs inscrits par commune et par mois, additionnés par province. Les fichiers bruts (environ
  10 Mo chacun) sont lus dans un dossier temporaire hors du projet, puis effacés ; adresse, taille
  et empreinte de chacun sont gardées.
- Seguridad Social, « Afiliados medios por sexo, provincia y régimen » (requête PXWeb publiée par
  datos.gob.es) : affiliés moyens par province et par mois, tous régimes, hommes et femmes. Le
  fichier brut (2,2 Mo) est gardé dans data/raw/espagne/, sans être versionné (fins de ligne Windows).

Sorties : data/raw/espagne/emploi_provinces_mensuel.csv, espagne_fichiers.csv, ss_afiliados_brut.csv.
Usage   : python -m src.collect.espagne_emploi
"""
from __future__ import annotations

import hashlib
import io
import shutil
import tempfile
from pathlib import Path

import pandas as pd
import requests

from src.config import ESPAGNE_DIR, ESPAGNE_EMPLOI_CSV

SEPE = "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Paro_por_municipios_{}_csv.csv"
SS = "https://w6.seg-social.es/PXWeb/sq/a3c32b16-4574-47bd-9b86-67cbe6278766"


def empreinte(contenu: bytes) -> str:
    return hashlib.sha256(contenu).hexdigest()


def main() -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "datathon-fnideq/1.0 (recherche ; donnees publiques)"
    ESPAGNE_DIR.mkdir(parents=True, exist_ok=True)
    temporaire = Path(tempfile.gettempdir()) / "fnideq_sepe"
    temporaire.mkdir(exist_ok=True)
    fichiers, paro = [], []
    for annee in range(2014, 2027):
        url = SEPE.format(annee)
        r = session.get(url, timeout=300)
        r.raise_for_status()
        contenu = r.content
        fichiers.append({"source": "SEPE", "periode": str(annee), "url": url, "taille_octets": len(contenu),
                         "sha256": empreinte(contenu), "garde": False})
        df = pd.read_csv(io.BytesIO(contenu), sep=";", skiprows=1, encoding="latin-1", dtype=str)
        df.columns = [c.strip() for c in df.columns]
        df["paro"] = pd.to_numeric(df["total Paro Registrado"], errors="coerce")
        g = df.groupby(["Código mes", "Codigo Provincia", "Provincia"], as_index=False)["paro"].sum()
        paro.append(g)
        print(f"SEPE {annee} : {len(contenu):,} octets, {g['Código mes'].nunique()} mois")
    shutil.rmtree(temporaire, ignore_errors=True)
    p = pd.concat(paro, ignore_index=True)
    p["mois"] = p["Código mes"].str[:4] + "-" + p["Código mes"].str[4:6]
    p["code_province"] = p["Codigo Provincia"].astype(int)
    p = p.groupby(["code_province", "mois"], as_index=False).agg(province_sepe=("Provincia", "first"),
                                                                  paro_registrado=("paro", "sum"))

    r = session.get(SS, timeout=300)
    r.raise_for_status()
    (ESPAGNE_DIR / "ss_afiliados_brut.csv").write_bytes(r.content)
    fichiers.append({"source": "Seguridad Social", "periode": "2012-", "url": SS, "taille_octets": len(r.content),
                     "sha256": empreinte(r.content), "garde": True})
    ss = pd.read_csv(io.BytesIO(r.content), sep=";", skiprows=2, encoding="cp1252", dtype=str)
    ss = ss[ss["Provincia"].str.match(r"^\d+\. ")]
    ss["code_province"] = ss["Provincia"].str.extract(r"^(\d+)\.")[0].astype(int)
    ss["province_ss"] = ss["Provincia"].str.replace(r"^\d+\. ", "", regex=True)
    ss["mois"] = ss["Periodo"].str[:4] + "-" + ss["Periodo"].str[4:6]
    ss["afiliados"] = pd.to_numeric(ss["TODOS LOS REGÍMENES Total Sexo"], errors="coerce")
    ss = ss[["code_province", "province_ss", "mois", "afiliados"]]

    out = p.merge(ss, on=["code_province", "mois"], how="outer").sort_values(["code_province", "mois"])
    out.to_csv(ESPAGNE_EMPLOI_CSV, index=False, encoding="utf-8", lineterminator="\n")
    pd.DataFrame(fichiers).to_csv(ESPAGNE_DIR / "espagne_fichiers.csv", index=False, encoding="utf-8",
                                  lineterminator="\n")
    print(f"{len(out)} lignes, {out['code_province'].nunique()} provinces, {out['mois'].min()} -> {out['mois'].max()}"
          f" -> {ESPAGNE_EMPLOI_CSV}")
    print(out[out["code_province"].isin([51, 52])].groupby("code_province")[["paro_registrado", "afiliados"]].count())


if __name__ == "__main__":
    main()
