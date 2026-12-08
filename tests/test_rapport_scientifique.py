"""Contrôle de cohérence du rapport scientifique (D86).

Chaque chiffre du rapport est recalculé à partir des tables de `reports/tables/`
au moment du test, formaté comme dans le texte, puis cherché dans le `.tex`.
Aucune valeur attendue n'est écrite à la main : seules les clés (commune, phase,
colonne) le sont. Les faits sans table (dates de presse, comptages de méthode)
sont cherchés mot pour mot dans `docs/DECISIONS.md`.

Le dernier test échoue si un nombre du rapport n'est couvert par aucun contrôle.

Lancer : python3 -m pytest tests/test_rapport_scientifique.py -v
"""
import csv
import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
TABLES = RACINE / "reports" / "tables"
TEX = (RACINE / "reports" / "rapport" / "rapport_scientifique.tex").read_text(encoding="utf-8")
DECISIONS = (RACINE / "docs" / "DECISIONS.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ outils
def texte_plat(tex: str) -> str:
    """Le corps du rapport sans balises de mise en forme des nombres."""
    corps = tex.split("\\begin{document}")[1].split("\\begin{thebibliography}")[0]
    corps = re.sub(r"(?m)(?<!\\)%.*$", "", corps)
    corps = re.sub(r"\\D\{[^}]*\}", "", corps)          # numéros de décision en exposant
    corps = re.sub(r"\\(cite|ref|label|includegraphics(\[[^]]*\])?)\{[^}]*\}", "", corps)
    for a, b in [("{,}", ","), ("$", ""), ("~", " "), ("\\,", " "), ("\\%", "%"),
                 ("\\quad", " "), ("--", "-")]:
        corps = corps.replace(a, b)
    return re.sub(r"\s+", " ", corps)


PLAT = texte_plat(TEX)


def lire(nom):
    with open(TABLES / nom, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ligne(nom, **cles):
    r = [x for x in lire(nom) if all(x[k] == v for k, v in cles.items())]
    assert len(r) == 1, f"{nom} {cles} : {len(r)} lignes"
    return r[0]


def num(nom, col, **cles):
    return float(ligne(nom, **cles)[col])


def fr(x, d=0, signe=False):
    """Arrondi au demi supérieur (pas d'arrondi bancaire), virgule décimale."""
    q = 10 ** d
    v = abs(x) * q
    v = int(v + 0.5 + 1e-9) / q
    s = f"{v:.{d}f}".replace(".", ",")
    if x < 0 and v != 0:
        s = "-" + s
    elif signe and x > 0:
        s = "+" + s
    return s


def ecart_depuis_2019T4(suffixe):
    r = [x for x in lire(f"sc_trajectoires{suffixe}.csv")
         if x["commune"] == "Fnideq" and x["trimestre"] >= "2019Q4"]
    o = sum(float(x["observe"]) for x in r)
    s = sum(float(x["synthetique"]) for x in r)
    return 100 * (o / s - 1)


def placebo(suffixe, commune="Fnideq"):
    return ligne(f"sc_placebos{suffixe}.csv", commune=commune, type="traitee")


def phase(suffixe, commune, debut):
    r = [x for x in lire(f"sc_phases{suffixe}.csv")
         if x["commune"] == commune and x["phase"].startswith(debut)]
    assert len(r) == 1
    return r[0]


def rangs(suffixe):
    p = placebo(suffixe)
    return (int(float(p["rang"])), int(float(p["rang_unilateral"])),
            float(p["p_valeur"]), float(p["p_unilateral"]))


# ------------------------------------------------------------ affirmations
def affirmations():
    """(description, fragment attendu dans le texte), fragment construit depuis les tables."""
    A = []
    add = lambda desc, frag: A.append((desc, frag))

    # --- référence D15 : phases, poids, placebos
    ref = rangs("_elargi")
    assert ref[:2] == (1, 1)
    p048 = fr(ref[2], 3)
    poids = {x["donneuse"]: float(x["poids"]) for x in lire("sc_poids_elargi.csv")
             if x["traitee"] == "Fnideq" and float(x["poids"]) > 0}
    add("poids Aïn Harrouda", f"Aïn Harrouda ({fr(poids['Ain Harrouda'], 2)})")
    add("poids Essaouira", f"Essaouira ({fr(poids['Essaouira'], 2)})")
    add("poids Gueznaia", f"Gueznaia ({fr(poids['Gueznaia'], 2)})")
    add("trois donneuses seulement", "combine Aïn Harrouda" if len(poids) == 3 else "<<plus de 3 donneuses>>")
    pl = placebo("_elargi")
    add("RMSPE avant", f"erreur moyenne de {fr(float(pl['rmspe_avant']), 1)} points d'indice (RMSPE)")
    add("ratio RMSPE", f"Le rapport des RMSPE de Fnideq ({fr(float(pl['ratio']), 1)})")
    add("p référence", f"rang 1 aux deux tests, p = {p048}")
    tps = ligne("sc_placebos_elargi.csv", commune="Fnideq", type="placebo_temps_2017Q4")
    add("faux choc 2017T4", f"(rapport {fr(float(tps['ratio']), 2)})")
    noms = ["Avant (2014T1-2019T3)", "Fin de la contrebande, frontière ouverte",
            "Frontière fermée", "Réouverture et zone d'activités"]
    for n, k in zip(noms, ["1.", "2.", "3.", "4."]):
        ph = phase("_elargi", "Fnideq", k)
        add(f"tableau 2 {n}", f"{n} & {fr(float(ph['observe']), 1)} & "
            f"{fr(float(ph['synthetique']), 1)} & {fr(float(ph['ecart_pct']), 1)} %")
    p4 = phase("_elargi", "Fnideq", "4.")
    p1 = phase("_elargi", "Fnideq", "1.")
    add("deux mouvements", f"la jumelle progresse de {fr(100 * (float(p4['synthetique']) / float(p1['synthetique']) - 1))} % et Fnideq recule de "
        f"{fr(100 * (1 - float(p4['observe']) / float(p1['observe'])))} %, chacune par rapport à son niveau d'avant le choc")
    e42 = ecart_depuis_2019T4("_elargi")
    add("tableau 2 depuis 2019T4", f"Depuis 2019T4 & & & {fr(e42, 1)} %")
    ph2 = float(phase("_elargi", "Fnideq", "2.")["ecart_pct"])
    ph4 = float(phase("_elargi", "Fnideq", "4.")["ecart_pct"])
    add("résumé 42 %", f"la lumière de Fnideq est {fr(-e42)} % sous")
    add("résumé 49 %", f"({fr(ph4)} % depuis la réouverture")
    add("résumé rang", f"(rang 1 sur 21, p = {p048})")
    add("phase 2 avant Covid", f"L'écart de la première phase, {fr(ph2)} %, est mesuré pour l'essentiel avant le Covid")

    # --- rupture quotidienne D24
    r = ligne("rupture_quotidienne_resultats.csv", specification="principale")
    mois = {"09": "septembre", "10": "octobre", "11": "novembre", "12": "décembre"}
    j = lambda d: f"{int(d[8:])} {mois[d[5:7]]}"
    add("date de rupture", f"place la date au {j(r['date_rupture'])} 2019")
    add("IC 90 %", f"IC 90 % : {j(r['ic90_debut'])} - {j(r['ic90_fin'])} 2019")
    add("résumé date", f"datent la rupture à l'automne 2019 (estimation centrale : {j(r['date_rupture'])})")
    add("titre 4.2", "La rupture date de l'automne 2019"
        if "2019-09-23" <= r["date_rupture"] <= "2019-12-20" else "<<la rupture n'est pas en automne>>")
    add("saut de la rupture", f"avec un saut de {fr(float(r['saut_pct']))} %")
    from datetime import date
    largeur = (date.fromisoformat(r["ic90_fin"]) - date.fromisoformat(r["ic90_debut"])).days
    add("largeur de l'intervalle", "L'intervalle couvre onze semaines" if round(largeur / 7) == 11 else "<<largeur IC>>")
    rv = ligne("rupture_quotidienne_resultats.csv", specification="ecart_fnideq")
    add("rupture, variante Fnideq seule", f"(variante, rupture le {j(rv['date_rupture'])})")
    jours = int(r["date_rupture"][8:]) - 9  # fermeture du 9 octobre (D5)
    add("jours après la fermeture", f"soit {jours} jours après la fermeture")

    # --- côté Ceuta D31, D54
    port = {x["mois"]: float(x["Ceuta"]) for x in lire("sebta_port_glissements.csv")}
    add("Ro-Ro octobre", f"baisse de {fr(-port['2019-10'], 1)} % sur un an dès octobre 2019")
    nf = [port[m] for m in ["2019-11", "2019-12", "2020-01", "2020-02"]]
    add("Ro-Ro nov.-févr.", f"de {fr(-max(nf))} à {fr(-min(nf))} % de novembre à février")
    c = [x for x in lire("sebta_commerce_ecarts.csv") if x["partenaire"] == "Ceuta" and x["phase"].startswith("2 ")][0]
    add("Comext", f"reculent de {fr(-float(c['ecart_pct']))} % face à {int(float(c['n_unites'])) - 1} partenaires "
        f"(rang {int(float(c['rang_unilateral']))} sur {int(float(c['n_unites']))}, p = {fr(float(c['p_unilateral']), 3)})")

    # --- robustesse (tableau 3)
    def rob(libelle, suffixe, decision):
        rb, ru, pb, pu = rangs(suffixe)
        e = fr(ecart_depuis_2019T4(suffixe))
        if (rb, ru) == (1, 1):
            add(f"robustesse {libelle}", f"{libelle} & {e} % & 1 et 1 ({fr(pb, 3)}) & {decision}")
        else:
            add(f"robustesse {libelle}", f"{libelle} & {e} % & {rb} et {ru} ({fr(pb, 2)} ; {fr(pu, 2)}) & {decision}")
    rob("Référence (20 villes côtières)", "_elargi", "D15")
    rob("Sans les mois de juin (lumière parasite du solstice)", "_elargi_sans-mois-6", "D28")
    rob("Sans l'été (tourisme, retour estival des Marocains de l'étranger)", "_elargi_sans-mois-6-7-8-9", "D28")
    rob("Arrêt en 2022T3, avant tout passage aux LED documenté", "_elargi_fin-2022T3", "D32")
    rob("Arrêt en 2020T1, avant la fermeture de la frontière", "_elargi_fin-2020T1", "D32")
    rob("Black Marble (NASA) non masqué, 15 villes", "_blackmarble", "D18")
    assert rangs("_elargi_fin-2020T1")[:2] == (2, 1) and rangs("_blackmarble")[:2] == (5, 2)
    add("sept contrôles sur neuf", "Le rang 1 tient dans sept des neuf contrôles fixés à l'avance")
    add("résumé -28 %", f"{fr(ecart_depuis_2019T4('_elargi_fin-2022T3'))} % jusqu'en septembre 2022")
    rob("Masque de population au lieu du masque de lumière", "_pop_elargi", "D43")
    rob("Black Marble (NASA) masqué, \\emph{exploratoire}", "_bm_gee_elargi", "D33")
    rob("Sans Aïn Harrouda (60 % de la jumelle), \\emph{exploratoire}", "_elargi_sans_ain-harrouda", "D15, D67")
    add("Aïn Harrouda 60 %", f"(60 % de la jumelle)" if fr(100 * poids["Ain Harrouda"]) == "60" else "<<poids>>")
    did = ligne("did_effets.csv", indicateur="viirs", commune="Fnideq", specification="apres")
    add("robustesse DiD", f"Différence-de-différences, test par permutation & {fr(float(did['effet_pct']))} % & "
        f"{did['rang_permutation']} ({fr(float(did['p_permutation']), 3)}) & D17")
    h = ligne("halo_effets.csv", variante="Sans la bande de 2 km")
    add("robustesse halo", f"(halo de Sebta) & {fr(float(h['ecart_apres_pct']))} % & "
        f"{h['rang']} et {h['rang_unilateral']} ({fr(float(h['p_valeur']), 3)}) & D22")
    add("texte LED -28 %", f"Avant eux, l'écart est déjà de {fr(ecart_depuis_2019T4('_elargi_fin-2022T3'))} %")
    add("limites LED", f"({fr(ecart_depuis_2019T4('_elargi_fin-2022T3'))} %, rang {rangs('_elargi_fin-2022T3')[0]})")
    add("limites sans Aïn Harrouda", f"laisse l'écart à {fr(ecart_depuis_2019T4('_elargi_sans_ain-harrouda'))} % (exploratoire)")

    # --- ampleur (tableau 4), échelle D67
    pib = {(x["periode"]): x for x in lire("equivalent_pib.csv")
           if x["source"] == "D15 (référence)" and x["commune"] == "Fnideq"}
    a, b = pib["depuis 2019Q4"], pib["phase 4 (depuis mai 2022)"]
    eps = lambda x, c: fr(float(x[c]))
    add("PIB depuis 2019T4", f"depuis 2019T4 & {eps(a, 'equivalent_pib_eps_0262_pct')} à {eps(a, 'equivalent_pib_eps_036_pct')} %")
    add("PIB depuis mai 2022", f"depuis mai 2022 & {eps(b, 'equivalent_pib_eps_0262_pct')} à {eps(b, 'equivalent_pib_eps_036_pct')} %")
    add("résumé 13 à 18 %", f"l'écart représente {fr(-float(a['equivalent_pib_eps_0262_pct']))} à "
        f"{fr(-float(a['equivalent_pib_eps_036_pct']))} % d'activité en moins depuis fin 2019")
    add("conclusion 13 à 18 %", f"de {fr(-float(a['equivalent_pib_eps_0262_pct']))} à "
        f"{fr(-float(a['equivalent_pib_eps_036_pct']))} % d'activité en moins depuis fin 2019")
    add("texte 13 à 18 %", f"correspond à {fr(-float(a['equivalent_pib_eps_0262_pct']))} à "
        f"{fr(-float(a['equivalent_pib_eps_036_pct']))} % d'activité en moins")
    d40 = ligne("elasticite_regionale_equivalent_pib.csv", periode="depuis 2019Q4", elasticite="D40, β")
    add("PIB avec notre élasticité", f"{fr(-float(d40['equivalent_pib_pct']))} % avec la nôtre")
    el = lire("elasticite_regionale.csv")[0]
    assert el["variante"].startswith("principal")
    add("élasticité", f"\\hat\\beta = {fr(float(el['beta']), 2)} (IC 95 % par bootstrap par région : "
        f"{fr(float(el['ic95_bas']), 2)} à {fr(float(el['ic95_haut']), 2)} ; p = {fr(float(el['p_wcr']), 3)})")
    add("élasticité 10 régions", f"Sur {el['n_regions']} régions (celles dont le contour satellite correspond à la région du HCP) et {el['annees']}")
    add("tableau lumière 2019T4", f"Lumière, 20 villes côtières & depuis 2019T4 & {fr(e42)} % & 1/21 ({p048})")
    add("tableau lumière mai 2022", f"Lumière, 20 villes côtières & depuis mai 2022 & {fr(ph4)} % & 1/21 ({p048})")
    add("intervalle 16 à 35 %", f"vont de {fr(float(b['equivalent_pib_eps_0262_pct']))} % (équivalent PIB) à "
        f"{fr(float(phase('_kalman', 'Fnideq', '4.')['ecart_pct']))} % (Kalman, villes côtières)")

    def amp(libelle, suffixe, n):
        e = fr(float(phase(suffixe, "Fnideq", "4.")["ecart_pct"]))
        p = placebo(suffixe)
        add(f"ampleur {libelle}", f"{libelle} & depuis mai 2022 & {e} % & "
            f"{int(float(p['rang_unilateral']))}/{n} ({fr(float(p['p_unilateral']), 3)})")
    bas = ligne("elasticite_regionale_equivalent_pib.csv", periode="depuis 2019Q4", elasticite="D40, borne basse")
    haut = ligne("elasticite_regionale_equivalent_pib.csv", periode="depuis 2019Q4", elasticite="D40, borne haute")
    add("fourchette avec l'IC de l'élasticité", f"({fr(float(el['ic95_bas']), 2)} à {fr(float(el['ic95_haut']), 2)}), elle va de "
        f"{fr(-float(bas['equivalent_pib_pct']))} à {fr(-float(haut['equivalent_pib_pct']))} %")
    rb = lambda s: int(float(placebo(s)["rang"]))
    e_ = "\\textsuperscript{e}"
    add("rangs bilatéraux", f"{rb('_kalman')}{e_} sur 16 et {rb('_kalman_elargi')}{e_} sur 37 pour l'indice fusionné, "
        f"{rb('_bam_depots')}{e_} sur 16 et {rb('_bam_depots_elargi')}{e_} sur 38 pour les dépôts totaux")
    tot = {g: ligne("depots_residents_ecarts.csv", mesure="total (variante c)", groupe=g, apres="2019-2024", commune="Fnideq")
           for g in ("D16", "D27")}
    add("dépôts totaux, méthode de D47", f"les dépôts totaux donnent {fr(float(tot['D16']['ecart_pct']))} % et "
        f"{fr(float(tot['D27']['ecart_pct']))} %")
    faux = [float(ligne(f"sc_placebos{s}.csv", commune="Fnideq", type="placebo_temps_2017Q4")["ratio"])
            for s in ("_kalman", "_kalman_elargi", "_bam_depots", "_bam_depots_elargi")]
    add("faux choc, indice fusionné et dépôts", f"(rapports de {fr(min(faux), 1)} à {fr(max(faux), 1)}, "
        f"contre {fr(float(tps['ratio']), 2)} pour la lumière)")
    elb = [x for x in lire("elasticite_regionale.csv") if x["variante"].startswith("(b)")][0]
    add("élasticité sans 2020-2021", f"elle vaut {fr(float(elb['beta']), 2)} (p = {fr(float(elb['p_wcr']), 3)})")
    amp("Kalman lumière + dépôts, 15 villes côtières", "_kalman", 16)
    amp("Kalman lumière + dépôts, 36 villes du pays", "_kalman_elargi", 37)
    amp("Dépôts totaux, 15 villes côtières", "_bam_depots", 16)
    amp("Dépôts totaux, 37 villes du pays", "_bam_depots_elargi", 38)
    for lib, g, n in [("Dépôts des résidents, 15 villes côtières", "D16", 16),
                      ("Dépôts des résidents, 37 villes du pays", "D27", 38)]:
        x = ligne("depots_residents_ecarts.csv", mesure="residents", groupe=g, apres="2019-2024", commune="Fnideq")
        add(f"ampleur {lib}", f"{lib} & fin 2019 - fin 2024 & {fr(float(x['ecart_pct']))} % & "
            f"{x['rang_unilateral']}/{n} ({fr(float(x['p_unilateral']), 3)})")
    lo = fr(float(phase("_bam_depots_elargi", "Fnideq", "4.")["ecart_pct"]))
    hi = fr(float(phase("_bam_depots", "Fnideq", "4.")["ecart_pct"]))
    add("limites dépôts", f"varie de {lo} % à {hi} % selon le groupe")

    # --- H2
    for c, ph in [("M'diq", "2."), ("Martil", "2.")]:
        add(f"H2 phase 2 {c}", f"{fr(float(phase('_elargi', c, ph)['ecart_pct']))} % {'à M' if c == 'M' else 'à ' + c}")
    add("H2 phase 2 Fnideq", f"{fr(ph2)} % de lumière dès la première phase")
    for c in ["Fnideq", "M'diq", "Martil"]:
        assert int(float(placebo("_elargi", c)["rang_unilateral"])) == 1
    add("H2 rang unilatéral", "Sur la lumière, les trois communes sont au premier rang du test unilatéral")
    k = {c: fr(float(phase("_kalman_elargi", c, "4.")["ecart_pct"])) for c in ["Fnideq", "M'diq", "Martil"]}
    add("H2 Kalman national", f"{k['Fnideq']} % pour Fnideq depuis la réouverture, {k[chr(77)+chr(39)+'diq']} % pour M'diq, {k['Martil']} % pour Martil")
    m = ligne("depots_residents_ecarts.csv", mesure="residents", groupe="D16", apres="2019-2024", commune="Martil")
    add("H2 résidents Martil", f"({fr(float(m['ecart_pct']), signe=True)} %)")

    # --- H3
    zh = ligne("proximite_effets.csv", zone="Haidara", fenetre="base")
    za = ligne("proximite_effets.csv", zone="ZAEF", fenetre="base")
    add("H3 l'écart se creuse", f"{fr(float(phase('_elargi', 'Fnideq', '3.')['ecart_pct']))} % pendant la fermeture, "
        f"{fr(ph4)} % depuis la réouverture, et déjà {fr(float(phase('_elargi_fin-2022T3', 'Fnideq', '4.')['ecart_pct']))} % "
        f"sur les deux premiers trimestres de la réouverture")
    add("H3 Haidara", f"autour de Haidara ({fr(float(zh['effet_pct']))} %, p = {fr(float(zh['p_unilateral']), 2)})")
    add("H3 ZAEF", f"gagne {fr(float(za['effet_pct']))} % autour de la ZAEF (p = {fr(float(za['p_unilateral']), 2)})")
    cee = lire("cee_communes.csv")
    f = [x for x in cee if x["commune"] == "Fnideq"][0]
    don = sorted(float(x["m3_part_creees_2020_pct"]) for x in cee if x["statut"] == "donneuse_d15")
    med = (don[len(don) // 2 - 1] + don[len(don) // 2]) / 2
    assert fr(med) == fr(float(f["m3_part_creees_2020_pct"])), "part créée depuis 2020 ≠ médiane"
    add("H3 CEE créations", f"la part créée depuis 2020 ({fr(float(f['m3_part_creees_2020_pct']))} %)")
    assert f["rang_m4"] == "1"
    add("H3 CEE commerces", f"({fr(float(f['m4_part_commerce_pct']), 1)} % des établissements, la plus forte part des {len(cee)} communes)")
    m2 = sorted(float(x["m2_emplois_pour_1000_hab"]) for x in cee if x["statut"] == "donneuse_d15")
    add("H3 CEE emplois", f"{fr(float(f['m2_emplois_pour_1000_hab']))} emplois permanents pour 1 000 habitants, "
        f"contre {fr((m2[9] + m2[10]) / 2)} pour la commune de comparaison médiane")

    # --- H4
    hp = lambda v: ligne("h4_pauvrete_population.csv", groupe="elargi", variable=v, commune="Fnideq")
    pop, pauv = hp("var_population_pct"), hp("var_pauvrete_pct")
    add("H4 population", f"({fr(float(pop['valeur']), 1)} %, rang {pop['rang']} sur {pop['n_unites']}, p = {fr(float(pop['p_unilateral']), 2)})")
    add("H4 pauvreté", f"({fr(float(pauv['valeur']))} %, rang {pauv['rang']} sur {pauv['n_unites']})")
    add("H4 population, médiane", f"gagne {fr(float(pop['mediane_donneuses']))} %")
    rad = ligne("radar_did_effets.csv", indicateur="radar_elargi", commune="Fnideq", specification="apres")
    add("H4 radar", f"au radar ({fr(float(rad['effet_pct']))} %, p = {fr(float(rad['p_permutation']), 2)})")
    ok = ligne("presence_ookla_ecarts.csv", mesure="devices", groupe="D15",
               phase="4. Réouverture + zone d'activités", commune="Fnideq")
    add("H4 Ookla", f"({fr(float(ok['ecart_pct']), signe=True)} %, rang {ok['rang']} sur {ok['n_unites']})")
    add("donneuses avec Ookla", f"et {int(ok['n_unites']) - 1} ont des données Ookla")
    e = ligne("emploi_rgph_communes.csv", commune="Fnideq")
    add("H4 chômage 2014-2024", f"passe de {fr(float(e['chomage_2014']), 1)} % à {fr(float(e['chomage_2024']), 1)} %")
    add("résumé chômage", f"le chômage passe de {fr(float(e['chomage_2014']), 1)} % à {fr(float(e['chomage_2024']), 1)} % entre les recensements")
    ch = ligne("emploi_rgph_ecarts.csv", mesure="chômage (points)", commune="Fnideq")
    ncomp = len([x for x in lire("emploi_rgph_ecarts.csv") if x["mesure"] == "chômage (points)" and x["type"] == "placebo"])
    add("H4 +16 points", f"soit {fr(float(ch['valeur']), signe=True)} points contre {fr(float(ch['moyenne_comparaison']), signe=True)} "
        f"en moyenne dans les {ncomp} autres municipalités")
    em = ligne("emploi_rgph_ecarts.csv", mesure="emploi (log)", commune="Fnideq")
    esp = lambda x: f"{round(float(x)):,}".replace(",", " ")
    reculs = {x["commune"]: float(x["log_emploi"]) for x in lire("emploi_rgph_communes.csv") if x["statut"] == "comparaison"}
    assert float(e["log_emploi"]) < min(reculs.values()), "Fnideq n'a pas le plus fort recul"
    add("H4 emploi -32 %", f"actifs occupés reculent de {fr(100 * (1 - float(e['occupes_2024']) / float(e['occupes_2014'])))} % "
        f"(de {esp(e['occupes_2014'])} à {esp(e['occupes_2024'])}), le plus fort recul des {int(float(em['n_unites']))} municipalités")
    add("H4 rang 1/12", f"(rang {int(float(em['rang_sens_du_choc']))} sur {int(float(em['n_unites']))}, p = {fr(float(em['p_unilateral']), 3)}, exploratoire)")
    c24 = lire("chomage_2024_communes.csv")
    fn = [x for x in c24 if x["commune"] == "Fnideq"][0]
    d = sorted((float(x["chomage"]) for x in c24 if x["statut"] == "donneuse_d15"), reverse=True)
    dm = sorted(d)
    med = (dm[len(dm) // 2 - 1] + dm[len(dm) // 2]) / 2
    add("H4 2024 suivante et médiane", f"(la suivante : {fr(d[0], 1)} % ; médiane : {fr(med, 1)} %)")
    add("H4 taux d'emploi", f"son taux d'emploi le plus bas, {fr(float(fn['taux_emploi']), 1)} % (p = {fr(float(fn['p_taux_emploi']), 3)})")
    assert fn["rang_chomage"] == "1" and fn["rang_taux_emploi"] == "1"
    n21 = 1 + len(d)
    p_chom = fr(float(fn["p_chomage"]), 3)
    add("résumé chômage rang", f"le plus haut des {n21} villes (rang {fn['rang_chomage']} sur {n21}, p = {p_chom})")
    add("conclusion deux mesures au premier rang", f"au premier rang des {n21} villes (p = {p_chom} chacune)"
        if p_chom == p048 else "<<p-valeurs différentes>>")
    add("conclusion lumière et chômage", f"la lumière satellitaire, {fr(-e42)} % sous sa trajectoire depuis fin 2019, "
        f"et le chômage du recensement, {fr(float(e['chomage_2024']), 1)} % en 2024 contre "
        f"{fr(float(e['chomage_2014']), 1)} % en 2014 (le rang porte sur le niveau de 2024)")
    add("résumé habitants", f"commune frontalière de {int(fn['pop_legale']):,} habitants".replace(",", " "))
    add("conclusion chômage presque doublé", "le chômage a presque doublé"
        if 1.8 <= float(e["chomage_2024"]) / float(e["chomage_2014"]) < 2 else "<<ratio>>")

    # --- validation et Melilla
    v = lire("validation_rgph_stats.csv")[0]
    add("validation Spearman", f"(Spearman {fr(float(v['spearman']), 2)}, p = {fr(float(v['p_spearman']), 2)})")
    add("validation 22 communes", f"Sur les {v['n']} communes du HCP")
    mel = {x["commune"]: x for x in lire("melilla_effets.csv")
           if x["indicateur"] == "lumieres" and x["date"] == "principale"}
    add("Melilla", f"sur la lumière ({fr(float(mel['Nador']['ecart_apres_pct']))} % et {fr(float(mel['Beni Ansar']['ecart_apres_pct']))} %)")

    # --- D87 (exploratoire) : validation hors échantillon, combinaisons de jumelle, borne LED
    RP = "remarques_prof/"
    v1, v2 = lire(RP + "validation_hors_echantillon.csv")
    assert v1["test_hors_echantillon"] == "2017T4-2019T3" and v1["n_trimestres_test"] == "8"
    assert v2["ajustement"] == "2014T1-2016T4" and v2["n_trimestres_test"] == "11"
    pv = sorted(((float(x["poids"]), x["donneuse"]) for x in lire(RP + "validation_hors_echantillon_poids.csv")
                 if x["coupure"] == "2017T4" and float(x["poids"]) > 0.01), reverse=True)
    add("D87 poids hors échantillon", "(" + ", ".join(
        f"{d.replace('Ain Harrouda', 'Aïn Harrouda')} {fr(w, 2)}" for w, d in pv) + ")")
    add("D87 erreur hors échantillon 2017T4", f"prédit les huit trimestres 2017T4-2019T3 avec une erreur de "
        f"{fr(float(v1['rmspe_hors_echantillon']), 2)} points, contre {fr(float(v1['rmspe_ajustement']), 2)} sur l'ajustement")
    add("D87 erreur hors échantillon 2017T1", f"l'erreur est de {fr(float(v2['rmspe_hors_echantillon']), 2)} points "
        f"contre {fr(float(v2['rmspe_ajustement']), 2)}")
    add("D87 rang de l'erreur hors échantillon", f"Fnideq est {v1['rang_rmspe_hors_echantillon_sur_21']}\\textsuperscript{{e}} "
        f"puis {v2['rang_rmspe_hors_echantillon_sur_21']}\\textsuperscript{{e}} sur 21")
    add("D87 médianes des placebos", f"(médianes de {fr(float(v1['rmspe_hors_echantillon_mediane_placebos']), 1)} et "
        f"{fr(float(v2['rmspe_hors_echantillon_mediane_placebos']), 1)} points)")
    add("D87 jumelles prolongées", f"un écart de {fr(float(v1['ecart_pct_depuis_2019T4_memes_poids']), 1)} % et "
        f"{fr(float(v2['ecart_pct_depuis_2019T4_memes_poids']), 1)} % depuis 2019T4")
    der = [float(x["ecart"]) for x in lire(RP + "validation_hors_echantillon_series.csv")
           if x["coupure"] == "2017T4" and x["periode"].startswith("test")][-4:]
    add("D87 quatre derniers trimestres", f"sont tous légèrement sous la jumelle ({fr(max(der), 1)} à {fr(min(der), 1)} points)"
        if max(der) < 0 else "<<un trimestre au-dessus de la jumelle>>")
    add("D87 écart moyen après", f"devant les {fr(-float(pl['ecart_moyen_apres']))} points d'écart moyen après le choc")

    led = lire(RP + "borne_led.csv")
    l0, l56, l100, lint = led
    assert l56["part_convertie"] == "0.56" and l100["part_convertie"] == "1.0"
    add("D87 facteur et part de Tucson", f"d'un facteur d'environ {fr(float(l100['facteur_applique_depuis_2022T4']), 2)}, et "
        f"l'éclairage public y faisait {fr(100 * float(l56['part_convertie']))} % des lumens installés")
    e4 = lambda x: fr(float(x["ecart_pct_depuis_2022T2"]), 1)
    e19 = lambda x: fr(float(x["ecart_pct_depuis_2019T4"]), 1)
    add("D87 borne LED depuis la réouverture", f"passe de {e4(l0)} % à {e4(l56)} % si le facteur s'applique à 56 % de la lumière, "
        f"et à {e4(l100)} % s'il s'applique à toute la lumière")
    add("D87 borne LED depuis 2019T4", f"il passe de {e19(l0)} % à {e19(l56)} % et {e19(l100)} %")
    add("D87 borne LED rangs", "Fnideq reste au premier rang du test unilatéral dans les deux cas, et passe au deuxième rang "
        "du test bilatéral dans le cas extrême"
        if (l56["rang_bilateral"], l56["rang_unilateral"], l100["rang_bilateral"], l100["rang_unilateral"]) == ("1", "1", "2", "1")
        else "<<rangs de la borne LED>>")
    add("D87 borne interne", f"ne baisse que de {fr(100 * (1 - float(l0['fnideq_2023']) / float(l0['fnideq_2022'])))} % entre 2022 et 2023, "
        f"et attribuer toute cette baisse aux LED laisse l'écart à {e4(lint)} % depuis la réouverture")
    add("D87 borne LED, tableau 3", f"Borne LED, facteur 1,16 sur toute la lumière de Fnideq depuis 2022T4, \\emph{{exploratoire}} "
        f"& {fr(float(l100['ecart_pct_depuis_2019T4']))} % & {l100['rang_bilateral']} et {l100['rang_unilateral']} "
        f"({fr(float(l100['p_bilateral']), 2)} ; {fr(float(l100['p_unilateral']), 2)}) & D87")
    add("D87 borne LED, limites", f"entre {e4(l100)} % et {e4(l56)} %, au lieu de {e4(l0)} %")

    comb = {x["specification"]: x for x in lire(RP + "combinaisons_jumelle.csv")}

    def cellules(x):
        return (f"& {fr(float(x['rmspe_avant']), 1)} & {fr(float(x['ecart_pct_depuis_2019T4']), 1)} "
                f"& {fr(float(x['ecart_pct_2019T4_2022T3']), 1)} & {x['rang_bilateral']} et {x['rang_unilateral']} ({x['n_unites']}) \\\\")

    def jumelle(x):
        return x["poids_sup_1pct"].replace(".", ",").replace("Ain Harrouda", "Aïn Harrouda")

    for libelle, spec in [("Référence", "reference"), ("Sans Aïn Harrouda", "sans Ain Harrouda"),
                          ("Sans Essaouira", "sans Essaouira"), ("Sans Gueznaia", "sans Gueznaia"),
                          ("Sans Aïn Harrouda ni Essaouira", "sans Ain Harrouda + Essaouira"),
                          ("Sans Aïn Harrouda ni Gueznaia", "sans Ain Harrouda + Gueznaia"),
                          ("Sans Essaouira ni Gueznaia", "sans Essaouira + Gueznaia"),
                          ("Sans les trois villes de la jumelle", "sans le trio de la jumelle"),
                          ("Sans la périphérie de Casablanca", "sans la périphérie de Casablanca")]:
        add(f"D87 tableau 4 : {libelle}", f"{libelle} & {jumelle(comb[spec])} {cellules(comb[spec])}")
    for libelle, spec in [("Moyenne simple des 20 villes & poids égaux, sans ajustement", "moyenne simple des 20 donneuses"),
                          ("Médiane des 20 villes & sans ajustement", "médiane des 20 donneuses"),
                          ("Fnideq seule, face à son niveau moyen d'avant & aucune jumelle", "Fnideq seule, niveau moyen 2014T1-2019T3"),
                          ("Fnideq seule, face à ses quatre derniers trimestres & aucune jumelle",
                           "Fnideq seule, niveau des 4 derniers trimestres (2018T4-2019T3)")]:
        add(f"D87 tableau 4 : {libelle[:30]}", f"{libelle} {cellules(comb[spec])}")
    autres = [x for x in comb.values() if x["famille"].startswith("b.")
              and x["specification"] not in ("sans Ain Harrouda", "sans Essaouira", "sans Gueznaia")]
    pah = [float(x["poids"]) for x in lire(RP + "combinaisons_poids.csv")
           if x["donneuse"] == "Ain Harrouda" and x["specification"] in {a["specification"] for a in autres}]
    assert len(pah) == len(autres) and {(x["rang_bilateral"], x["rang_unilateral"], x["n_unites"]) for x in autres} == {("1", "1", "20")}
    bornes = lambda col, d=1: (fr(max(float(x[col]) for x in autres), d), fr(min(float(x[col]) for x in autres), d))
    add("D87 tableau 4 : les autres retraits", f"Les {len(autres)} autres retraits d'une ville & Aïn Harrouda ({fr(min(pah), 2)} à {fr(max(pah), 2)}), "
        f"Essaouira et Gueznaia & {bornes('rmspe_avant')[1]} à {bornes('rmspe_avant')[0]} & {bornes('ecart_pct_depuis_2019T4')[0]} à "
        f"{bornes('ecart_pct_depuis_2019T4')[1]} & {bornes('ecart_pct_2019T4_2022T3')[0]} à {bornes('ecart_pct_2019T4_2022T3')[1]} & 1 et 1 (20) \\\\")
    add("D87 nombre de compositions", f"avec {len(comb)} compositions")
    avec = [float(x["ecart_pct_depuis_2019T4"]) for x in comb.values() if not x["famille"].startswith("f.")]
    add("D87 fourchette avec une jumelle", f"l'écart depuis 2019T4 va de {fr(max(avec), 1)} % à {fr(min(avec), 1)} %")
    add("D87 sans jumelle", f"sans jumelle, il est de {fr(float(comb['Fnideq seule, niveau moyen 2014T1-2019T3']['ecart_pct_depuis_2019T4']), 1)} %")
    add("D87 unilatéral partout", f"au premier rang dans les {len(comb)} compositions"
        if {x["rang_unilateral"] for x in comb.values()} == {"1"} else "<<rang unilatéral>>")
    rb = [int(x["rang_bilateral"]) for x in comb.values()]
    add("D87 bilatéral fragile", f"deuxième ou troisième dans {sum(r in (2, 3) for r in rb)} compositions, et cinquième quand elle est comparée à son seul passé"
        if max(rb) == 5 and sum(r > 3 for r in rb) == 1 else "<<rangs bilatéraux>>")
    casa = [x["commune"] for x in lire(RP + "donneuses_provinces_poids.csv") if x["peripherie_casablanca"] == "True"]
    add("D87 périphérie de Casablanca", "les cinq villes de la périphérie de Casablanca retirées ensemble (Aïn Harrouda, Dar Bouazza, "
        "Bouznika, El Mansouria, Sidi Rahal Chatai)"
        if sorted(casa) == ["Ain Harrouda", "Bouznika", "Dar Bouazza", "El Mansouria", "Sidi Rahal Chatai"] else "<<périphérie>>")
    ah = ligne(RP + "croissance_avant_apres.csv", commune="Ain Harrouda")
    add("D87 Aïn Harrouda accélère", f"({fr(float(ah['croissance_annuelle_avant_pct']), 1, True)} % par an avant, "
        f"{fr(float(ah['croissance_annuelle_apres_pct']), 1, True)} % après, quatrième accélération des 20 villes)"
        if ah["rang_acceleration_sur_20"] == "4" else "<<rang de l'accélération>>")
    add("D87 Aïn Harrouda niveau", f"sa hausse de niveau ({fr(float(ah['variation_niveau_pct']), signe=True)} %) est au milieu des 20 villes "
        f"(rang {ah['rang_variation_niveau_sur_20']})")
    e41 = {fr(float(comb[k]["ecart_pct_depuis_2019T4"])) for k in ("sans Ain Harrouda", "sans la périphérie de Casablanca")}
    add("D87 sans Aïn Harrouda ou sans la périphérie", f"laisse l'écart à {e41.pop()} % (exploratoire)" if len(e41) == 1 else "<<écarts différents>>")

    # --- p plancher
    add("p minimum 21", f"1/21 = {fr(1 / 21, 3)}")
    add("plancher 12 et 16", f"ne descendent pas sous {fr(1 / 12, 3)} et {fr(1 / 16, 3)}")
    add("plancher 20 donneuses", f"p ne descend pas sous {fr(1 / 21, 3)}")
    return A


AFFIRMATIONS = affirmations()


@pytest.mark.parametrize("desc,frag", AFFIRMATIONS, ids=[a[0] for a in AFFIRMATIONS])
def test_chiffre_conforme_aux_tables(desc, frag):
    assert frag in PLAT, f"\n  attendu (depuis les tables) : « {frag} »\n  absent du rapport"


# ------------------------------------------- faits sourcés dans DECISIONS.md
# (fragment du rapport, citation exacte de docs/DECISIONS.md)
FAITS = [
    ("fermeture du passage des porteurs le 9 octobre", "fermé le 9 octobre 2019"),
    ("les 13-14 mars 2020", "13 ou 14 mars 2020"),
    ("le 12 février 2022", "le trait des figures et la chronologie retiennent le 12 février 2022"),
    ("le 17 mai 2022", "nuit du 16 au 17 mai 2022"),
    ("novembre 2022 à Fnideq et de juin 2023 à Martil", "les seuls passages aux LED documentés datent de novembre 2022 (Fnideq) et de juin 2023 (Martil)"),
    ("à 0,95 km", "il commence au moment de la réouverture de Bab Sebta, à 0,95 km"),
    ("objectif annoncé de 1 000 emplois directs", "plus de 1.000 emplois stables et directs"),
    ("20 communes urbaines situées à moins de 1 km de la côte", "**Littorale :** à moins de 1 km du trait de côte"),
    ("(51 trimestres, 2014T1-2026T3)", "51 trimestres, de 2014T1 à 2026T3"),
    ("(23 trimestres)", "La période avant compte 23 trimestres (2014T1-2019T3)"),
    ("bootstrap par blocs de 7 nuits (999 tirages)", "bootstrap par blocs mobiles de 7 nuits valides sur les résidus, 999 tirages"),
    ("du 15 août au 31 décembre 2019", "chaque jour du 15 août au 31 décembre 2019"),
    ("0,26 à 0,36", "Elle tombe au milieu de celle de la Banque mondiale** (0,262 à 0,36"),
    ("Sans la bande de 2 km le long de la frontière", "Sans la bande de 2 km"),
    ("faux choc en 2017T4", "faux traitement en 2017T4"),
    ("journal des 87 décisions", "## D87 "),
    ("projet de 1 830 ha situé dans la commune", "un projet de 1 830 ha situé dans la commune d'Aïn Harrouda"),
    ("10 milliards de dirhams sur les 23 prévus", "10 milliards de dirhams investis sur les 23 prévus"),
    ("lancée en juillet 2019", "lancée en juillet 2019"),
    ("d'un facteur d'environ 1,16, et l'éclairage public y faisait 56 % des lumens installés",
     "d'un facteur d'environ 1,16, et que l'éclairage public faisait 56 % des lumens installés"),
    ("Radiance des pixels éclairés, 500 m", "500 m"),
    ("2014-01 à 2026-09", "2014-01 à 2026-09"),
    ("Ookla Open Data & Téléphones ayant fait un test de débit (présence) & 2019T1 à 2026T3", "2019T1 à 2026T3"),
    ("Sentinel-1, Dynamic World, Esri & Bâti (radar et occupation du sol) & 2015 – 2026", "2015-01 à 2026-09"),
    ("le radar Sentinel-1 date le chantier de la ZAEF de 2021-2022 et celui de Haidara de 2022 à 2024",
     "La ZAEF se construit en 2021-2022, Haidara de 2022 à 2024** : le radar date les chantiers"),
    ("97 tables sur 190 sont identiques à l'octet", "| Identiques à l'octet | 97 |"),
    ("indice annuel de 57 et 73 en 2025 dans ses deux arrondissements, contre 65 à Fnideq", "| Tétouan Al Azhar | 98 | 65 | 57 |"),
    ("indice annuel de 57 et 73 en 2025", "| Tétouan Sidi Al Mandri | 120 | 75 | 73 |"),
    ("contre 65 à Fnideq", "| Fnideq | 98 | 73 | 65 |"),
    ("les 20 donneuses font 23 communes", "Mêmes 23 communes que NOAA"),
    ("15 donneuses ont leur propre ligne dans les statistiques bancaires", "cela devrait donner 15 donneuses"),
    ("(-42,0 % au lieu de -42,2 %)", "| Écart depuis 2019T4 | −42,2 % | −42,0 % |"),
    ("passe de 0,015 à 0,016", "| p de l'élasticité | 0,015 | 0,016 |"),
    ("dans un rayon de 2 km, le bâti suit le reste de la commune", "les anneaux de 0-1 km et de 1-2 km restent au même niveau"),
    ("8 162 à 194 934 habitants en 2014", "population légale 2014 entre 8 162 (Mirleft) et 194 934 (El Jadida)"),
    ("la frontière ferme à la mi-mars 2020", "13 ou 14 mars 2020"),
    ("Sur les 22 communes du HCP de l'étude", "la commune du HCP, soit 22 communes"),
    ("10 régions (celles dont le contour satellite correspond à la région du HCP)", "dont le contour correspond à la région du HCP. Elles sont **10**"),
]


@pytest.mark.parametrize("frag,citation", FAITS, ids=[f[0][:40] for f in FAITS])
def test_fait_source_dans_decisions(frag, citation):
    assert frag in PLAT, f"fragment absent du rapport : « {frag} »"
    sources = DECISIONS + (RACINE / "docs" / "VERIFICATION_RAPPORT.md").read_text(encoding="utf-8")
    assert citation in sources, f"citation introuvable dans DECISIONS.md : « {citation} »"


# --------------------------------------------- aucun nombre non contrôlé
# Nombres de structure, sans valeur de résultat : années, hypothèses, numéros d'équation.
STRUCTURE = {"1", "2", "3", "4", "10", "20", "21", "36", "37", "15", "16", "12", "11", "100", "90", "95",
             "1/21", "1/16", "1/37", "2/16", "9/38", "2/38", "69", "70", "8", "5", "7", "999"}


def test_aucun_nombre_hors_controle():
    couverts = set()
    for _, frag in AFFIRMATIONS:
        couverts |= set(re.findall(r"\d+(?:[,/ ]\d+)*", frag))
    for frag, _ in FAITS:
        couverts |= set(re.findall(r"\d+(?:[,/ ]\d+)*", frag))
    trouves = set(re.findall(r"(?<![\w.])\d+(?:,\d+)?(?:/\d+)?", PLAT))
    orphelins = sorted(n for n in trouves
                       if n not in couverts and n not in STRUCTURE
                       and not re.fullmatch(r"(19|20)\d\d", n)
                       and not any(n in c.split() or n in re.split(r"[ ,/]", c) for c in couverts))
    assert not orphelins, f"nombres du rapport sans contrôle : {orphelins}"
