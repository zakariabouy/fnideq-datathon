from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, Image, PageBreak, KeepTogether, NextPageTemplate)

GF = "/usr/share/fonts/truetype/google-fonts/"
pdfmetrics.registerFont(TTFont("P", GF + "Poppins-Regular.ttf"))
pdfmetrics.registerFont(TTFont("PB", GF + "Poppins-Bold.ttf"))
pdfmetrics.registerFont(TTFont("PM", GF + "Poppins-Medium.ttf"))
pdfmetrics.registerFont(TTFont("PI", GF + "Poppins-Italic.ttf"))
pdfmetrics.registerFont(TTFont("PL", GF + "Poppins-Light.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("P", normal="P", bold="PB", italic="PI", boldItalic="PB")

NAVY = colors.HexColor("#0F2A44"); AMBER = colors.HexColor("#F2A93B"); TEAL = colors.HexColor("#2A7F8E")
GREY = colors.HexColor("#8A94A3"); LIGHT = colors.HexColor("#EEF2F6"); RED = colors.HexColor("#C8553D")
CREAM = colors.HexColor("#FDF6EA")

W, H = A4
M = 2 * cm

body = ParagraphStyle("b", fontName="P", fontSize=9.6, leading=14.2, textColor=NAVY, spaceAfter=5)
small = ParagraphStyle("s", parent=body, fontSize=8.3, leading=11.5)
cell = ParagraphStyle("c", parent=body, fontSize=8.2, leading=11.2, spaceAfter=0)
cellh = ParagraphStyle("ch", parent=cell, fontName="PB", textColor=colors.white)
h1 = ParagraphStyle("h1", fontName="PB", fontSize=17, leading=22, textColor=NAVY, spaceBefore=4, spaceAfter=8)
h2 = ParagraphStyle("h2", fontName="PB", fontSize=11.5, leading=15, textColor=TEAL, spaceBefore=10, spaceAfter=5)
kick = ParagraphStyle("k", fontName="PB", fontSize=8, leading=10, textColor=AMBER, spaceAfter=2)
bullet = ParagraphStyle("bu", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3)
cap = ParagraphStyle("cap", parent=small, textColor=GREY, fontName="PI", alignment=TA_CENTER, spaceBefore=2, spaceAfter=10)
box_t = ParagraphStyle("bt", parent=body, fontSize=9.2, leading=13.4, spaceAfter=3)


def P(t, s=body): return Paragraph(t, s)


def bl(items):
    return [Paragraph(i, bullet, bulletText="•") for i in items]


def section(num, title):
    return [P(f"SECTION {num}", kick), P(title, h1)]


def fig(path, width, caption=None):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(path).getSize()
    out = [Image(path, width=width, height=width * ih / iw)]
    if caption: out.append(P(caption, cap))
    return out


def table(data, widths, head=NAVY, zebra=True):
    rows = []
    for i, r in enumerate(data):
        rows.append([Paragraph(str(c), cellh if i == 0 else cell) for c in r])
    t = Table(rows, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), head),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
          ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
          ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#D9DFE7"))]
    if zebra:
        for i in range(1, len(data)):
            if i % 2 == 0: st.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(st))
    return t


def callout(content, bg=CREAM, bar=AMBER, width=W - 2 * M):
    inner = [c if not isinstance(c, str) else P(c, box_t) for c in content]
    t = Table([[inner]], colWidths=[width])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg),
                           ("LINEBEFORE", (0, 0), (0, -1), 3.5, bar),
                           ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                           ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
    return t


# ---------- page decorations ----------
def cover(c, d):
    c.saveState()
    c.setFillColor(NAVY); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setStrokeColor(colors.HexColor("#1F4A6E")); c.setLineWidth(0.8)
    for r in range(40, 340, 28): c.circle(W - 2 * cm, H - 4 * cm, r, stroke=1, fill=0)
    c.setFillColor(AMBER); c.rect(M, H - 3.2 * cm, 6.3 * cm, 0.75 * cm, stroke=0, fill=1)
    c.setFillColor(NAVY); c.setFont("PB", 9); c.drawString(M + 0.35 * cm, H - 2.95 * cm, "DOSSIER PROJET · ÉQUIPE")
    c.setFillColor(colors.white); c.setFont("PM", 11); c.drawString(M, H - 5 * cm, "Datathon Data-Territoires 2026 · HCP Tanger-Tétouan-Al Hoceima")
    c.setFont("PB", 36); c.drawString(M, H - 7.6 * cm, "Fnideq après")
    c.setFillColor(AMBER); c.drawString(M, H - 9.2 * cm, "la contrebande")
    c.setFillColor(colors.white); c.setFont("P", 13)
    c.drawString(M, H - 10.7 * cm, "Mesurer la reconversion économique d'un territoire")
    c.drawString(M, H - 11.4 * cm, "frontalier par les données satellitaires")
    c.setFillColor(colors.HexColor("#C9D3DE")); c.setFont("P", 10)
    c.drawString(M, H - 13 * cm, "Thématique 05 · Économie territoriale en temps quasi réel")
    # team card
    y = 6.2 * cm
    c.setFillColor(colors.HexColor("#163756")); c.roundRect(M, y, W - 2 * M, 4.2 * cm, 8, stroke=0, fill=1)
    c.setFillColor(AMBER); c.setFont("PB", 9); c.drawString(M + 0.7 * cm, y + 3.4 * cm, "L'ÉQUIPE")
    names = [("Zakariae Bouyaknifen", "Coordination & modélisation"), ("Adam Daoudi", "Satellite & géomatique"), ("Mouad Aoussar", "Données & tableau de bord")]
    for i, (n, r) in enumerate(names):
        x = M + 0.7 * cm + i * 5.5 * cm
        c.setFillColor(colors.white); c.setFont("PB", 10.5); c.drawString(x, y + 2.3 * cm, n)
        c.setFillColor(colors.HexColor("#C9D3DE")); c.setFont("P", 8.5); c.drawString(x, y + 1.7 * cm, r)
    c.setFillColor(colors.HexColor("#8FA3B8")); c.setFont("PI", 7.5)
    c.drawString(M + 0.7 * cm, y + 0.7 * cm, "Rôles provisoires, à ajuster ensemble lors du cadrage.")
    c.setFillColor(colors.HexColor("#8FA3B8")); c.setFont("P", 8.5)
    c.drawString(M, 2.2 * cm, "Document interne à l'équipe · version du 29 octobre 2026")
    c.drawRightString(W - M, 2.2 * cm, "Finale : 14 décembre 2026 · FST Tanger")
    c.restoreState()


def later(c, d):
    c.saveState()
    c.setFillColor(NAVY); c.rect(0, H - 1.1 * cm, W, 1.1 * cm, stroke=0, fill=1)
    c.setFillColor(AMBER); c.rect(0, H - 1.1 * cm, 0.35 * cm, 1.1 * cm, stroke=0, fill=1)
    c.setFillColor(colors.white); c.setFont("PM", 8)
    c.drawString(M, H - 0.7 * cm, "Fnideq après la contrebande · Datathon Data-Territoires 2026")
    c.drawRightString(W - M, H - 0.7 * cm, "Zakariae · Adam · Mouad")
    c.setFillColor(GREY); c.setFont("P", 7.5)
    c.drawString(M, 1.1 * cm, "Document interne – équipe")
    c.drawRightString(W - M, 1.1 * cm, f"{d.page}")
    c.restoreState()


doc = BaseDocTemplate("Datathon_Fnideq_dossier_equipe.pdf", pagesize=A4, leftMargin=M, rightMargin=M,
                      topMargin=1.9 * cm, bottomMargin=1.8 * cm,
                      title="Fnideq après la contrebande – Dossier équipe", author="Zakariae Bouyaknifen")
fr = Frame(M, 1.8 * cm, W - 2 * M, H - 3.7 * cm, id="f")
doc.addPageTemplates([PageTemplate("cover", frames=[fr], onPage=cover),
                      PageTemplate("std", frames=[fr], onPage=later)])
CW = W - 2 * M
s = [NextPageTemplate("std"), PageBreak()]

# ---------- 0. En bref ----------
s += section("0", "L'essentiel en une page")
s.append(callout([
    P("<b>En une phrase :</b> nous allons mesurer, avec des images satellite et des données web croisées avec les "
      "statistiques du HCP, si l'économie de Fnideq, M'diq et Martil s'est reconvertie après la fin de la contrebande "
      "avec Sebta, ou si elle a décroché.", box_t)]))
s.append(Spacer(1, 10))
s.append(table([
    ["Question", "Réponse courte"],
    ["C'est quoi ?", "Un concours de data science organisé par le HCP (direction régionale TTA) avec des partenaires. Équipes de 3 à 4 étudiants (FST, ENSA, INSEA, ESI)."],
    ["Qu'est-ce qu'on doit faire ?", "Poser une question concrète sur la région, croiser données officielles HCP + au moins une donnée « non conventionnelle », et produire une réponse utile aux décideurs."],
    ["Notre sujet", "L'impact de la fin de la contrebande (2019) sur l'économie de la préfecture de M'diq-Fnideq, mesuré « en temps quasi réel »."],
    ["Notre méthode", "Indicateur d'activité par satellite (lumières nocturnes) + contrôle synthétique (une « Fnideq virtuelle » sans le choc)."],
    ["Ce qu'on rend", "Dataset, code documenté sur Git, rapport de 5 à 10 pages, slides, pitch de 10 minutes."],
    ["Dates clés", "Candidature 30 oct. · Lancement 2 nov. · Mi-parcours 23 nov. · Dépôt 4 déc. · Finale 14 déc."],
    ["À la clé", "Prix pour les 3 finalistes, présentation au Forum Data-Territoires 2026, valorisation possible par le HCP. Très bon pour nos CV."],
    ["Pourquoi on peut gagner", "Sujet 100 % local que personne d'autre ne traitera, méthode causale rare dans ce type de concours, forte utilité pour les décideurs."],
], [4.2 * cm, CW - 4.2 * cm]))
s.append(Spacer(1, 10))
s.append(P("Prochaine action immédiate", h2))
s += bl(["<b>Avant le 30 octobre :</b> soumettre le formulaire (toutes les réponses sont en annexe A, prêtes à coller).",
         "<b>Chacun :</b> lire ce document et noter ses questions ou désaccords sur les rôles (section 6).",
         "<b>Le 2 novembre :</b> réunion de lancement d'une heure (création du repo Git, répartition définitive)."])

# ---------- 1. Le datathon ----------
s.append(PageBreak())
s += section("1", "Le datathon : comment ça marche")
s.append(P("Le datathon <b>Data-Territoires</b> a pour slogan « Innover par la donnée au service des territoires ». "
           "L'idée : les statistiques officielles (recensement, enquêtes) sont précises mais lentes (tous les 10 ans "
           "pour le recensement) et souvent agrégées. Les données « non conventionnelles » (satellite, web, capteurs) "
           "sont rapides et fines. Le HCP veut voir ce qu'on obtient en <b>combinant les deux</b> pour la région "
           "Tanger-Tétouan-Al Hoceima."))
s += fig("fig/flow.png", CW, "Figure 1 – Les étapes du concours, de la candidature à la finale.")
s.append(P("Ce que le jury attend", h2))
s.append(table([
    ["Critère implicite", "Ce que ça veut dire concrètement", "Notre réponse"],
    ["Question territoriale précise", "Pas « l'économie de la région », mais une commune, un corridor, un littoral.", "3 communes précises : Fnideq, M'diq, Martil."],
    ["Au-delà de la moyenne nationale", "Montrer un phénomène que les moyennes cachent.", "Le choc de la contrebande est invisible dans les chiffres régionaux, tirés par Tanger."],
    ["Croisement de données", "Au moins une source non conventionnelle + données HCP.", "Satellite + scraping + RGPH, pauvreté, établissements."],
    ["Aide à la décision", "Un livrable qu'une préfecture ou une agence peut utiliser.", "Indicateur mensuel + carte + tableau de bord."],
    ["Rigueur et reproductibilité", "Code propre, documenté, sur Git.", "Repo structuré, notebooks commentés, README."],
], [4 * cm, 6.5 * cm, CW - 10.5 * cm]))
s.append(Spacer(1, 6))
s.append(P("Livrables officiels", h2))
s.append(table([
    ["Livrable", "Format", "Échéance"],
    ["Jeu de données", "Fichiers propres (CSV / GeoJSON) + dictionnaire des variables", "4 décembre"],
    ["Code documenté", "Dépôt Git (GitHub)", "4 décembre"],
    ["Rapport", "5 à 10 pages", "4 décembre"],
    ["Support de présentation", "Slides", "4 décembre"],
    ["Pitch", "10 minutes devant un jury mixte (académiques, institutionnels, privé)", "14 décembre, FST Tanger"],
], [4.5 * cm, 8 * cm, CW - 12.5 * cm]))
# ---------- 2. Pourquoi ce sujet ----------
s.append(PageBreak())
s += section("2", "Notre sujet : pourquoi Fnideq ?")
s.append(P("Le contexte", h2))
s.append(P("Pendant des décennies, une grande partie de l'économie de Fnideq et de ses environs reposait sur la "
           "<b>contrebande « vivrière »</b> avec Sebta : des milliers de porteurs, souvent des femmes, faisaient passer "
           "des marchandises à pied. En 2019, le Maroc ferme le couloir des porteurs à Bab Sebta, puis la frontière "
           "est totalement fermée en 2020 (Covid). Elle rouvre aux personnes en mai 2022, mais sans la contrebande. "
           "Entre-temps, une <b>zone d'activités économiques</b> est créée à Fnideq en avril 2022 pour reconvertir le territoire."))
s += fig("fig/timeline.png", CW, "Figure 2 – Chronologie du choc et des réponses publiques.")
s.append(P("Selon les analyses publiées, la zone d'activités n'a absorbé qu'une petite partie des personnes qui vivaient "
           "de la contrebande. Le CESE (Conseil économique, social et environnemental) a appelé à un modèle économique "
           "spécifique pour cette zone. <b>Personne n'a encore mesuré précisément, commune par commune, où en est la reconversion.</b> "
           "C'est notre angle."))
s.append(P("Pourquoi c'est original", h2))
s.append(P("Les autres équipes utiliseront probablement, comme nous, des assistants IA. Ceux-ci proposent spontanément "
           "les mêmes sujets « évidents ». Notre sujet sort de ce lot."))
s.append(table([
    ["Sujets que beaucoup d'équipes vont choisir", "Notre sujet"],
    ["Indice d'accès rural (RAI) avec OpenStreetMap", "Un événement unique à la région (fin de la contrebande)"],
    ["PIB estimé par lumières nocturnes (version générique)", "Lumières nocturnes utilisées pour mesurer un <b>effet causal</b>"],
    ["Cartes de feux de forêt / sécheresse", "Une question de politique publique encore ouverte"],
    ["Accès aux centres de santé", "Un résultat directement utilisable par la préfecture et les agences"],
    ["Méthode : construire un indice", "Méthode : contrôle synthétique + différence-de-différences"],
], [CW / 2, CW / 2], head=TEAL))

# ---------- 3. Question & hypothèses ----------
s.append(PageBreak())
s += section("3", "Question de recherche et hypothèses")
s.append(callout([P("<b>Question centrale :</b> six ans après la fin de la contrebande, l'économie des communes littorales "
                    "de la préfecture de M'diq-Fnideq (Fnideq, M'diq, Martil) s'est-elle reconvertie, ou a-t-elle "
                    "durablement décroché par rapport à des communes comparables ?", box_t)]))
s.append(Spacer(1, 8))
s.append(table([
    ["Hypothèse", "Énoncé", "Comment on la teste"],
    ["H1 – Décrochage", "Après 2019, l'activité de Fnideq décroche par rapport à sa trajectoire « sans choc ».", "Écart entre Fnideq réelle et Fnideq synthétique après 2019."],
    ["H2 – Hétérogénéité", "Fnideq (la plus dépendante de Sebta) est plus touchée que M'diq et Martil (plus touristiques).", "Comparer l'effet estimé commune par commune."],
    ["H3 – Reconversion partielle", "La zone d'activités (2022) n'a refermé qu'une partie de l'écart.", "Évolution de l'écart après 2022 + bâti autour de la zone."],
    ["H4 – Impact social", "Le choc se voit dans la pauvreté et l'emploi entre 2014 et 2024.", "Comparaison RGPH et cartographie de la pauvreté HCP 2014/2024."],
], [3.6 * cm, 6.6 * cm, CW - 10.2 * cm]))
s.append(P("Périmètre", h2))
s += bl(["<b>Zone traitée :</b> communes de Fnideq, M'diq et Martil (préfecture de M'diq-Fnideq). On pourra ajouter Belyounech et Alliyene si les données sont suffisantes.",
         "<b>Communes de comparaison (« donneurs ») :</b> communes côtières non frontalières (ex. Assilah, Larache, Oued Laou, Al Hoceima, et d'autres hors région). <b>On exclut Nador</b>, elle aussi touchée par la fin de la contrebande avec Melilla.",
         "<b>Période :</b> 2014–2026, en mensuel pour les données satellite."])

# ---------- 4. Données ----------
s.append(PageBreak())
s += section("4", "Les données")
s.append(P("Données officielles (HCP)", h2))
s.append(table([
    ["Source", "Niveau", "Ce qu'on en tire", "Responsable"],
    ["RGPH 2004, 2014, 2024", "Commune", "Population, âge, activité, chômage, habitat. Points d'ancrage avant/après le choc.", "Mouad"],
    ["Cartographie de la pauvreté multidimensionnelle 2014 et 2024", "Commune", "Impact social du choc (H4).", "Mouad"],
    ["Cartographie des établissements économiques 2023/2024", "Commune / secteur", "Structure du tissu économique après la contrebande.", "Mouad"],
    ["Comptes régionaux, emploi, IPC Tétouan", "Région / ville", "Validation de l'indicateur satellite à l'échelle régionale.", "Zakariae"],
], [4.6 * cm, 2.4 * cm, CW - 9.4 * cm, 2.4 * cm]))
s.append(P("Point d'entrée : base de données régionale du HCP (bds-tanger.hcp.ma) et site de la direction régionale.", small))
s.append(P("Données non conventionnelles", h2))
s.append(table([
    ["Source", "Résolution", "Ce qu'on en tire", "Responsable"],
    ["Lumières nocturnes VIIRS (NASA Black Marble, mensuel)", "~500 m, mensuel, 2012→", "<b>Cœur du projet</b> : proxy de l'activité économique par commune et par mois.", "Adam"],
    ["Sentinel-2 + couches de bâti (GHSL, Google Open Buildings)", "10 m", "Construction autour de la zone d'activités, évolution des quartiers commerçants.", "Adam"],
    ["Scraping web (annonces de locaux, offres d'emploi, commerces)", "Adresse / commune", "Signaux de recomposition de l'activité (secteurs qui ouvrent / ferment).", "Mouad"],
    ["OpenStreetMap", "Point", "Commerces et équipements, limites et routes.", "Mouad"],
    ["Ookla Open Data (tests de connexion)", "Tuiles ~600 m, trimestriel", "Proxy complémentaire de présence et fréquentation.", "Adam"],
], [4.6 * cm, 3 * cm, CW - 10 * cm, 2.4 * cm], head=TEAL))
s.append(Spacer(1, 8))
s.append(callout([P("<b>Attention sur les lumières nocturnes.</b> Une étude de la Banque mondiale sur le Maroc montre que "
                    "les lumières suivent bien les variations du PIB, mais seulement après avoir retiré le bruit de fond "
                    "et la saisonnalité. Elles indiquent bien la <b>direction</b> des variations, moins leur ampleur exacte. "
                    "D'où l'importance de l'étape de validation avec les données HCP.", box_t)], bg=colors.HexColor("#FBEAE6"), bar=RED))

# ---------- 5. Méthode ----------
s.append(PageBreak())
s += section("5", "La méthode, étape par étape")
s += fig("fig/pipeline.png", CW, "Figure 3 – Chaîne de traitement : des données brutes aux livrables.")
s.append(table([
    ["Étape", "Ce qu'on fait", "Outils"],
    ["1. Collecte", "Téléchargement HCP, extraction satellite par commune, scraping.", "Google Earth Engine, Python (requests, BeautifulSoup)"],
    ["2. Nettoyage", "Suppression du bruit VIIRS, désaisonnalisation, agrégation communale, harmonisation des noms de communes.", "pandas, geopandas, rasterio, statsmodels"],
    ["3. Indicateur", "Indice d'activité mensuel par commune (base 100), validé avec les variations RGPH 2014→2024.", "pandas, scikit-learn"],
    ["4. Modèle causal", "Contrôle synthétique + différence-de-différences, tests placebo.", "pysyncon / SparseSC, statsmodels"],
    ["5. Visualisation", "Cartes des écarts, graphiques, tableau de bord interactif.", "QGIS, matplotlib / plotly, Streamlit"],
], [2.8 * cm, 8.4 * cm, CW - 11.2 * cm]))
s.append(PageBreak())
s.append(P("Le contrôle synthétique, expliqué simplement", h2))
s.append(P("Problème : on ne peut pas observer ce que serait devenue Fnideq <i>sans</i> la fin de la contrebande. "
           "Solution : on fabrique une <b>« Fnideq synthétique »</b>, c'est-à-dire une moyenne pondérée d'autres communes "
           "côtières dont la courbe d'activité ressemblait le plus à celle de Fnideq <b>avant 2019</b>. Après 2019, "
           "l'écart entre la vraie Fnideq et la Fnideq synthétique est notre estimation de l'effet du choc."))
s += fig("fig/synth.png", CW * 0.95, "Figure 4 – Logique du contrôle synthétique (courbes fictives, à titre pédagogique).")
s.append(table([
    ["Difficulté", "Comment on la traite"],
    ["Le Covid (2020) touche tout le monde en même temps que la fermeture", "Les communes de comparaison subissent aussi le Covid : la méthode retire automatiquement ce choc commun. Ce qui reste est propre à Fnideq."],
    ["La frontière est totalement fermée de 2020 à 2022", "On découpe en 3 phases : fin de la contrebande (2019), fermeture totale (2020–22), après réouverture et zone d'activités (2022→)."],
    ["Le résultat pourrait être dû au hasard", "Tests placebo : on applique la méthode à chaque commune donneuse ; si Fnideq ressort nettement, l'effet est crédible."],
    ["Les lumières sont un proxy imparfait", "Validation avec le RGPH et croisement avec bâti, scraping et Ookla."],
], [5.6 * cm, CW - 5.6 * cm], head=TEAL))

# ---------- 6. Équipe ----------
s.append(PageBreak())
s += section("6", "L'équipe et les rôles")
s += fig("fig/team.png", CW, "Figure 5 – Répartition proposée (à valider ensemble le 2 novembre).")
s.append(table([
    ["Membre", "Rôle principal", "Tâches concrètes", "Livrable dont il est garant"],
    ["Zakariae Bouyaknifen", "Coordination & modélisation causale", "Cadrage, contrôle synthétique, DiD, placebos, validation de l'indicateur, structure du rapport et du pitch, lien avec les mentors.", "Résultats causaux + rapport"],
    ["Adam Daoudi", "Satellite & géomatique", "Extraction VIIRS / Sentinel sur Earth Engine, nettoyage du signal, agrégation communale, cartes QGIS.", "Indicateur d'activité + cartes"],
    ["Mouad Aoussar", "Données, scraping & tableau de bord", "Collecte HCP, scraping, OSM, pipeline de données, organisation du repo Git, tableau de bord Streamlit.", "Dataset + tableau de bord + Git"],
], [3.4 * cm, 3.5 * cm, CW - 10.4 * cm, 3.5 * cm]))
s.append(P("Règles de fonctionnement", h2))
s += bl(["<b>Point d'équipe</b> : 30 minutes, deux fois par semaine (en ligne).",
         "<b>Un seul repo Git</b>, une branche par personne, chaque fusion relue par un autre membre.",
         "<b>Un fichier « décisions »</b> dans le repo : chaque choix méthodologique y est noté (utile pour le rapport).",
         "<b>Disponibilité</b> : les trois membres sont disponibles du 2 novembre au 15 décembre, finale du 14 décembre à Tanger comprise."])

# ---------- 7. Planning ----------
s.append(PageBreak())
s += section("7", "Le planning sur 6 semaines")
s += fig("fig/gantt.png", CW, "Figure 6 – Diagramme de Gantt (2 novembre → 14 décembre).")
s.append(table([
    ["Semaine", "Objectif", "Fin de semaine : on doit avoir…"],
    ["S1 (2–8 nov.)", "Cadrage et accès aux données", "Repo Git créé, liste des communes donneuses, premiers téléchargements HCP et VIIRS."],
    ["S2 (9–15 nov.)", "Collecte complète", "Toutes les séries brutes disponibles, scraping lancé."],
    ["S3 (16–22 nov.)", "Indicateur d'activité", "Indice mensuel par commune, validé avec le RGPH. Slides de mi-parcours prêtes."],
    ["S4 (23–29 nov.)", "Mi-parcours + modèle causal", "Présentation du 23/11 faite, premiers résultats du contrôle synthétique."],
    ["S5 (30 nov.–6 déc.)", "Robustesse + rédaction", "Placebos, tableau de bord, rapport final. <b>Dépôt le 4 décembre.</b>"],
    ["S6 (7–14 déc.)", "Pitch", "Slides finales, 3 répétitions chronométrées, questions-réponses préparées."],
], [3.2 * cm, 4.3 * cm, CW - 7.5 * cm]))

# ---------- 8. Risques ----------
s.append(Spacer(1, 6))
s.append(KeepTogether([P("Risques et parades", h2), table([
    ["Risque", "Probabilité", "Parade"],
    ["Données HCP communales difficiles à obtenir", "Moyenne", "Commencer dès S1 ; demander l'appui des mentors du HCP ; utiliser les notes provinciales publiées."],
    ["Signal satellite trop bruité à l'échelle de la commune", "Moyenne", "Agréger par trimestre ; combiner avec bâti et Ookla ; présenter des intervalles de confiance."],
    ["Pas de bon « jumeau » pour Fnideq", "Faible à moyenne", "Élargir les donneurs hors région ; utiliser la DiD comme méthode de secours."],
    ["Scraping historique limité", "Élevée", "Le scraping sert à décrire la situation actuelle, pas à reconstruire le passé."],
    ["Manque de temps en fin de parcours", "Moyenne", "Gel des analyses le 1er décembre ; rapport rédigé au fil de l'eau."],
], [5.3 * cm, 2.6 * cm, CW - 7.9 * cm], head=RED)]))

# ---------- 9. Pitch ----------
s.append(PageBreak())
s += section("8", "Ce qu'on présentera le 14 décembre")
s.append(table([
    ["Minute", "Contenu du pitch", "Visuel"],
    ["0–1", "L'accroche : les porteuses de Bab Sebta, et ce qu'est devenue Fnideq.", "Photo libre de droits ou carte"],
    ["1–2", "La question et pourquoi les moyennes la cachent.", "Chronologie (figure 2)"],
    ["2–4", "Les données : HCP + satellite + web.", "Schéma de la chaîne (figure 3)"],
    ["4–7", "Les résultats : écart Fnideq réelle / synthétique, commune par commune.", "Graphique type figure 4 + carte"],
    ["7–9", "Ce que ça change pour les décideurs : où cibler, quoi évaluer.", "Tableau de bord en démo"],
    ["9–10", "Limites, réplicabilité (Nador, autres zones frontalières), conclusion.", "Slide de synthèse"],
], [1.8 * cm, 9.5 * cm, CW - 11.3 * cm]))
s.append(P("Qui pourrait utiliser nos résultats ?", h2))
s.append(table([
    ["Acteur", "Décision éclairée"],
    ["Préfecture de M'diq-Fnideq", "Cibler les quartiers et communes encore en décrochage."],
    ["Conseil régional TTA et son agence d'exécution des projets", "Prioriser les investissements de reconversion."],
    ["CRI Tanger-Tétouan-Al Hoceima, gestionnaire de la zone d'activités", "Évaluer l'effet de la zone et ajuster l'offre."],
    ["ANAPEC", "Orienter les programmes d'emploi, notamment pour les femmes."],
    ["Direction régionale du HCP", "Disposer d'un indicateur infra-annuel entre deux recensements."],
], [7 * cm, CW - 7 * cm], head=TEAL))

# ---------- Annexe A ----------
s.append(PageBreak())
s.append(P("ANNEXE A", kick)); s.append(P("Réponses au formulaire de candidature", h1))
s.append(P("Texte prêt à copier-coller. Thématique à cocher : <b>Économie territoriale en temps quasi réel</b>. "
           "Le champ « thématique autre » reste vide.", small))
form = [
    ("Titre de projet", "Fnideq après la contrebande : mesurer la reconversion économique d'un territoire frontalier par les données satellitaires"),
    ("Résumé du projet", "La fermeture du passage de Bab Sebta aux porteurs en 2019, puis de la frontière en 2020, a privé la préfecture de M'diq-Fnideq de sa principale activité économique informelle. La zone d'activités économiques de Fnideq, lancée en 2022, devait assurer la reconversion du territoire. Notre projet évalue cet effet en croisant les données officielles du HCP (RGPH 2014 et 2024, emploi, pauvreté multidimensionnelle communale) avec des sources non conventionnelles : luminosité nocturne mensuelle VIIRS (2014–2026), évolution du bâti par imagerie satellite et scraping d'annonces commerciales et d'emploi. Une méthode de contrôle synthétique construit une « Fnideq contrefactuelle » à partir de communes côtières comparables, afin d'isoler l'effet de la fermeture de celui du Covid. Livrables : un indicateur d'activité infra-annuel par commune, une mesure de l'écart à la trajectoire attendue et un tableau de bord d'aide à la décision."),
    ("Problématique / enjeu territorial", "Six ans après la fin de la contrebande, l'économie des communes littorales de la préfecture de M'diq-Fnideq (Fnideq, M'diq, Martil) s'est-elle reconvertie, ou a-t-elle durablement décroché ? Ce territoire frontalier a subi un choc unique au Maroc : la disparition brutale d'une économie informelle installée depuis des décennies. Ce choc reste invisible dans les moyennes nationales et régionales, tirées par la dynamique de Tanger et de Tanger Med. Les statistiques officielles, décennales ou provinciales, ne permettent pas de suivre cette transition en temps réel. Nous mesurons l'écart entre la trajectoire observée et celle attendue sans le choc, pour orienter les politiques de reconversion."),
    ("Sources de données officielles", "RGPH 2004, 2014 et 2024 (HCP) au niveau communal : population, âge, activité, chômage, habitat, utilisés comme points d'ancrage et variables de calibrage du contrôle synthétique. Cartographie de la pauvreté multidimensionnelle communale 2014 et 2024 : impact social du choc. Cartographie des établissements économiques 2023/2024 : structure du tissu économique post-contrebande. Comptes régionaux, emploi régional et IPC de Tétouan (DR HCP TTA) : validation de l'indicateur satellitaire."),
    ("Sources de données non conventionnelles", "Luminosité nocturne VIIRS mensuelle (NASA Black Marble, 2014–2026), agrégée par commune et corrigée du bruit et de la saisonnalité : proxy d'activité économique infra-annuelle. Imagerie Sentinel-2 et couches de bâti (GHSL, Google Open Buildings) : dynamique de construction autour de la zone d'activités de Fnideq. OpenStreetMap et scraping web (annonces de locaux commerciaux, offres d'emploi, commerces référencés) : signaux de recomposition de l'activité. Tuiles Ookla Open Data : proxy complémentaire de présence."),
    ("Démarche et outils", "(1) Collecte via Google Earth Engine, API et scraping ; (2) nettoyage, désaisonnalisation et agrégation communale des séries satellitaires ; (3) croisement avec les données HCP pour valider l'indicateur d'activité ; (4) estimation de l'effet du choc par contrôle synthétique et différence-de-différences sur un panel de communes côtières comparables, avec séparation de l'effet Covid ; (5) cartographie et tableau de bord interactif. Outils : Python (pandas, geopandas, rasterio, scikit-learn, statsmodels, pysyncon), Google Earth Engine, QGIS, Streamlit, dépôt Git documenté."),
    ("Valeur d'aide à la décision", "Utilisateurs : préfecture de M'diq-Fnideq, Conseil régional TTA et son agence d'exécution des projets, CRI Tanger-Tétouan-Al Hoceima, gestionnaire de la zone d'activités de Fnideq, ANAPEC et DR HCP. Décisions : ciblage des communes et quartiers en décrochage, évaluation de la zone d'activités, priorisation des programmes d'emploi. Livrables : indicateur d'activité mensuel par commune, carte de l'écart à la trajectoire attendue, tableau de bord réplicable à d'autres territoires frontaliers."),
    ("Complémentarité de l'équipe et disponibilité", "Zakariae Bouyaknifen (INSEA) : coordination, modélisation économétrique et inférence causale (contrôle synthétique, DiD). Adam Daoudi : traitement satellitaire et géomatique (Earth Engine, QGIS), construction de l'indicateur. Mouad Aoussar : collecte, scraping, ingénierie des données et tableau de bord. Les trois membres sont disponibles sur toute la durée du concours, du 2 novembre au 15 décembre 2026, y compris pour la finale du 14 décembre à Tanger."),
]
for k, v in form:
    s.append(KeepTogether([P(k, ParagraphStyle("fk", parent=h2, fontSize=9.8, spaceBefore=7, spaceAfter=3)),
                           callout([P(v, ParagraphStyle("fv", parent=box_t, fontSize=8.6, leading=12.6))], bg=LIGHT, bar=NAVY)]))
s.append(Spacer(1, 4))
s.append(P("<b>À vérifier par Adam et Mouad :</b> votre école et filière, à ajouter entre parenthèses dans le dernier champ.", small))

# ---------- Annexe B ----------
s.append(PageBreak())
s.append(P("ANNEXE B", kick)); s.append(P("Glossaire", h1))
s.append(table([
    ["Terme", "Définition simple"],
    ["HCP", "Haut-Commissariat au Plan : l'institut national de statistique du Maroc, organisateur du datathon."],
    ["RGPH", "Recensement général de la population et de l'habitat. Le dernier date de 2024, le précédent de 2014."],
    ["Données non conventionnelles", "Données qui ne viennent pas d'enquêtes officielles : satellite, web, téléphones, capteurs."],
    ["VIIRS / lumières nocturnes", "Capteur satellite qui mesure la lumière émise la nuit. Plus une zone est active économiquement, plus elle brille."],
    ["Sentinel-2", "Satellite européen gratuit qui photographie la Terre à 10 m de résolution tous les 5 jours."],
    ["Google Earth Engine (GEE)", "Plateforme gratuite pour traiter des images satellite dans le cloud, sans tout télécharger."],
    ["Contrôle synthétique", "Méthode qui construit un « jumeau » d'une zone à partir d'autres zones, pour estimer ce qui se serait passé sans un événement."],
    ["Différence-de-différences (DiD)", "Comparer l'évolution avant/après d'une zone touchée à celle d'une zone non touchée."],
    ["Test placebo", "Appliquer la méthode à des zones non touchées pour vérifier qu'on ne trouve pas d'effet « par hasard »."],
    ["Zone d'activités économiques de Fnideq", "Zone créée en 2022 pour accueillir commerçants et entrepôts, avec des avantages douaniers, afin de remplacer la contrebande."],
], [5 * cm, CW - 5 * cm]))
s.append(Spacer(1, 12))
s.append(P("Sources principales", h2))
for src in ["HCP, direction régionale Tanger-Tétouan-Al Hoceima : page du datathon et notes RGPH 2024 (hcp.ma/region-tanger).",
            "HCP, Cartographie de la pauvreté multidimensionnelle 2014–2024.",
            "Banque mondiale (M. Roberts, 2021), « Tracking Economic Activity in Response to the COVID-19 Crisis Using Nighttime Lights – The Case of Morocco ».",
            "Médias24 (2020), entretien avec A. R. Chami (CESE) sur la contrebande ; Finances News Hebdo, « Zone d'activités économiques de Fnideq : bon démarrage, mais… ».",
            "Hespress (2022), réouverture de Bab Sebta et fin de la contrebande."]:
    s.append(Paragraph(src, ParagraphStyle("src", parent=small, leftIndent=12, bulletIndent=2), bulletText="•"))

doc.build(s)
print("built")
