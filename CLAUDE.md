# CLAUDE.md : Datathon Data-Territoires 2026, projet « Fnideq après la contrebande »

Ce fichier donne à Claude Code tout le contexte du projet. Lis-le en entier avant toute action.
Les documents de référence sont dans `docs/` :
- `Datathon_Fnideq_dossier_equipe.pdf` : dossier projet complet de 14 pages, la référence principale.
- `poster_datathon.pdf` : l'affiche officielle du concours.

---

## 1. Qui je suis et comment travailler avec moi

- **Zakariae Bouyaknifen (ALTIDORE)**, élève ingénieur en Data Science à l'INSEA (Rabat), promotion 2024–2027. J'ai fait la prépa MP.
- Je vise un poste en finance quantitative ou en conseil data et IA. J'ai déjà construit un « fear index » pour le marché MASI pendant un stage chez Ecofinance Analytics.
- Je maîtrise Python, R, l'économétrie (MCO, tests) et les GLM. La géomatique et la télédétection sont plus nouvelles pour moi : explique les choix dans ces domaines.
- **Style attendu :** réponses concises et directes. Je veux des livrables prêts à l'emploi : du code qui tourne, des textes à coller tels quels. Pas de longues questions préalables : fais un choix raisonnable et signale-le.
- **Langues :** je te parle en français ou en anglais. Tous les livrables du concours (rapport, slides, tableau de bord, README) sont **en français**.
- **Ma machine :** Windows 11. J'ai deux PC portables, un ASUS ROG Zephyrus G16 et un MSI Cyborg 15. Les commandes doivent marcher sous Windows (PowerShell) ou proposer une alternative.

## 2. Le concours

- **Organisateurs :** le Haut-Commissariat au Plan (HCP), direction régionale Tanger-Tétouan-Al Hoceima (TTA), et ses partenaires. Contact : forumdata@hcp.ma.
- **Principe :** croiser les données officielles du HCP avec au moins une source **non conventionnelle** (satellite, web scraping, mobilité…) pour éclairer une question territoriale de la région TTA.
- **Calendrier :**

  | Étape | Date |
  |---|---|
  | Candidature (faite) | 30 oct. 2026 |
  | Lancement | 2 nov. 2026 |
  | Mi-parcours | 23 nov. 2026 |
  | Dépôt des livrables | 4 déc. 2026 |
  | Finale (pitch de 10 min, FST Tanger) | 14 déc. 2026 |
  | Remise des prix | 15 déc. 2026 |

- **Livrables :**
  - un dataset propre avec son dictionnaire des variables ;
  - le code documenté sur Git ;
  - un rapport de 5 à 10 pages ;
  - des slides ;
  - un pitch de 10 minutes.
- **Ce que le jury valorise :**
  - une question territoriale précise ;
  - un constat qui va au-delà de la moyenne nationale ;
  - un vrai croisement entre données officielles et non conventionnelles ;
  - une utilité pour les décideurs ;
  - un travail reproductible.

## 3. L'équipe

| Membre | Rôle | Garant de |
|---|---|---|
| Zakariae Bouyaknifen (INSEA) | Coordination, modélisation causale (contrôle synthétique, DiD, placebos), rapport et pitch | Résultats causaux et rapport |
| Adam Daoudi | Satellite et géomatique (Google Earth Engine, VIIRS, Sentinel, QGIS) | Indicateur d'activité et cartes |
| Mouad Aoussar | Collecte HCP, scraping, OSM, pipeline de données, repo Git, tableau de bord Streamlit | Dataset, tableau de bord et Git |

## 4. Le projet

**Titre :** *Fnideq après la contrebande : mesurer la reconversion économique d'un territoire frontalier par les données satellitaires.*
**Thématique officielle :** 05, « Économie territoriale en temps quasi réel ».

**Question centrale :** six ans après la fin de la contrebande avec Sebta, l'économie des communes littorales de la préfecture de M'diq-Fnideq (Fnideq, M'diq, Martil) s'est-elle reconvertie ? Ou a-t-elle durablement décroché par rapport à des communes comparables ?

**Chronologie du choc :**
- **2019 :** fermeture du couloir des porteurs à Bab Sebta, fin de la contrebande dite « vivrière ».
- **2020 :** Covid et fermeture totale de la frontière.
- **12 février 2022 :** la zone d'activités économiques de Fnideq (ZAEF) accueille ses 53 premiers commerçants ; 10 ha et 76 entrepôts en première phase. La douane (ADII) date d'avril 2022 le démarrage de ses opérations, la date du dossier (D39).
- **17 mai 2022 :** réouverture de la frontière aux personnes, sans les marchandises ni la contrebande (D39).
- **RGPH 2014 et 2024 :** les mesures officielles avant et après le choc.

**Hypothèses :**
- **H1, décrochage :** après 2019, l'activité de Fnideq passe sous sa trajectoire contrefactuelle.
- **H2, hétérogénéité :** Fnideq est la plus touchée ; M'diq et Martil, plus touristiques, le sont moins.
- **H3, reconversion partielle :** la zone d'activités de 2022 n'a refermé qu'une partie de l'écart.
- **H4, impact social :** le choc est visible dans la pauvreté multidimensionnelle et l'emploi entre 2014 et 2024.

**Périmètre :**
- **Communes traitées :** Fnideq, M'diq et Martil. On ajoute Belyounech et Alliyene si les données le permettent.
- **Communes donneuses :** des communes côtières non frontalières, par exemple Assilah, Larache, Oued Laou ou Al Hoceima, y compris hors région si besoin.
- **Exclure Nador**, touchée par la fin de la contrebande avec Melilla.
- **Période :** 2014 à 2026, au pas mensuel pour le satellite.

## 5. Les données

**Données officielles (HCP) :** base régionale bds-tanger.hcp.ma et site hcp.ma/region-tanger.
- **RGPH 2004, 2014 et 2024, par commune :** population, structure par âge, activité, chômage, habitat.
- **Cartographie de la pauvreté multidimensionnelle 2014 et 2024, par commune.**
- **Cartographie des établissements économiques 2023/2024.**
- **Comptes régionaux, emploi régional et IPC de Tétouan :** pour valider l'indicateur.

**Données non conventionnelles :**
- **Lumières nocturnes VIIRS mensuelles 2014–2026 : c'est le cœur de l'indicateur.**
  - Options : NASA Black Marble VNP46A3 (librairie Python `blackmarblepy`) ou les composites mensuels NOAA VIIRS DNB disponibles sur Google Earth Engine.
  - Vérifier l'identifiant exact de la collection avant de coder.
- **Sentinel-2 et couches de bâti** (GHSL, Google Open Buildings) : construction autour de la zone d'activités.
- **OpenStreetMap et scraping** (annonces de locaux commerciaux, offres d'emploi, commerces) : décrit la situation actuelle. On ne peut pas reconstruire le passé ainsi.
- **Ookla Open Data** (bucket S3 public `s3://ookla-open-data`, tuiles d'environ 600 m, trimestriel) : proxy complémentaire de présence.
- **Limites communales :** à trouver (HCP, HDX ou OSM `admin_level`). Documenter la source retenue.

**Point de vigilance (Banque mondiale, M. Roberts 2021, cas du Maroc) :** les lumières nocturnes ne suivent le PIB qu'après avoir retiré le bruit de fond et la saisonnalité. Elles donnent bien la **direction** des variations, moins leur **ampleur**. Il faut donc valider l'indicateur avec le RGPH et le croiser avec le bâti et Ookla.

## 6. La méthode

1. **Collecte :** Earth Engine, API, scraping.
2. **Nettoyage :** retrait du bruit VIIRS (seuil, masque), désaisonnalisation (STL), agrégation par commune, harmonisation des noms de communes.
3. **Indicateur :** indice d'activité mensuel par commune (base 100), validé contre les variations RGPH 2014→2024.
4. **Inférence causale :**
   - contrôle synthétique (`pysyncon` ou `SparseSC`), plus une différence-de-différences en secours ;
   - **trois phases :** 2019 (fin de la contrebande), 2020–2022 (frontière fermée), à partir de 2022 (réouverture et zone d'activités) ;
   - **le Covid est un choc commun** aux donneuses : il se neutralise dans la comparaison ;
   - **tests placebo** sur chaque donneuse (in-space) et sur une fausse date (in-time), avec le ratio RMSPE post/pré.
5. **Visualisation :** cartes des écarts (QGIS ou geopandas), graphiques, tableau de bord Streamlit.

**Stack :** Python (pandas, geopandas, rasterio, statsmodels, scikit-learn, pysyncon), Google Earth Engine (API Python), QGIS, Streamlit, Git et GitHub.

## 7. Structure de repo proposée

```
data/raw/          # brut, jamais modifié (gitignoré si lourd)
data/processed/    # séries propres + dictionnaire des variables
notebooks/         # exploration, numérotés 01_, 02_…
src/               # code réutilisable (collect/, clean/, indicator/, causal/, viz/)
app/               # tableau de bord Streamlit
reports/           # rapport, slides, figures
docs/              # dossier projet, poster, DECISIONS.md
```

Tiens à jour `docs/DECISIONS.md` : chaque choix méthodologique, daté et justifié. Ce fichier sert à rédiger le rapport.

## 8. Règles pour Claude

- **N'invente jamais de données ni de chiffres.** Chaque statistique citée dans le rapport ou les slides doit avoir une source vérifiable. Si une donnée manque, dis-le.
- Le code doit être reproductible : chemins relatifs, `requirements.txt`, seeds fixées, README qui explique comment tout relancer.
- Garder la cohérence avec le dossier projet et les réponses de candidature ci-dessous. Si on s'en écarte, le noter dans `DECISIONS.md`.
- Priorité au livrable qui marche avant le livrable parfait. Le gel des analyses du 1er décembre est levé (D41) : aucune contrainte de temps, on enchaîne toutes les analyses faisables ; seul le dépôt du 4 décembre est une échéance.

## 9. État d'avancement et engagements (fiche de mi-parcours du 25/11/2026)

La fiche envoyée aux organisateurs est dans `docs/Evaluation_mi-parcours_Datathon_corrigee.pdf`. Ses chiffres viennent du repo (D7 à D14). Les résultats définitifs doivent rester cohérents avec elle, ou l'écart doit être expliqué dans `docs/DECISIONS.md`.

- **Fait :** cadrage, lumières NOAA (2014-01 → 2026-09) et Black Marble, bâti Dynamic World, contours des zones d'activités, tables HCP, validation partielle face au RGPH (D10), contrôle synthétique avec placebos et robustesse (D8, D11), vérification automatique.
- **Pas encore produit :** tableau de bord, rapport, slides.
- **Point à traiter avant le gel :** le test placebo ne peut pas descendre sous p = 1/16 = 0,0625 avec 15 donneuses, et le rang de Fnideq dépend d'Oued Laou. Pistes annoncées : élargir les donneuses, ou présenter le résultat comme « le plus grand écart possible avec 15 donneuses », avec les deux tests et les trois spécifications.
- **Demandé au HCP et aux mentors :** emploi et chômage du RGPH 2024 par commune ; cartographie des établissements économiques 2023/2024 par commune.

**Engagements pris dans la fiche :**

| Action | Échéance | Responsable |
|---|---|---|
| Confirmer le contour de Haidara | 27/11 | Adam |
| Croiser lumières et bâti (piste LED) ; test du halo de Sebta | 28/11 | Adam |
| Black Marble quotidien, septembre à décembre 2019, pour dater la rupture | 28/11 | Adam |
| Contrôle synthétique avec Black Marble ; DiD en secours | 30/11 | Zakariae |
| Validation avec l'emploi du RGPH ; H4 avec la pauvreté 2014-2024 | 30/11 | Zakariae, Mouad |
| Cartes des écarts par commune, figures finales | 30/11 | Adam |
| ~~Gel des analyses~~ (levé, D41) | ~~01/12~~ | Équipe |
| Tableau de bord Streamlit | 03/12 | Mouad |
| Rapport, slides, dataset final, dictionnaire, README ; dépôt | 04/12 | Zakariae, équipe |
| Pitch (finale à la FST Tanger) | 14/12 | Équipe |

- **Lien du repo GitHub :** `zakariabouy/fnideq-datathon`.

**Suivi depuis la fiche :**
- **27/11 : p-valeur traitée (D15).** Avec la règle de donneuses fixée à l'avance (20 communes urbaines du littoral), Fnideq est 1ʳᵉ sur 21 aux deux tests (p = 0,048). Écart de −38 % (base) à −49 % (élargie) depuis la réouverture.
- **28/11 : deuxième indicateur sans lumière (D16).** Dépôts bancaires de Bank Al-Maghrib : Fnideq −23 % et Martil −28 % depuis la réouverture, toutes deux 2ᵉ sur 16 (p = 0,125). M'diq −9 % seulement, donc H2 est à revoir. Crédits : rien d'inhabituel.
- **28/11 : H3 testée (D21).** Les zones d'activités sont construites à partir de fin 2021, mais aucun effet d'entraînement n'est mesurable autour d'elles : pas de construction dans leurs abords, pas de gain de lumière autour de Haidara. Le gain autour de la ZAEF (+29 %, p = 0,10) se confond avec la réouverture de la frontière. H3 n'est soutenue que dans sa version la plus faible.
- **28/11 : halo de Sebta (D22).** Sans les pixels à moins de 2 km de la frontière, Fnideq reste 1ʳᵉ sur 21 aux deux tests (p = 0,048), avec un écart plus grand (−46 % contre −42 %). La bande frontalière, elle, ne baisse que de 15 %. Le décrochage n'est pas un effet de la lumière de Sebta.
- **28/11 : H4 (D23).** La pauvreté multidimensionnelle de Fnideq baisse presque comme celle des donneuses (−30 %, 8ᵉ sur 21) : H4 n'est pas confirmée par cet indicateur. Sa population stagne (−0,2 % en dix ans, 3ᵉ plus faible sur 21) et sa vulnérabilité baisse peu (3ᵉ sur 21), sans être significatives (p = 0,14). L'emploi par commune reste à obtenir.
- **28/11 : date de la rupture (D24).** Black Marble nuit par nuit : la lumière de Fnideq décroche fin octobre 2019 (le 26, intervalle à 90 % du 25 septembre au 12 décembre), quelques semaines après la fermeture du passage le 9 octobre, et pas fin août. La date de D5 est confirmée.
- **28/11 : cartes des écarts (D25).** Par commune (lumières, dépôts, activité fusionnée) et pixel par pixel. À Fnideq, la lumière baisse surtout dans le centre et le sud de la ville ; Alliyene, commune rurale de l'intérieur, progresse.
- **29/11 : réplication à Melilla (D26).** La méthode ne détecte pas de décrochage comparable à Nador et à Beni Ansar : leurs lumières suivent leur synthétique (−1 % et −4 %), leurs dépôts s'en écartent modestement (−8 % et −19 %, au mieux 2ᵉ sur 16). La validité externe n'est pas démontrée ; le décrochage de Fnideq n'est pas un trait de toute ville frontalière.
- **29/11 : donneuses bancaires de tout le pays (D27).** Avec 37 villes de même taille, l'écart des dépôts de Fnideq depuis la réouverture tombe à −8 % (9ᵉ sur 38, non significatif), contre −23 % face aux villes côtières (D16). Les dépôts confirment la direction après 2022, pas l'ampleur ; le résultat principal reste celui des lumières.
- **29/11 : robustesse aux saisons et à la fin de période (D28).** Sans juin, sans l'été ou en s'arrêtant en juin 2026, Fnideq reste 1ʳᵉ sur 21 aux deux tests (p = 0,048), avec un écart de −42 % à −45 % depuis 2019T4.
- **29/11 : équivalent PIB (D29).** Avec l'élasticité de la Banque mondiale pour le Maroc (Roberts 2021 : 0,262 à 0,36), l'écart de lumière de Fnideq correspond à une activité 13 à 20 % plus basse que sa trajectoire depuis fin 2019. C'est dans la fourchette des dépôts (−8 % à −23 %).
- **29/11 : concordance lumière / dépôts (D30).** Dans les communes sans choc, les fluctuations trimestrielles de la lumière ne suivent pas celles des dépôts plus qu'au hasard (56 % contre 54 %, p = 0,10). Seul un choc grand et durable, comme à Fnideq, se retrouve dans les deux. Le projet s'appuie donc sur des écarts moyens pluriannuels, pas sur un trimestre isolé.
- **29/11 : le choc vu de Sebta (D31).** Le trafic de camions (Ro-Ro) du port de Ceuta chute dès octobre 2019 (−24 % à −33 % sur un an de novembre à février, avant le Covid), quand Melilla et les ports espagnols progressent. Il reste 40 % sous son niveau d'avant en 2022. Le choc se voit des deux côtés de la frontière.
- **29/11 : avant les LED (D32).** Arrêté en 2022T3, avant les premiers passages aux LED documentés, le contrôle synthétique laisse Fnideq 1ʳᵉ sur 21 aux deux tests (p = 0,048), avec un écart de −28 % au lieu de −42 %. Martil aussi est 1ʳᵉ. Les LED ne peuvent toucher que l'ampleur d'après 2022 : on présentera −28 % avant les LED et −42 % sur toute la période.
- **29/11 : Black Marble masqué (D33).** Refait dans Earth Engine à partir du quotidien, avec le masque des pixels éclairés de D2, Black Marble (NASA) met Fnideq 1ʳᵉ sur 21 aux deux tests (p = 0,048), avec un écart de −34 % (−42 % avec NOAA). Il confirme désormais la date, la direction et la significativité, plus seulement la date et l'ampleur (D18). Résultat exploratoire, décidé après D18.
- **29/11 : Kalman avec les donneuses de tout le pays (D34).** Lumières et dépôts fusionnés, face à 36 villes de même taille de tout le pays : Fnideq et M'diq sont 1ʳᵉˢ sur 37 au test unilatéral (p = 0,027), Martil 2ᵉ. L'ampleur baisse : Fnideq −22 % depuis la réouverture, contre −35 % face aux villes côtières (D19). La dérive lumière / dépôts de la zone de Tétouan est propre à la zone (rangs 1 et 2 sur 37).
- **29/11 : radar Sentinel-1 (D35).** Une mesure du bâti qui ne dépend ni de l'éclairage ni des nuages confirme D21 : le bâti de Fnideq n'a pas décroché après 2019 (−4 %, 8ᵉ sur 20, p = 0,40). La ZAEF se construit en 2021-2022 et Haidara de 2022 à 2024, sans construction dans leurs abords.
- **29/11 : annonces et présence (D36, D37).** Le scraping d'annonces promis n'est pas fait : les conditions des sites l'interdisent, et OpenStreetMap est trop clairsemé (22 commerces cartographiés à Fnideq). Ookla (appareils Speedtest) ne montre pas de baisse de présence à Fnideq depuis la réouverture (+1 % face aux donneuses, 11ᵉ sur 18) : les habitants sont là, c'est l'activité qui a baissé.
- **29/11 : placebo d'El Jadida (D38).** Ce n'est ni un reclassement d'agences ni un choc d'activité : sa jumelle (Bouznika, Dar Bouazza) suit le boom bancaire des banlieues de Casablanca-Rabat après 2019. Le même biais gonfle l'écart des dépôts de Martil en D16 (Dar Bouazza fait 78 % de sa synthétique en phase 4), d'où la fourchette des dépôts.
- **30/11 : notre élasticité du PIB à la lumière (D40).** Sur 10 régions et les comptes régionaux du HCP (2015-2024), le PIB d'une région progresse plus que celui des autres quand sa lumière progresse plus : élasticité 0,32 (intervalle à 95 % : 0,10 à 0,55, p = 0,015), au milieu de celle de la Banque mondiale (0,26 à 0,36). L'écart de lumière de Fnideq vaut environ −16 % d'équivalent PIB depuis fin 2019 (−20 % depuis la réouverture). Le lien porte sur les écarts d'une année à l'autre : la différence longue 2014-2024 ne trouve rien.
- **30/11 : gel levé (D41) et NO₂ (D42).** Le gel des analyses du 1/12 est levé : on enchaîne toutes les analyses faisables. Le NO₂ de Sentinel-5P ne montre pas de différence à Fnideq (−1 % depuis la réouverture face aux donneuses, 11ᵉ sur 21, p = 0,52) : le pixel du satellite (5,5 × 3,5 km) mêle Fnideq à Ceuta et à Tétouan, et le NO₂ suit la circulation de tous les jours plus que l'activité marchande.
- **01/12 : historique d'OpenStreetMap (D52).** Par Overpass : la carte de Fnideq s'enrichit au rythme des donneuses (bâtiments +516 %, 8ᵉ sur 18 ; commerces +113 %, 9ᵉ sur 19, de janvier 2019 à juillet 2026). Descriptif : les comptes suivent les contributeurs, pas l'économie.
- **01/12 : chômage de 2024 face aux villes côtières (D64).** RGPH 2024 national téléchargé : chômage de Fnideq 34,5 %, 1ʳᵉ sur 21 (p = 0,048 ; Azemmour, la donneuse la plus touchée, 25,8 % ; médiane 17,6 %) ; taux d'emploi le plus bas (29,5 %). Règle fixée avant de voir les données.
- **01/12 : réponse du HCP, emploi et établissements (D62, D63).** Chômage de Fnideq de 18,2 % (2014) à 34,5 % (2024), +14 points de plus que les municipalités de la région ; actifs occupés −33 % ; 1ʳᵉ sur 12 pour les deux (p = 0,083, exploratoire) : H4 se voit dans le marché du travail. CEE 2023 : beaucoup de petits commerces, peu d'emplois, créations depuis 2020 à la médiane. L'IPC reçu (Tétouan, 2017-2019) ne permet pas le test de prix. L'électricité est à demander à la SRM ou à Amendis.
- **30/11 : masques, bâti, chantiers, attention, MRE (D43 à D47).** Esri confirme Dynamic World : pas de décrochage du bâti (Fnideq −10 %, 2ᵉ sur 21, p = 0,095, D44). Sentinel-2 : la ZAEF perd son cycle saisonnier en 2021 (terrain recouvert), Haidara en 2025 ; rien autour (D45). Wikipédia : Fnideq n'attire l'attention que lors des crises (D46). Dépôts des résidents sans les MRE : Fnideq −23 %, 1ʳᵉ sur 16 (p = 0,0625, le minimum possible), 2ᵉ sur 38 (p = 0,053) ; la part des MRE de Fnideq reste stable, la baisse ne vient pas d'eux (D47). Masque choisi par les données (D43) : la population gagne de justesse, et Fnideq reste 1ʳᵉ sur 21 (−42,4 %).

### Plan d'action complet (28/11/2026)

**Règle d'équipe : on n'écarte aucune tâche faute de temps.** Chaque membre travaille avec Claude Code. Les sources, et la raison de chaque choix, sont dans `docs/SOURCES_DONNEES.md`. Chaque nouvelle analyse a sa décision dans `docs/DECISIONS.md`, écrite et commitée **avant** le calcul quand elle produit un test, comme D15 et D16. Les dates du concours ordonnent le travail sans retirer de tâche : le gel du 1/12 est levé (D41), le dépôt est le 4/12.

**1. Inférence causale (Zakariae)** : les lignes sont dans l'ordre logique de travail. Chaque tâche garde son numéro.

| # | Tâche | Ce qu'elle apporte | État |
|---|---|---|---|
| 1 | Différence-de-différences sur les lumières et sur les dépôts, avec intervalles de confiance | Le résultat de secours promis, lisible par le jury | **Fait (D17)** |
| 2 | Contrôle synthétique sur Black Marble (D14) | Engagement de la fiche ; robustesse au traitement NASA ; dit quelle série de lumière entre dans le filtre de Kalman | **Fait (D18)** : date et ampleur confirmées (−33 % contre −38 %), significativité non (5ᵉ et 2ᵉ sur 16, série non masquée) |
| 28 | **Filtre de Kalman** (modèle espace-état) : un indice d'activité latent par commune, qui fusionne lumières et dépôts, gère les mois manquants et sépare une composante propre à la lumière | Mesure débruitée ; test de la piste LED (composante « lumière seule ») ; outil de temps réel pour le tableau de bord (thème 05) ; contrôle synthétique et DiD refaits sur l'indice filtré | **Fait (D19)** : Fnideq −35 % et Martil −26 %, 1ʳᵉ sur 16 au test unilatéral ; la lumière de la zone décroche des dépôts depuis 2014, pas depuis 2019 |
| 31 | Calibrer l'ampleur comme la Banque mondiale (Roberts, 2021) : élasticité du PIB à la lumière, sur le PIB trimestriel national et sur le PIB annuel des 12 régions (comptes régionaux du HCP) | Traduire l'écart de lumière en « équivalent PIB » (avec l'élasticité publiée, 0,26 à 0,36 : −12 % à −22 %) | **Fait (D29, D40)** : avec Roberts, Fnideq −13 % à −20 % d'équivalent PIB depuis 2019T4 (D29). Notre élasticité sur 10 régions et les comptes régionaux du HCP : 0,32 (intervalle à 95 % : 0,10 à 0,55, p = 0,015), au milieu de celle de Roberts ; Fnideq −16 % depuis 2019T4, −20 % en phase 4 ; la différence longue 2014-2024 ne trouve rien (D40) |
| 29 | Élargir les donneuses bancaires au-delà du littoral, avec une règle fixée avant le calcul | Permettre p < 0,05 sur les dépôts et sur l'indice de Kalman | **Fait pour les dépôts (D27)** : avec 37 donneuses de tout le pays, Fnideq −8 % depuis la réouverture, 9ᵉ sur 38 (p = 0,24) ; l'ampleur de D16 (−23 %) dépend du groupe côtier, seule la direction tient. **Kalman fait (D34)** : avec 36 donneuses de tout le pays, Fnideq et M'diq 1ʳᵉˢ sur 37 au test unilatéral (p = 0,027), Fnideq −22 % depuis la réouverture (−35 % en D19) ; Martil 2ᵉ (p = 0,054) |
| 3 | Réplication Melilla : Nador et Beni Ansar, lumières et dépôts, avec la date du choc de Melilla | Le choc est-il détecté là où il a eu lieu ailleurs ? Validité externe | **Fait (D26)** : rien de détecté ; lumières −1 % (Nador) et −4 % (Beni Ansar) depuis 2018T3 ; dépôts −8 % et −19 %, au mieux 2ᵉ sur 16 |
| 4 | H4 : pauvreté et ménages 2014 → 2024, Fnideq face aux donneuses | Impact social | **Fait (D23)** : pauvreté multidimensionnelle −30 %, 8ᵉ sur 21 (p = 0,38), rien de détecté ; population stagnante (−0,2 %) et vulnérabilité qui baisse peu, 3ᵉ sur 21 (p = 0,14) |
| 5 | Test du halo de Sebta : retirer une bande de 2 km autour de la frontière | Le biais va-t-il dans le sens conservateur ? | **Fait (D22)** : sans la bande de 2 km, Fnideq reste 1ʳᵉ sur 21 aux deux tests, écart −46 % contre −42 % ; le biais est conservateur |
| 6 | Variante VIIRS arrêtée en juin 2026, à cause de la crise migratoire de l'été 2026 à Ceuta (à vérifier) | Robustesse de la fin de période | **Fait (D28)** : en s'arrêtant en juin 2026, Fnideq reste 1ʳᵉ sur 21 aux deux tests, écart inchangé (−42 %) |
| 7 | Comptes de dépôt Bank Al-Maghrib par localité (part des MRE) | Corriger le biais des dépôts | **Fait (D47)** : dépôts des résidents de Fnideq −23 %, 1ʳᵉ sur 16 (p = 0,0625, le minimum possible) et 2ᵉ sur 38 (p = 0,053) ; la part des MRE y reste stable (26-28 %) quand elle baisse ailleurs : la baisse ne vient pas des MRE. Martil +13 % : son écart de D16 venait de sa jumelle (D38) |
| 8 | Comprendre le placebo El Jadida (dépôts) | Limite à documenter | **Fait (D38)** : pas de reclassement d'agences ni de choc d'activité ; sa jumelle (Bouznika, Dar Bouazza) suit le boom bancaire des banlieues de Casablanca-Rabat. Le même biais fait 78 % de la Martil synthétique des dépôts en phase 4 |
| 33 | Variante sans les mois de juin (lumière parasite du solstice, Roberts 2021), puis sans tout l'été (tourisme de M'diq et Martil, opération Marhaba à Fnideq) | Robustesse aux effets saisonniers propres à la zone | **Fait (D28)** : sans juin et sans l'été, Fnideq reste 1ʳᵉ sur 21 aux deux tests (écart −44 % et −45 %) |
| 34 | Concordance des retournements lumière / dépôts, commune par commune : même trimestre au-dessus ou au-dessous de la tendance (méthode de Roberts 2021, 43,5 % avec le PIB national) | Valider « la direction, pas l'ampleur » sur nos propres données | **Fait (D30)** : chez les donneuses, lumière et dépôts du même côté de leur tendance 56 % des trimestres contre 54 % au hasard (p = 0,10) ; seuls les grands chocs durables se retrouvent dans les deux séries |
| 36 | Contrôle synthétique arrêté avant les LED (2022T3) et avant la fermeture de la frontière (2020T1) | Lever le doute LED sur le résultat principal | **Fait (D32)** : jusqu'en 2022T3, Fnideq 1ʳᵉ sur 21 aux deux tests, écart −28 % ; jusqu'en 2020T1, −17 %, 2ᵉ au test bilatéral et 1ʳᵉ au test unilatéral |

**2. Satellite (Adam)**

| # | Tâche | Ce qu'elle apporte |
|---|---|---|
| 9 | Analyse du bâti Dynamic World : tendances avant et après 2019 par commune, et autour de la ZAEF et de Haidara | H3 ; données déjà collectées. **Fait (D21, par Zakariae)** : pas de rupture du bâti de Fnideq en 2019 (−11 %, 2ᵉ sur 20, p = 0,10), mais une croissance plus lente que les donneuses depuis 2017 ; ZAEF et Haidara construites à partir de fin 2021, leurs abords non |
| 10 | Bâti annuel Esri LULC 2017-2025 | Contrôle de Dynamic World. **Fait (D44, par Zakariae)** : Fnideq −10 %, 2ᵉ sur 21 (p = 0,095), comme Dynamic World (D21) ; ZAEF bâtie de 2020 à 2022, Haidara dès 2020 chez Esri ; rien autour |
| 11 | Radar Sentinel-1 : rétrodiffusion annuelle par commune et autour des zones | La mesure la plus indépendante de l'éclairage. **Fait (D35, par Zakariae)** : pas de décrochage du bâti de Fnideq (−4 %, 8ᵉ sur 20, p = 0,40), comme D21 ; ZAEF construite en 2021-2022, Haidara de 2022 à 2024, rien autour |
| 12 | Black Marble quotidien, septembre à décembre 2019 | Dater la rupture au jour près. **Fait (D24, par Zakariae)** : rupture le 26 octobre 2019 (intervalle à 90 % : 25 septembre – 12 décembre), aucun jour d'août ; D5 confirmée |
| 30 | Black Marble mensuel avec le masque des pixels éclairés de D2, appliqué aux rasters conservés (D14), puis contrôle synthétique refait (exploratoire) | Vérifier que la perte de significativité de D18 vient de l'absence de masque. **Fait (D33, par Zakariae)**, sur un composite mensuel refait dans Earth Engine à partir du quotidien (les rasters de D14 sont chez Adam) : masqué, Black Marble met Fnideq 1ʳᵉ sur 21 aux deux tests (p = 0,048), écart −34 % ; la perte de D18 venait du composite VNP46A3 et de l'absence de masque. Reste : le même masque sur les rasters VNP46A3 d'Adam |
| 13 | Indices Sentinel-2 (NDBI, sol nu) sur les zones d'activités | Suivi des chantiers (H3). **Fait (D45, par Zakariae)** : la règle prévue ne date rien (saison trop forte) ; constat après coup : le cycle saisonnier disparaît à la ZAEF en 2021 et à Haidara en 2025 ; rien autour |
| 14 | Camions détectés sur Sentinel-2 (méthode Fisser 2022) sur la N13, la N16 et l'accès à Bab Sebta | Un flux, pas un stock : vrai test face aux LED. **Fait (D51, par Zakariae)** : forêt réentraînée sur les données des auteurs (84,6 % de pixels de validation bien classés) ; Fnideq −14 % de camions depuis la réouverture face aux donneuses, 7ᵉ sur 19 (p = 0,37) : pas de baisse détectable |
| 15 | NO₂ TROPOMI, 2018-2019 contre 2022-2025, par préfecture | Description complémentaire. **Fait (D42, par Zakariae)**, par commune face aux donneuses : pas de différence de NO₂ détectable (Fnideq −1 % depuis la réouverture, 11ᵉ sur 21, p = 0,52) ; pixel natif de 5,5 × 3,5 km, mêlé à Ceuta et à Tétouan |
| 16 | Dater le passage aux LED dans la presse locale (Fnideq, M'diq, Martil, Tétouan) | Trancher la piste LED, surtout pour M'diq. **Fait (D20, par Zakariae)** : LED à Fnideq à partir de novembre 2022, à Martil à partir de juin 2023, rien pour M'diq |
| 17 | Contour de Haidara à valider ; cartes des écarts par commune ; figures finales | Engagements de la fiche. **Cartes faites (D25, par Zakariae)** : figures 13 (par commune, trois mesures) et 14 (pixel par pixel) ; **contour de Haidara vérifié (D50, par Zakariae)** : non validé selon la règle (seuls 55 % du nouveau bâti dans un rayon de 1 km sont dans le contour) ; la zone fait environ 15,3 ha d'après Esri (15 ha annoncés), le contour de D13 en couvre 70 % ; contour proposé, non utilisé dans les résultats |
| 32 | Choisir le masque par les données, comme Roberts (2021) : comparer le masque des pixels éclairés (D2) à un masque de bâti (Dynamic World) et à un masque de population (GHS-POP), et garder celui qui colle le mieux aux dépôts et au RGPH | Moins de bruit ; un masque de bâti retire l'éclairage des routes, là où Martil est passé aux LED (D20). **Fait (D43, par Zakariae)** : masque de bâti par Esri (Dynamic World dépassait la mémoire d'Earth Engine) ; le masque de population gagne de justesse (note 0,481 contre 0,430 pour D2) ; avec lui, Fnideq −42,4 % depuis 2019T4 (−42,2 % avec D2), 1ʳᵉ sur 21 aux deux tests : le résultat ne dépend pas du masque |
| 35 | Effet de proximité de la zone d'activités (idée de Muhwezi et al. 2021) : évolution de la lumière pixel par pixel dans Fnideq après 2022, selon la distance à la ZAEF et à Haidara | Premier test direct de la reconversion (H3) à l'intérieur de Fnideq ; à faire avec la tâche 9. **Fait (D21, par Zakariae)** : aucun gain de lumière autour de Haidara (p = 0,63) ; +29 % autour de la ZAEF (p = 0,10), mêlé à la réouverture de Bab Sebta à 0,95 km |

**3. Données, scraping et tableau de bord (Mouad)**

| # | Tâche | Ce qu'elle apporte |
|---|---|---|
| 18 | Trafic mensuel du port de Ceuta (Puertos del Estado), 2014-2022 | Prouver et dater le choc (premier étage). **Fait (D31, par Zakariae)** : le Ro-Ro de Ceuta chute dès octobre 2019 (−24 % à −33 % sur un an en novembre-février), sans reprise après 2022 |
| 19 | Hôtellerie (INE), chômage (SEPE) et affiliés (Seguridad Social) à Ceuta ; Comext, partenaire Ceuta | Côté Sebta ; validation. **En partie (D31)** : lumière de Ceuta et Melilla extraite, en baisse régulière depuis 2014, donc inutilisable pour isoler le choc ; **INE fait (D48)** : l'hôtellerie de Ceuta ne décroche pas nettement après la fin des porteurs (−7 %, 4ᵉ sur 51, p = 0,078) ; **SEPE et Seguridad Social faits (D53)** : pas de décrochage net de l'emploi de Ceuta (chômage +2,5 %, 7ᵉ sur 51 ; affiliés −0,9 %, 9ᵉ) ; **Comext fait (D54)** : exportations de l'Espagne vers Ceuta −33 % de novembre 2019 à février 2020 face à 69 pays, 5ᵉ sur 70 (p = 0,071), comme le port (D31) ; le Maroc progresse |
| 20 | Scraping des annonces (locaux commerciaux, offres d'emploi) par ville, avec comptes agrégés seulement | **Promis dans la candidature** ; situation actuelle. **Non fait (D36)** : les conditions d'Avito et de Mubawab interdisent l'extraction, Rekrute l'interdit dans son `robots.txt`, Emploi.ma bloque les robots ; OpenStreetMap testé à la place, trop clairsemé (22 commerces cartographiés à Fnideq) |
| 21 | Test des archives d'annonces (Wayback Machine) avant 2019 | Un historique, peut-être. **Non fait (D56)** : la page d'Avito pour Fnideq n'a de captures valides que de 2015 à mi-2017, puis des redirections ; et les pages archivées restent le contenu d'Avito, dont les conditions interdisent l'extraction (D36) |
| 22 | Pêche par port (ONP), M'diq face aux ports méditerranéens | Placebo sectoriel. **Fait (D49, par Zakariae)** : le placebo passe ; M'diq −31 % en valeur face à 49 ports, 8ᵉ sur 50 (p = 0,16) ; Fnideq et Martil sans écart |
| 23 | Tableau de bord de l'Observatoire du tourisme (inscription gratuite) : Tétouan, M'diq | H2. **Non fait (D66)** : compte créé, mais les nuitées n'y sont que par région (2019, 2023-2026), pas par destination |
| 24 | ACLED, manifestations (compte gratuit) | H4, angle social. **Non fait (D65)** : le compte gratuit ne donne que des agrégats par région ; les préfectures demandent une licence payante |
| 25 | Ookla, historique d'OpenStreetMap, consultations Wikipédia, Meta RWI | Situation actuelle et attention, pour le tableau de bord. **Ookla fait (D37, par Zakariae)** : pas de baisse de présence à Fnideq depuis la réouverture (+1 % face aux donneuses, 11ᵉ sur 18) ; OSM trop clairsemé (D36). **Wikipédia fait (D46)** : la fin de la contrebande n'attire pas l'attention ; Fnideq est regardée lors des crises (mai 2021, août 2026). **Meta RWI fait (D55)** : indice trop imprécis à l'échelle de nos communes (Spearman −0,15 avec la pauvreté du HCP). **Historique d'OSM fait (D52)** : la carte de Fnideq s'enrichit comme celle des donneuses (bâtiments +516 %, 8ᵉ sur 18 ; commerces +113 %, 9ᵉ sur 19) ; les comptes suivent les contributeurs, pas l'économie |
| 26 | IPC de Tétouan par produit, notes depuis 2020 ; archives d'avant 2020 à demander au HCP | Test de prix sur les biens de contrebande |
| 27 | Tableau de bord Streamlit | Livrable. **Première version faite (29/11, par Zakariae)** : `app/tableau_de_bord.py`, sept pages (vue d'ensemble, lumière, jumelle et placebos, suivi Kalman, autres sources, cartes, méthode) ; lit les tables du dépôt, aucun chiffre écrit à la main. Reste : mise en ligne éventuelle (compte Streamlit Community Cloud) |

**4. Livrables (équipe)** : dataset final et dictionnaire, README, rapport de 5 à 10 pages, slides, pitch. Demandes en parallèle, sans les attendre : emploi par commune et archives de l'IPC au HCP ; électricité par catégorie au distributeur, via la préfecture.

## 10. Réponses envoyées dans le formulaire de candidature (référence de cohérence)

**Résumé :** La fermeture du passage de Bab Sebta aux porteurs en 2019, puis de la frontière en 2020, a privé la préfecture de M'diq-Fnideq de sa principale activité économique informelle. La zone d'activités économiques de Fnideq, lancée en 2022, devait assurer la reconversion du territoire. Notre projet évalue cet effet en croisant les données officielles du HCP (RGPH 2014 et 2024, emploi, pauvreté multidimensionnelle communale) avec des sources non conventionnelles : luminosité nocturne mensuelle VIIRS (2014–2026), évolution du bâti par imagerie satellite et scraping d'annonces commerciales et d'emploi. Une méthode de contrôle synthétique construit une « Fnideq contrefactuelle » à partir de communes côtières comparables, afin d'isoler l'effet de la fermeture de celui du Covid. Livrables : un indicateur d'activité infra-annuel par commune, une mesure de l'écart à la trajectoire attendue et un tableau de bord d'aide à la décision.

**Problématique :** Six ans après la fin de la contrebande, l'économie des communes littorales de la préfecture de M'diq-Fnideq (Fnideq, M'diq, Martil) s'est-elle reconvertie, ou a-t-elle durablement décroché ? Ce territoire frontalier a subi un choc unique au Maroc : la disparition brutale d'une économie informelle installée depuis des décennies. Ce choc reste invisible dans les moyennes nationales et régionales, tirées par la dynamique de Tanger et de Tanger Med. Les statistiques officielles, décennales ou provinciales, ne permettent pas de suivre cette transition en temps réel. Nous mesurons l'écart entre la trajectoire observée et celle attendue sans le choc, pour orienter les politiques de reconversion.

**Utilisateurs visés :**
- la préfecture de M'diq-Fnideq ;
- le Conseil régional TTA et son agence d'exécution des projets ;
- le CRI Tanger-Tétouan-Al Hoceima ;
- le gestionnaire de la zone d'activités de Fnideq ;
- l'ANAPEC ;
- la direction régionale du HCP.

## 11. Sources clés

- HCP, direction régionale TTA : page du datathon, notes RGPH 2024 et cartographie de la pauvreté multidimensionnelle 2014–2024.
- Banque mondiale, M. Roberts (2021), *Tracking Economic Activity in Response to the COVID-19 Crisis Using Nighttime Lights – The Case of Morocco*, WPS 9538.
- Médias24 (2020), entretien avec A. R. Chami (CESE) sur la contrebande.
- Finances News Hebdo, « Zone d'activités économiques de Fnideq : bon démarrage, mais… ».
- Hespress (2022), sur la réouverture de Bab Sebta.
- SNRT News, sur la zone économique de Fnideq.

## 12. Avant chaque push : checklist pour Claude Code (tous les membres)

L'équipe ne relit pas les Pull Requests à la main (CONTRIBUTING.md, §2). Cette checklist et la vérification automatique remplacent la relecture. Elle s'applique quel que soit le membre qui utilise Claude Code. Avant de proposer un commit ou un push, vérifie chaque point et signale ce qui manque :

1. **`python -m src.verifier` passe**, sans `ERREUR`. Corrige d'abord ce qu'il signale.
2. **Chaque fichier de données nouveau ou modifié** a sa ligne dans `data/MANIFEST.md`, avec la bonne empreinte SHA-256, et sa description dans `data/processed/DICTIONNAIRE.md` (titre `##` avec son chemin, puis une ligne par variable).
3. **Chaque figure** de `reports/figures/` est produite par un script de `src/`. Son numéro (`01_`, `02_`…) n'est pas déjà pris par une autre figure.
4. **Chaque chiffre ou fait extérieur** (presse, rapport, site officiel) a sa référence complète : titre, média ou auteur, date, lien. Sinon, écris « source à trouver » au lieu du chiffre.
5. **Chaque choix méthodologique** a son entrée dans `docs/DECISIONS.md`, avec le numéro suivant (le vérificateur l'indique), la date et l'auteur.
6. **Un résultat déjà présenté change** : `!` dans le titre (`feat(causal)!: …`) et explication dans `docs/DECISIONS.md`. Cette PR-là demande la lecture d'un autre membre.
7. **Ce qui est provisoire est dit** : contour non validé (`validee = false`), calcul exploratoire, donnée manquante.
8. **Donne le titre et la description de la PR**, prêts à coller : le titre au format de CONTRIBUTING.md (§4) ; la description dit quoi, pourquoi, comment vérifier et ce qui reste incertain. Rappelle de fusionner avec « Squash and merge », puis de prévenir l'équipe.
