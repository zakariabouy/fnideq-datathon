"""Tableau de bord : Fnideq après la contrebande (Datathon Data-Territoires 2026, HCP TTA).

Lance-le depuis la racine du dépôt :
    streamlit run app/tableau_de_bord.py

Il ne calcule rien de nouveau : il lit les fichiers produits par les scripts de src/
(data/processed/, data/raw/, reports/tables/, reports/figures/). Chaque chiffre affiché
renvoie à sa décision dans docs/DECISIONS.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import (  # noqa: E402
    DATA_PROCESSED,
    FIGURES_DIR,
    HCP_CSV,
    HCP_ELARGI_CSV,
    INDICE_BAM_CSV,
    INDICE_CSV,
    INDICE_ELARGI_CSV,
    INDICE_KALMAN_CSV,
    INDICE_KALMAN_ELARGI_CSV,
    OSM_HISTORIQUE_CSV,
    PUERTOS_CSV,
    TABLES_DIR,
)

TRAITEES = ["Fnideq", "M'diq", "Martil"]
COULEURS = {"Fnideq": "#2a78d6", "M'diq": "#eb6834", "Martil": "#1f9e74"}
GRIS = "#8a8984"
DEPOT = "https://github.com/zakariabouy/fnideq-datathon"
# Dates et sources : docs/DECISIONS.md, D5 et D39.
EVENEMENTS = [("2019-10-09", "Fin du passage des porteurs (9 octobre 2019)"),
              ("2020-03-13", "Frontière fermée (mars 2020)"),
              ("2022-02-12", "Zone d'activités : 53 premiers commerçants (12 février 2022)"),
              ("2022-05-17", "Réouverture aux personnes (17 mai 2022)")]

# Variantes du contrôle synthétique : libellé -> (suffixe des tables, décision, groupe de donneuses).
VARIANTES = {
    "Lumières NOAA, 20 villes côtières (référence)": ("elargi", "D15", "20 villes côtières"),
    "Lumières NOAA, arrêt avant les LED (2022T3)": ("elargi_fin-2022T3", "D32", "20 villes côtières"),
    "Lumières NOAA, sans les mois de juin": ("elargi_sans-mois-6", "D28", "20 villes côtières"),
    "Lumières NOAA, sans l'été": ("elargi_sans-mois-6-7-8-9", "D28", "20 villes côtières"),
    "Lumières NASA Black Marble, masquées": ("bm_gee_elargi", "D33", "20 villes côtières"),
    "Lumières NOAA, masque de population choisi par les données": ("pop_elargi", "D43", "20 villes côtières"),
    "Activité fusionnée lumière + dépôts, villes côtières": ("kalman", "D19", "15 villes côtières"),
    "Activité fusionnée lumière + dépôts, villes de tout le pays": ("kalman_elargi", "D34", "36 villes du pays"),
    "Dépôts bancaires, villes côtières": ("bam_depots", "D16", "15 villes côtières"),
    "Dépôts bancaires, villes de tout le pays": ("bam_depots_elargi", "D27", "37 villes du pays"),
}

# Niveau de confiance affiché à côté de chaque chiffre (D71) : libellé, fond, encre, définition.
CONFIANCE = {
    "solide": ("Solide", "#e7f3ea", "#1e6b34",
               "Règle fixée avant le calcul, et constat qui ne dépend pas du choix de la mesure."),
    "fourchette": ("Fourchette", "#fff3dd", "#8a5a00",
                   "La direction tient ; l'ampleur dépend de la mesure ou des villes de comparaison."),
    "exploratoire": ("Exploratoire", "#e8ecf3", "#3b4a66",
                     "Variante ou test décidé après un premier résultat, et dit exploratoire dans sa décision."),
}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
# Échelle de la grille mois × année (D71) : deux teintes autour d'un gris neutre à 100.
GRILLE_BAS, GRILLE_NEUTRE, GRILLE_HAUT = "#c2410c", "#e4e3df", "#2a78d6"
MEDIANE_COTIERES = "Médiane des 20 villes côtières"

st.set_page_config(page_title="Fnideq après la contrebande", page_icon=":material/insights:", layout="wide")


# --- Données ------------------------------------------------------------------------

@st.cache_data
def lire(chemin: str) -> pd.DataFrame:
    return pd.read_csv(chemin)


def debut_trimestre(trimestres: pd.Series) -> pd.Series:
    return pd.PeriodIndex(trimestres, freq="Q").to_timestamp()


@st.cache_data
def resultat_sc(suffixe: str) -> dict:
    """Trajectoires, écarts des placebos et rangs d'une variante du contrôle synthétique."""
    traj = lire(str(TABLES_DIR / f"sc_trajectoires_{suffixe}.csv"))
    plac = lire(str(TABLES_DIR / f"sc_placebos_{suffixe}.csv"))
    ecarts = lire(str(TABLES_DIR / f"sc_placebos_ecarts_{suffixe}.csv"))
    resume = {}
    for c in TRAITEES:
        t = traj[traj["commune"] == c]
        apres = t[t["trimestre"] >= "2019Q4"]
        ligne = plac[(plac["commune"] == c) & (plac["type"] == "traitee")].iloc[0]
        p4 = t[t["phase"].str.startswith("4")]
        resume[c] = {
            "ecart_pct": 100 * apres["ecart"].mean() / apres["synthetique"].mean(),
            "ecart_p4_pct": 100 * p4["ecart"].mean() / p4["synthetique"].mean() if len(p4) else np.nan,
            "rang": int(ligne["rang"]), "p": ligne["p_valeur"],
            "rang_u": int(ligne["rang_unilateral"]), "p_u": ligne["p_unilateral"],
            "n": int((plac["type"] == "placebo").sum()) + 1,
        }
    return {"traj": traj, "ecarts": ecarts, "resume": resume}


def fr(x: float, d: int = 0, signe: bool = True) -> str:
    texte = f"{x:+.{d}f}" if signe else f"{x:.{d}f}"
    return texte.replace("-", "−").replace(".", ",")


# --- Graphiques ----------------------------------------------------------------------

def regles_evenements(debut: str | None = None) -> alt.Chart:
    ev = pd.DataFrame(EVENEMENTS, columns=["date", "evenement"])
    ev["date"] = pd.to_datetime(ev["date"])
    if debut:
        ev = ev[ev["date"] >= pd.Timestamp(debut)]
    return alt.Chart(ev).mark_rule(strokeDash=[4, 4], color="#52514e", size=1).encode(
        x="date:T", tooltip=[alt.Tooltip("evenement:N", title="Événement"),
                             alt.Tooltip("date:T", title="Date", format="%m/%Y")])


def courbes(df: pd.DataFrame, x: str, y: str, couleur: str, titre_y: str, format_y: str = ".0f",
            hauteur: int = 360, evenements: bool = True) -> alt.Chart:
    """Courbes des communes traitées (couleurs fixes) ; les autres séries en gris."""
    domaine = [c for c in df[couleur].unique() if c in COULEURS] + \
              [c for c in df[couleur].unique() if c not in COULEURS]
    gamme = [COULEURS.get(c, GRIS) for c in domaine]
    selection = alt.selection_point(fields=[couleur], bind="legend")
    base = alt.Chart(df).mark_line(strokeWidth=2).encode(
        x=alt.X(f"{x}:T", title=None, axis=alt.Axis(format="%Y", tickCount="year")),
        y=alt.Y(f"{y}:Q", title=titre_y, scale=alt.Scale(zero=False)),
        color=alt.Color(f"{couleur}:N", scale=alt.Scale(domain=domaine, range=gamme),
                        legend=alt.Legend(title=None, orient="top", labelLimit=320, columns=4)),
        opacity=alt.condition(selection, alt.value(1), alt.value(0.15)),
        tooltip=[alt.Tooltip(f"{couleur}:N", title="Série"), alt.Tooltip(f"{x}:T", title="Date", format="%m/%Y"),
                 alt.Tooltip(f"{y}:Q", title=titre_y.split("(")[0].strip(), format=format_y)],
    ).add_params(selection)
    graphique = base + regles_evenements(str(df[x].min())) if evenements else base
    return graphique.properties(height=hauteur)


def grille_mois(df: pd.DataFrame, titre: str) -> alt.Chart:
    """Une case par mois : l'indice du mois, en deux teintes autour d'un gris neutre à 100 (D71)."""
    g = df[["mois", "indice"]].copy()
    g["annee"] = g["mois"].str[:4]
    g["nom_mois"] = g["mois"].str[5:7].astype(int).map(lambda m: MOIS[m - 1])
    cases = alt.Chart(g).mark_rect(stroke="#fcfcfb", strokeWidth=2, cornerRadius=2).encode(
        x=alt.X("annee:O", title=None, axis=alt.Axis(labelAngle=0, ticks=False, domain=False)),
        y=alt.Y("nom_mois:O", sort=MOIS, title=None, axis=alt.Axis(ticks=False, domain=False)),
        color=alt.Color("indice:Q", scale=alt.Scale(domain=[40, 100, 160], clamp=True, interpolate="rgb",
                                                    range=[GRILLE_BAS, GRILLE_NEUTRE, GRILLE_HAUT]),
                        legend=alt.Legend(title="Indice (100 = 2014-2018)", orient="bottom", gradientLength=220)),
        tooltip=[alt.Tooltip("nom_mois:N", title="Mois"), alt.Tooltip("annee:O", title="Année"),
                 alt.Tooltip("indice:Q", title="Indice", format=".0f")])
    # Le mois de la fin du passage des porteurs (D5), entouré.
    fin = EVENEMENTS[0][0][:7]
    repere = alt.Chart(g[g["mois"] == fin]).mark_rect(filled=False, stroke="#0b0b0b", strokeWidth=2,
                                                      cornerRadius=2).encode(
        x="annee:O", y=alt.Y("nom_mois:O", sort=MOIS))
    return (cases + repere).properties(height=330, title=alt.TitleParams(titre, anchor="start", fontSize=14))


def source(texte: str) -> None:
    st.caption(f"Source : {texte}")


def pastille(niveau: str) -> str:
    """Pastille HTML du niveau de confiance (D71). Le libellé est écrit : la couleur ne porte pas seule le sens."""
    libelle, fond, encre, definition = CONFIANCE[niveau]
    return (f"<span title=\"{definition}\" style='display:inline-block;font-size:0.7rem;font-weight:600;"
            f"padding:1px 9px;border-radius:30px;background:{fond};color:{encre}'>{libelle}</span>")


def legende_confiance() -> None:
    st.markdown(" &nbsp; ".join(f"{pastille(k)} <span style='font-size:0.8rem;color:#52514e'>{v[3]}</span>"
                                for k, v in CONFIANCE.items()), unsafe_allow_html=True)


def carte(col, titre: str, valeur: str, detail: str, aide: str | None = None,
          confiance: str | None = None) -> None:
    """Petite carte : niveau de confiance (D71), titre, valeur, contexte (sans flèche de variation)."""
    with col.container(border=True):
        tete = f"<div style='margin-bottom:4px'>{pastille(confiance)}</div>" if confiance else ""
        st.markdown(f"{tete}<div style='font-size:0.85rem;color:#52514e;min-height:2.4em'>{titre}</div>"
                    f"<div style='font-size:1.9rem;font-weight:600;line-height:1.3'>{valeur}</div>"
                    f"<div style='font-size:0.8rem;color:#52514e'>{detail}</div>", unsafe_allow_html=True,
                    help=aide)


# --- Pages ---------------------------------------------------------------------------

def page_accueil() -> None:
    st.title("Fnideq après la contrebande")
    st.markdown(
        "**Six ans après la fin de la contrebande avec Sebta, l'économie de Fnideq s'est-elle reconvertie, "
        "ou a-t-elle durablement décroché ?** On compare Fnideq, M'diq et Martil à une « jumelle » : "
        "un mélange de villes comparables qui n'ont pas subi le choc. L'écart entre les deux mesure l'effet du choc.")
    ref = resultat_sc("elargi")["resume"]["Fnideq"]
    led = resultat_sc("elargi_fin-2022T3")["resume"]["Fnideq"]
    nasa = resultat_sc("bm_gee_elargi")["resume"]["Fnideq"]
    kal = resultat_sc("kalman_elargi")["resume"]["Fnideq"]
    st.subheader("La réponse : Fnideq a décroché, et la zone d'activités n'a pas refermé l'écart")
    c1, c2, c3, c4 = st.columns(4)
    carte(c1, "Lumière nocturne depuis fin 2019, face à 20 villes côtières", f"{fr(ref['ecart_pct'])} %",
          f"rang {ref['rang']} sur {ref['n']} · p = {fr(ref['p'], 3, False)} (D15)",
          "Écart à la jumelle, lumières NOAA, 20 villes côtières (D15).", confiance="solide")
    carte(c2, "Même calcul, arrêté avant les LED (2022T3)", f"{fr(led['ecart_pct'])} %",
          f"rang {led['rang']} sur {led['n']} · p = {fr(led['p'], 3, False)} (D32)",
          "Arrêté avant les LED de Fnideq (novembre 2022) et de Martil (juin 2023).", confiance="solide")
    carte(c3, "Lumière NASA Black Marble, masquée", f"{fr(nasa['ecart_pct'])} %",
          f"rang {nasa['rang']} sur {nasa['n']} · p = {fr(nasa['p'], 3, False)} (D33)",
          "Traitement NASA indépendant, masqué comme NOAA. Exploratoire.", confiance="exploratoire")
    carte(c4, "Lumière + dépôts depuis mai 2022, face à 36 villes du pays", f"{fr(kal['ecart_p4_pct'])} %",
          f"test unilatéral : rang {kal['rang_u']} sur {kal['n']} · p = {fr(kal['p_u'], 3, False)} (D34)",
          "Activité fusionnée par le filtre de Kalman, villes de tout le pays.", confiance="fourchette")

    pib = lire(str(TABLES_DIR / "equivalent_pib.csv"))
    p = pib[(pib["commune"] == "Fnideq") & (pib["periode"] == "depuis 2019Q4")].iloc[0]
    el = lire(str(TABLES_DIR / "elasticite_regionale.csv")).iloc[0]  # modèle principal de D40
    eq = lire(str(TABLES_DIR / "elasticite_regionale_equivalent_pib.csv"))
    eq40 = eq[(eq["periode"] == "depuis 2019Q4") & (eq["elasticite"] == "D40, β")].iloc[0]
    ook = lire(str(TABLES_DIR / "presence_ookla_ecarts.csv"))
    o = ook[(ook["mesure"] == "devices") & (ook["groupe"] == "D15") & (ook["commune"] == "Fnideq")
            & (ook["phase"].str.startswith("4"))].iloc[0]
    rad = lire(str(TABLES_DIR / "radar_did_effets.csv"))
    r = rad[(rad["indicateur"] == "radar_elargi") & (rad["specification"] == "apres") & (rad["commune"] == "Fnideq")].iloc[0]
    dep_c = resultat_sc("bam_depots")["resume"]["Fnideq"]["ecart_p4_pct"]
    dep_n = resultat_sc("bam_depots_elargi")["resume"]["Fnideq"]["ecart_p4_pct"]
    d1, d2, d3, d4 = st.columns(4)
    carte(d1, "Équivalent en activité (PIB) depuis fin 2019", f"{fr(eq40['equivalent_pib_pct'])} %",
          f"notre élasticité, {fr(el['beta'], 2, False)}, sur les régions du HCP (D40)",
          f"Banque mondiale (0,26 à 0,36) : {fr(p['equivalent_pib_eps_0262_pct'])} à "
          f"{fr(p['equivalent_pib_eps_036_pct'])} % (D29).", confiance="fourchette")
    carte(d2, "Dépôts bancaires depuis mai 2022", f"{fr(dep_n)} à {fr(dep_c)} %",
          "villes de tout le pays ou villes côtières (D27, D16, D38)",
          "L'ampleur dépend des villes de comparaison ; la direction tient.", confiance="fourchette")
    carte(d3, "Présence (appareils Speedtest) depuis mai 2022", f"{fr(o['ecart_pct'])} %",
          f"rang {int(o['rang'])} sur {int(o['n_unites'])} · pas de baisse (D37)",
          "Appareils par rapport à 2019, face aux villes côtières (Ookla).", confiance="solide")
    carte(d4, "Bâti vu au radar après 2019", f"{fr(r['effet_pct'])} %",
          f"rang {int(r['rang_permutation'])} sur {int(r['n_unites'])} · pas de baisse (D35)",
          "Rétrodiffusion Sentinel-1, différence-de-différences.", confiance="solide")
    st.markdown(
        "- **La rupture date de fin octobre 2019**, juste après la fermeture du passage des porteuses (D24). "
        "Le trafic de camions du port de Ceuta chute au même moment (D31).\n"
        "- **Les habitants sont restés** : population, bâti et présence ne baissent pas. **C'est l'activité qui a baissé.**\n"
        "- **Les zones d'activités sont construites** (ZAEF en 2021-2022, Haidara de 2022 à 2024), "
        "mais rien n'a bougé autour d'elles (D21, D35).")
    legende_confiance()
    st.info("Chaque chiffre renvoie à sa décision dans `docs/DECISIONS.md`. "
            "Chaque test a sa règle écrite et publiée sur GitHub avant le calcul.", icon=":material/verified:")


def page_lumiere() -> None:
    st.title("La lumière nocturne, mois par mois")
    st.markdown("Indice corrigé de la saison : **100 = le niveau habituel de ce mois-là en 2014-2018** (D7). "
                "Lumières NOAA VIIRS, pixels éclairés seulement (D2).")
    base = lire(str(INDICE_CSV))
    elargi = lire(str(INDICE_ELARGI_CSV))
    donneuses = elargi[elargi["statut"] == "donneuse_elargie"]
    mediane = donneuses.groupby("mois", as_index=False)["indice"].median().assign(commune=MEDIANE_COTIERES)
    choix = st.multiselect("Communes", TRAITEES + ["Tétouan Al Azhar", "Tétouan Sidi Al Mandri", "Alliyene"],
                           default=TRAITEES)
    lisse = st.toggle("Moyenne mobile sur 12 mois", value=True)
    df = pd.concat([base[base["commune"].isin(choix)][["commune", "mois", "indice"]], mediane])
    df["date"] = pd.to_datetime(df["mois"])
    if lisse:
        df = df.sort_values("date")
        df["indice"] = df.groupby("commune")["indice"].transform(lambda s: s.rolling(12, min_periods=12).mean())
        df = df.dropna(subset=["indice"])
    st.altair_chart(courbes(df, "date", "indice", "commune", "Indice (100 = 2014-2018)"), width="stretch")
    dernier = base["mois"].max()
    st.caption(f"Dernier mois disponible : {dernier}. Cliquer sur une série de la légende pour la mettre en avant.")
    source("NOAA VIIRS DNB (VCMSLCFG), Google Earth Engine ; contours GADM 4.1 ; calculs de l'équipe.")

    st.subheader("Chaque mois, une case")
    st.markdown("Le même indice, sans lissage : une case par mois, de janvier (en haut) à décembre. "
                "**Gris : le niveau habituel de 2014-2018. Orangé : en dessous. Bleu : au-dessus.** "
                "La case entourée est octobre 2019, le mois où le passage des porteurs ferme (D5).")
    commune_g = st.selectbox("Commune de la grille", TRAITEES)
    gauche, droite = st.columns(2)
    gauche.altair_chart(grille_mois(base[base["commune"] == commune_g], commune_g), width="stretch")
    droite.altair_chart(grille_mois(mediane, MEDIANE_COTIERES), width="stretch")
    st.caption("Même échelle de couleur des deux côtés, bornée à 40 et 160 : au-delà, la teinte ne change plus. "
               "La médiane est celle des 20 villes côtières de comparaison, mois par mois (D15). "
               "Description de l'indice, pas un test : le test est sur la page « Fnideq face à sa jumelle ».")
    source("même indice que ci-dessus (data/processed/indice_mensuel.csv et indice_mensuel_elargi.csv, D7).")


def qui_est_la_jumelle(commune: str, suffixe: str, groupe: str) -> None:
    """Les villes qui composent la jumelle et leur poids : barres, et carte quand les villes sont situées (D71)."""
    st.subheader("Qui est la jumelle ?")
    poids = lire(str(TABLES_DIR / f"sc_poids_{suffixe}.csv"))
    poids = poids[poids["traitee"] == commune].sort_values("poids", ascending=False)
    retenues = poids[poids["poids"] >= 0.005].assign(pct=lambda d: 100 * d["poids"])
    st.markdown(f"La jumelle de {commune} est un mélange de **{len(retenues)} villes sur les {len(poids)}** du groupe "
                f"({groupe}). L'algorithme choisit les poids pour reproduire {commune} avant octobre 2019 ; "
                "les autres villes ont un poids nul, mais servent toutes de placebo.")
    gauche, droite = st.columns([2, 3])
    with gauche:
        barres = alt.Chart(retenues).mark_bar(color=COULEURS[commune], cornerRadiusEnd=4, height=18).encode(
            x=alt.X("pct:Q", title="Poids dans la jumelle (%)", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("donneuse:N", sort=None, title=None),
            tooltip=[alt.Tooltip("donneuse:N", title="Ville"), alt.Tooltip("pct:Q", title="Poids (%)", format=".0f")])
        valeurs = barres.mark_text(align="left", dx=5, color="#0b0b0b").encode(text=alt.Text("pct:Q", format=".0f"))
        st.altair_chart((barres + valeurs).properties(height=max(120, 34 * len(retenues) + 50)), width="stretch")
        st.caption("Poids d'au moins 0,5 %. Table : " f"`reports/tables/sc_poids_{suffixe}.csv`.")
    with droite:
        centres = lire(str(DATA_PROCESSED / "communes_centroides.csv"))
        villes = poids.merge(centres, left_on="donneuse", right_on="commune", how="left")
        if villes["lon"].isna().any():
            st.info("La carte n'existe que pour les villes côtières des variantes de lumière : "
                    "les villes de ce groupe ne sont pas situées dans le dépôt.", icon=":material/map:")
            return
        import pydeck as pdk  # livré avec Streamlit ; chargé ici seulement, la carte est la seule à s'en servir

        teinte = [int(COULEURS[commune][i:i + 2], 16) for i in (1, 3, 5)]
        villes["dans"] = villes["poids"] >= 0.005
        villes["role"] = np.where(villes["dans"], "dans la jumelle, poids " +
                                  (100 * villes["poids"]).round().astype(int).astype(str) + " %",
                                  "ville de comparaison, poids nul (placebo)")
        villes["rayon"] = np.where(villes["dans"], 9000 + 45000 * np.sqrt(villes["poids"]), 6000)
        villes["couleur"] = [teinte + [220] if d else [138, 137, 132, 150] for d in villes["dans"]]
        cible = centres[centres["commune"] == commune].assign(
            role="commune étudiée", nom=commune, rayon=9000.0)
        cible["couleur"] = [[11, 11, 11, 255]] * len(cible)
        replication = centres[centres["statut"] == "autre_frontaliere"].assign(
            role="frontière de Melilla : ville de réplication (D26), jamais dans la jumelle", rayon=6000.0)
        replication["nom"] = replication["commune"]
        points = pd.concat([villes.rename(columns={"donneuse": "nom"})[["nom", "lon", "lat", "role", "rayon", "couleur"]],
                            cible[["nom", "lon", "lat", "role", "rayon", "couleur"]]])
        # Étiquettes : les villes de la jumelle au-dessus de leur disque, la commune étudiée en dessous,
        # et une seule étiquette pour les deux villes voisines de la frontière de Melilla.
        etiquettes = pd.concat([
            points[points["role"].str.startswith("dans")][["nom", "lon", "lat"]].assign(dy=-18),
            cible[["nom", "lon", "lat"]].assign(dy=18),
            replication.sort_values("commune").head(1)[["lon", "lat"]].assign(
                nom=", ".join(sorted(replication["commune"], reverse=True)), dy=-18)])
        etiquettes["decalage"] = [[0, int(d)] for d in etiquettes["dy"]]
        couches = [
            pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_radius="rayon",
                      get_fill_color="couleur", get_line_color=[252, 252, 251], stroked=True,
                      line_width_min_pixels=2, radius_min_pixels=4, pickable=True),
            pdk.Layer("ScatterplotLayer", replication, get_position="[lon, lat]", get_radius="rayon",
                      filled=False, stroked=True, get_line_color=[11, 11, 11], line_width_min_pixels=2,
                      radius_min_pixels=5, pickable=True),
            pdk.Layer("TextLayer", etiquettes, get_position="[lon, lat]", get_text="nom", get_size=13,
                      get_color=[11, 11, 11], get_pixel_offset="decalage",
                      background=True, get_background_color=[252, 252, 251, 215],
                      background_padding=[4, 2]),
        ]
        # Vue fixe (ni zoom ni déplacement), cadrée sur le littoral des 20 villes, d'El Ouatia à Fnideq.
        vue = pdk.ViewState(latitude=32.45, longitude=-7.0, zoom=4.6)
        st.pydeck_chart(pdk.Deck(layers=couches, initial_view_state=vue, map_style="light",
                                 views=[pdk.View(type="MapView", controller=False)],
                                 tooltip={"text": "{nom}\n{role}"}), height=350)
        st.caption(f"Disque en couleur : ville de la jumelle, surface proportionnelle au poids. Gris : ville de "
                   f"comparaison au poids nul. Noir plein : {commune}. Cercle vide : Nador et Beni Ansar, où la "
                   "méthode a été rejouée (D26). Un point par commune : le centre de son contour, à 1 km près.")


def page_jumelle() -> None:
    st.title("Fnideq face à sa jumelle")
    st.markdown("La jumelle (contrôle synthétique) est un mélange pondéré de villes non touchées, choisi pour "
                "reproduire la commune **avant** octobre 2019. Après, l'écart mesure l'effet du choc. "
                "Chaque ville comparable est aussi traitée « à tort » (placebo) : si l'écart de la commune est le "
                "plus grand de tous, il n'est pas dû au hasard.")
    col1, col2 = st.columns([3, 1])
    variante = col1.selectbox("Mesure et villes de comparaison", list(VARIANTES))
    commune = col2.selectbox("Commune", TRAITEES)
    suffixe, decision, groupe = VARIANTES[variante]
    res = resultat_sc(suffixe)
    r = res["resume"][commune]
    m1, m2, m3, m4 = st.columns(4)
    carte(m1, "Écart à la jumelle depuis fin 2019", f"{fr(r['ecart_pct'])} %", f"décision {decision}")
    carte(m2, "Écart depuis la réouverture (mai 2022)", f"{fr(r['ecart_p4_pct'])} %", groupe)
    carte(m3, "Test bilatéral (hausse ou baisse)", f"{r['rang']} sur {r['n']}", f"p = {fr(r['p'], 3, False)}",
          "Rang du ratio RMSPE après / avant parmi la commune et ses placebos.")
    carte(m4, "Test unilatéral (baisse seulement)", f"{r['rang_u']} sur {r['n']}", f"p = {fr(r['p_u'], 3, False)}",
          "Rang de l'écart moyen après le choc, divisé par l'erreur d'avant.")

    t = res["traj"][res["traj"]["commune"] == commune].copy()
    t["date"] = debut_trimestre(t["trimestre"])
    longue = t.melt(id_vars="date", value_vars=["observe", "synthetique"], var_name="serie", value_name="indice")
    longue["serie"] = longue["serie"].map({"observe": f"{commune} observée", "synthetique": "Jumelle (sans le choc)"})
    gauche, droite = st.columns(2)
    with gauche:
        st.markdown("**La commune et sa jumelle**")
        jumelle = alt.Chart(longue).mark_line(strokeWidth=2).encode(
            x=alt.X("date:T", title=None),
            y=alt.Y("indice:Q", title="Indice (100 = avant le choc)", scale=alt.Scale(zero=False)),
            color=alt.Color("serie:N", scale=alt.Scale(domain=[f"{commune} observée", "Jumelle (sans le choc)"],
                                                         range=[COULEURS[commune], GRIS]),
                            legend=alt.Legend(title=None, orient="top", labelLimit=320)),
            strokeDash=alt.StrokeDash("serie:N", scale=alt.Scale(domain=[f"{commune} observée", "Jumelle (sans le choc)"],
                                                                 range=[[1, 0], [6, 3]]), legend=None),
            tooltip=[alt.Tooltip("serie:N", title="Série"), alt.Tooltip("date:T", format="%m/%Y", title="Trimestre"),
                     alt.Tooltip("indice:Q", format=".1f", title="Indice")])
        st.altair_chart((jumelle + regles_evenements()).properties(height=330), width="stretch")
    with droite:
        st.markdown(f"**Son écart (en couleur), face aux {r['n'] - 1} placebos (en gris)**")
        e = res["ecarts"].melt(id_vars="trimestre", var_name="ville", value_name="ecart")
        e["date"] = debut_trimestre(e["trimestre"])
        placebos = alt.Chart(e).mark_line(strokeWidth=1, color=GRIS, opacity=0.45).encode(
            x=alt.X("date:T", title=None), y=alt.Y("ecart:Q", title="Écart observé − jumelle (points)"),
            detail="ville:N", tooltip=[alt.Tooltip("ville:N", title="Placebo"),
                                       alt.Tooltip("date:T", format="%m/%Y", title="Trimestre"),
                                       alt.Tooltip("ecart:Q", format=".1f", title="Écart")])
        principal = alt.Chart(t).mark_line(strokeWidth=2.5, color=COULEURS[commune]).encode(
            x="date:T", y="ecart:Q", tooltip=[alt.Tooltip("date:T", format="%m/%Y", title="Trimestre"),
                                              alt.Tooltip("ecart:Q", format=".1f", title=f"Écart de {commune}")])
        zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#52514e", size=1).encode(y="y:Q")
        st.altair_chart((placebos + zero + principal + regles_evenements()).properties(height=330),
                        width="stretch")
    st.caption(f"Décision {decision} ; villes de comparaison : {groupe}. Le test unilatéral ne compte que les baisses. "
               "Avec n villes, le plus petit p possible est 1/n.")
    source("calculs de l'équipe (pysyncon), tables reports/tables/sc_*.csv.")
    qui_est_la_jumelle(commune, suffixe, groupe)


def page_temps_reel() -> None:
    st.title("Suivi de l'activité en temps quasi réel")
    st.markdown("Le **filtre de Kalman** fusionne chaque mois la lumière et les dépôts bancaires en un seul indice "
                "d'activité, en donnant à chaque mesure un poids selon sa fiabilité (D19). Il n'utilise que les mois "
                "passés : c'est l'outil de suivi mensuel proposé aux décideurs (thématique 05).")
    jeu = st.radio("Villes de comparaison", ["Villes de tout le pays (D34)", "Villes côtières (D19)"], horizontal=True)
    k = lire(str(INDICE_KALMAN_ELARGI_CSV if jeu.startswith("Villes de tout") else INDICE_KALMAN_CSV))
    don = k[k["statut"] == "donneuse"]
    q = don.groupby("mois")["indice_activite"].quantile([0.1, 0.5, 0.9]).unstack()
    q.columns = ["p10", "mediane", "p90"]
    q = q.reset_index()
    q["date"] = pd.to_datetime(q["mois"])
    tr = k[k["commune"].isin(TRAITEES)].copy()
    tr["date"] = pd.to_datetime(tr["mois"])
    dernier = tr["mois"].max()
    cols = st.columns(3)
    for col, c in zip(cols, TRAITEES):
        v = tr[(tr["commune"] == c) & (tr["mois"] == dernier)]["indice_activite"].iloc[0]
        med = q[q["mois"] == dernier]["mediane"].iloc[0]
        carte(col, f"{c}, indice d'activité de {dernier}", fr(v, 0, False),
              f"{fr(100 * (v / med - 1))} % face à la médiane des villes de comparaison ({fr(med, 0, False)})")
    bande = alt.Chart(q).mark_area(opacity=0.18, color=GRIS).encode(
        x=alt.X("date:T", title=None), y=alt.Y("p10:Q", title="Indice d'activité (100 = niveau 2014-2018)"),
        y2="p90:Q", tooltip=[alt.Tooltip("date:T", format="%m/%Y", title="Mois"),
                             alt.Tooltip("p10:Q", format=".0f", title="10 % des villes sous"),
                             alt.Tooltip("p90:Q", format=".0f", title="90 % des villes sous")])
    mediane = alt.Chart(q).mark_line(color=GRIS, strokeDash=[5, 3], strokeWidth=2).encode(
        x="date:T", y="mediane:Q", tooltip=[alt.Tooltip("mediane:Q", format=".0f", title="Médiane des villes")])
    lignes = courbes(tr, "date", "indice_activite", "commune", "Indice d'activité (100 = niveau 2014-2018)",
                     evenements=False)
    st.altair_chart((bande + mediane + lignes + regles_evenements()).properties(height=380), width="stretch")
    st.caption("Bande grise : 80 % des villes de comparaison ; tirets : leur médiane.")
    source("NOAA VIIRS et Bank Al-Maghrib ; modèle espace-état de l'équipe (statsmodels).")


def onglets_suite(onglets: list) -> None:
    """Onglets ajoutés avec D42 à D54 : dépôts des résidents, Ceuta (hôtels, emploi, commerce), chantiers, NO₂, pêche, attention, camions."""
    with onglets[1]:
        part = lire(str(TABLES_DIR / "depots_residents_part_mre.csv"))
        part = part.rename(columns={"médiane des donneuses de D16": "Médiane des 15 villes côtières",
                                    "médiane des donneuses de D27": "Médiane des 37 villes du pays"})
        df = part.melt(id_vars="annee", var_name="commune", value_name="part")
        df["date"] = pd.to_datetime(df["annee"].astype(str) + "-12-31")
        st.altair_chart(courbes(df, "date", "part", "commune", "Part des MRE dans les dépôts, fin d'année (%)",
                                format_y=".1f"), width="stretch")
        e = lire(str(TABLES_DIR / "depots_residents_ecarts.csv"))
        r = e[(e["mesure"] == "residents") & (e["groupe"] == "D16") & (e["apres"] == "2019-2024")
              & (e["commune"] == "Fnideq")].iloc[0]
        st.caption(f"Dépôts des résidents seuls (sans les MRE) : Fnideq {fr(r['ecart_pct'])} % depuis fin 2019, "
                   f"rang {int(r['rang_unilateral'])} sur {int(r['n_unites'])} villes côtières "
                   f"(p = {fr(r['p_unilateral'], 4, False)}, le minimum possible avec 15 villes). La part des MRE reste "
                   "stable à Fnideq quand elle baisse ailleurs : la baisse des dépôts ne vient pas d'eux (D47).")
        source("Bank Al-Maghrib, ventilation par localités des comptes de dépôt ; calculs de l'équipe.")
    with onglets[3]:
        st.image(str(FIGURES_DIR / "24_sebta_hotels.png"), width="stretch")
        h = lire(str(TABLES_DIR / "sebta_hotels_ecarts.csv"))
        r = h[(h["mesure"] == "nuitées, total") & h["phase"].str.startswith("2") & (h["unite"] == "Ceuta")].iloc[0]
        st.caption(f"De novembre 2019 à février 2020, les nuitées de Ceuta sont à {fr(r['ecart_pct'])} % face aux "
                   f"provinces espagnoles, rang {int(r['rang_unilateral'])} sur {int(r['n_unites'])} : pas de décrochage net. "
                   "Le choc se voit dans le port de Ceuta, pas dans ses hôtels (D48).")
        emploi = lire(str(TABLES_DIR / "sebta_emploi_ecarts.csv"))
        commerce = lire(str(TABLES_DIR / "sebta_commerce_ecarts.csv")).drop_duplicates()
        test = "2 (nov. 2019 - févr. 2020, test)"
        lignes = [(f"Nuitées d'hôtel (INE, {int(r['n_unites'])} unités)", r["ecart_pct"], r["rang_unilateral"],
                   r["p_unilateral"], "D48")]
        for mesure, nom in [("affiliés (Seguridad Social)", "Affiliés à la Sécurité sociale"),
                            ("chômage inscrit (SEPE)", "Chômeurs inscrits (sens du choc : hausse)")]:
            e = emploi[(emploi["mesure"] == mesure) & (emploi["phase"] == test) & (emploi["unite"] == "Ceuta")].iloc[0]
            lignes.append((f"{nom} ({int(e['n_unites'])} unités)", e["ecart_pct"], e["rang_sens_du_choc"],
                           e["p_unilateral"], "D53"))
        c = commerce[(commerce["phase"] == test) & (commerce["partenaire"] == "Ceuta")].iloc[0]
        lignes.append((f"Exportations de l'Espagne vers Ceuta ({int(c['n_unites'])} pays)", c["ecart_pct"],
                       c["rang_unilateral"], c["p_unilateral"], "D54"))
        tab = pd.DataFrame(lignes, columns=["Mesure, nov. 2019 - févr. 2020", "Écart (%)", "Rang", "p unilatéral",
                                            "Décision"]).set_index("Mesure, nov. 2019 - févr. 2020")
        tab["Rang"] = tab["Rang"].astype(int)
        st.table(tab.style.format({"Écart (%)": "{:+.1f}", "p unilatéral": "{:.3f}"}, decimal=","))
        st.caption("Côté Sebta, le choc touche les flux de marchandises (port, D31 ; exportations espagnoles, D54), "
                   "pas les hôtels ni l'emploi de l'enclave : les porteurs n'y étaient pas déclarés.")
        source("INE, Encuesta de Ocupación Hotelera ; SEPE ; Seguridad Social ; Eurostat Comext ; calculs de l'équipe.")
    with onglets[5]:
        st.image(str(FIGURES_DIR / "22_chantiers_zones_s2.png"), width="stretch")
        st.caption("Un terrain recouvert perd le cycle saisonnier de la végétation : la ZAEF dès 2021, Haidara peu à peu "
                   "jusqu'en 2025. Les anneaux autour des zones gardent leur cycle : rien ne s'y construit (D45, D44). "
                   "Le contour de Haidara n'est pas validé ; la zone fait environ 15 ha (D50).")
        source("Copernicus Sentinel-2 niveau 2A, Google Earth Engine ; calculs de l'équipe.")
    with onglets[7]:
        s = lire(str(TABLES_DIR / "no2_series.csv"))
        s["date"] = pd.PeriodIndex(s["mois"], freq="M").to_timestamp()
        long = s.melt(id_vars=["mois", "date"], var_name="commune", value_name="y")
        moy = long[~long["commune"].isin(TRAITEES)].groupby("date", as_index=False)["y"].mean()
        df = pd.concat([long[long["commune"].isin(TRAITEES)][["commune", "date", "y"]],
                        moy.assign(commune="Moyenne des villes côtières")])
        df = df.sort_values("date")
        df["pct"] = 100 * (np.exp(df.groupby("commune")["y"].transform(lambda v: v.rolling(6, min_periods=4).mean())) - 1)
        st.altair_chart(courbes(df.dropna(subset=["pct"]), "date", "pct", "commune",
                                "NO₂, écart au même mois de 2018-2019 (%, sur 6 mois)"), width="stretch")
        e = lire(str(TABLES_DIR / "no2_ecarts.csv"))
        r = e[(e["geometrie"] == "commune") & (e["groupe"] == "D15") & e["phase"].str.startswith("4")
              & (e["commune"] == "Fnideq")].iloc[0]
        st.caption(f"Depuis la réouverture, NO₂ de Fnideq : {fr(r['ecart_pct'])} % face aux villes côtières, rang "
                   f"{int(r['rang_unilateral'])} sur {int(r['n_unites'])} : pas de différence détectable. Le pixel du satellite "
                   "(5,5 × 3,5 km) mêle Fnideq à Ceuta et à Tétouan (D42).")
        source("Copernicus Sentinel-5P TROPOMI, Google Earth Engine ; calculs de l'équipe.")
    with onglets[8]:
        e = lire(str(TABLES_DIR / "peche_ecarts.csv"))
        t = e[e["mesure"].str.startswith("valeur") & (e["apres"] == "2020-2025")].set_index("unite")
        tab = pd.DataFrame({"Écart de la valeur débarquée (%)": t["ecart_pct"].round(0),
                            "Rang (sur 50 ports)": t["rang_unilateral"].astype(int),
                            "p unilatéral": t["p_unilateral"].round(2)}).rename_axis(None)
        st.table(tab.style.format({"Écart de la valeur débarquée (%)": "{:+.0f}", "p unilatéral": "{:.2f}"},
                                  decimal=","))
        st.caption("Placebo sectoriel : la pêche n'a pas de lien avec la contrebande. Elle n'a pas décroché de façon "
                   "inhabituelle (2020-2025 face à 2014-2018, 49 ports de comparaison, D49).")
        source("Office National des Pêches, rapports statistiques annuels ; calculs de l'équipe.")
    with onglets[9]:
        w = lire(str(TABLES_DIR / "wikipedia_indice.csv"))
        w["date"] = pd.PeriodIndex(w["mois"], freq="M").to_timestamp()
        long = w.melt(id_vars=["mois", "date"], var_name="commune", value_name="indice")
        long = long[long["commune"].isin(TRAITEES + ["Moyenne des 5 villes de comparaison"])].sort_values("date")
        long["indice"] = long.groupby("commune")["indice"].transform(lambda v: v.rolling(3, min_periods=3).mean())
        st.altair_chart(courbes(long.dropna(), "date", "indice", "commune",
                                "Consultations Wikipédia (100 = 2016-2018, sur 3 mois)"), width="stretch")
        st.caption("L'attention n'est pas l'activité : la fin de la contrebande n'a pas fait lire l'article de Fnideq ; "
                   "les crises, si (mai 2021, été 2026). Contexte, pas preuve (D46).")
        source("Wikimedia, API des consultations ; calculs de l'équipe.")
    with onglets[11]:
        c = lire(str(TABLES_DIR / "camions_communes.csv"))
        c = c[c["periode"].isin(["avant", "reference : juin 2022 - octobre 2026"])]
        large = c.pivot(index="commune", columns="periode", values="camions_10km")
        large.columns = ["Avant (avril 2017 - sept. 2019)", "Après (juin 2022 - oct. 2026)"]
        large["Variation (%)"] = 100 * (large.iloc[:, 1] / large.iloc[:, 0] - 1)
        ordre = TRAITEES + sorted(i for i in large.index if i not in TRAITEES)
        st.table(large.loc[ordre].style.format({large.columns[0]: "{:.2f}", large.columns[1]: "{:.2f}",
                                                "Variation (%)": "{:+.0f}"}, decimal=",", na_rep="–"))
        e = lire(str(TABLES_DIR / "camions_ecarts.csv"))
        r = e[(e["commune"] == "Fnideq") & e["periode_apres"].str.startswith("reference")].iloc[0]
        st.caption(f"Camions en mouvement par image claire et par 10 km de route. Depuis la réouverture, Fnideq : "
                   f"{fr(r['ecart_pct'])} % face aux villes côtières, rang {int(r['rang_unilateral'])} sur "
                   f"{int(r['n_unites'])} (p = {fr(r['p_unilateral'], 2, False)}) : pas de baisse détectable. Ses routes "
                   "ne gagnent pas de camions quand celles des autres villes en gagnent (D51).")
        source("Copernicus Sentinel-2 niveau 2A, Google Earth Engine ; méthode de Fisser et al. (2022) ; "
               "routes OpenStreetMap ; calculs de l'équipe.")
    with onglets[12]:
        h = lire(str(OSM_HISTORIQUE_CSV))
        mesure = st.radio("Objets cartographiés", ["batiments", "commerces_services"], horizontal=True,
                          format_func={"batiments": "Bâtiments", "commerces_services": "Commerces et services"}.get)
        s = h[h["mesure"] == mesure].pivot(index="commune", columns="date", values="nombre")
        s = s[s["2019-01-01"] >= 10]
        indice = 100 * s.div(s["2019-01-01"], axis=0)
        donneuses = indice.drop(index=[c for c in TRAITEES if c in indice.index])
        indice.loc[f"Médiane des {len(donneuses)} donneuses"] = donneuses.median()
        long = indice.loc[[c for c in TRAITEES if c in indice.index] + [indice.index[-1]]].reset_index()
        long = long.melt(id_vars="commune", var_name="date", value_name="indice")
        long["date"] = pd.to_datetime(long["date"])
        st.altair_chart(courbes(long, "date", "indice", "commune", "Objets cartographiés (100 = janvier 2019)"),
                        width="stretch")
        t = lire(str(TABLES_DIR / "osm_historique.csv"))
        t = t[t["mesure"] == mesure].set_index("commune")
        tab = t[["objets_2019", "objets_2026", "croissance_pct", "rang_croissance"]].rename(columns={
            "objets_2019": "Janvier 2019", "objets_2026": "Juillet 2026", "croissance_pct": "Croissance (%)",
            "rang_croissance": "Rang"}).rename_axis(None)
        ordre = TRAITEES + [i for i in tab.index if i not in TRAITEES]
        st.table(tab.loc[ordre].style.format({"Janvier 2019": "{:.0f}", "Juillet 2026": "{:.0f}",
                                              "Croissance (%)": "{:+.0f}", "Rang": "{:.0f}"},
                                             decimal=",", thousands=" ", na_rep="–"))
        st.caption("La carte de Fnideq s'enrichit au rythme des villes côtières. Les comptes suivent l'effort des "
                   "contributeurs (imports en bloc, campagnes), pas l'économie : description, sans test (D52). "
                   "Rang parmi les communes ayant au moins 10 objets en 2019.")
        source("© contributeurs d'OpenStreetMap (ODbL), historique Overpass ; calculs de l'équipe.")


def page_sources() -> None:
    st.title("Ce que disent les autres sources")
    onglets = st.tabs(["Dépôts bancaires", "Dépôts sans les MRE", "Port de Ceuta", "Ceuta : hôtels, emploi, commerce",
                       "Zones d'activités (radar)", "Chantiers (Sentinel-2)", "Présence (Ookla)", "NO₂ (Sentinel-5P)",
                       "Pêche", "Attention (Wikipédia)", "RGPH 2014-2024", "Camions (Sentinel-2)",
                       "OpenStreetMap"])
    onglets_suite(onglets)
    onglets = [onglets[0], onglets[2], onglets[4], onglets[6], onglets[10]]
    with onglets[0]:
        b = lire(str(INDICE_BAM_CSV))
        med = b[b["statut"] == "donneuse"].groupby("mois", as_index=False)["indice_depots"].median()
        df = pd.concat([b[b["commune"].isin(TRAITEES)][["commune", "mois", "indice_depots"]],
                        med.assign(commune="Médiane des 15 villes côtières")])
        df["date"] = pd.to_datetime(df["mois"])
        st.altair_chart(courbes(df, "date", "indice_depots", "commune", "Indice des dépôts (100 = 2014, 2016-2018)"),
                        width="stretch")
        st.caption("Les dépôts confirment la direction du décrochage après 2022, pas son ampleur : −8 % à −23 % "
                   "pour Fnideq selon les villes de comparaison (D16, D27, D38). Mois manquants : 2015, novembre 2020.")
        source("Bank Al-Maghrib, répartition des dépôts par localité ; calculs de l'équipe.")
    with onglets[1]:
        p = lire(str(PUERTOS_CSV))
        p = p[p["indicateur"] == "roro_t"].copy()
        p["date"] = pd.to_datetime(p["mois"])
        p = p.sort_values("date")
        p["somme_12"] = p.groupby("port")["valeur"].transform(lambda s: s.rolling(12, min_periods=12).sum())
        ref = p[p["date"].dt.year.between(2014, 2018)].groupby("port")["valeur"].mean() * 12
        p["indice"] = 100 * p["somme_12"] / p["port"].map(ref)
        p = p.dropna(subset=["indice"])
        p["port"] = p["port"].replace({"Total des ports": "Ensemble des ports espagnols"})
        COULEURS["Ceuta"] = COULEURS["Fnideq"]
        st.altair_chart(courbes(p, "date", "indice", "port", "Trafic de camions sur 12 mois (100 = 2014-2018)"),
                        width="stretch")
        st.caption("Le trafic de camions (Ro-Ro) de Ceuta chute dès octobre 2019 et ne revient pas (D31).")
        source("Puertos del Estado, statistiques mensuelles ; calculs de l'équipe.")
    with onglets[2]:
        z = lire(str(TABLES_DIR / "radar_zones_trimestriel.csv"))
        z["date"] = debut_trimestre(z["trimestre"])
        z = z[z["commune"].str.contains("zone|reste")]
        COULEURS["ZAEF : zone"], COULEURS["Haidara : zone"] = COULEURS["Fnideq"], COULEURS["M'diq"]
        st.altair_chart(courbes(z, "date", "indice", "commune", "Rétrodiffusion radar (100 = 2015-2018)"),
                        width="stretch")
        st.caption("Le radar Sentinel-1 date les chantiers : ZAEF en 2021-2022, Haidara (contour non validé) de 2022 à "
                   "2024 ; le reste de Fnideq ne bouge pas (D35). Pas de correction de la saison dans cette vue.")
        source("Copernicus Sentinel-1 (COPERNICUS/S1_GRD), Google Earth Engine ; calculs de l'équipe.")
    with onglets[3]:
        s = lire(str(TABLES_DIR / "presence_ookla_series.csv"))
        s["date"] = debut_trimestre(s["trimestre"])
        s["pct"] = 100 * (np.exp(s["y"]) - 1)
        moy = s[~s["commune"].isin(TRAITEES)].groupby("date", as_index=False)["y"].mean()
        moy = moy.assign(commune="Moyenne des villes côtières", pct=100 * (np.exp(moy["y"]) - 1))
        df = pd.concat([s[s["commune"].isin(TRAITEES)], moy])
        st.altair_chart(courbes(df, "date", "pct", "commune", "Appareils Speedtest, écart au même trimestre de 2019 (%)"),
                        width="stretch")
        st.caption("Pas de baisse de présence à Fnideq depuis la réouverture (D37). Creux de 2022T1 : données Ookla "
                   "presque vides ce trimestre-là. Trimestres 1 à 3 seulement.")
        source("Speedtest by Ookla Global Fixed and Mobile Network Performance Maps (CC BY-NC-SA 4.0).")
    with onglets[4]:
        h = pd.concat([lire(str(HCP_CSV)), lire(str(HCP_ELARGI_CSV))]).drop_duplicates("gid_4")
        h["groupe"] = np.where(h["commune"].isin(TRAITEES), h["commune"], "Villes côtières (médiane)")
        h = h[h["commune"].isin(TRAITEES) | (h["statut"] == "donneuse_elargie")]
        tab = h.groupby("groupe").agg(
            **{"Population 2014": ("population_2014", "median"), "Population 2024": ("population_2024", "median"),
               "Variation de la population (%)": ("var_population_pct", "median"),
               "Pauvreté 2014 (%)": ("taux_pauvrete_2014", "median"), "Pauvreté 2024 (%)": ("taux_pauvrete_2024", "median"),
               "Vulnérabilité 2014 (%)": ("taux_vulnerabilite_2014", "median"),
               "Vulnérabilité 2024 (%)": ("taux_vulnerabilite_2024", "median")})
        tab = tab.reindex(TRAITEES + ["Villes côtières (médiane)"]).rename_axis(None)
        st.table(tab.style.format({c: "{:,.0f}" if c.startswith("Population") else "{:.1f}" for c in tab.columns},
                                  decimal=",", thousands=" "))
        st.caption("Pour les villes côtières, chaque colonne est la médiane des 20 villes de D15, calculée séparément. "
                   "La pauvreté multidimensionnelle de Fnideq baisse presque comme ailleurs ; sa population stagne "
                   "(D23).")
        st.subheader("Chômage et emploi, municipalités de la région")
        e = lire(str(TABLES_DIR / "emploi_rgph_communes.csv")).set_index("commune")
        e = e.sort_values("var_chomage_points", ascending=False)
        vue = pd.DataFrame({"Chômage 2014 (%)": e["chomage_2014"], "Chômage 2024 (%)": e["chomage_2024"],
                            "Variation (points)": e["var_chomage_points"],
                            "Actifs occupés, variation (%)": 100 * (np.exp(e["log_emploi"]) - 1)}).rename_axis(None)
        st.table(vue.style.format({"Chômage 2014 (%)": "{:.1f}", "Chômage 2024 (%)": "{:.1f}",
                                   "Variation (points)": "{:+.1f}", "Actifs occupés, variation (%)": "{:+.0f}"},
                                  decimal=","))
        r = lire(str(TABLES_DIR / "emploi_rgph_ecarts.csv"))
        r = r[(r["commune"] == "Fnideq") & (r["mesure"] == "chômage (points)")].iloc[0]
        st.caption(f"Le chômage de Fnideq monte de {fr(e.loc['Fnideq', 'var_chomage_points'], 1, False)} points, "
                   f"{fr(r['ecart'], 1, False)} de plus que la moyenne des 11 autres municipalités de la région hors Tétouan : "
                   f"rang {int(r['rang_sens_du_choc'])} sur {int(r['n_unites'])} (p = {fr(r['p_unilateral'], 3, False)}). "
                   "Test exploratoire ; définitions de 2014 et 2024 différentes, mais communes à toutes les villes (D62).")
        source("HCP, RGPH 2014 et 2024 (fichiers transmis le 01/12/2026), cartographie de la pauvreté multidimensionnelle.")


def page_cartes() -> None:
    st.title("Où la lumière a-t-elle baissé ?")
    st.image(str(FIGURES_DIR / "13_carte_ecarts_communes.png"), width="stretch",
             caption="Écart à la jumelle par commune : lumières, dépôts et activité fusionnée (D25).")
    st.image(str(FIGURES_DIR / "14_carte_ecarts_pixels.png"), width="stretch",
             caption="Pixel par pixel : à Fnideq, la lumière baisse surtout dans le centre et le sud (D25). "
                     "Description, pas effet causal.")


def page_methode() -> None:
    st.title("Méthode, robustesse et limites")
    st.subheader("Fnideq, variante par variante")
    st.markdown("**Avec la lumière, Fnideq est 1ʳᵉ dans toutes les variantes.** Les dépôts et l'activité fusionnée "
                "confirment la direction ; leur ampleur et leur rang dépendent des villes de comparaison (D27, D34, D38).")
    lignes = []
    for libelle, (suffixe, decision, groupe) in VARIANTES.items():
        r = resultat_sc(suffixe)["resume"]["Fnideq"]
        lignes.append({"Variante": libelle, "Décision": decision, "Villes de comparaison": groupe,
                       "Écart depuis fin 2019": f"{fr(r['ecart_pct'])} %",
                       "Test bilatéral": f"{r['rang']} sur {r['n']} (p = {fr(r['p'], 3, False)})",
                       "Test unilatéral": f"{r['rang_u']} sur {r['n']} (p = {fr(r['p_u'], 3, False)})"})
    st.table(pd.DataFrame(lignes).set_index("Variante").rename_axis(None))
    st.subheader("Limites, dites telles quelles")
    gauche, droite = st.columns(2)
    with gauche.container(border=True):
        st.markdown(
            "**Ce que le satellite ne voit pas**\n"
            "- **Les LED** (Fnideq novembre 2022, Martil juin 2023) peuvent gonfler l'écart de lumière après 2022 ; "
            "avant elles, Fnideq est déjà 1ʳᵉ (D32).\n"
            "- **L'ampleur dépend de la mesure** : la lumière exagère, les dépôts dépendent des villes de "
            "comparaison. On donne des fourchettes.")
    with droite.container(border=True):
        st.markdown(
            "**Ce que la méthode ne démontre pas**\n"
            "- **La réplication à Melilla ne trouve rien** (D26) : le résultat est propre au choc de Fnideq.\n"
            "- **Le contour de Haidara n'est pas validé** sur le terrain (D50). Contours communaux GADM 4.1 "
            "(usage académique).")
    st.markdown("**Ce qui n'a pas été fait.** Le scraping d'annonces promis : les conditions des sites "
                "l'interdisent (D36).")
    st.markdown("**Comment lire les pastilles de la vue d'ensemble :**")
    legende_confiance()
    st.subheader("Reproduire")
    st.markdown(f"Tout le code, les données et les décisions sont sur [{DEPOT.removeprefix('https://')}]({DEPOT}). "
                "`docs/REPRODUIRE.md` décrit chaque étape ; `docs/DECISIONS.md` justifie chaque choix.")
    st.markdown("**Le dataset final** réunit les séries mensuelles de chaque commune (lumières, dépôts, activité "
                "fusionnée, radar, bâti, NO₂) ; la table des communes donne leur rôle et les chiffres du HCP (D57). "
                "Les variables sont définies dans `data/processed/DICTIONNAIRE.md`.")
    col1, col2 = st.columns(2)
    for col, nom, libelle in [(col1, "dataset_final_mensuel.csv", "Télécharger le panel commune × mois"),
                              (col2, "dataset_final_communes.csv", "Télécharger la table des communes")]:
        chemin = DATA_PROCESSED / nom
        if chemin.exists():
            col.download_button(libelle, chemin.read_bytes(), file_name=nom, mime="text/csv",
                                icon=":material/download:")


pages = [
    st.Page(page_accueil, title="Vue d'ensemble", icon=":material/home:", default=True),
    st.Page(page_lumiere, title="Lumière mois par mois", icon=":material/nightlight:"),
    st.Page(page_jumelle, title="Fnideq face à sa jumelle", icon=":material/compare_arrows:"),
    st.Page(page_temps_reel, title="Suivi en temps quasi réel", icon=":material/monitoring:"),
    st.Page(page_sources, title="Les autres sources", icon=":material/stacked_line_chart:"),
    st.Page(page_cartes, title="Cartes", icon=":material/map:"),
    st.Page(page_methode, title="Méthode et limites", icon=":material/fact_check:"),
]
st.sidebar.markdown("**Fnideq après la contrebande**  \nDatathon Data-Territoires 2026 · HCP TTA")
st.navigation(pages).run()
st.sidebar.caption("Équipe : Z. Bouyaknifen, A. Daoudi, M. Aoussar")
