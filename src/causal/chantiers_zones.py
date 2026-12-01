"""Dater les chantiers des zones d'activités avec les indices Sentinel-2 (D45 ; tâche 13, descriptif).

Pour chaque polygone (zones, anneaux, reste de Fnideq) et chaque indice (BSI, NDBI) :
niveau de référence = moyenne et écart-type des trimestres valides de 2017-2018 ;
premier trimestre, à partir de 2019, où l'indice dépasse la référence de plus de deux
écarts-types. Un trimestre est valide si au moins 30 % du polygone a un pixel valide.

Entrée  : data/raw/sentinel2/s2_indices_zones.csv (src.collect.s2_indices_gee)
Sorties : reports/tables/s2_chantiers.csv, s2_amplitude_saisonniere.csv (constat non prévu par D45)
          et reports/figures/22_chantiers_zones_s2.png.
Usage   : python -m src.causal.chantiers_zones
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.config import FIGURES_DIR, S2_INDICES_CSV, TABLES_DIR

PART_MIN = 0.30
FIGURE = FIGURES_DIR / "22_chantiers_zones_s2.png"
COULEURS = {"zone": "#2a78d6", "anneau_1km": "#eb6834", "anneau_2km": "#1f9e74", "reste": "#8a8984"}
LIBELLES = {"zone": "zone", "anneau_1km": "anneau 0-1 km", "anneau_2km": "anneau 1-2 km", "reste": "reste de Fnideq"}
TEXTE, TEXTE_2 = "#0b0b0b", "#52514e"


def dates(df: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for (pid, nom), g in df.groupby(["id", "nom"]):
        g = g.set_index("periode").sort_index()
        for indice in ["bsi", "ndbi"]:
            s = g.loc[g["part_valide"] >= PART_MIN, indice]
            ref = s[s.index.year <= 2018]
            seuil = ref.mean() + 2 * ref.std()
            apres = s[s.index.year >= 2019]
            depasse = apres[apres > seuil]
            lignes.append({"id": pid, "nom": nom, "indice": indice.upper(), "ref_moyenne": ref.mean(),
                           "ref_ecart_type": ref.std(), "n_trimestres_ref": len(ref), "seuil": seuil,
                           "premier_depassement": str(depasse.index[0]) if len(depasse) else "",
                           "n_depassements": len(depasse), "n_trimestres_apres": len(apres),
                           "valeur_2026T3": s.get(pd.Period("2026Q3", "Q"))})
    return pd.DataFrame(lignes)


def amplitudes(df: pd.DataFrame) -> pd.DataFrame:
    """Constat après coup, non prévu par D45 : amplitude saisonnière annuelle (max − min des
    trimestres valides de l'année). Un terrain bâti ou goudronné perd le cycle de la végétation."""
    d = df[df["part_valide"] >= PART_MIN].copy()
    d["annee"] = d["periode"].dt.year
    g = d.groupby(["id", "nom", "annee"]).agg(bsi_amplitude=("bsi", lambda s: s.max() - s.min()),
                                              ndbi_amplitude=("ndbi", lambda s: s.max() - s.min()),
                                              n_trimestres=("bsi", "size")).reset_index()
    return g[g["n_trimestres"] >= 3]


def tracer(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), dpi=200, sharex=True)
    fig.patch.set_facecolor("#fcfcfb")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.83, bottom=0.12, hspace=0.25, wspace=0.18)
    for j, zone in enumerate(["ZAEF", "Haidara"]):
        polys = [zone, f"{zone}_0-1km", f"{zone}_1-2km", "Fnideq_reste"]
        for i, indice in enumerate(["bsi", "ndbi"]):
            ax = axes[i, j]
            ax.set_facecolor("#fcfcfb")
            for pid in polys:
                g = df[(df["id"] == pid) & (df["part_valide"] >= PART_MIN)].sort_values("periode")
                statut = g["statut"].iloc[0]
                ax.plot(g["periode"].dt.to_timestamp(), g[indice], color=COULEURS[statut],
                        lw=2 if statut == "zone" else 1.2, label=LIBELLES[statut])
            ax.set_title(f"{zone}{' (contour non validé)' if zone == 'Haidara' else ''} : "
                         f"{'sol nu (BSI)' if indice == 'bsi' else 'bâti (NDBI)'}",
                         fontsize=9.5, color=TEXTE, loc="left")
            ax.tick_params(colors=TEXTE_2, labelsize=8, length=0)
            ax.grid(axis="y", color="#e4e3df", lw=0.6)
            for cote in ("top", "right"):
                ax.spines[cote].set_visible(False)
            if i == 0 and j == 0:
                ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    fig.text(0.08, 0.93, "Les chantiers des zones d'activités vus par Sentinel-2", fontsize=12,
             fontweight="bold", color=TEXTE)
    fig.text(0.08, 0.875, "Médiane trimestrielle des pixels sans nuage, moyenne sur chaque polygone. "
             "Le sol nu monte au décapage, l'indice de bâti quand les surfaces dures arrivent.",
             fontsize=8.5, color=TEXTE_2)
    fig.text(0.08, 0.02, "Source : Copernicus Sentinel-2 niveau 2A (Earth Engine) ; contours des zones : D13, D21 ; "
             "calculs de l'équipe (D45).", fontsize=7, color=TEXTE_2)
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    df = pd.read_csv(S2_INDICES_CSV)
    df["periode"] = pd.PeriodIndex(df["trimestre"], freq="Q")
    tab = dates(df)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    tab.to_csv(TABLES_DIR / "s2_chantiers.csv", index=False, encoding="utf-8", lineterminator="\n")
    amp = amplitudes(df)
    amp.to_csv(TABLES_DIR / "s2_amplitude_saisonniere.csv", index=False, encoding="utf-8", lineterminator="\n")
    tracer(df)
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))
    print("\nAmplitude saisonnière du BSI (max − min des trimestres de l'année), constat non prévu par D45 :")
    print(amp.pivot(index="annee", columns="id", values="bsi_amplitude").round(3).to_string())


if __name__ == "__main__":
    main()
