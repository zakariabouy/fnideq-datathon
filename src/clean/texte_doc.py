"""Texte d'un document Word 97-2003 (.doc), sans Word ni macro (D40).

Lit le flux WordDocument et la table des pièces (CLX) du flux 0Table ou 1Table,
selon la spécification [MS-DOC]. Les cellules de tableau sont séparées par
le caractère 0x07, les paragraphes par 0x0D. Ne lit que du texte : aucune
partie active du fichier n'est interprétée.
"""
from __future__ import annotations

import struct
from pathlib import Path

import olefile


def texte_doc(chemin: Path) -> str:
    ole = olefile.OleFileIO(str(chemin))
    wd = ole.openstream("WordDocument").read()
    drapeaux = struct.unpack_from("<H", wd, 0x000A)[0]
    table = ole.openstream("1Table" if drapeaux & 0x0200 else "0Table").read()
    # FibRgFcLcb97 : fcClx / lcbClx sont la 34e paire (index 33) après fibRgLw et fibRgW.
    csw = struct.unpack_from("<H", wd, 32)[0]
    pos = 34 + 2 * csw
    cslw = struct.unpack_from("<H", wd, pos)[0]
    pos += 2 + 4 * cslw
    pos += 2  # cbRgFcLcb
    fc_clx, lcb_clx = struct.unpack_from("<II", wd, pos + 8 * 33)
    clx = table[fc_clx:fc_clx + lcb_clx]
    i = 0
    while clx[i] == 0x01:  # Prc (propriétés), à sauter
        i += 3 + struct.unpack_from("<H", clx, i + 1)[0]
    assert clx[i] == 0x02, "table des pièces introuvable"
    lcb = struct.unpack_from("<I", clx, i + 1)[0]
    plc = clx[i + 5:i + 5 + lcb]
    n = (lcb - 4) // 12
    cps = struct.unpack_from(f"<{n + 1}I", plc, 0)
    morceaux = []
    for k in range(n):
        pcd = plc[4 * (n + 1) + 8 * k: 4 * (n + 1) + 8 * (k + 1)]
        fc = struct.unpack_from("<I", pcd, 2)[0]
        longueur = cps[k + 1] - cps[k]
        if fc & 0x40000000:  # texte compressé (CP1252, 1 octet par caractère)
            debut = (fc & 0x3FFFFFFF) // 2
            morceaux.append(wd[debut:debut + longueur].decode("cp1252", errors="replace"))
        else:
            morceaux.append(wd[fc:fc + 2 * longueur].decode("utf-16-le", errors="replace"))
    ole.close()
    return "".join(morceaux)
