"""Bank Al-Maghrib : guichets, dépôts et crédits des banques par localité, chaque mois.

Source : page « Ventilation par localités des guichets, des dépôts et des crédits
par décaissement des banques » de Bank Al-Maghrib (BAM), 138 PDF mensuels de
2014-01 à 2026-06. L'année 2015 n'est pas publiée sur la page (docs/DECISIONS.md, D16).

Ce que fait le script :
1. Lit la page de BAM et y trouve tous les PDF.
2. Télécharge ceux qui manquent dans data/raw/bam/pdf/ (gitignoré, environ 4 Mo).
3. Lit chaque PDF case par case. Les PDF de BAM (Crystal Reports) écrivent chaque
   case (code, localité, guichets, dépôts, crédits) comme un texte séparé, avec sa
   position : on la lit avec la seule bibliothèque standard, sans OCR ni outil
   externe. Une ligne du tableau = les cases de même hauteur sur une page ; une
   colonne = les cases de même abscisse.
4. Contrôle chaque fichier :
   - le mois est lu dans l'en-tête (« AU 31 JANVIER 2014 »), pas dans le nom du
     fichier, car les noms changent d'une année à l'autre ;
   - la somme des localités doit égaler la ligne SOUS-TOTAL du fichier, au millier
     de DH près, pour les guichets, les dépôts et les crédits.
   Un fichier qui échoue est écarté et signalé, et son mois reste vide.

Sorties :
- data/raw/bam/bam_localites_mensuel.csv : une ligne par localité et par mois ;
- data/raw/bam/bam_fichiers.csv : chaque PDF, son adresse, son empreinte SHA-256,
  le mois lu et le résultat du contrôle.

Usage (depuis la racine du repo) :
    python -m src.collect.bam
"""
from __future__ import annotations

import hashlib
import html
import re
import time
import unicodedata
import urllib.parse
import urllib.request
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from src.config import BAM_CSV, BAM_FICHIERS_CSV, BAM_PAGE, BAM_PDF_DIR

SITE = "https://www.bkam.ma"
ENTETES = {"User-Agent": "Mozilla/5.0 (datathon; lecture de statistiques publiques)"}
MOIS = {"JANVIER": 1, "FEVRIER": 2, "MARS": 3, "AVRIL": 4, "MAI": 5, "JUIN": 6, "JUILLET": 7,
        "AOUT": 8, "SEPTEMBRE": 9, "OCTOBRE": 10, "NOVEMBRE": 11, "DECEMBRE": 12}
VARIABLES = ("guichets", "depots_kdh", "credits_kdh")

# Une case : « 1 0 0 1 x y cm BT … (texte)Tj … ET ». ET doit être un opérateur isolé,
# sinon « TETOUAN » couperait le bloc.
BLOC = re.compile(rb"1 0 0 1 ([\d.]+) ([\d.]+) cm\s*BT(.*?)\sET(?=\s)", re.S)
TEXTE = re.compile(rb"\(((?:\\.|[^\\)])*)\)\s*Tj")


# --- Téléchargement -------------------------------------------------------------

def lire_url(url: str, essais: int = 3) -> bytes:
    for essai in range(1, essais + 1):
        try:
            requete = urllib.request.Request(url, headers=ENTETES)
            with urllib.request.urlopen(requete, timeout=60) as reponse:
                return reponse.read()
        except OSError as erreur:
            if essai == essais:
                raise
            print(f"  essai {essai} échoué ({erreur}), nouvel essai…")
            time.sleep(3 * essai)
    raise AssertionError("inaccessible")


def liens_pdf() -> list[tuple[str, str]]:
    """(URL complète, nom de fichier local) de chaque PDF listé sur la page de BAM."""
    page = lire_url(BAM_PAGE).decode("utf-8", errors="replace")
    chemins = re.findall(r'href="(/content/download/(\d+)/(\d+)/[^"]+?\.pdf)"', page, flags=re.I)
    liens, vus = [], set()
    for chemin, id1, id2 in chemins:
        if (id1, id2) in vus:
            continue
        vus.add((id1, id2))
        url = SITE + urllib.parse.quote(html.unescape(chemin), safe="/%+,'()-._~")
        liens.append((url, f"{id1}_{id2}.pdf"))
    return liens


def telecharger(liens: list[tuple[str, str]]) -> None:
    BAM_PDF_DIR.mkdir(parents=True, exist_ok=True)
    manquants = [(u, n) for u, n in liens if not (BAM_PDF_DIR / n).exists()]
    print(f"{len(liens)} PDF sur la page, {len(manquants)} à télécharger")
    for i, (url, nom) in enumerate(manquants, 1):
        contenu = lire_url(url)
        if not contenu.startswith(b"%PDF"):
            raise ValueError(f"{url} ne renvoie pas un PDF")
        (BAM_PDF_DIR / nom).write_bytes(contenu)
        if i % 20 == 0 or i == len(manquants):
            print(f"  {i}/{len(manquants)}")
        time.sleep(0.5)  # politesse envers le serveur


# --- Lecture d'un PDF -------------------------------------------------------------

def _chaine(b: bytes) -> str:
    """Décode une chaîne PDF littérale (échappements \\( \\) \\\\ et octaux)."""
    sortie, i = bytearray(), 0
    while i < len(b):
        if b[i] == 0x5C and i + 1 < len(b):
            suivant = b[i + 1]
            if 0x30 <= suivant <= 0x37:
                j = i + 1
                while j < len(b) and j < i + 4 and 0x30 <= b[j] <= 0x37:
                    j += 1
                sortie.append(int(b[i + 1:j], 8) & 0xFF)
                i = j
                continue
            sortie.append({ord("n"): 10, ord("r"): 13, ord("t"): 9}.get(suivant, suivant))
            i += 2
            continue
        sortie.append(b[i])
        i += 1
    return sortie.decode("cp1252", errors="replace")


def cases(chemin: Path) -> list[tuple[int, float, float, str]]:
    """(page, x, y, texte) de chaque case du PDF."""
    data = chemin.read_bytes()
    flux = {}
    for m in re.finditer(rb"(\d+) 0 obj\s*<<[^>]*?/Length (\d+)\s*>>\s*stream\r?\n", data, re.S):
        try:
            flux[int(m.group(1))] = zlib.decompressobj().decompress(
                data[m.end():m.end() + int(m.group(2))])
        except zlib.error:
            pass
    # Une page peut avoir plusieurs flux (/Contents [a b …]), et une case peut commencer
    # dans un flux et finir dans le suivant : on les recolle dans l'ordre.
    sortie = []
    for m in re.finditer(rb"(\d+) 0 obj\s*<<(.*?)>>\s*endobj", data, re.S):
        corps = m.group(2)
        if not re.search(rb"/Type\s*/Page\b", corps):
            continue
        contenu = re.search(rb"/Contents\s*(\[[^\]]*\]|\d+ 0 R)", corps)
        refs = [int(r) for r in re.findall(rb"(\d+) 0 R", contenu.group(1))] if contenu else []
        texte_page = b"\n".join(flux.get(r, b"") for r in refs)
        for b in BLOC.finditer(texte_page):
            texte = "".join(_chaine(s.group(1)) for s in TEXTE.finditer(b.group(3))).strip()
            if texte:
                sortie.append((int(m.group(1)), round(float(b.group(1)), 1),
                               round(float(b.group(2)), 1), texte))
    return sortie


def entier(texte: str) -> int | None:
    t = texte.replace("\xa0", "").replace(" ", "")
    return int(t) if re.fullmatch(r"\d+", t) else None


def sans_accents(texte: str) -> str:
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().upper()


def mois_du_fichier(toutes: list[tuple[int, float, float, str]]) -> str | None:
    """Mois de l'en-tête, au format AAAA-MM (« AU 31 JANVIER 2014 »)."""
    texte = sans_accents(" ".join(t for *_, t in toutes))
    nom_mois = re.search(r"\b(" + "|".join(MOIS) + r")\b", texte)
    annee = re.search(r"(?<!\d)(20[12]\d)(?!\d)", texte)
    if not (nom_mois and annee):
        return None
    return f"{annee.group(1)}-{MOIS[nom_mois.group(1)]:02d}"


def lire_pdf(chemin: Path) -> tuple[str | None, pd.DataFrame, dict, str]:
    """Mois, tableau des localités, sous-total et diagnostic (« ok » ou la raison du rejet)."""
    toutes = cases(chemin)
    mois = mois_du_fichier(toutes)
    lignes = defaultdict(list)
    for page, x, y, t in toutes:
        lignes[(page, y)].append((x, t))

    # Les 3 colonnes numériques : les abscisses les plus fréquentes des nombres
    # sur les lignes qui ont un code de localité (3 chiffres, première colonne).
    x_code = Counter(x for cellules in lignes.values() for x, t in cellules
                     if re.fullmatch(r"\d{3}", t)).most_common(1)
    if not x_code:
        return mois, pd.DataFrame(), {}, "aucun code de localité"
    x_code = x_code[0][0]
    x_nombres = Counter()
    for cellules in lignes.values():
        if any(x == x_code and re.fullmatch(r"\d{3}", t) for x, t in cellules):
            x_nombres.update(x for x, t in cellules if x != x_code and entier(t) is not None)
    colonnes = sorted(x for x, _ in x_nombres.most_common(3))
    if len(colonnes) != 3:
        return mois, pd.DataFrame(), {}, "colonnes introuvables"

    enregistrements = []
    for (page, y), cellules in lignes.items():
        codes = [t for x, t in cellules if x == x_code and re.fullmatch(r"\d{3}", t)]
        noms = [t for x, t in cellules if re.search(r"[A-Za-z]", t)]
        if not codes or not noms:
            continue
        if sans_accents(noms[0]).startswith(("AUTRES", "SOUS-TOTAL", "TOTAL")):
            continue
        valeurs = {}
        for x, t in cellules:
            v = entier(t)
            if v is None or (x == x_code and t in codes):
                continue
            k = min(range(3), key=lambda i: abs(colonnes[i] - x))
            valeurs[VARIABLES[k]] = v
        enregistrements.append({"code_localite": codes[0], "localite": noms[0].strip(), **valeurs})
    tableau = pd.DataFrame(enregistrements)

    # Sous-total : étiquette et valeurs sont décalées de quelques points en hauteur.
    sous_total = {}
    for page, x, y, t in toutes:
        if sans_accents(t) == "SOUS-TOTAL":
            proches = sorted((cx, entier(ct)) for p, cx, cy, ct in toutes
                             if p == page and abs(cy - y) < 4 and entier(ct) is not None)
            if len(proches) == 3:
                sous_total = dict(zip(VARIABLES, (v for _, v in proches)))
    if mois is None:
        return mois, tableau, sous_total, "mois introuvable dans l'en-tête"
    if tableau.empty or not sous_total:
        return mois, tableau, sous_total, "tableau ou sous-total introuvable"
    if tableau["code_localite"].duplicated().any():
        return mois, tableau, sous_total, "codes de localité en double"
    for var in VARIABLES:
        somme = int(tableau[var].fillna(0).sum()) if var in tableau else 0
        if somme != sous_total[var]:
            return mois, tableau, sous_total, f"{var} : somme {somme} ≠ sous-total {sous_total[var]}"
    return mois, tableau, sous_total, "ok"


def sha256(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


# --- Programme principal --------------------------------------------------------

def main() -> None:
    liens = liens_pdf()
    telecharger(liens)

    fichiers, tableaux = [], []
    for url, nom in liens:
        chemin = BAM_PDF_DIR / nom
        mois, tableau, sous_total, diagnostic = lire_pdf(chemin)
        fichiers.append({"fichier": nom, "url": url, "sha256_pdf": sha256(chemin), "mois": mois,
                         "n_localites": len(tableau), "controle": diagnostic,
                         **{f"sous_total_{v}": sous_total.get(v) for v in VARIABLES}})
        if diagnostic == "ok":
            tableaux.append(tableau.assign(mois=mois))
        else:
            print(f"ÉCARTÉ : {nom} ({mois}) : {diagnostic}")

    fichiers = pd.DataFrame(fichiers).sort_values(["mois", "fichier"], na_position="last")
    valides = fichiers[fichiers["controle"] == "ok"]
    doublons = valides["mois"][valides["mois"].duplicated()]
    if not doublons.empty:
        raise SystemExit(f"Plusieurs fichiers valides pour les mêmes mois : {sorted(doublons)}")

    donnees = pd.concat(tableaux, ignore_index=True)
    for var in VARIABLES:
        donnees[var] = donnees[var].astype("Int64")
    donnees = donnees[["mois", "code_localite", "localite", *VARIABLES]].sort_values(
        ["mois", "code_localite"]).reset_index(drop=True)

    BAM_CSV.parent.mkdir(parents=True, exist_ok=True)
    donnees.to_csv(BAM_CSV, index=False, encoding="utf-8", lineterminator="\n")
    for col in [f"sous_total_{v}" for v in VARIABLES] + ["n_localites"]:
        fichiers[col] = fichiers[col].astype("Int64")
    fichiers.to_csv(BAM_FICHIERS_CSV, index=False, encoding="utf-8", lineterminator="\n")

    tous_mois = pd.period_range(donnees["mois"].min(), donnees["mois"].max(), freq="M").astype(str)
    absents = sorted(set(tous_mois) - set(donnees["mois"]))
    print(f"\n{len(valides)} fichiers valides sur {len(fichiers)}, "
          f"{donnees['mois'].nunique()} mois, {donnees['code_localite'].nunique()} localités, "
          f"{len(donnees)} lignes  ->  {BAM_CSV}")
    print(f"Mois absents entre {tous_mois[0]} et {tous_mois[-1]} : {len(absents)} "
          f"({', '.join(absents[:14])}{' …' if len(absents) > 14 else ''})")
    print(f"Détail des fichiers  ->  {BAM_FICHIERS_CSV}")


if __name__ == "__main__":
    main()
