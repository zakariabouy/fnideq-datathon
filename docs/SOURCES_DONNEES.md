# Catalogue des sources de données

Version du 28/11/2026. Elle remplace celle du 23/11/2026.

Ce document liste toutes les sources envisagées pour mesurer l'économie de Fnideq, M'diq et Martil avant et après la fin de la contrebande (octobre 2019). Pour chacune, il dit ce qu'elle mesure, si on l'utilise, et pourquoi.

Les vérifications détaillées et les liens sont dans [Sources de données activité Fnideq.md](Sources%20de%20donn%C3%A9es%20activit%C3%A9%20Fnideq.md), le rapport de recherche du 28/11/2026. Les choix déjà faits sont justifiés dans [DECISIONS.md](DECISIONS.md).

---

## 1. Comment on juge une source

### Les trois critères

Une source ne peut **mesurer l'effet du choc** que si elle remplit les trois critères suivants :

1. **Avant et après.** Elle couvre l'avant-choc, dès 2014-2017, et l'après, 2020-2025. Sans avant-choc, impossible de construire la « jumelle » de Fnideq : on ne sait pas comment Fnideq évoluait avant.
2. **Les communes de comparaison.** Elle existe aussi, à l'identique, pour les donneuses. Une donnée sur Fnideq seule ne dit pas ce qui se serait passé sans le choc.
3. **Le niveau local.** Elle descend au moins à la préfecture, idéalement à la commune, et elle est au moins annuelle (idéalement mensuelle).
   - Une donnée régionale noie Fnideq dans Tanger et Tanger Med. C'est précisément le défaut des moyennes que critique notre problématique.

### Les quatre rôles

Une source qui échoue à un critère peut quand même servir à autre chose. On distingue quatre rôles :

| Rôle | Ce qu'il faut | Exemple |
|---|---|---|
| **A. Mesurer l'effet** (contrôle synthétique, DiD) | Les trois critères | Lumières VIIRS, dépôts bancaires |
| **B. Dater et dimensionner le choc** | Une série sur le territoire traité ou sur Sebta, avant et après | Trafic mensuel du port de Ceuta |
| **C. Valider ou expliquer** | Une ou deux dates, ou un territoire proche | RGPH 2014 et 2024, pauvreté |
| **D. Décrire la situation actuelle** (tableau de bord) | Une photo récente suffit | Annonces en ligne, Ookla |

### Légende

- ✅ **Utilisée** : déjà dans le repo, avec la décision qui la justifie.
- 🔜 **À exploiter** : elle a un rôle, la tâche est dans le plan (`CLAUDE.md`, §9).
- ❌ **Écartée** : la raison est donnée.
- ❓ **À vérifier** : son existence ou son contenu n'est pas confirmé.

---

## 2. Ce qu'il faut retenir

- **Deux sources seulement passent les trois critères au niveau de la commune, chaque mois :**
  - **les lumières nocturnes VIIRS**, archivées depuis 2012 ;
  - **les dépôts et crédits bancaires de Bank Al-Maghrib**, publiés par localité depuis 2014.

  Ce sont nos deux indicateurs d'effet (D7, D8, D15, D16).
- **Les satellites de bâti (Dynamic World, Esri, Sentinel-1) passent aussi les critères.** Mais ils mesurent un stock : la fin de la contrebande ne détruit pas de bâtiments. Ils servent surtout pour H3 (construction autour des zones d'activités) et comme contrôle.
- **Les données « en temps réel » à la mode commencent trop tard.** Mobilité Google et Meta, Ookla, réseaux sociaux : elles naissent en 2019-2020, après le choc ou presque. Ce n'est pas un défaut de notre projet, c'est une limite de ces données pour mesurer un choc de 2019. Ce constat est un résultat à présenter au jury.
- **Côté Sebta, le choc se voit dans les flux de marchandises, pas dans l'emploi :** le port (D31) et les exportations espagnoles vers Ceuta (D54) chutent dès la fin de 2019 ; les hôtels (D48) et l'emploi (D53) de Ceuta ne décrochent pas.
- **Les statistiques marocaines fondent souvent M'diq-Fnideq dans Tétouan ou dans la région** : OMPIC, CNSS, comptes régionaux, finances locales. Bank Al-Maghrib est l'exception, et c'est pour cela qu'elle est précieuse.

---

## 3. Satellite

| Source | Mesure | Période | Niveau | Rôle | Statut et raison |
|---|---|---|---|---|---|
| **VIIRS mensuel NOAA** (`NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG`) | Lumière nocturne | 2014-01 → 2026-09 | Pixel ≈ 460 m, somme par commune | A | ✅ Indicateur principal (D1, D2, D7). Limite : passage possible aux LED, que le capteur voit mal. |
| **Black Marble mensuel NASA** (VNP46A3) | Lumière nocturne, traitement NASA indépendant | 2014-01 → 2026-07 | ≈ 460 m | A (robustesse) | ✅ D14. **Même capteur que NOAA : ne lève pas le doute sur les LED.** |
| **Black Marble quotidien** (`NASA/VIIRS/002/VNP46A2`) | Lumière nuit par nuit | 2012 → | ≈ 500 m | B | ✅ D24 : la lumière de Fnideq décroche le 26 octobre 2019 (intervalle à 90 % : 25 septembre - 12 décembre), pas fin août. |
| **Dynamic World** (`GOOGLE/DYNAMICWORLD/V1`) | Probabilité « bâti », à chaque passage de Sentinel-2 | 2015-07 → 2026-10 | 10 m | A, C (H3) | ✅ D12, D21 : pas de rupture du bâti de Fnideq en 2019 (−11 %, 2ᵉ sur 20, p = 0,10) ; zones construites, rien autour. Le mode annuel de Dynamic World dépasse la mémoire d'Earth Engine pour un masque national (D43). |
| **Esri / Impact Observatory LULC v3** (`projects/sat-io/open-datasets/landcover/ESRI_Global-LULC_10m_TS`) | Classe « bâti », annuelle | 2017 → 2025 | 10 m | C (robustesse du bâti) | ✅ D44 : −10 %, 2ᵉ sur 21 (p = 0,095), comme Dynamic World. Sert aussi à valider le contour de Haidara (D50) et au masque de bâti (D43). |
| **Sentinel-1 GRD** (`COPERNICUS/S1_GRD`) | Rétrodiffusion radar des surfaces bâties | 2014-10 → | 10 m, tous les 6 jours | A, C | ✅ D35 : pas de décrochage du bâti de Fnideq (−4 %, 8ᵉ sur 20) ; ZAEF construite en 2021-2022, Haidara de 2022 à 2024. |
| **Sentinel-2 L2A** (`COPERNICUS/S2_SR_HARMONIZED`) | Indices maison : bâti (NDBI), sol nu (BSI), chantiers | 2017-04 → | 10-20 m | C (H3) | ✅ D45 : la ZAEF perd son cycle saisonnier en 2021 (terrain recouvert), Haidara en 2025 ; rien autour. |
| **Camions détectés sur Sentinel-2** (Fisser et al., 2022, code S2TD) | Camions en mouvement sur les routes | 2015 → | Axe routier | A, B | ✅ D51 : forêt réentraînée sur les données des auteurs (84,6 % de pixels de validation bien classés) ; Fnideq −14 % de camions depuis la réouverture, 7ᵉ sur 19 (p = 0,37) : pas de baisse détectable. Valide en relatif seulement (r = 0,82 en Allemagne, F1 de 0,36 au Kenya). |
| **TROPOMI NO₂** (`COPERNICUS/S5P/OFFL/L3_NO2`) | Pollution liée au trafic et à l'industrie | 2018-06 → | Pixel natif de plusieurs km | C | ✅ D42, par commune : pas de différence à Fnideq (−1 % depuis la réouverture, 11ᵉ sur 21). Une seule année avant le choc ; pixel de 5,5 × 3,5 km. |
| OMI NO₂ | Pollution | 2004 → | 0,25° (≈ 25 km) | — | ❌ Une seule cellule pour Fnideq, M'diq, Martil, Tétouan et Sebta (critère 3). |
| GHSL Built-S | Surface bâtie | Pas de 5 ans | 100 m | C | ❌ Pas annuel ; 2020 et 2025 sont modélisés. Contexte seulement. |
| WSF Evolution ; GAIA | Extension du bâti | jusqu'en 2015 ; jusqu'en 2018 | 30 m | — | ❌ S'arrêtent avant le choc (critère 1). Pré-tendance seulement. |
| Google Open Buildings Temporal | Bâtiments et hauteurs, chaque année | 2016 → 2023 | 4 m | — | ❌ **Ne couvre pas le Maroc** (testé le 23/11/2026, D12). |
| ESA WorldCover | Occupation du sol | 2020, 2021 | 10 m | — | ❌ Rien avant le choc (critère 1). |
| Global Fishing Watch, détections radar | Navires | 2017 → | — | — | ❌ Exclut le premier kilomètre au large du rivage, donc les ports de M'diq et Fnideq. |
| Global Fishing Watch, AIS | Navires équipés d'AIS | 2012 → | Port | C | ❓ La petite pêche est rarement équipée d'AIS : à tester sur M'diq. |
| Planet NICFI | Images à 5 m | 2015 → | — | — | ❌ Programme réservé aux tropiques. |
| Images très haute résolution (Maxar, Pléiades) | Véhicules, parkings, chantiers | — | < 1 m | B | ❌ Payantes. |
| WorldPop ; LandScan | Population modélisée | 2015 → ; 2000 → 2023 | 100 m ; 1 km | C | ❌ Construits en partie à partir du bâti et des recensements : les utiliser comme résultat serait circulaire. Dénominateur seulement. |
| Meta Relative Wealth Index | Richesse relative | Une date (vers 2021) | 2,4 km | C | ✅ D55 : trop imprécis à l'échelle de nos communes (Spearman −0,15 avec la pauvreté du HCP, erreur d'environ 0,55). |

---

## 4. Big data administratif et statistiques officielles marocaines

| Source | Mesure | Période | Niveau | Rôle | Statut et raison |
|---|---|---|---|---|---|
| **Bank Al-Maghrib, guichets, dépôts et crédits par localité** | Dépôts et crédits bancaires, en DH | 2014-01 → 2026-06, sans 2015 | Localité ; Fnideq, M'diq, Martil séparées | A | ✅ **Deuxième indicateur, sans lumière** (D16). Limites : dépôts comptés à l'agence, dépôts des MRE, crédits comptés au lieu de décaissement. |
| **Bank Al-Maghrib, comptes de dépôt par localité** | Nombre et montant des comptes, résidents, MRE et autres non-résidents | 2005 → 2024, annuel | Localité | A, C | ✅ D47 : dépôts des résidents de Fnideq −23 %, 1ʳᵉ sur 16 (p = 0,0625) ; la part des MRE y reste stable : la baisse ne vient pas d'eux. |
| **HCP, RGPH 2014 et 2024** | Population, ménages | 2 dates | Commune | C | ✅ Validation des lumières (D9, D10), H4. |
| **HCP, pauvreté multidimensionnelle 2014 et 2024** | Pauvreté, vulnérabilité | 2 dates | Commune | C | ✅ D9, D23 : la pauvreté de Fnideq baisse presque comme ailleurs (8ᵉ sur 21) ; H4 non confirmée par cet indicateur. |
| **HCP, RGPH 2014 et 2024, emploi et chômage par commune** | Activité, chômage | 2014, 2024 | Commune (région TTA) | C (H4) | ✅ Reçu du HCP le 01/12/2026. D62 : chômage de Fnideq +16 points (18,2 % → 34,5 %), emploi −33 % face aux municipalités de la région, 1ʳᵉ sur 12 pour les deux (p = 0,083, exploratoire). D64 : le RGPH 2024 national est en ligne (hcp.ma/file/242671) ; chômage de Fnideq 34,5 %, 1ʳᵉ sur 21 villes côtières (p = 0,048). Le RGPH 2014 par commune hors région TTA n'est pas publié sous forme exploitable. |
| **HCP, cartographie des établissements économiques 2023/2024 (CEE)** | Établissements, emplois permanents, secteur, date de création | 2023 | Commune (tout le pays) | C (H3) | ✅ Reçu du HCP le 01/12/2026. D63 : à Fnideq, beaucoup de petits établissements, d'abord commerciaux (1ʳᵉ sur 23), peu d'emplois (16ᵉ) ; créations depuis 2020 à la médiane. |
| HCP, IPC par ville (Tétouan) | Prix à la consommation, par produit | Base 2017 publiée depuis 2020 ; base 2006 depuis 2007 | Ville (Tétouan) | A (test de prix), C | 🔜 Reçu du HCP le 01/12/2026 : Tétouan seule, par produit, de janvier 2017 à décembre 2019. Deux mois seulement après le choc et aucune autre ville : le test de prix prévu n'est pas faisable tel quel. |
| HCP, annuaires statistiques régionaux | Eau, électricité, transports… | Éditions 2014 → 2020 | Province ; eau et électricité pour toute la zone d'Amendis Tétouan seulement | C | ❌ Rien après 2019, et Fnideq n'est pas séparée de Tétouan (lu le 28/11/2026). |
| **HCP, comptes régionaux** | PIB par région, en volume | Annuel, 2015 → 2024 | Région | C (calibrage) | ✅ D40 : ne mesurent pas le choc (critère 3), mais donnent notre élasticité du PIB à la lumière (0,32, comme la Banque mondiale). |
| HCP, monographie de M'diq-Fnideq | Portrait de la préfecture | 2018 seulement | Préfecture | C | ❌ Une édition, avant le choc. Contexte. |
| ONP, pêche commercialisée par port | Tonnage, valeur | 2001 → 2025, annuel | Port ; M'diq et Fnideq séparés | C (placebo sectoriel) | ✅ D49 : le placebo passe ; M'diq −31 % en valeur face à 49 ports, 8ᵉ sur 50 (p = 0,16). |
| Observatoire du tourisme, tableau de bord | Arrivées, nuitées | ❓ | ❓ (délégation ?) | A ou C (H2) | ❌ D66 non fait : compte créé le 01/12, mais le tableau de bord ne donne les nuitées que par région (2019, 2023-2026), pas par destination. Le jeu de data.gov.ma s'arrête en 2020 et n'a pas Tétouan. |
| Indice des prix immobiliers (BAM et ANCFCC) | Prix immobiliers | Trimestriel | 10 villes | — | ❌ Ni Tétouan, ni M'diq, ni Martil. |
| OMPIC, créations d'entreprises | Nouvelles entreprises | Mensuel | Registre du commerce | — | ❌ M'diq et Fnideq sont rattachées au registre de Tétouan (critère 3). |
| CNSS, affiliés | Entreprises, salariés déclarés | 2018, 2023 | Agence (Tétouan) | — | ❌ Agence de Tétouan ; rupture de série avec l'extension de l'assurance maladie (critères 1 et 3). |
| ANAPEC, DGI, TGR (finances locales), ciment | Emploi, impôts, recettes communales, construction | — | National ou régional | — | ❌ Rien d'ouvert par commune. |
| ADII (douane), Office des changes | Saisies, commerce par bureau | Ponctuel | — | B (contexte) | ❌ Pas de série publique. Les chiffres de presse (recettes, zone d'activités) servent de contexte pour H3. |
| Électricité et eau par commune (Amendis, ONEE) | Consommation | — | — | A (test LED) | ❓ Pas publiques par commune. Distributeur : la SRM Tanger-Tétouan-Al Hoceima depuis le 1er septembre 2025 (après Amendis). Demandé au HCP par e-mail le 30/11 pour orienter la demande. |
| Permis de construire, immatriculations, comptages routiers, carburants | Construction, véhicules, trafic | — | — | — | ❌ Aucune série ouverte trouvée par commune. |

---

## 5. Côté Sebta (données espagnoles et européennes)

Ces séries ne servent pas de témoin, puisqu'elles ne portent que sur le territoire touché. Elles **prouvent, datent et dimensionnent** le choc (rôle B).

| Source | Mesure | Période | Rôle | Statut et raison |
|---|---|---|---|---|
| **Puertos del Estado, statistique mensuelle** | Trafic du port de Ceuta : marchandise générale, camions roulants (Ro-Ro), passagers, voitures | 2006 → 2026, mensuel | B | ✅ D31 : le Ro-Ro de Ceuta chute dès octobre 2019 (−24 % à −33 % sur un an de novembre à février), sans reprise après 2022. |
| **INE, enquête hôtelière de Ceuta** (tableau 2074) | Voyageurs, nuitées | 1999 → 2026, mensuel | B, C | ✅ D48 : pas de décrochage net des hôtels de Ceuta après la fin des porteurs (−7 %, 4ᵉ sur 51). |
| SEPE et Seguridad Social, Ceuta | Chômage, affiliés, dont étrangers et transfrontaliers | 2005 → 2026, mensuel | B, C | ✅ D53 : pas de décrochage net de l'emploi de Ceuta après la fin des porteurs (chômage +2,5 %, 7ᵉ sur 51 ; affiliés −0,9 %, 9ᵉ). Les porteurs n'y figuraient pas. |
| Eurostat Comext, partenaire Ceuta (XC) | Commerce de l'UE vers Ceuta | Mensuel | B | ✅ D54 : exportations de l'Espagne vers Ceuta −33 % de novembre 2019 à février 2020 face à 69 pays, 5ᵉ sur 70 (p = 0,071). |
| DataComex, province de Ceuta | Commerce déclaré | Mensuel | B | ❓ La contrebande n'était pas déclarée : intérêt limité. |
| IPSI de Ceuta (taxe à l'importation) | Proxy fiscal des marchandises entrées | Annuel (budgets) | B | ❌ Pas de série ouverte ; chiffres de presse seulement (−21,8 % en janvier-août 2018). |
| Passages au Tarajal (personnes, porteuses, véhicules) | Le flux lui-même | — | B | ❌ Aucune série ouverte. Seulement des estimations de presse et d'ONG, très dispersées. |
| Chronologie officielle | Dates : 9/10/2019, 13 ou 14/03/2020, 17/05/2022 | — | B | ✅ Sourcée (D5, D15) : Arnet Rodríguez (2024), BOE, La Moncloa. |
| Opération Marhaba | Passagers des MRE, chaque été | Annuel | C | ❌ Totaux nationaux, sans détail pour Bab Sebta. |
| Données équivalentes pour Melilla | Port, hôtels, emploi | Mensuel | A (réplication) | ✅ D26 : la méthode ne détecte pas de décrochage comparable à Nador et à Beni Ansar ; la validité externe n'est pas démontrée. |

---

## 6. Web scraping, réseaux sociaux et attention en ligne

| Source | Mesure | Période | Rôle | Statut et raison |
|---|---|---|---|---|
| **Annonces en ligne** (Avito : locaux commerciaux à louer ; Rekrute, Emploi.ma : offres d'emploi) | Vacance commerciale, offres d'emploi | Aujourd'hui seulement | D | ❌ D36 : promis dans la candidature, non fait. Les conditions d'Avito et de Mubawab interdisent l'extraction, Rekrute l'interdit dans son `robots.txt`, Emploi.ma bloque les robots. |
| Archives des annonces (Wayback Machine) | Nombre d'annonces par ville dans le passé | Captures irrégulières | A ou B | ❌ D56 : 15 captures valides de la page d'Avito pour Fnideq, de mars 2015 à juillet 2017, puis des redirections ; les pages archivées restent celles d'Avito, dont les conditions interdisent l'extraction (D36). |
| Facebook, Instagram, X, TikTok | Publications, commerces actifs | — | — | ❌ API fermées ou payantes, rien par commune. |
| Google Trends | Intérêt de recherche | 2004 → | — | ❌ Niveau régional au mieux (critère 3). Peut illustrer l'attention portée à « Bab Sebta ». |
| Consultations Wikipédia (API Wikimedia) | Attention portée aux pages « Fnideq », « M'diq » | 2015 → , quotidien | D | ✅ D46 : la fin de la contrebande n'attire pas l'attention ; Fnideq est regardée lors des crises (mai 2021, été 2026). |
| GDELT 2.0 | Articles de presse géolocalisés, tonalité | 2015-02 → | C | ❌ pour l'effet : mesure l'attention médiatique. Peut dater les événements dans le récit. |
| ACLED | Manifestations et émeutes géolocalisées | ❓ | C (H4) | ❌ D65 non fait : avec le compte gratuit (créé le 01/12), seules les données agrégées par région et par semaine sont téléchargeables ; les préfectures demandent une licence payante. |

---

## 7. Mobilité et capteurs

| Source | Mesure | Période | Rôle | Statut et raison |
|---|---|---|---|---|
| Ookla Open Data | Débits internet, nombre d'appareils | 2019T1 → , trimestriel | D | ✅ D37 : pas de baisse de présence à Fnideq depuis la réouverture (+1 %, 11ᵉ sur 18). Trois trimestres seulement avant le choc. |
| Google Community Mobility Reports | Fréquentation des commerces, du travail… | 02/2020 → 10/2022 | — | ❌ Après le choc, et au niveau régional. |
| Meta Movement Range ; Apple Mobility | Déplacements | 2020 → 2022 | — | ❌ Années Covid seulement. |
| Données des opérateurs télécoms | Présence, appels | — | A | ❌ Confidentielles (accord de l'ANRT nécessaire). |
| Paiements par carte (CMI) | Consommation | — | A | ❌ Non publiques. |
| Capteurs publics (qualité de l'air, comptages) | Trafic, pollution | — | — | ❌ Aucun réseau public local trouvé à Fnideq. Les satellites jouent ce rôle. |

---

## 8. Crowdsourcing

| Source | Mesure | Période | Rôle | Statut et raison |
|---|---|---|---|---|
| **OpenStreetMap** | Contours, commerces, routes | — | C | ✅ Contour de la zone d'activités (D13). |
| Historique d'OpenStreetMap (API ohsome) | Nombre de commerces cartographiés, date par date | 2007 → | D | ✅ D52 fait par l'historique d'Overpass (ohsome indisponible les 29 et 30/11) : la carte de Fnideq s'enrichit comme celle des donneuses (bâtiments +516 %, 8ᵉ sur 18 ; commerces +113 %, 9ᵉ sur 19). Mesure surtout l'effort des cartographes bénévoles. |
| Mapillary (photos de rue) | Devantures, commerces fermés | Irrégulier | D | ❓ Couverture de Fnideq à vérifier. |

---

## 9. Ce qui manque, à signaler aux décideurs

Ces trous expliquent pourquoi une banque centrale et des satellites mesurent mieux ce choc que les statistiques d'emploi. C'est une recommandation à porter dans le rapport et le pitch :
- aucune série ouverte ne compte les passages au Tarajal ;
- aucune série de prix par ville n'est en ligne avant 2020 ;
- aucune donnée d'emploi formel n'est publiée par commune ;
- l'électricité et l'eau ne sont publiées que pour la zone d'Amendis, sans détail par commune ;
- les principales bases marocaines confondent M'diq-Fnideq avec Tétouan.
