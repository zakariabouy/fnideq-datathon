<h1 align="center">Fnideq après la contrebande</h1>

<p align="center">
  <b>Mesurer la reconversion économique d'un territoire frontalier par les données satellitaires.</b>
</p>

<p align="center">
  Datathon Data-Territoires 2026 · HCP, direction régionale Tanger-Tétouan-Al Hoceima<br>
  Thématique 05, « Économie territoriale en temps quasi réel »
</p>

<p align="center">
  <a href="https://fnideq-apres-la-contrebande.vercel.app"><img alt="Présentation en ligne" src="https://img.shields.io/badge/Pr%C3%A9sentation_3D-en_ligne-000000?logo=vercel&logoColor=white"></a>
  <a href="https://fnideq-datathon.streamlit.app"><img alt="Tableau de bord" src="https://img.shields.io/badge/Tableau_de_bord-Streamlit-FF4B4B?logo=streamlit&logoColor=white"></a>
  <a href="reports/rapport_scientifique.pdf"><img alt="Rapport" src="https://img.shields.io/badge/Rapport-10_pages-1F4E79"></a>
  <a href="docs/DECISIONS.md"><img alt="Journal des décisions" src="https://img.shields.io/badge/D%C3%A9cisions-D1_%C3%A0_D87-2E7D32"></a>
  <img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white">
</p>

<p align="center">
  <a href="reports/rapport_scientifique.pdf"><b>Rapport (10 pages)</b></a> ·
  <a href="reports/slides_fnideq.pdf"><b>Slides (15)</b></a> ·
  <a href="https://fnideq-apres-la-contrebande.vercel.app"><b>Présentation en ligne</b></a> ·
  <a href="https://fnideq-datathon.streamlit.app"><b>Tableau de bord</b></a><br>
  <a href="data/processed/"><b>Dataset</b></a> et
  <a href="data/processed/DICTIONNAIRE.md"><b>dictionnaire</b></a> ·
  <a href="presentation/versions.html"><b>Récit 3D</b></a> ·
  <a href="docs/DECISIONS.md"><b>Journal des décisions</b></a>
</p>

---

## En une minute

**La question.** En octobre 2019, le Maroc ferme le passage des porteurs de Bab Sebta : Fnideq perd en quelques semaines la contrebande qui la faisait vivre depuis des décennies. Six ans plus tard, son économie s'est-elle reconvertie, ou a-t-elle durablement décroché ? Les moyennes régionales, tirées par Tanger, ne le disent pas, et le recensement n'a lieu que tous les dix ans.

**La méthode.** On suit l'activité de chaque commune, mois par mois, avec la lumière nocturne vue par satellite. On compare Fnideq à une « jumelle » : un mélange de 20 villes côtières non touchées, qui reproduit sa trajectoire d'avant le choc (contrôle synthétique). Le Covid touche aussi ces villes : il s'annule dans l'écart. Les données du HCP et une dizaine d'autres sources vérifient ensuite le résultat.

> [!IMPORTANT]
> **Le résultat.** Fnideq a décroché, et la zone d'activités ouverte en 2022 n'a pas refermé l'écart.

| | |
|---|---|
| **−42 %** | de lumière nocturne face à sa jumelle depuis fin 2019. Aucune des 20 villes comparables ne fait pire : **1ʳᵉ sur 21, p = 0,048**. |
| **26 octobre 2019** | date de la rupture, mesurée nuit par nuit, quelques semaines après la fermeture du passage (9 octobre). |
| **18,2 % → 34,5 %** | taux de chômage de Fnideq entre les recensements de 2014 et de 2024 : le plus élevé des 21 villes côtières comparables. |
| **13 % à 18 %** | d'activité en moins depuis fin 2019, une fois la lumière traduite en équivalent PIB ; **16 % à 35 %** depuis la réouverture de la frontière en mai 2022. |

![Fnideq face à sa jumelle sans le choc : la lumière observée décroche fin 2019 et l'écart ne se referme pas](reports/figures/02_controle_synthetique_fnideq_elargi.png)

*En haut, Fnideq (bleu) et sa jumelle sans le choc (tirets). En bas, son écart (bleu) face à celui des 20 villes de comparaison traitées à tort comme si elles avaient subi le choc (gris). Indice trimestriel de lumière NOAA VIIRS ; calculs de l'équipe (D15).*

## Les livrables

| Livrable | Où le trouver |
|---|---|
| Rapport final, 10 pages (D86, D87) | [reports/rapport_scientifique.pdf](reports/rapport_scientifique.pdf) ; source LaTeX dans [reports/rapport/](reports/rapport/) |
| Version PDF de secours de la présentation 3D (15 diapositives) | [reports/slides_fnideq.pdf](reports/slides_fnideq.pdf) |
| Présentation en ligne | [fnideq-apres-la-contrebande.vercel.app](https://fnideq-apres-la-contrebande.vercel.app) : le récit 3D du pitch, sans rien installer |
| Tableau de bord | En ligne : [fnideq-datathon.streamlit.app](https://fnideq-datathon.streamlit.app), en accès privé jusqu'au 13 décembre 2026. En local : `streamlit run app/tableau_de_bord.py` |
| Dataset final | [dataset_final_mensuel.csv](data/processed/dataset_final_mensuel.csv) : une ligne par commune et par mois, 2014-2026. [dataset_final_communes.csv](data/processed/dataset_final_communes.csv) : une ligne par commune |
| Dictionnaire des variables | [data/processed/DICTIONNAIRE.md](data/processed/DICTIONNAIRE.md) |
| Récit 3D du pitch | [presentation/versions.html](presentation/versions.html) : le récit complet et trois mises en image de la jumelle (voir [plus bas](#le-récit-3d-du-pitch)) |
| Code | [src/](src/), par étape : collecte, nettoyage, indicateur, inférence causale, figures |
| Choix méthodologiques | [docs/DECISIONS.md](docs/DECISIONS.md) : 87 décisions datées et justifiées (D1 à D87) |
| Figures | [reports/figures/](reports/figures/), toutes produites par les scripts de `src/` |

## Ce que montrent les données

Les quatre hypothèses ont été fixées au départ, dans le dossier de candidature.

| Hypothèse | Verdict | Ce qui l'établit |
|---|---|---|
| **H1.** Fnideq décroche après 2019 | **Confirmée** | Lumière −42 % depuis fin 2019, 1ʳᵉ sur 21 aux deux tests (p = 0,048). L'écart s'ouvre par paliers : −17 % avant le Covid, −29 % frontière fermée, −49 % depuis la réouverture |
| **H2.** Fnideq est plus touchée que M'diq et Martil | **Confirmée en partie** | Fnideq décroche la première et le plus fort. Lumière et dépôts fusionnés, face à 36 villes de tout le pays : Fnideq −22 %, M'diq −12 %, Martil −10 % depuis la réouverture |
| **H3.** La zone d'activités referme une partie de l'écart | **Seulement dans sa version la plus faible** | Les zones sont construites (ZAEF en 2021-2022, Haidara de 2022 à 2024), mais rien ne bouge autour d'elles, et l'écart de la ville se creuse |
| **H4.** Le choc se voit dans les indicateurs sociaux | **Dans l'emploi, pas dans la pauvreté** | Chômage +16 points en dix ans, actifs occupés −33 %. La pauvreté multidimensionnelle baisse presque comme ailleurs (−30 %, 8ᵉ sur 21) |

**Les habitants sont restés, c'est l'activité qui a baissé.** La population stagne (−0,2 % en dix ans), le bâti ne décroche pas (radar Sentinel-1, Dynamic World, Esri) et la présence mesurée par Ookla est stable (+1 %).

**Le résultat résiste aux contrôles.** Fnideq reste 1ʳᵉ sur 21 aux deux tests (p = 0,048) dans chacune de ces variantes :

| Contrôle | Ce qu'il vérifie | Écart depuis fin 2019 |
|---|---|---|
| Référence (D15) | 20 villes côtières, règle fixée d'avance | −42 % |
| Sans la bande de 2 km le long de la frontière (D22) | La lumière de Sebta déborde-t-elle ? | −46 % |
| Sans juin, puis sans l'été (D28) | Solstice, tourisme, opération Marhaba | −44 % et −45 % |
| Arrêt en septembre 2022 (D32) | Avant tout passage de l'éclairage public aux LED | −28 % |
| Traitement NASA Black Marble, masqué (D33, exploratoire) | Le résultat dépend-il du traitement NOAA ? | −34 % |
| Masque de pixels choisi par les données (D43) | Le résultat dépend-il du masque ? | −42 % |

**Le choc se voit aussi côté Sebta.** Le trafic de camions du port de Ceuta chute dès octobre 2019 (−24 % à −33 % sur un an de novembre à février, avant le Covid), quand Melilla et les ports espagnols progressent (D31).

## Les données croisées

| Type | Source | Ce qu'elle mesure |
|---|---|---|
| **Officielles (HCP)** | RGPH 2014 et 2024, cartographie de la pauvreté multidimensionnelle, comptes régionaux, cartographie des établissements économiques 2023 | Population, emploi, chômage et pauvreté par commune ; PIB par région |
| **Satellite** | Lumières nocturnes NOAA VIIRS et NASA Black Marble | L'activité éclairée, chaque mois et chaque nuit : le cœur de l'indicateur |
| | Radar Sentinel-1, bâti Dynamic World et Esri, indices Sentinel-2, NO₂ Sentinel-5P | La ville bâtie, les chantiers des zones d'activités, les camions sur les routes |
| **Bancaires** | Dépôts et crédits par localité, Bank Al-Maghrib | Une mesure en dirhams, sans lien avec l'éclairage |
| **Côté Sebta** | Puertos del Estado, Eurostat, INE, SEPE, Seguridad Social | Port, exportations, hôtels et emploi de Ceuta |
| **Autres** | Ookla, ONP, Wikimedia, OpenStreetMap | Présence, pêche, attention, cartographie |

Les villes de comparaison sont choisies par une règle, pas à la main : les 20 communes urbaines du littoral de même taille, hors des provinces frontières et de celle de Tétouan (D15). Le catalogue complet des sources, avec la raison de chaque choix, est dans [docs/SOURCES_DONNEES.md](docs/SOURCES_DONNEES.md).

## La méthode

1. **Un indice d'activité mensuel par commune.** On ne garde que les pixels éclairés au moins une année entre 2014 et 2024, pour retirer le bruit de fond. L'indice vaut 100 quand la lumière du mois est à son niveau habituel de 2014-2018 (D2, D7).
2. **Une validation face au recensement.** Entre 2014 et 2024, les communes qui gagnent le plus de ménages gagnent aussi le plus de lumière (corrélation de rang 0,49, p = 0,02 ; D10).
3. **Une jumelle par contrôle synthétique** (Abadie, Diamond et Hainmueller, 2010). Après octobre 2019, l'écart entre Fnideq et sa jumelle mesure l'effet du choc.
4. **Des placebos.** Chaque ville de comparaison est traitée à tort comme si elle avait subi le choc. Si l'écart de Fnideq est le plus grand des 21, la probabilité que ce soit le hasard est de 1/21 = 0,048. Un faux choc placé en 2017 vérifie que la méthode n'invente pas d'effet.
5. **Des méthodes de contrôle.** Une différence-de-différences (D17), une datation de la rupture nuit par nuit (D24), et un filtre de Kalman qui fusionne lumière et dépôts en un seul indice d'activité (D19).
6. **Une traduction en activité.** L'écart de lumière est converti en équivalent PIB avec l'élasticité de la Banque mondiale pour le Maroc (0,26 à 0,36 ; Roberts, 2021) et avec la nôtre, estimée sur les comptes régionaux du HCP (0,32 ; D40).

**Les règles sont fixées avant le calcul.** Chaque test a sa décision écrite et publiée sur GitHub avant d'être lancé. Les variantes ajoutées après avoir vu un résultat sont dites exploratoires. Tout est dans [docs/DECISIONS.md](docs/DECISIONS.md).

## Les limites, dites telles quelles

Le décrochage de Fnideq, sa date et sa significativité sont solides. Son ampleur exacte ne l'est pas.

- **Les LED.** Fnideq change son éclairage public en novembre 2022 (D20), et le capteur voit mal la lumière blanche des LED. Arrêtée avant, l'analyse donne déjà −28 %, 1ʳᵉ sur 21 (D32) : les LED ne peuvent gonfler que l'ampleur d'après 2022.
- **L'ampleur se lit en fourchette.** La lumière donne la direction mieux que l'ampleur. Les dépôts bancaires confirment la direction, de −8 % à −23 % selon les villes de comparaison (D16, D27).
- **La réplication à Melilla ne trouve rien.** Nador et Beni Ansar suivent leur jumelle (D26). Le résultat est propre à Fnideq ; sa validité pour d'autres frontières n'est pas démontrée.
- **Un engagement n'a pas pu être tenu.** Le scraping d'annonces annoncé dans la candidature est interdit par les conditions des sites (D36). On l'a remplacé par Ookla.
- **Le contour de la zone de Haidara n'est pas validé** sur le terrain (D50).

La liste complète est dans la section 5 du [rapport](reports/rapport_scientifique.pdf).

## Reproduire le résultat principal en cinq minutes

Aucun compte n'est nécessaire : les séries de lumière sont dans le dépôt. Sous Windows (PowerShell), avec Python 3.13 :

```powershell
git clone https://github.com/zakariabouy/fnideq-datathon.git
cd fnideq-datathon
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.causal.controle_synthetique --donneuses elargies
```

Sous Mac ou Linux, remplacer les lignes 3 et 4 par `python3.13 -m venv .venv` et `source .venv/bin/activate`.

La commande refait le contrôle synthétique et ses 20 placebos, en cinq minutes environ. Elle affiche le rang de Fnideq (1 sur 21 aux deux tests, p = 0,048) et l'écart par phase, puis réécrit la figure ci-dessus et les tables `reports/tables/sc_*_elargi.csv`. Les écarts peuvent varier de quelques dixièmes de point selon la version des bibliothèques ; le rang ne change pas.

**Tout refaire, de la collecte aux slides :** [docs/REPRODUIRE.md](docs/REPRODUIRE.md) détaille les 45 étapes, avec leurs commandes, leurs sorties et leur durée. Les extractions satellite demandent un projet Google Earth Engine, gratuit pour l'usage académique.

**Vérifier l'intégrité du dépôt :** `python -m src.verifier` contrôle les empreintes SHA-256 des données ([data/MANIFEST.md](data/MANIFEST.md)), le dictionnaire, les figures et le journal des décisions. GitHub relance cette vérification sur chaque Pull Request.

## Le tableau de bord

[fnideq-datathon.streamlit.app](https://fnideq-datathon.streamlit.app) suit Fnideq, M'diq et Martil en temps quasi réel. Jusqu'au 13 décembre 2026, la version en ligne demande une invitation ; la version locale ci-dessous est identique. Il ne recalcule rien : il lit les tables du dépôt, et chaque chiffre affiché renvoie à sa décision. Sept pages : vue d'ensemble, lumière mois par mois, Fnideq face à sa jumelle, suivi par le filtre de Kalman, autres sources, cartes, méthode et limites.

En local, il n'a besoin que de quatre bibliothèques :

```powershell
pip install -r app/requirements.txt
streamlit run app/tableau_de_bord.py
```

## Le récit 3D du pitch

Une maquette 3D de Fnideq, éclairée par les données du dépôt, raconte le choc en images. Elle est en ligne : <https://fnideq-apres-la-contrebande.vercel.app>. Pour la lancer depuis le dépôt : le navigateur bloque la lecture des données d'une page ouverte directement depuis le disque : il faut un serveur local.

```powershell
cd presentation
python -m http.server 8766
```

Puis ouvrir <http://127.0.0.1:8766/versions.html> : le sommaire donne accès au récit complet, aux trois mises en image de la jumelle et à quatre scènes pour lire le résultat : grille mois par mois, villes de la jumelle, niveaux de confiance, limites (D61, D68 à D71).

## Structure du dépôt

```
config/            communes traitées, donneuses et exclues
data/raw/          données brutes, jamais modifiées
data/processed/    séries propres, dataset final et dictionnaire des variables
data/MANIFEST.md   source, script et empreinte SHA-256 de chaque fichier
src/collect/       collecte : Earth Engine, HCP, Bank Al-Maghrib, sources espagnoles…
src/clean/         nettoyage et dataset final
src/indicator/     indice d'activité, filtre de Kalman, validation
src/causal/        contrôle synthétique, différence-de-différences, placebos
src/viz/           figures, cartes, slides
app/               tableau de bord Streamlit
presentation/      récit 3D du pitch
reports/           rapport, slides, figures et tables de résultats
docs/              journal des décisions, guide, sources, étapes de reproduction
```

Pour aller plus loin : [docs/GUIDE_PROJET.md](docs/GUIDE_PROJET.md) explique le projet simplement, et [CONTRIBUTING.md](CONTRIBUTING.md) décrit les règles de travail de l'équipe.

## L'équipe

| Membre | Rôle |
|---|---|
| **Zakariae Bouyaknifen** (INSEA) | Coordination, modélisation causale, rapport et pitch |
| **Adam Daoudi** | Satellite et géomatique, cartes, récit 3D |
| **Mouad Aoussar** | Collecte des données, pipeline, tableau de bord |

## Sources

**Données.** HCP (RGPH 2014 et 2024, cartographie de la pauvreté multidimensionnelle, comptes régionaux, cartographie des établissements économiques) ; NOAA VIIRS DNB, composites mensuels `VCMSLCFG`, via Google Earth Engine, et NASA Black Marble (VNP46) ; Sentinel-1, Sentinel-2 et Sentinel-5P (Copernicus) ; Dynamic World (Google) et Esri Land Cover ; Bank Al-Maghrib, répartition des dépôts et des crédits par localité ; Puertos del Estado, Eurostat (Comext), INE, SEPE et Seguridad Social ; Ookla Open Data ; ONP ; Wikimedia ; OpenStreetMap ; GADM 4.1 pour les limites communales, en usage académique. Chaque fichier a sa source exacte dans [data/MANIFEST.md](data/MANIFEST.md) ; ces données restent soumises à la licence de leur producteur.

**Références.**
- Roberts, M. (2021), *Tracking Economic Activity in Response to the COVID-19 Crisis Using Nighttime Lights – The Case of Morocco*, Banque mondiale, Policy Research Working Paper 9538.
- Abadie, A., Diamond, A. et Hainmueller, J. (2010), « Synthetic Control Methods for Comparative Case Studies », *Journal of the American Statistical Association*, 105(490).

Les références de presse de la chronologie sont dans le [rapport](reports/rapport_scientifique.pdf), section 1 et références.
