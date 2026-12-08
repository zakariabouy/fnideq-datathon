"""Compare les tables recalculées (copie isolée) aux tables versionnées (HEAD).

Pour chaque CSV de reports/tables et data/processed : même forme, mêmes clés,
et écart numérique maximal cellule par cellule. Aucune valeur n'est saisie à la main.
"""
import csv
import io
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1])  # copie isolée où les analyses ont été relancées
DEPOT = Path(sys.argv[2])
dossiers = ["reports/tables", "data/processed"]


def lire(texte):
    return list(csv.reader(io.StringIO(texte)))


def nombre(x):
    try:
        return float(x)
    except ValueError:
        return None


ident, proches, diff, absents = [], [], [], []
for d in dossiers:
    suivis = subprocess.run(["git", "-C", str(DEPOT), "ls-files", d], capture_output=True, text=True).stdout.split()
    for chemin in sorted(p for p in suivis if p.endswith(".csv")):
        ancien = subprocess.run(["git", "-C", str(DEPOT), "show", f"HEAD:{chemin}"], capture_output=True, text=True).stdout
        neuf_p = W / chemin
        neuf = neuf_p.read_text(encoding="utf-8")
        if neuf == ancien:
            ident.append(chemin)
            continue
        a, b = lire(ancien), lire(neuf)
        if len(a) != len(b) or (a and b and a[0] != b[0]):
            diff.append((chemin, f"forme différente : {len(a)} → {len(b)} lignes ; colonnes égales : {a[:1] == b[:1]}"))
            continue
        max_abs, max_rel, textes, ou = 0.0, 0.0, 0, None
        for i, (ra, rb) in enumerate(zip(a, b)):
            for j, (x, y) in enumerate(zip(ra, rb)):
                if x == y:
                    continue
                fx, fy = nombre(x), nombre(y)
                if fx is None or fy is None:
                    textes += 1
                    ou = ou or (i, a[0][j], x, y)
                    continue
                e = abs(fx - fy)
                r = e / max(abs(fx), 1e-12)
                if e > max_abs:
                    max_abs, ou = e, (i, a[0][j], x, y)
                max_rel = max(max_rel, r)
        info = f"écart abs. max {max_abs:.3g}, rel. max {max_rel:.3g}, cellules texte différentes {textes} ; ex. ligne {ou}"
        (proches if (textes == 0 and max_rel < 1e-6) else diff).append((chemin, info))

print(f"identiques à l'octet : {len(ident)}")
print(f"différences numériques négligeables (< 1e-6 relatif) : {len(proches)}")
for c, i in proches:
    print("  ~", c, "|", i)
print(f"différences réelles : {len(diff)}")
for c, i in diff:
    print("  ≠", c, "|", i)
