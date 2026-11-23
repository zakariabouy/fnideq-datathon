"""Vérification automatique des règles du contrat (CONTRIBUTING.md), avant chaque fusion.

Rôle : remplacer la relecture humaine des Pull Requests pour tout ce qui est
mécanique. Le script ne juge pas la méthode ; il vérifie que le repo reste
reproductible et documenté :
1. Manifeste   : chaque fichier de données suivi par Git a sa ligne dans
                 data/MANIFEST.md, et son empreinte SHA-256 est la bonne.
2. Dictionnaire: chaque fichier de données (CSV, GeoJSON) de data/, config/ et
                 reports/tables/ est décrit dans data/processed/DICTIONNAIRE.md.
3. Fins de ligne : pas de CRLF dans data/ ni dans reports/tables/ (sinon
                 l'empreinte change d'un PC à l'autre).
4. Figures     : chaque figure de reports/figures/ est produite par un script
                 de src/, et deux figures différentes n'ont pas le même numéro.
5. Code        : chaque fichier Python de src/ et de app/ se compile.
6. Décisions   : les décisions D1, D2… de docs/DECISIONS.md se suivent, sans
                 doublon ni trou.
7. Sécurité    : aucun secret ni fichier de plus de 50 Mo n'est suivi par Git.

N'utilise que la bibliothèque standard : il tourne sans installer les
dépendances du projet, sur un PC comme sur GitHub.

Sortie : la liste des ERREUR et des AVERTISSEMENT. Code de sortie 1 s'il y a
au moins une ERREUR (la vérification GitHub passe alors au rouge).

Usage (depuis la racine du repo) :
    python -m src.verifier            # avant chaque push
    python -m src.verifier --strict   # avant le gel et le dépôt : les avertissements deviennent des erreurs
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import re
import subprocess
import sys
import warnings
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTE = ROOT / "data" / "MANIFEST.md"
DICTIONNAIRE = ROOT / "data" / "processed" / "DICTIONNAIRE.md"
DECISIONS = ROOT / "docs" / "DECISIONS.md"
FIGURES = ROOT / "reports" / "figures"

EXTENSIONS_TABLES = (".csv", ".geojson")
FICHIERS_IGNORES = (".md", ".gitkeep")
TAILLE_MAX_OCTETS = 50 * 1024 * 1024  # CONTRIBUTING.md, §5
MOTIFS_SECRETS = ("*.env", ".env", "*credentials*", "*.pem", "*.key", "*secret*", "*token*")


class Rapport:
    """Accumule les problèmes, section par section."""

    def __init__(self, strict: bool) -> None:
        self.strict = strict
        self.erreurs = 0
        self.avertissements = 0
        self.section = ""
        self.problemes_section = 0

    def ouvrir(self, titre: str) -> None:
        self.fermer()
        self.section = titre
        self.problemes_section = 0
        print(f"\n== {titre}")

    def fermer(self) -> None:
        if self.section and self.problemes_section == 0:
            print("   OK")

    def erreur(self, message: str) -> None:
        self.erreurs += 1
        self.problemes_section += 1
        print(f"   ERREUR : {message}")

    def avertissement(self, message: str) -> None:
        if self.strict:
            self.erreur(message)
            return
        self.avertissements += 1
        self.problemes_section += 1
        print(f"   AVERTISSEMENT : {message}")

    def info(self, message: str) -> None:
        print(f"   info : {message}")


def fichiers_suivis() -> list[str]:
    """Fichiers suivis par Git, chemins relatifs avec des /."""
    sortie = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    return [f for f in sortie.stdout.decode("utf-8").split("\0") if f]


def sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with chemin.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def est_donnee(chemin: str) -> bool:
    return chemin.startswith("data/") and not chemin.endswith(FICHIERS_IGNORES)


# --- 1. Manifeste ---------------------------------------------------------------

def lire_manifeste() -> dict[str, tuple[str, bool]]:
    """{chemin: (empreinte, versionné)} d'après les tableaux du manifeste."""
    lignes = {}
    versionne = True
    for ligne in MANIFESTE.read_text(encoding="utf-8").splitlines():
        if ligne.startswith("## "):
            versionne = "non versionn" not in ligne.lower()
        m = re.match(r"^\|\s*`([^`]+)`.*`([0-9a-fA-F]{64})`\s*\|\s*$", ligne)
        if m:
            lignes[m.group(1)] = (m.group(2).lower(), versionne)
    return lignes


def verifier_manifeste(r: Rapport, suivis: list[str]) -> None:
    r.ouvrir("1. Manifeste des données (data/MANIFEST.md)")
    manifeste = lire_manifeste()
    for chemin, (empreinte, versionne) in manifeste.items():
        fichier = ROOT / chemin
        if not fichier.exists():
            if versionne:
                r.erreur(f"{chemin} est dans le manifeste mais introuvable")
            else:
                r.info(f"{chemin} absent (non versionné, régénéré par script) : empreinte non vérifiée")
            continue
        if sha256(fichier) != empreinte:
            r.erreur(f"{chemin} : l'empreinte SHA-256 ne correspond pas au manifeste "
                     "(fichier modifié sans mettre le manifeste à jour, ou fins de ligne converties)")
    for chemin in suivis:
        if est_donnee(chemin) and chemin not in manifeste:
            r.erreur(f"{chemin} est suivi par Git mais absent du manifeste")


# --- 2. Dictionnaire des variables ----------------------------------------------

def motifs_dictionnaire() -> list[str]:
    """Chemins (avec jokers *) cités dans les titres ## du dictionnaire."""
    motifs = []
    for ligne in DICTIONNAIRE.read_text(encoding="utf-8").splitlines():
        if ligne.startswith("## "):
            motifs += [m for m in re.findall(r"`([^`]+)`", ligne) if "/" in m]
    return motifs


def verifier_dictionnaire(r: Rapport, suivis: list[str]) -> None:
    r.ouvrir("2. Dictionnaire des variables (data/processed/DICTIONNAIRE.md)")
    motifs = motifs_dictionnaire()
    for chemin in suivis:
        if not chemin.startswith(("data/", "config/", "reports/tables/")):
            continue
        if not chemin.endswith(EXTENSIONS_TABLES):
            continue
        if not any(fnmatch.fnmatch(chemin, motif) for motif in motifs):
            r.erreur(f"{chemin} n'est pas décrit dans le dictionnaire (titre ## avec son chemin)")


# --- 3. Fins de ligne -------------------------------------------------------------

def verifier_fins_de_ligne(r: Rapport, suivis: list[str]) -> None:
    r.ouvrir("3. Fins de ligne LF dans data/ et reports/tables/")
    for chemin in suivis:
        if not chemin.startswith(("data/", "reports/tables/")) or not chemin.endswith(EXTENSIONS_TABLES):
            continue
        fichier = ROOT / chemin
        if fichier.exists() and b"\r\n" in fichier.read_bytes():
            r.erreur(f"{chemin} contient des fins de ligne CRLF : écrire avec lineterminator=\"\\n\"")


# --- 4. Figures -----------------------------------------------------------------

def noms_de_figures_dans_le_code() -> set[str]:
    """Débuts de noms de figures (« 02_controle_synthetique_fnideq ») écrits dans src/."""
    noms = set()
    for script in (ROOT / "src").rglob("*.py"):
        noms |= set(re.findall(r"(\d{2}_[a-z][A-Za-z0-9_-]*)", script.read_text(encoding="utf-8")))
    return noms


def verifier_figures(r: Rapport) -> None:
    r.ouvrir("4. Figures (reports/figures/) produites par un script")
    noms_code = noms_de_figures_dans_le_code()
    familles_par_numero = defaultdict(set)
    for figure in sorted(FIGURES.glob("*.png")):
        nom = figure.stem
        sources = [n for n in noms_code if nom.startswith(n)]
        if not sources:
            r.avertissement(f"{figure.name} : aucun script de src/ ne la produit (figure non reproductible)")
            famille = nom
        else:
            famille = max(sources, key=len)
        familles_par_numero[nom[:2]].add(famille)
    for numero, familles in sorted(familles_par_numero.items()):
        if len(familles) > 1:
            r.avertissement(f"numéro {numero} utilisé par plusieurs figures différentes : "
                            f"{', '.join(sorted(familles))}. Prendre le prochain numéro libre")


# --- 5. Code ----------------------------------------------------------------------

def verifier_code(r: Rapport) -> None:
    r.ouvrir("5. Le code Python se compile (src/, app/)")
    for dossier in ("src", "app"):
        for script in sorted((ROOT / dossier).rglob("*.py")):
            source = script.read_text(encoding="utf-8")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    compile(source, str(script), "exec")
                except SyntaxError as e:
                    r.erreur(f"{script.relative_to(ROOT).as_posix()}, ligne {e.lineno} : {e.msg}")


# --- 6. Décisions -------------------------------------------------------------------

def verifier_decisions(r: Rapport) -> None:
    r.ouvrir("6. Numérotation de docs/DECISIONS.md")
    numeros = [int(n) for n in re.findall(r"^## D(\d+)\b", DECISIONS.read_text(encoding="utf-8"), flags=re.M)]
    doublons = sorted({n for n in numeros if numeros.count(n) > 1})
    if doublons:
        r.erreur(f"décisions en double : {', '.join(f'D{n}' for n in doublons)}")
    attendus = list(range(1, len(set(numeros)) + 1))
    if sorted(set(numeros)) != attendus:
        r.erreur(f"numéros non consécutifs : {', '.join(f'D{n}' for n in numeros)}")
    else:
        r.info(f"D1 à D{len(attendus)} ; la prochaine décision est D{len(attendus) + 1}")


# --- 7. Sécurité et taille -------------------------------------------------------------

def verifier_securite(r: Rapport, suivis: list[str]) -> None:
    r.ouvrir("7. Pas de secret ni de fichier de plus de 50 Mo dans Git")
    for chemin in suivis:
        nom = chemin.rsplit("/", 1)[-1].lower()
        if any(fnmatch.fnmatch(nom, motif) for motif in MOTIFS_SECRETS):
            r.erreur(f"{chemin} ressemble à un secret : le retirer de Git (git rm --cached) et du .gitignore")
        fichier = ROOT / chemin
        if fichier.exists() and fichier.stat().st_size > TAILLE_MAX_OCTETS:
            r.erreur(f"{chemin} dépasse 50 Mo : le sortir de Git (CONTRIBUTING.md, §5)")


def main() -> None:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--strict", action="store_true",
                        help="les avertissements comptent comme des erreurs (gel du 1er décembre, dépôt)")
    args = parser.parse_args()

    r = Rapport(strict=args.strict)
    suivis = fichiers_suivis()
    verifier_manifeste(r, suivis)
    verifier_dictionnaire(r, suivis)
    verifier_fins_de_ligne(r, suivis)
    verifier_figures(r)
    verifier_code(r)
    verifier_decisions(r)
    verifier_securite(r, suivis)
    r.fermer()

    print(f"\nBilan : {r.erreurs} erreur(s), {r.avertissements} avertissement(s).")
    if r.erreurs:
        print("A corriger avant de fusionner.")
        sys.exit(1)
    print("Vérification réussie." + (" Les avertissements sont à traiter avant le gel." if r.avertissements else ""))


if __name__ == "__main__":
    main()
