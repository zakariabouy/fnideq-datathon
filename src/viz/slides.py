"""Support de présentation (slides) du datathon, en HTML puis en PDF (D67).

Chaque chiffre affiché est lu dans les tables du dépôt (reports/tables/) ou
dans presentation/donnees/recit/recit.json (lui-même produit par
src.viz.pitch.recit à partir des mêmes tables) : aucun chiffre n'est écrit à
la main. Les dates et faits extérieurs (chronologie) reprennent ceux du
rapport, sourcés dans docs/DECISIONS.md (D5, D20, D39).

Commandes, depuis la racine du repo :

    python -m src.viz.slides            # écrit reports/slides/slides_fnideq.html
    python -m src.viz.slides --pdf      # et reports/slides_fnideq.pdf (Playwright)

Le PDF demande Playwright et son Chromium (`pip install playwright` puis
`playwright install chromium`), ou l'option `--navigateur` vers Chrome ou Edge,
par exemple sous Windows :
`--navigateur "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"`. Sans eux, ouvrir le HTML dans Chrome ou Edge,
Imprimer, « Enregistrer au format PDF », sans marges, arrière-plans cochés.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src.config import ROOT

TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"
RECIT = ROOT / "presentation" / "donnees" / "recit" / "recit.json"
BLENDER = ROOT / "presentation" / "blender"
POLICES = ROOT / "presentation" / "vendor" / "polices"
SORTIE_DIR = ROOT / "reports" / "slides"
SORTIE_HTML = SORTIE_DIR / "slides_fnideq.html"
SORTIE_PDF = ROOT / "reports" / "slides_fnideq.pdf"

DEBUT = "2019Q4"
PHASE2 = "2. Fin contrebande, frontière ouverte"
PHASE3 = "3. Frontière fermée"
PHASE4 = "4. Réouverture + zone d'activités"
APP_URL = "fnideq-datathon.streamlit.app"
REPO_URL = "github.com/zakariabouy/fnideq-datathon"


# --- Mise en forme des nombres ---------------------------------------------
def nb(x: float, d: int = 0, signe: bool = True) -> str:
    """Nombre à la française : virgule décimale, vrai signe moins."""
    s = f"{abs(x):,.{d}f}".replace(",", " ").replace(".", ",")
    if x < 0 and round(abs(x), d) != 0:
        return "−" + s
    return ("+" if signe and x > 0 else "") + s


def pct(x: float, d: int = 0) -> str:
    return nb(x, d) + " %"


def mag(x: float, d: int = 0) -> str:
    """Valeur absolue, sans signe (« 42 % sous… »)."""
    return nb(abs(x), d, signe=False)


def p_(x: float) -> str:
    return nb(x, 3, signe=False)


def rel(chemin: Path) -> str:
    """Chemin relatif depuis le dossier du HTML."""
    return Path("../..", chemin.relative_to(ROOT)).as_posix()


# --- Lecture des chiffres ---------------------------------------------------
def lire(nom: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / nom)


def ecart_depuis_2019(suffixe: str, commune: str = "Fnideq") -> float:
    """Écart moyen depuis 2019T4, en % de la synthétique (même calcul que
    src.causal.equivalent_pib)."""
    t = lire(f"sc_trajectoires_{suffixe}.csv")
    t = t[(t["commune"] == commune) & (t["trimestre"] >= DEBUT)]
    return 100 * t["ecart"].mean() / t["synthetique"].mean()


def rangs(suffixe: str, commune: str = "Fnideq") -> tuple[int, int, float, int]:
    t = lire(f"sc_placebos_{suffixe}.csv")
    r = t[(t["commune"] == commune) & (t["type"] == "traitee")].iloc[0]
    n = int(round(1 / r["p_valeur"] * r["rang"])) if r["p_valeur"] else 0
    return int(r["rang"]), int(r["rang_unilateral"]), float(r["p_valeur"]), n


def phase(nom: str, commune: str, ph: str) -> float:
    t = lire(nom)
    return float(t[(t["commune"] == commune) & (t["phase"] == ph)]["ecart_pct"].iloc[0])


def chiffres() -> dict:
    c: dict = {}
    recit = json.loads(RECIT.read_text(encoding="utf-8"))
    ch = recit["chiffres"]

    # Résultat principal (D15)
    c["depuis_2019"] = ecart_depuis_2019("elargi")
    c["rang_bi"], c["rang_uni"], c["p"], c["n"] = rangs("elargi")
    for k, ph in (("ph2", PHASE2), ("ph3", PHASE3), ("ph4", PHASE4)):
        for com in ("Fnideq", "M'diq", "Martil"):
            c[f"{k}_{com}"] = phase("sc_phases_elargi.csv", com, ph)
    pl = lire("sc_placebos_elargi.csv")
    c["ratio_faux_choc"] = float(pl[(pl["commune"] == "Fnideq") & (pl["type"].str.startswith("placebo_temps"))]["ratio"].iloc[0])
    c["ratio_fnideq"] = float(pl[(pl["commune"] == "Fnideq") & (pl["type"] == "traitee")]["ratio"].iloc[0])
    poids = lire("sc_poids_elargi.csv")
    poids = poids[(poids["traitee"] == "Fnideq") & (poids["poids"] > 0.01)].sort_values("poids", ascending=False)
    c["poids"] = list(zip(poids["donneuse"], poids["poids"]))
    c["n_donneuses"] = int((pl["type"] == "placebo").sum())

    # Date de la rupture (D24) et côté Sebta (D31, D54)
    rq = lire("rupture_quotidienne_resultats.csv").set_index("specification").loc["principale"]
    c["rupture"], c["ic_deb"], c["ic_fin"] = rq["date_rupture"], rq["ic90_debut"], rq["ic90_fin"]
    port = lire("sebta_port_glissements.csv").set_index("mois")
    c["port_oct"] = float(port.loc["2019-10", "Ceuta"])
    c["port_min"] = float(port.loc[["2019-11", "2019-12", "2020-01", "2020-02"], "Ceuta"].min())
    c["port_max"] = float(port.loc[["2019-11", "2019-12", "2020-01", "2020-02"], "Ceuta"].max())
    com = lire("sebta_commerce_ecarts.csv")
    com = com[com["partenaire"] == "Ceuta"].iloc[0]
    c["comext"], c["comext_rang"], c["comext_n"], c["comext_p"] = (
        float(com["ecart_pct"]), int(com["rang_unilateral"]), int(com["n_unites"]), float(com["p_unilateral"]))

    # Robustesse, depuis 2019T4 (rang bilatéral et unilatéral)
    rob = []
    for libelle, suffixe, dec in (
        ("Référence : 20 villes côtières, règle fixée d'avance", "elargi", "D15"),
        ("Sans les mois de juin (solstice)", "elargi_sans-mois-6", "D28"),
        ("Sans l'été (tourisme, opération Marhaba)", "elargi_sans-mois-6-7-8-9", "D28"),
        ("Arrêt en juin 2026", "elargi_fin-2026T2", "D28"),
        ("Arrêt en septembre 2022, avant les LED", "elargi_fin-2022T3", "D32"),
        ("Lumière NASA Black Marble, masquée", "bm_gee_elargi", "D33 (exploratoire)"),
        ("Masque choisi par les données (population)", "pop_elargi", "D43"),
        ("Sans Aïn Harrouda dans la jumelle", "elargi_sans_ain-harrouda", "D15 (exploratoire)"),
    ):
        rb, ru, p, n = rangs(suffixe)
        rob.append((libelle, ecart_depuis_2019(suffixe), f"{rb} et {ru} sur {n}", dec))
    halo = lire("halo_effets.csv").set_index("variante").loc["Sans la bande de 2 km"]
    rob.insert(1, ("Sans la bande de 2 km le long de Sebta", float(halo["ecart_apres_pct"]),
                   f"{int(halo['rang'])} et {int(halo['rang_unilateral'])} sur {int(halo['n_unites'])}", "D22"))
    did = lire("did_effets.csv")
    did = did[(did["indicateur"] == "viirs") & (did["commune"] == "Fnideq") & (did["specification"] == "apres")].iloc[0]
    rob.insert(1, ("Différence-de-différences", float(did["effet_pct"]),
                   f"{int(did['rang_permutation'])} sur {int(did['n_unites'])}", "D17"))
    c["robustesse"] = rob

    # Ampleur (D19, D29, D34, D40, D47)
    eq = lire("equivalent_pib.csv")
    eq = eq[(eq["source"] == "D15 (référence)") & (eq["commune"] == "Fnideq")].set_index("periode")
    cols = ["equivalent_pib_eps_0262_pct", "equivalent_pib_eps_036_pct"]
    c["pib_2019"] = sorted(abs(eq.loc[f"depuis {DEBUT}", cols]))
    c["pib_ph4"] = sorted(abs(eq.loc["phase 4 (depuis mai 2022)", cols]))
    el = lire("elasticite_regionale.csv").iloc[0]
    c["beta"], c["beta_bas"], c["beta_haut"], c["beta_p"] = el["beta"], el["ic95_bas"], el["ic95_haut"], el["p_wcr"]
    c["kalman_cote"] = phase("sc_phases_kalman.csv", "Fnideq", PHASE4)
    c["kalman_pays"] = {k: phase("sc_phases_kalman_elargi.csv", k, PHASE4) for k in ("Fnideq", "M'diq", "Martil")}
    c["depots"] = ch["depots"]
    dr = lire("depots_residents_ecarts.csv")
    dr = dr[(dr["mesure"] == "residents") & (dr["groupe"] == "D16") & (dr["apres"] == "2019-2024") & (dr["commune"] == "Fnideq")].iloc[0]
    c["residents"], c["residents_rang"], c["residents_n"] = float(dr["ecart_pct"]), int(dr["rang_unilateral"]), int(dr["n_unites"])

    # Zones d'activités (D21)
    px = lire("proximite_effets.csv")
    px = px[px["fenetre"] == "base"].set_index("zone")
    c["zaef"], c["zaef_p"] = float(px.loc["ZAEF", "effet_pct"]), float(px.loc["ZAEF", "p_unilateral"])
    c["haidara"], c["haidara_p"] = float(px.loc["Haidara", "effet_pct"]), float(px.loc["Haidara", "p_unilateral"])

    # H4 : emploi, population, présence (D23, D37, D62, D64)
    em = lire("emploi_rgph_communes.csv").set_index("commune").loc["Fnideq"]
    c["chom_2014"], c["chom_2024"] = float(em["chomage_2014"]), float(em["chomage_2024"])
    ec = lire("emploi_rgph_ecarts.csv")
    ec = ec[ec["commune"] == "Fnideq"].set_index("mesure")
    c["chom_moy_region"] = float(ec.loc["chômage (points)", "moyenne_comparaison"])
    c["chom_rang"], c["chom_n"] = int(ec.loc["chômage (points)", "rang_sens_du_choc"]), int(ec.loc["chômage (points)", "n_unites"])
    c["occupes"] = float(ec.loc["emploi (log)", "ecart_pct"])
    c24 = lire("chomage_2024_communes.csv")
    f24 = c24[c24["commune"] == "Fnideq"].iloc[0]
    don = c24[c24["statut"] == "donneuse_d15"]
    c["c24_rang"], c["c24_n"] = int(f24["rang_chomage"]), len(don) + 1
    c["c24_med"] = float(don["chomage"].median())
    c["temploi"], c["temploi_med"] = float(f24["taux_emploi"]), float(don["taux_emploi"].median())
    h4 = lire("h4_pauvrete_population.csv")
    h4 = h4[(h4["groupe"] == "elargi") & (h4["commune"] == "Fnideq")].set_index("variable")
    c["pop"], c["pop_rang"] = float(h4.loc["var_population_pct", "valeur"]), int(h4.loc["var_population_pct", "rang"])
    c["pauv"], c["pauv_rang"] = float(h4.loc["var_pauvrete_pct", "valeur"]), int(h4.loc["var_pauvrete_pct", "rang"])
    c["ookla"], c["ookla_rang"], c["ookla_n"] = ch["ookla"]["valeur"], ch["ookla"]["rang"], ch["ookla"]["n"]
    c["melilla"] = ch["melilla"]
    return c


# --- Gabarit ---------------------------------------------------------------
CSS = """
@font-face{font-family:Inter;font-weight:300;src:url(POL/inter-latin-300-normal.woff2)}
@font-face{font-family:Inter;font-weight:400;src:url(POL/inter-latin-400-normal.woff2)}
@font-face{font-family:Inter;font-weight:600;src:url(POL/inter-latin-600-normal.woff2)}
@font-face{font-family:Cormorant;font-weight:600;src:url(POL/cormorant-garamond-latin-600-normal.woff2)}
@page{size:1600px 900px;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#0b1020}
body{font-family:Inter,system-ui,sans-serif;color:#1d2433;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.s{width:1600px;height:900px;position:relative;overflow:hidden;background:#fbfaf7;page-break-after:always;break-after:page;padding:70px 90px 60px}
.s.nuit{background:#0b1020;color:#eef1f7}
.s.nuit .src{color:#8b93a7}
h1{font-family:Cormorant,serif;font-weight:600;font-size:104px;line-height:1}
h2{font-size:40px;font-weight:600;line-height:1.18;max-width:1400px;letter-spacing:-.01em}
.kick{font-size:19px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#c98a2b;margin-bottom:18px}
.lead{font-size:25px;font-weight:300;line-height:1.45;margin-top:22px;max-width:1300px}
.src{position:absolute;left:90px;right:90px;bottom:26px;font-size:14px;color:#6b7280}
.num{position:absolute;right:40px;top:30px;font-size:15px;color:#9aa1b0}
.cols{display:flex;gap:56px;margin-top:38px}
.col{flex:1}
.big{font-size:96px;font-weight:600;color:#c0392b;line-height:1;letter-spacing:-.02em}
.nuit .big{color:#ffb347}
.bigl{font-size:21px;line-height:1.4;margin-top:8px;color:#4b5563}
.nuit .bigl{color:#c6ccd9}
.fig{display:block;max-width:100%;max-height:640px;margin:0 auto}
ul.l{list-style:none;margin-top:10px}
ul.l li{font-size:24px;line-height:1.4;padding:11px 0 11px 30px;position:relative;border-bottom:1px solid #e7e4dc}
.nuit ul.l li{border-color:#263049}
ul.l li:before{content:"";position:absolute;left:4px;top:23px;width:11px;height:11px;border-radius:50%;background:#c98a2b}
b{font-weight:600}
table{border-collapse:collapse;width:100%;margin-top:30px;font-size:22px}
th{text-align:left;font-weight:600;font-size:16px;text-transform:uppercase;letter-spacing:.08em;color:#6b7280;padding:10px 14px;border-bottom:2px solid #1d2433}
td{padding:12px 14px;border-bottom:1px solid #e7e4dc}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
tr.ref td{font-weight:600;background:#f3efe6}
.tl{display:flex;margin-top:60px;position:relative}
.tl:before{content:"";position:absolute;left:0;right:0;top:15px;height:3px;background:#c98a2b}
.ev{flex:1;padding-right:30px;position:relative;padding-top:48px}
.ev:before{content:"";position:absolute;left:0;top:5px;width:22px;height:22px;border-radius:50%;background:#0b1020;border:4px solid #c98a2b}
.ev .d{font-size:24px;font-weight:600;color:#ffb347}
.ev .t{font-size:21px;line-height:1.4;margin-top:10px;color:#dfe3ec}
.card{background:#fff;border:1px solid #e7e4dc;border-radius:14px;padding:26px 28px}
.nuit .card{background:#131a30;border-color:#263049}
.card h3{font-size:25px;font-weight:600;margin-bottom:10px}
.card p{font-size:22px;line-height:1.45;color:#4b5563}
.nuit .card p{color:#c6ccd9}
.tag{display:inline-block;font-size:15px;font-weight:600;padding:5px 12px;border-radius:30px;margin-bottom:12px}
.ok{background:#e7f3ea;color:#1e6b34}.mi{background:#fff3dd;color:#8a5a00}.no{background:#f9e3e1;color:#9b2c22}
.ex{background:#e8ecf3;color:#3b4a66}
ul.l li .tag{margin:0 10px 0 0;vertical-align:3px}
.conf{font-size:17px;line-height:1.5;color:#6b7280;margin-top:18px}
.nuit .conf{color:#c6ccd9}
.conf .tag{margin:0 6px 0 14px;font-size:13px;padding:3px 10px}
.conf .tag:first-child{margin-left:0}
.card ul.l li{font-size:22px}
.grid{display:grid;gap:24px;margin-top:36px}
.g2{grid-template-columns:1fr 1fr}.g3{grid-template-columns:1fr 1fr 1fr}.g4{grid-template-columns:repeat(4,1fr)}
.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.6}
.voile{position:absolute;inset:0;background:linear-gradient(90deg,rgba(11,16,32,.92) 0%,rgba(11,16,32,.75) 45%,rgba(11,16,32,.1) 100%)}
.over{position:relative}
.duo{display:flex;gap:18px;margin-top:26px}
.duo figure{flex:1}.duo img{width:100%;border-radius:10px;display:block}
.duo figcaption{font-size:18px;color:#c6ccd9;margin-top:8px}
.step{font-size:54px;font-family:Cormorant,serif;color:#c98a2b;line-height:1}
"""


# Niveau de confiance affiché à côté d'un chiffre (D71) : mêmes libellés et mêmes définitions que le tableau de bord.
SOLIDE = '<span class="tag ok">Solide</span>'
FOURCHETTE = '<span class="tag mi">Fourchette</span>'
EXPLORATOIRE = '<span class="tag ex">Exploratoire</span>'
LEGENDE_CONFIANCE = (f'<p class="conf">{SOLIDE}règle fixée avant le calcul, constat qui ne dépend pas de la mesure'
                     f'{FOURCHETTE}la direction tient, l\'ampleur dépend de la mesure'
                     f'{EXPLORATOIRE}test décidé après un premier résultat</p>')


def slide(contenu: str, i: int, cls: str = "", src: str = "") -> str:
    s = f'<div class="src">{src}</div>' if src else ""
    return f'<section class="s {cls}"><div class="num">{i}</div>{contenu}{s}</section>'


def construire(c: dict) -> str:
    fn = lambda k: c[f"{k}_Fnideq"]  # noqa: E731
    S = []
    poids = ", ".join(f"{d} ({nb(100 * w, 0, False)} %)" for d, w in c["poids"])
    lo19, hi19 = c["pib_2019"]
    lo4, hi4 = c["pib_ph4"]
    act_lo = min(lo4, abs(c["kalman_pays"]["Fnideq"]))
    act_hi = abs(c["kalman_cote"])

    # 1. Titre
    S.append(slide(f"""
<img class="bg" src="{rel(BLENDER / 'lumiere_batiments_2018.png')}"><div class="voile"></div>
<div class="over" style="margin-top:300px">
<div class="kick">Datathon Data-Territoires 2026 · HCP Tanger-Tétouan-Al Hoceima · Thématique 05</div>
<h1>Fnideq après la contrebande</h1>
<p class="lead" style="color:#dfe3ec">Mesurer la reconversion économique d'un territoire frontalier par les données satellitaires</p>
<p style="font-size:21px;margin-top:40px;color:#c6ccd9">Zakariae Bouyaknifen · Adam Daoudi · Mouad Aoussar</p>
</div>""", 1, "nuit", "Maquette de Fnideq la nuit, 2018 : chaque bâtiment brille à la radiance VIIRS mesurée de son pixel (D59)."))

    # 2. Le choc
    S.append(slide("""
<div class="kick">Le choc</div>
<h2>En quelques mois, Fnideq perd l'activité informelle qui la faisait vivre depuis des décennies</h2>
<div class="tl">
<div class="ev"><div class="d">9 octobre 2019</div><div class="t">Fermeture du passage de Tarajal II, celui des porteurs : fin de la contrebande dite « vivrière »</div></div>
<div class="ev"><div class="d">13-14 mars 2020</div><div class="t">Covid : la frontière avec Sebta se ferme complètement</div></div>
<div class="ev"><div class="d">12 février 2022</div><div class="t">La zone d'activités économiques de Fnideq accueille ses 53 premiers commerçants</div></div>
<div class="ev"><div class="d">17 mai 2022</div><div class="t">Réouverture aux personnes, pas aux marchandises</div></div>
</div>
<p class="lead" style="color:#c6ccd9;margin-top:70px">Ce choc est invisible dans les statistiques habituelles : les moyennes régionales sont tirées par Tanger et Tanger Med, et le recensement n'a lieu que tous les dix ans.</p>
""", 2, "nuit", "Sources des dates : Yabiladi (cité par BIG Review), e-RIPS, Médias24 (17/05/2022), MAP via Médias24 (13/02/2022) ; voir le rapport, section 1, et D5, D39."))

    # 3. Question
    S.append(slide("""
<div class="kick">La question</div>
<h2>Six ans après, l'économie de Fnideq, M'diq et Martil s'est-elle reconvertie, ou a-t-elle durablement décroché face à des villes comparables ?</h2>
<div class="grid g4">
<div class="card"><h3>H1 · Décrochage</h3><p>Après 2019, l'activité de Fnideq passe sous la trajectoire qu'elle aurait eue sans le choc.</p></div>
<div class="card"><h3>H2 · Hétérogénéité</h3><p>Fnideq est la plus touchée ; M'diq et Martil, plus touristiques, le sont moins.</p></div>
<div class="card"><h3>H3 · Reconversion partielle</h3><p>La zone d'activités de 2022 ne referme qu'une partie de l'écart.</p></div>
<div class="card"><h3>H4 · Impact social</h3><p>Le choc se voit dans l'emploi et la pauvreté entre les recensements de 2014 et 2024.</p></div>
</div>
<p class="lead">Quatre hypothèses fixées dès la candidature. Chaque test a sa règle écrite et publiée sur GitHub <b>avant</b> le calcul.</p>
""", 3, src="Dossier de candidature ; docs/DECISIONS.md."))

    # 4. Données
    S.append(slide("""
<div class="kick">Les données</div>
<h2>On croise les données officielles du HCP avec des mesures non conventionnelles, mensuelles et par commune</h2>
<div class="grid g2">
<div class="card"><span class="tag ok">Officielles · HCP</span>
<p><b>RGPH 2014 et 2024 par commune</b> : population, ménages, chômage, actifs occupés<br><b>Pauvreté multidimensionnelle</b> 2014-2024<br><b>Comptes régionaux</b> 2015-2024 : calibrer la lumière en PIB<br><b>Établissements économiques</b> 2023</p></div>
<div class="card"><span class="tag mi">Non conventionnelles</span>
<p><b>Lumière nocturne</b> NOAA VIIRS mensuelle 2014-2026 et NASA Black Marble nuit par nuit<br><b>Dépôts bancaires</b> par localité (Bank Al-Maghrib)<br><b>Bâti</b> : radar Sentinel-1, Dynamic World, Esri · <b>Présence</b> : Ookla<br><b>Côté Sebta</b> : port de Ceuta, exportations espagnoles (Eurostat)</p></div>
</div>
<p class="lead">Chaque mesure a ses défauts. La lumière suit l'activité chaque mois mais réagit à l'éclairage public ; les dépôts n'en dépendent pas. On les croise pour que le résultat ne dépende d'aucune.</p>
""", 4, src="Détail des sources : docs/SOURCES_DONNEES.md ; dataset final et dictionnaire dans data/processed/."))

    # 5. Méthode
    S.append(slide(f"""
<div class="kick">La méthode</div>
<h2>On compare Fnideq à une « jumelle » qui n'a pas subi le choc, et on vérifie que l'écart n'est pas dû au hasard</h2>
<div class="grid g4">
<div class="card"><div class="step">1</div><h3>Un indice mensuel</h3><p>Lumière des pixels éclairés, base 100 = même mois en 2014-2018. Validé par le RGPH.</p></div>
<div class="card"><div class="step">2</div><h3>Une jumelle</h3><p>Contrôle synthétique : un mélange de villes qui reproduit Fnideq de 2014 à septembre 2019.</p></div>
<div class="card"><div class="step">3</div><h3>Des placebos</h3><p>Chacune des {c['n_donneuses']} villes est traitée « à tort ». Fnideq doit faire pire que toutes. Un faux choc en 2017 ne doit rien donner.</p></div>
<div class="card"><div class="step">4</div><h3>Des règles d'avance</h3><p>Villes de comparaison choisies par une règle publiée avant tout calcul : {c['n_donneuses']} villes côtières de même taille, hors frontières.</p></div>
</div>
<p class="lead">Le Covid touche aussi les villes de comparaison : il s'annule dans l'écart. La jumelle de Fnideq : {poids}.</p>
""", 5, src="Abadie, Diamond et Hainmueller (2010) ; D2, D7, D10, D15. Calculs : python -m src.causal.controle_synthetique --donneuses elargies."))

    # 6. Résultat principal
    S.append(slide(f"""
<div class="kick">Résultat principal · H1</div>
<h2>Depuis fin 2019, la lumière de Fnideq est {mag(c['depuis_2019'])} % sous celle de sa jumelle, et aucune des {c['n_donneuses']} villes ne fait pire</h2>
<div class="cols" style="margin-top:24px">
<div class="col" style="flex:1.45"><img class="fig" style="max-height:610px" src="{rel(FIGURES / '02_controle_synthetique_fnideq_elargi.png')}"></div>
<div class="col">
{SOLIDE}<div class="big">{pct(c['depuis_2019'])}</div><div class="bigl">depuis fin 2019<br><b>{c['rang_bi']}ʳᵉ sur {c['n']}</b> aux deux tests (p = {p_(c['p'])})</div>
<ul class="l" style="margin-top:30px">
<li>Fin de la contrebande, avant le Covid : <b>{pct(fn('ph2'))}</b></li>
<li>Frontière fermée : <b>{pct(fn('ph3'))}</b></li>
<li>Depuis la réouverture : <b>{pct(fn('ph4'))}</b>, l'écart ne se referme pas</li>
<li>Faux choc en 2017 : ratio {nb(c['ratio_faux_choc'], 2, False)}, contre {nb(c['ratio_fnideq'], 1, False)} pour le vrai</li>
</ul></div></div>
""", 6, src="NOAA VIIRS DNB ; calculs de l'équipe (D15). Tables : reports/tables/sc_*_elargi.csv."))

    # 7. Date
    S.append(slide(f"""
<div class="kick">La date</div>
<h2>La rupture tombe le {pd.Timestamp(c['rupture']).day} octobre 2019, quelques semaines après la fermeture du passage, et Sebta la voit au même moment</h2>
<div class="cols" style="margin-top:24px">
<div class="col" style="flex:1.3"><img class="fig" style="max-height:600px" src="{rel(FIGURES / '12_rupture_quotidienne_fnideq.png')}"></div>
<div class="col">
<ul class="l">
<li><b>Nuit par nuit</b> (NASA Black Marble) : rupture le {pd.Timestamp(c['rupture']).strftime('%d/%m/%Y')}, intervalle à 90 % du {pd.Timestamp(c['ic_deb']).strftime('%d/%m')} au {pd.Timestamp(c['ic_fin']).strftime('%d/%m')}. Aucune date d'août.</li>
<li><b>Port de Ceuta</b>, camions Ro-Ro sur un an : {pct(c['port_oct'], 1)} en octobre 2019, puis {pct(c['port_max'])} à {pct(c['port_min'])} de novembre à février, avant le Covid.</li>
<li><b>Exportations de l'Espagne vers Ceuta</b>, novembre 2019-février 2020 : {pct(c['comext'])} face à {c['comext_n'] - 1} pays, {c['comext_rang']}ᵉ sur {c['comext_n']}.</li>
</ul></div></div>
""", 7, src="NASA VNP46A2 (D24) ; Puertos del Estado (D31) ; Eurostat Comext (D54)."))

    # 8. Robustesse
    rob_min = min(e for _, e, _, _ in c["robustesse"])
    rob_max = max(e for _, e, _, _ in c["robustesse"])
    lignes = "".join(
        f'<tr class="{"ref" if i == 0 else ""}"><td>{l}</td><td class="r">{pct(e)}</td><td class="r">{r}</td><td>{d}</td></tr>'
        for i, (l, e, r, d) in enumerate(c["robustesse"]))
    S.append(slide(f"""
<div class="kick">Robustesse</div>
<h2>Le décrochage tient à tous les contrôles : l'écart va de {mag(rob_max)} à {mag(rob_min)} %, et Fnideq reste première au test unilatéral dans chaque variante</h2>
<table><tr><th>Contrôle</th><th class="r">Écart depuis fin 2019</th><th class="r">Rang (bilatéral et unilatéral)</th><th>Décision</th></tr>{lignes}</table>
""", 8, src="Écart moyen depuis 2019T4, en % de la jumelle. La différence-de-différences n'a qu'un test, par permutation. Le rang 1 sur 21 donne p = 0,048, le minimum possible."))

    # 9. Ampleur
    S.append(slide(f"""
<div class="kick">L'ampleur &nbsp;{FOURCHETTE}</div>
<h2>La lumière donne la direction, moins l'ampleur : en activité, l'écart est de {mag(lo19)} à {mag(hi19)} % depuis fin 2019</h2>
<table>
<tr><th>Mesure</th><th class="r">Depuis fin 2019</th><th class="r">Depuis la réouverture (mai 2022)</th><th>Décision</th></tr>
<tr><td>Lumière nocturne, face à la jumelle</td><td class="r">{pct(c['depuis_2019'])}</td><td class="r">{pct(fn('ph4'))}</td><td>D15</td></tr>
<tr class="ref"><td>Équivalent PIB de la lumière, élasticité de la Banque mondiale (0,262 à 0,36)</td><td class="r">−{mag(lo19)} à −{mag(hi19)} %</td><td class="r">−{mag(lo4)} à −{mag(hi4)} %</td><td>D29</td></tr>
<tr><td>Lumière + dépôts fusionnés (Kalman), villes côtières</td><td class="r">—</td><td class="r">{pct(c['kalman_cote'])}</td><td>D19</td></tr>
<tr><td>Lumière + dépôts fusionnés (Kalman), 36 villes du pays</td><td class="r">—</td><td class="r">{pct(c['kalman_pays']['Fnideq'])}</td><td>D34</td></tr>
<tr><td>Dépôts des résidents, sans les Marocains de l'étranger</td><td class="r">{pct(c['residents'])} (fin 2019-fin 2024)</td><td class="r">—</td><td>D47</td></tr>
</table>
<p class="lead">Notre propre élasticité, estimée sur les comptes régionaux du HCP : <b>{nb(c['beta'], 2, False)}</b> (intervalle à 95 % : {nb(c['beta_bas'], 2, False)} à {nb(c['beta_haut'], 2, False)}), au milieu de celle de la Banque mondiale. <b>En une phrase : l'activité de Fnideq est de {mag(act_lo)} à {mag(act_hi)} % sous sa trajectoire depuis la réouverture.</b></p>
""", 9, src="Roberts (2021), Banque mondiale WPS 9538 ; comptes régionaux du HCP (D40) ; Bank Al-Maghrib. Tables : equivalent_pib.csv, sc_phases_kalman*.csv, depots_residents_ecarts.csv."))

    # 10. H2
    S.append(slide(f"""
<div class="kick">Qui est touché · H2</div>
<h2>Fnideq décroche la première et le plus fort ; M'diq et Martil suivent, moins fort</h2>
<img class="fig" style="max-height:470px;margin-top:22px" src="{rel(FIGURES / '13_carte_ecarts_communes.png')}">
<div class="grid g3" style="margin-top:18px">
<div class="card"><h3>Fnideq</h3><p>Lumière avant le Covid : <b>{pct(fn('ph2'))}</b> · Activité depuis 2022 : <b>{pct(c['kalman_pays']['Fnideq'])}</b></p></div>
<div class="card"><h3>M'diq</h3><p>Lumière avant le Covid : <b>{pct(c["ph2_M'diq"])}</b> · Activité depuis 2022 : <b>{pct(c['kalman_pays']["M'diq"])}</b></p></div>
<div class="card"><h3>Martil</h3><p>Lumière avant le Covid : <b>{pct(c['ph2_Martil'])}</b> · Activité depuis 2022 : <b>{pct(c['kalman_pays']['Martil'])}</b></p></div>
</div>
""", 10, src="Avant le Covid = octobre 2019-février 2020 (D15). Activité = lumière et dépôts fusionnés, face à 36 villes du pays (D34). Carte : D25."))

    # 11. H3
    S.append(slide(f"""
<div class="kick">La reconversion · H3</div>
<h2>Les zones d'activités sont construites, mais rien ne bouge autour d'elles, et l'écart de la ville se creuse</h2>
<div class="cols" style="margin-top:24px">
<div class="col" style="flex:1.3"><img class="fig" style="max-height:580px" src="{rel(FIGURES / '09_lumiere_distance_zones.png')}"></div>
<div class="col"><ul class="l">
<li><b>Construites</b> : le radar Sentinel-1 date les chantiers, la ZAEF en 2021-2022, Haidara de 2022 à 2024.</li>
<li><b>Autour de Haidara</b> : la lumière ne gagne rien ({pct(c['haidara'])}, p = {nb(c['haidara_p'], 2, False)}).</li>
<li><b>Autour de la ZAEF</b> : {pct(c['zaef'])} (p = {nb(c['zaef_p'], 2, False)}), mais elle est à moins d'un kilomètre de Bab Sebta, rouvert au même moment.</li>
<li><b>La ville</b> : {pct(fn('ph3'))} pendant la fermeture, {pct(fn('ph4'))} depuis la réouverture.</li>
</ul>
<p class="lead" style="font-size:21px">H3 n'est pas confirmée telle qu'énoncée : aucune partie de l'écart ne se referme. Le contour de Haidara n'est pas validé sur le terrain.</p></div></div>
""", 11, src="Sentinel-1 (D35), Dynamic World (D21), Esri (D44), lumière pixel par pixel selon la distance aux zones (D21, D50)."))

    # 12. H4
    S.append(slide(f"""
<div class="kick">L'impact social · H4</div>
<h2>Les habitants sont restés, c'est l'activité qui est partie : le chômage de Fnideq a presque doublé</h2>
<div class="cols" style="margin-top:30px">
<div class="col">
<div class="big">{nb(c['chom_2014'], 1, False)} → {nb(c['chom_2024'], 1, False)} %</div>
<div class="bigl">chômage de Fnideq, RGPH 2014 → 2024 ({nb(c['chom_2024'] - c['chom_2014'], 0)} points, contre {nb(c['chom_moy_region'], 0)} en moyenne dans les autres municipalités de la région ; {c['chom_rang']}ʳᵉ sur {c['chom_n']}) {EXPLORATOIRE}</div>
<ul class="l" style="margin-top:22px">
<li>En 2024, chômage le plus haut des {c['c24_n']} villes côtières comparées : <b>{c['c24_rang']}ʳᵉ sur {c['c24_n']}</b> (médiane {nb(c['c24_med'], 1, False)} %) {SOLIDE}</li>
<li>Taux d'emploi le plus bas : <b>{nb(c['temploi'], 1, False)} %</b> des 15 ans et plus (médiane {nb(c['temploi_med'], 1, False)} %)</li>
<li>Actifs occupés : <b>{pct(c['occupes'])}</b> face à la comparaison régionale</li>
</ul></div>
<div class="col"><div class="card"><h3>Ce qui ne baisse pas</h3><p>Population 2014-2024 : <b>{pct(c['pop'], 1)}</b> · Présence mesurée par Ookla depuis 2022 : <b>{pct(c['ookla'])}</b> ({c['ookla_rang']}ᵉ sur {c['ookla_n']}) · Bâti : pas de décrochage (radar, Dynamic World, Esri)</p></div>
<div class="card" style="margin-top:20px"><h3>Ce qui ne tranche pas</h3><p>Pauvreté multidimensionnelle : <b>{pct(c['pauv'])}</b> en dix ans, {c['pauv_rang']}ᵉ sur 21. Elle mesure l'éducation, le logement et les services, pas le revenu.</p></div></div>
</div>
""", 12, src="HCP : RGPH 2014 et 2024 par commune (D62, D64), pauvreté multidimensionnelle (D23) ; Ookla Open Data, CC BY-NC-SA 4.0 (D37)."))

    # 13. Limites
    S.append(slide(f"""
<div class="kick">Limites</div>
<h2>Le décrochage, sa date et sa significativité sont solides ; son ampleur exacte ne l'est pas</h2>
<div class="grid g2" style="margin-top:26px">
<div class="card"><span class="tag mi">Ce que le satellite ne voit pas</span>
<ul class="l">
<li><b>Le passage aux LED</b> (Fnideq en novembre 2022, Martil en juin 2023) peut gonfler l'écart après 2022 : arrêtée avant, l'analyse est déjà première sur 21.</li>
<li><b>L'ampleur dépend de la mesure</b> : d'où une fourchette, et des écarts moyens sur plusieurs années plutôt qu'un trimestre isolé.</li>
</ul></div>
<div class="card"><span class="tag ex">Ce que la méthode ne démontre pas</span>
<ul class="l">
<li><b>Nador et Beni Ansar</b>, après Melilla, ne décrochent pas ({pct(c['melilla']['Nador']['ecart'])} et {pct(c['melilla']['Beni Ansar']['ecart'])}) : le résultat est propre à Fnideq, pas à toute ville frontière.</li>
<li><b>Le chômage 2014-2024</b> est un test exploratoire (12 communes de la région) ; le niveau de 2024 face aux villes côtières, lui, suit une règle fixée d'avance.</li>
</ul></div>
</div>
<p class="lead" style="font-size:22px"><b>Ce qui n'a pas été fait.</b> Le scraping d'annonces promis : les conditions d'Avito et de Mubawab l'interdisent. Ookla et Bank Al-Maghrib le remplacent.</p>
""", 13, src="D20, D26, D30, D32, D36, D62, D64. Chaque limite est mesurée, pas seulement citée."))

    # 14. Recommandations
    S.append(slide(f"""
<div class="kick">Pour les décideurs</div>
<h2>La reconversion se jouera sur l'emploi des habitants restés, et elle doit se mesurer chaque mois</h2>
<div class="grid g2">
<div class="card"><h3>Préfecture de M'diq-Fnideq, HCP</h3><p>Suivre chaque mois l'indice d'activité lumière + dépôts de Fnideq, M'diq et Martil face à des villes comparables : il est livré, avec son tableau de bord.</p></div>
<div class="card"><h3>Gestionnaire de la ZAEF, CRI</h3><p>Juger les zones à leurs effets sur la ville, pas à leurs chantiers : publier les entreprises installées et les emplois créés.</p></div>
<div class="card"><h3>ANAPEC, Conseil régional</h3><p>Viser l'emploi et le revenu des habitants de Fnideq d'abord, puis M'diq et Martil.</p></div>
<div class="card"><h3>HCP, distributeur d'électricité</h3><p>Mettre en ligne l'emploi et le chômage par commune ; rendre disponible l'électricité par catégorie, pour séparer éclairage public et activité.</p></div>
</div>
<p class="lead">Tableau de bord en temps quasi réel : <b>{APP_URL}</b></p>
""", 14, src="Rapport, section 6 ; tableau de bord : app/tableau_de_bord.py, qui lit les mêmes tables."))

    # 15. Conclusion
    S.append(slide(f"""
<img class="bg" src="{rel(BLENDER / 'lumiere_batiments_2025.png')}"><div class="voile"></div>
<div class="over" style="margin-top:120px">
<div class="kick">En résumé</div>
<h2 style="font-size:46px">Fnideq a décroché en octobre 2019, et la zone d'activités n'a pas refermé l'écart</h2>
<ul class="l" style="margin-top:30px;max-width:1250px">
<li>{SOLIDE}Lumière <b>{pct(c['depuis_2019'])}</b> face à sa jumelle depuis fin 2019, <b>{c['rang_bi']}ʳᵉ sur {c['n']}</b> (p = {p_(c['p'])})</li>
<li>{FOURCHETTE}Activité <b>−{mag(act_lo)} à −{mag(act_hi)} %</b> sous sa trajectoire depuis la réouverture</li>
<li>{SOLIDE}Chômage <b>{nb(c['chom_2014'], 1, False)} → {nb(c['chom_2024'], 1, False)} %</b> : les habitants sont restés, l'activité est partie</li>
</ul>
{LEGENDE_CONFIANCE}
<p style="font-size:20px;margin-top:40px;color:#c6ccd9">Chaque chiffre de ces slides est relu dans les tables du dépôt : python -m src.viz.slides · {REPO_URL} · Rapport : reports/rapport_scientifique.pdf · Tableau de bord : {APP_URL}</p>
</div>""", 15, "nuit", "Maquette de Fnideq la nuit, 2025, même échelle de lumière qu'en ouverture (D59)."))

    corps = "\n".join(S)
    css = CSS.replace("POL/", rel(POLICES) + "/")
    return f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Fnideq après la contrebande</title><style>{css}</style></head><body>{corps}</body></html>'


def exporter_pdf(html: Path, pdf: Path, navigateur: str | None = None) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=navigateur) if navigateur else p.chromium.launch()
        page = nav.new_page(viewport={"width": 1600, "height": 900})
        page.goto(html.resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(pdf), width="1600px", height="900px", print_background=True,
                 margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        nav.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Slides du datathon (HTML, puis PDF)")
    parser.add_argument("--pdf", action="store_true", help="exporter aussi le PDF avec Playwright")
    parser.add_argument("--navigateur", metavar="CHEMIN",
                        help="exécutable Chrome ou Edge à utiliser à la place du Chromium de Playwright")
    args = parser.parse_args()
    SORTIE_DIR.mkdir(parents=True, exist_ok=True)
    SORTIE_HTML.write_text(construire(chiffres()), encoding="utf-8", newline="\n")
    print(f"HTML : {SORTIE_HTML.relative_to(ROOT)}")
    if args.pdf:
        exporter_pdf(SORTIE_HTML, SORTIE_PDF, args.navigateur)
        print(f"PDF  : {SORTIE_PDF.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
