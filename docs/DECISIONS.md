# Journal des décisions méthodologiques

Chaque choix est daté et justifié. Ce fichier sert à rédiger la section « Données et méthode » du rapport.
Format : **D<n> (date) : décision.** Pourquoi, alternatives écartées, limites.

---

## D1 (22/11/2026) : collection VIIRS mensuelle `NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG`

- **Vérifié dans le catalogue Earth Engine le 22/11/2026 :** images de 2014-01 à 2026-09, bandes `avg_rad` (radiance moyenne, nW/cm²/sr) et `cf_cvg` (nombre d'observations sans nuage dans le mois).
- **Pourquoi cette version :** elle est corrigée de la lumière parasite (*stray light*) qui dégrade les mois d'été aux latitudes moyennes. Elle commence en janvier 2014, ce qui couvre toute notre période.
- **Écartées :**
  - `VCMCFG` : remonte à 2012, mais n'a pas cette correction.
  - Black Marble (VNP46) : il faudrait un second environnement (compte NASA Earthdata, `blackmarblepy`). On garde un seul outil, Earth Engine, comme prévu dans le dossier.

## D2 (22/11/2026) : retrait du bruit par un masque de pixels « éclairés »

- **Problème :** les composites mensuels contiennent du bruit de fond, des valeurs négatives et des lumières éphémères (feux, bateaux). C'est le point de vigilance de Roberts (Banque mondiale, 2021).
- **Choix :** on ne somme la radiance (valeurs négatives ramenées à 0) que sur les pixels éclairés au moins une année entre 2014 et 2024. Ces pixels sont repérés avec les produits annuels « masqués » de la NOAA (`ANNUAL_V21` pour 2013-2021, `ANNUAL_V22` pour 2022-2024, bande `average_masked`), où le fond et les feux sont déjà retirés.
- **Union des années plutôt qu'une année de référence :** un masque calé sur 2014-2018 effacerait les zones éclairées après le choc, comme la zone d'activités (H3).
- **La série non filtrée est gardée aussi** (`sol_brut`) pour un test de robustesse.
- **Qualité :** `part_sans_obs` donne la part des pixels éclairés sans observation dans le mois. On écarte le mois au-delà de 50 % (seuil provisoire, à calibrer sur les données).
  - **Constat sur l'extraction du 22/11/2026 :** `part_sans_obs` n'est positive que pour 2 mois sur 3 519 (Mirleft 2018-06 : 0,20 ; Alliyene 2026-03 : 0,05) et ne dépasse jamais 50 %. `cf_cvg_moy` va de 1,8 à 43,9 observations par mois, avec une médiane de 13,7. Le seuil n'écarte donc aucun mois ; on le garde comme garde-fou.
  - **Effet du masque :** il compte surtout pour les communes rurales. Chez Mirleft, la radiance des pixels éclairés ne représente que 24 % de la somme brute (médiane mensuelle) ; le reste est du bruit de fond.
- La désaisonnalisation (STL) se fait ensuite, dans `src/clean`.

## D3 (22/11/2026) : limites communales GADM 4.1, niveau 4

- **Constat :** geoBoundaries (`gbOpen`) et HDX COD-AB (source HCP, 2024) s'arrêtent au niveau 2, celui des provinces. GADM 4.1 descend aux communes (1 515 entités).
- **Limites de GADM :**
  - découpage régional ancien (16 régions) ;
  - noms aux accents abîmés : la jointure se fait donc sur l'identifiant stable `GID_4`, et les noms propres, provinces et régions (découpage 2015) sont saisis dans `config/communes.csv` ;
  - **Belyounech est absente** de GADM : on ne la traite pas pour l'instant.
- **Licence :** usage académique autorisé, redistribution interdite. Les fichiers GADM sont gitignorés et `src/collect/boundaries.py` les régénère.
  - **À trancher avant le tableau de bord public :** passer aux limites OSM (licence ODbL) ou obtenir les limites du HCP.
- **Contrôle fait :** le polygone de Fnideq s'arrête à la frontière de Sebta (latitude max. 35,884° N) et n'inclut donc pas la ville espagnole.

## D4 (22/11/2026) : communes traitées, donneuses et exclues

- **Traitées :** Fnideq, M'diq, Martil, plus Alliyene (commune rurale au signal faible, traitée à part).
- **Donneuses (15) :** communes côtières non frontalières, petites ou moyennes, hors grandes métropoles :
  - Assilah, Larache, Oued Laou, Al Hoceima ;
  - Mehdia, Moulay Bousselham, Skhirate, Harhoura ;
  - Bouznika, El Jadida, Azemmour, Oualidia ;
  - Essaouira, Sidi Ifni, Mirleft.

  Avec 15 donneuses, la p-valeur des placebos in-space ne peut pas descendre sous 1/16 ≈ 0,06.
- **Extraites mais jamais donneuses :**
  - Tétouan (2 communes) : son économie dépendait aussi de la contrebande, ce qui contaminerait le contrôle. On la garde pour décrire les retombées.
  - Nador et Beni Ansar : fin de la contrebande avec Melilla. On les garde pour une réplication possible (pitch : « réplicabilité »).
- **Points à surveiller :**
  - Al Hoceima a connu le Hirak en 2016-2017, pendant la période pré-traitement ;
  - Oued Laou est proche de Tétouan.
  - Les poids du contrôle synthétique diront si ces deux communes pèsent ; sinon, on fera un test sans elles.
- **À valider par l'équipe :** liste modifiable dans `config/communes.csv`.

## D5 (22/11/2026) : date du traitement = octobre 2019

- **Sources :**
  - la FNH date le lancement de l'opération marocaine contre la contrebande à octobre 2019 ([FNH](https://www.fnh.ma/article/actualite-politique/lutte-contre-la-contrebande-et-maintenant)) ;
  - le passage piéton de Tarajal II est fermé le 9 octobre 2019 (Yabiladi, cité par [BIG Review](https://journals.uvic.ca/index.php/bigreview/article/view/19862/8810)).
- **Conséquence :** la période pré-traitement va de 2014-01 à 2019-09.
- **À sourcer avant le rapport :** le mois exact de la fermeture totale de la frontière (Covid). Il est provisoirement fixé à 2020-03 dans `src/config.py`. **Fait (D39) :** 13 ou 14 mars 2020.

## D6 (22/11/2026) : première figure descriptive (mi-parcours)

- **Figure :** `reports/figures/01_viirs_brut_traitees_vs_donneuses.png`.
- **Calcul :** indice base 100 = moyenne 2014-2018 de chaque commune, moyenne mobile centrée sur 12 mois, donneuses résumées par leur médiane et leur écart interquartile.
- **Statut :** c'est une figure **descriptive**, pas l'estimation causale. Ni la désaisonnalisation ni la validation contre le RGPH ne sont encore faites.
- **Indice moyen par phase** (non lissé, sortie de `plot_viirs_brut` du 22/11/2026 ; **remplacé par le tableau de D7**) :

  | Phase | Fnideq | M'diq | Martil | Médiane donneuses |
  |---|---|---|---|---|
  | Avant (2014-01 à 2019-09) | 100,5 | 101,6 | 101,4 | 102,3 |
  | Fin contrebande, frontière ouverte | 82,9 | 95,9 | 94,0 | 118,3 |
  | Frontière fermée | 77,8 | 86,1 | 87,4 | 116,4 |
  | Réouverture + zone d'activités | 66,1 | 74,5 | 76,7 | 133,0 |

- **Moment de la rupture :** on divise chaque mois par la moyenne du même mois calendaire sur 2014-2018, ce qui retire la saisonnalité.
  - Fnideq passe de 102 en octobre 2019 à 73 en novembre et 75 en décembre, donc avant la fermeture Covid de mars 2020.
  - Sur les mêmes mois, la médiane des donneuses reste entre 105 et 108.
  - Les valeurs mensuelles sont bruitées (Fnideq remonte à 101 en février 2020) : à confirmer avec la STL et le contrôle synthétique.
- **Limite du lissage :** la moyenne mobile centrée sur 12 mois mélange les 6 mois qui précèdent et les 6 qui suivent chaque date. Sur la courbe, la baisse de Fnideq semble donc commencer dès la mi-2019, avant le traitement. C'est en grande partie un artefact du lissage, pas une baisse anticipée. **Corrigé le 23/11/2026 (D7).**

## D7 (23/11/2026) : indice corrigé de la saisonnalité mois par mois, lissage sur 3 mois

- **Nouveau calcul de l'indice :** chaque mois est divisé par la moyenne du **même mois calendaire** sur 2014-2018 de la commune, puis multiplié par 100. On compare ainsi un novembre aux novembres d'avant le choc, un août aux mois d'août. La saisonnalité, notamment le tourisme d'été, disparaît sans lissage long.
- **Lissage :** moyenne mobile centrée sur 3 mois au lieu de 12. Une rupture n'est plus décalée que d'un mois au plus sur la figure.
- **Pourquoi :**
  - avec 12 mois, la chute de Fnideq paraissait commencer mi-2019, avant le traitement (voir D6) ;
  - l'ancien tableau par phase comparait des saisons différentes. La phase 2 (octobre 2019 à février 2020) ne contient que des mois d'hiver.
- **Contrepartie :** la courbe est plus bruitée. On l'accepte, parce que le calendrier des ruptures est le message principal.
- **Ce n'est pas la STL**, qui reste prévue dans `src/clean` pour l'analyse causale. C'est une correction simple et transparente, suffisante pour une figure descriptive.
- **Indice moyen par phase** (corrigé de la saisonnalité, non lissé, calcul du 23/11/2026) :

  | Phase | Fnideq | M'diq | Martil | Médiane donneuses |
  |---|---|---|---|---|
  | Avant (2014-01 à 2019-09) | 100,4 | 101,6 | 101,5 | 101,6 |
  | Fin contrebande, frontière ouverte | 85,6 | 98,8 | 95,8 | 113,4 |
  | Frontière fermée | 78,5 | 87,0 | 88,2 | 116,6 |
  | Réouverture + zone d'activités | 65,9 | 74,3 | 76,8 | 132,2 |

- **Lecture :**
  - dans la phase 2, Fnideq perd environ 15 points par rapport à avant, alors que M'diq et Martil restent proches de leur niveau ;
  - l'écart de M'diq et Martil se creuse surtout à partir de la fermeture de la frontière ;
  - c'est cohérent avec H2 : Fnideq est la commune la plus directement liée à la contrebande ;
  - reste à confirmer avec le contrôle synthétique.

## D8 (23/11/2026) : contrôle synthétique, spécification de base et premiers résultats

**Script :** `python -m src.causal.controle_synthetique` (pysyncon 1.7.0). Durée : environ 5 minutes.

- **Pas trimestriel.** L'indice mensuel corrigé de la saisonnalité (D7) est moyenné par trimestre complet, pour réduire le bruit des mois isolés. Ça donne 51 trimestres, de 2014T1 à 2026T3.
- **Début du traitement : 2019T4.** La période avant compte 23 trimestres (2014T1-2019T3), la période après 28 (2019T4-2026T3).
- **Donneuses :** les 15 de D4.
- **Prédicteurs :** l'indice moyen sur toute la période avant, et l'indice moyen de chaque année avant (2014 à 2018, puis 2019 jusqu'au T3). pysyncon choisit les poids des prédicteurs et des donneuses en minimisant l'erreur sur les 23 trimestres d'avant (méthode d'Abadie, Diamond et Hainmueller, optimiseur Nelder-Mead, départ à poids égaux).
- **Inférence :**
  - **placebos dans l'espace** : chaque donneuse est traitée à tort, avec les 14 autres comme donneuses. La statistique est le ratio RMSPE après/avant. p-valeur = (1 + nombre de placebos dont le ratio est au moins celui de la traitée) ÷ 16 ;
  - **placebo dans le temps** : faux traitement en 2017T4 pour Fnideq, ajusté sur 2014T1-2017T3 et observé jusqu'en 2019T3.
- **Phases :** un trimestre est rangé dans la phase de son mois du milieu. Ainsi 2020T1 (milieu en février) appartient à la phase 2, et 2022T2 (milieu en mai) à la phase 4.

**Environnement de référence :** les chiffres ci-dessous sortent de la venv installée avec `requirements.txt` (Python 3.13, pandas 3.1.1, numpy 2.5.5, scipy 1.17.1).
- Avec d'autres versions, l'optimiseur peut aboutir à des poids un peu différents.
- Constaté le 23/11 : avec le Python 3.14 global, l'écart de Martil en phase 4 était de −39,1 points au lieu de −39,9. Les rangs et les conclusions ne changent pas.
- Pour citer un chiffre, on relance donc toujours dans la venv.

**Résultats de la spécification de base** (calcul du 23/11/2026, environnement de référence) :

| | Fnideq | M'diq | Martil |
|---|---|---|---|
| Principales donneuses (poids) | Oued Laou 0,45 ; Harhoura 0,38 ; Essaouira 0,16 | Harhoura 0,39 ; Assilah 0,35 ; Mehdia 0,14 ; Azemmour 0,13 | Harhoura 0,49 ; Oued Laou 0,32 ; Essaouira 0,15 ; Al Hoceima 0,03 |
| RMSPE avant (points) | 4,8 | 4,8 | 4,0 |
| Écart, phase 2 (fin contrebande) | −15,3 pts (−15 %) | −11,6 pts (−10 %) | −9,0 pts (−9 %) |
| Écart, phase 3 (frontière fermée) | −21,1 pts (−21 %) | −22,0 pts (−20 %) | −15,2 pts (−15 %) |
| Écart, phase 4 (réouverture + zone) | −40,6 pts (−38 %) | −61,7 pts (−45 %) | −39,9 pts (−34 %) |
| Ratio RMSPE après/avant | 7,4 | 10,9 | 8,4 |
| Rang sur 16, p-valeur | 1, p = 0,0625 | 1, p = 0,0625 | 1, p = 0,0625 |

- **Placebo dans le temps (Fnideq, 2017T4) :** ratio de 1,5, contre 7,4 avec la vraie date. Il n'y a pas de faux effet avant le choc.
- **Lecture :**
  - les trois communes décrochent nettement de leur synthétique, avec la p-valeur la plus faible que permettent 15 donneuses ;
  - Fnideq décroche la première et le plus fort dans la phase 2, ce qui va dans le sens de H2 ;
  - en phase 4, l'écart en points est plus grand pour M'diq. Sa synthétique s'appuie sur Assilah et Harhoura, qui croissent fortement après 2022 ;
  - H2 se lit donc plutôt dans le calendrier (Fnideq touchée d'abord) que dans l'ampleur finale.

**Robustesse : sans Oued Laou** (`--exclure "Oued Laou"`, 14 donneuses, p minimum = 1/15 ≈ 0,067).
- **Pourquoi ce test :** Oued Laou pèse 45 % dans Fnideq synthétique. Elle est proche de Tétouan et sa lumière baisse aussi après 2019 (D4). Si elle a subi le choc, la synthétique est tirée vers le bas et l'effet est sous-estimé.
- **L'ampleur ne bouge presque pas.** Pour Fnideq : −14,6 points en phase 2, −15,0 en phase 3, −37,4 en phase 4 (−36 %). Les nouvelles principales donneuses sont Essaouira (0,51), Larache (0,25) et Harhoura (0,24).
- **La significativité de Fnideq, si.** Son ajustement d'avant se dégrade (RMSPE 5,9) et son ratio tombe à 5,4. Fnideq passe au **rang 3 sur 15 (p = 0,20)**, derrière Larache (ratio 7,9) et Assilah (5,4).
- **M'diq et Martil restent au rang 1** (p = 0,067).
- **Conclusion provisoire :** le décrochage de Fnideq est robuste en ampleur (environ −36 à −38 % depuis la réouverture). Sa significativité formelle dépend de la présence d'Oued Laou. Il faut le dire dans le rapport.
- **Test unilatéral, premier calcul exploratoire** (spécification de base, à partir de `sc_placebos_ecarts.csv`) :
  - on classe les unités par écart moyen après le choc divisé par leur RMSPE d'avant. Une baisse nette après un bon ajustement donne une valeur très négative ;
  - Fnideq : −33,2 ÷ 4,8 = −7,0. M'diq : −9,8. Martil : −7,6 ;
  - le placebo le plus négatif est Larache, à −5,1 (−24,9 ÷ 4,9) ;
  - les trois communes traitées sont donc toutes plus basses que les 15 placebos.
  - **Sans normalisation**, Mehdia a un écart moyen de −33,5, aussi grand que Fnideq. Mais son ajustement d'avant est mauvais (RMSPE de 13,2 : 22 pixels, série bruitée).
  - **Transparence :** H1 est directionnelle depuis le dossier de candidature, donc un test unilatéral se justifie. Mais on l'a calculé après avoir vu le test bilatéral, et il faut le dire.
  - **À intégrer au script**, puis à refaire sans Oued Laou.
- **Prochaines étapes :**
  - les tests sans Sidi Ifni et sans Mehdia ;
  - la différence-de-différences en complément ;
  - la validation RGPH ;
  - le test LED avec le bâti (Dynamic World).

## D9 (23/11/2026) : données officielles du HCP et jointure avec nos communes

- **Fichiers retenus**, téléchargés tels quels (sources dans `data/raw/hcp/SOURCE.md`, empreintes dans `data/MANIFEST.md`) :
  - la population légale par commune du RGPH 2014 (découpage en 12 régions) ;
  - la population légale par commune du RGPH 2024 ;
  - la base de la cartographie de la pauvreté multidimensionnelle 2014 et 2024 (HCP, mai 2025).

  Les trois couvrent tout le Maroc, donc aussi les donneuses hors de la région TTA.
- **Population légale plutôt que population municipale :** c'est la seule série publiée par commune pour les deux recensements dans le même format.
- **Jointure par code géographique HCP**, fixée commune par commune dans `config/correspondance_hcp.csv` :
  - le script vérifie que le nom HCP attendu figure dans la ligne trouvée, et s'arrête sinon ;
  - les codes de trois communes rurales diffèrent d'un fichier à l'autre (Allyene, Loualidia, Mirleft), d'où trois colonnes de codes ;
  - on n'a pas fait de jointure par nom : les orthographes varient (Mehdya, Loualidia, Bni Ansar) et des homonymes existent.
- **Tétouan :** le HCP compte une seule commune, GADM deux unités. Les deux lignes reçoivent les chiffres de toute la commune, marqués par `unite_hcp_partagee`. Pour comparer avec les lumières, il faut additionner les lumières des deux unités, pas les populations.
- **Belyounech** existe dans les fichiers du HCP (5 296 habitants en 2014, 5 208 en 2024) mais pas dans GADM (D3). Elle reste hors analyse tant qu'on n'a pas son contour.
- **Limite :** les limites communales ont pu changer entre 2014 et 2024. Les plus fortes hausses (Mehdia +105 %, Skhirate +105 %) sont à vérifier avant de s'en servir.
- **Premier constat** (descriptif) :
  - Fnideq est la seule commune traitée dont la population stagne entre 2014 et 2024 (77 436, puis 77 250, soit −0,2 %). M'diq gagne 20 % et Martil 49 % ;
  - Nador (−2 %) et Beni Ansar (−11 %), à la frontière de Melilla, stagnent ou baissent aussi ;
  - Al Hoceima baisse de 11 %.
- **Prochaine étape :** la validation de l'indicateur. On compare la variation des lumières entre 2014 et 2024 à celle de la population et des ménages, commune par commune.

## D10 (23/11/2026) : validation de l'indicateur face au RGPH 2014 → 2024

**Script :** `python -m src.indicator.validation`. Sorties : `reports/tables/validation_rgph*.csv` et `reports/figures/03_validation_lumieres_rgph.png`.

- **Unité :** la commune du HCP, soit 22 communes, les deux unités GADM de Tétouan étant additionnées.
- **Lumières :** moyenne annuelle de `sol_masque` en 2014 et en 2024. On prend les années civiles : les deux recensements ont eu lieu en septembre.
- **Variations en logarithme** (2024 / 2014) des lumières, de la population et des ménages. Le nombre de ménages est la variable principale : un ménage occupe un logement, donc éclaire, alors que la taille des ménages baisse partout.
- **Statistiques :** corrélations de Pearson et de Spearman, et une régression MCO Δln(lumières) = a + b Δln(ménages) avec écarts-types HC1. Avec n = 22, les p-valeurs sont indicatives.

**Résultats** (calcul du 23/11/2026) :

| Comparaison | n | Pearson (p) | Spearman (p) |
|---|---|---|---|
| Variations : lumières et ménages | 22 | 0,43 (0,045) | 0,49 (0,020) |
| Variations : lumières et population | 22 | 0,34 (0,117) | 0,44 (0,039) |
| Variations : lumières et ménages, donneuses seules | 15 | 0,45 (0,094) | 0,60 (0,018) |
| Niveaux 2024 : lumières et population | 22 | 0,61 (0,003) | 0,76 (< 0,001) |

- **Élasticité des lumières aux ménages :** b = 0,68 (écart-type HC1 0,23, p = 0,004), R² = 0,19.
- **Lecture : validation partielle.** Les lumières suivent la *direction* des changements démographiques : plus de ménages, plus de lumière. Elles en suivent moins l'*ampleur* (R² de 0,19). C'est le constat de Roberts (Banque mondiale, 2021) pour le Maroc.
- **Tout le secteur de Tétouan tombe nettement sous la droite.** La lumière y baisse alors que les ménages augmentent :

  | Commune | Lumières | Ménages |
  |---|---|---|
  | Tétouan | −31,5 % | +22,9 % |
  | Fnideq | −26,7 % | +8,5 % |
  | Oued Laou | −21,1 % | +29,2 % |
  | M'diq | −18,7 % | +30,2 % |
  | Martil | −16,3 % | +62,2 % |

  Essaouira, loin de la frontière, présente le même profil : −16,3 % de lumière pour +21,8 % de ménages.
- **Deux explications possibles, à départager :**
  1. Le choc a réduit l'activité par ménage dans tout le secteur de Tétouan. C'est cohérent avec H1, et avec la dépendance de Tétouan à la contrebande (D4).
  2. Un changement de l'éclairage public (LED) fait baisser la radiance mesurée à activité égale. Le cas d'Essaouira montre qu'une baisse de lumière avec des ménages en hausse peut exister sans contrebande.
- **Conséquence pour le contrôle synthétique (D8) :**
  - Oued Laou est dans le secteur touché : c'est une donneuse probablement contaminée. Cela renforce le test sans elle.
  - Essaouira pèse 0,16 dans Fnideq synthétique, et 0,51 sans Oued Laou. Si sa lumière est artificiellement basse, la synthétique est tirée vers le bas et l'effet est **sous-estimé**.
  - À tester : la spécification sans Oued Laou ni Essaouira.
- **Tests qui départageront :**
  - le bâti mensuel avec Dynamic World (Adam), insensible à l'éclairage ;
  - la recherche des programmes LED de Tétouan, Martil, M'diq, Fnideq et Essaouira ;
  - les lumières quotidiennes Black Marble.

## D11 (23/11/2026) : test unilatéral intégré et robustesse aux donneuses douteuses

- **Test unilatéral intégré au script** (`src/causal/controle_synthetique.py`). La statistique est l'écart moyen après le choc divisé par le RMSPE d'avant ; le rang se compte en partant de la valeur la plus basse.
  - Il complète le test bilatéral (ratio RMSPE), qui compte aussi les hausses.
  - Il est justifié parce que H1 prédit une baisse depuis le dossier de candidature.
  - On l'a pourtant ajouté après avoir vu le test bilatéral (D8) : on présentera toujours les deux.
- **Nouvelle variante : sans Oued Laou ni Essaouira.** Ce choix vient de la validation (D10), pas des résultats du contrôle synthétique. Ces deux donneuses sont les seules, hors secteur de Tétouan, à perdre de la lumière alors que leurs ménages augmentent nettement. Oued Laou est en plus voisine de Tétouan.
- **La spécification de base reste la référence**, déclarée en premier (D8). Les deux autres sont des tests de robustesse.

**Résultats pour Fnideq** (calcul du 23/11/2026, environnement de référence) :

| Spécification | Donneuses | RMSPE avant | Écart, phase 2 | Écart, phase 4 | Rang bilatéral (p) | Rang unilatéral (p) |
|---|---|---|---|---|---|---|
| Base | 15 | 4,8 | −15,3 pts (−15 %) | −40,6 pts (−38 %) | 1/16 (0,063) | 1/16 (0,063) |
| Sans Oued Laou | 14 | 5,9 | −14,6 pts (−15 %) | −37,4 pts (−36 %) | 3/15 (0,20) | 2/15 (0,13) |
| Sans Oued Laou ni Essaouira | 13 | 6,4 | −20,7 pts (−20 %) | −68,5 pts (−51 %) | 1/14 (0,071) | 1/14 (0,071) |

- **M'diq et Martil** sont au rang 1 dans les trois spécifications et aux deux tests.
- **Sans Oued Laou ni Essaouira,** la Fnideq synthétique repose sur Assilah (0,49), Al Hoceima (0,19), Harhoura (0,19) et Sidi Ifni (0,13).
- **Le placebo le plus fort est toujours Larache.** Son écart standardisé vaut −5,1, −6,8 et −6,4 selon la spécification : sa lumière croît moins que celle de sa propre synthétique. À examiner : programme LED, activité du port.
- **Placebo dans le temps** (Fnideq, faux choc en 2017T4) : écart standardisé de −0,6, −0,6 puis −1,8. Il reste loin des valeurs de Fnideq après le vrai choc (−5,0 à −8,5).

**Conclusion à reprendre dans le rapport :**
- l'écart de Fnideq à sa synthétique est négatif et grand dans les trois spécifications : de −36 % à −51 % depuis la réouverture ;
- il atteint la significativité la plus forte possible dans deux spécifications sur trois ;
- dans la troisième (sans Oued Laou), Fnideq n'est que 2ᵉ ou 3ᵉ sur 15, derrière Larache ;
- retirer les donneuses que la validation désigne comme douteuses **renforce** l'effet ; leur présence le tirait plutôt vers le bas.

## D12 (23/11/2026, Adam) : bâti mensuel par commune avec Dynamic World

- **Pourquoi :** les lumières ne disent pas si la ville a continué à se construire. Le bâti donne un deuxième indicateur satellite, **insensible à l'éclairage**. Il sert à :
  - l'analyse « structure » : construction après 2019, zones d'activités (H3) ;
  - trancher la piste LED (Points ouverts) : si le bâti ne décroche pas alors que la lumière décroche, la baisse de lumière peut venir de l'éclairage plutôt que de l'économie.
- **Source :** `GOOGLE/DYNAMICWORLD/V1` (Sentinel-2, 10 m). Probabilité de 9 classes pour chaque pixel sans nuage, à chaque passage. Vérifié le 23/11/2026 : images de 2015-07 à 2026-11 sur Fnideq, 8 à 13 images par mois.
- **Écartés :**
  - indices bruts (NDBI…) : ils confondent sol nu et bâti, fréquent dans nos communes méditerranéennes ;
  - GHSL : les années 2020 et 2025 sont modélisées (voir SOURCES_DONNEES.md) ;
  - **Google Open Buildings Temporal** (`GOOGLE/Research/open-buildings-temporal/v1`, nombre et hauteur des bâtiments, 2016-2023) : **le Maroc n'est pas couvert**. Test du 23/11/2026 : les tuiles existent, mais tous les pixels sont masqués à Fnideq, Tanger, Casablanca, Marrakech, Agadir et Laâyoune, alors que Tunis, Le Caire, Dakar et Nouakchott ont des valeurs. Dynamic World, agrégé par an, le remplace.
- **Calcul :** moyenne mensuelle de la probabilité « built » par pixel, puis par commune :
  - `part_bati` : part de la surface observée où cette moyenne est d'au moins 0,5 ;
  - `proba_bati_moy` : moyenne de la probabilité, sans seuil (test de sensibilité au seuil) ;
  - `part_observee` et `n_images` pour juger de la qualité du mois.
- **Limites :**
  - 2015-2016 : un seul satellite Sentinel-2, donc moins d'images par mois ;
  - Dynamic World voit l'**emprise** du bâti, pas sa hauteur ni son occupation. Un entrepôt vide compte comme du bâti. C'est pourquoi on le lit **avec** les lumières, pas à leur place ;
  - la série mensuelle est bruitée : à lisser ou à agréger par trimestre ou par an avant de l'interpréter.
- **Constats sur le fichier (complété le 23/11/2026, Zakariae)**, à intégrer au futur script d'analyse du bâti :
  - **Mois peu observés :** 46 commune-mois sans aucun pixel vu sans nuage (`part_bati` vide) et 118 avec `part_observee` < 0,5, dont 71 en 2015-2016. On écarte ces mois et la période de référence commence en 2017.
  - **Saisonnalité :** pour une même commune, la part bâtie détectée est plus basse en été (juillet-août) qu'en hiver. On compare donc chaque mois au même mois des années de référence, comme pour les lumières (D7), ou on agrège par année complète.
  - **Creux commun en 2022 :** la médiane des communes baisse en 2022 puis remonte en 2023. La surface bâtie ne recule pas en réalité : c'est probablement un artefact du capteur ou de la classification. Il s'annule dans une comparaison entre traitées et donneuses, mais interdit de lire les niveaux d'une année à l'autre.
  - **Lecture du test LED :** le bâti recule rarement. On compare donc son **rythme** de croissance avant et après 2019, entre traitées et donneuses, pas son niveau.
    - Si Fnideq construit nettement moins vite que ses donneuses après 2019, le choc est réel, indépendamment de l'éclairage.
    - Si elle construit au même rythme, ce n'est **pas** une preuve de l'effet LED : l'activité par bâtiment peut aussi avoir baissé (locaux vides).

## D13 (23/11/2026, Adam) : contours des deux zones d'activités

- **Pourquoi :** une zone de 10 à 15 ha fait moins d'un pixel de lumière nocturne (environ 21 ha). Pour suivre les zones elles-mêmes (H3), il faut leurs contours et des capteurs à 10 m : Dynamic World, Sentinel-1.
- **ZAEF :** polygone OpenStreetMap `way 1136596375`, dessiné en janvier 2023 : 11,0 ha, dans la commune de Fnideq. Cohérent avec les « environ 10 ha » de la presse. Licence ODbL : citer « © contributeurs OpenStreetMap ».
- **Zone industrielle de Haidara :** absente d'OSM, où seul le village de Haïdra est cartographié (nœud 9118269280).
  - **Contour détecté** avec Dynamic World : pixels dont la probabilité « bâti + sol nu » passe de moins de 0,3 (2020-01 à 2021-06) à au moins 0,5 (2025), à moins de 3 km du village, dans la commune de Fnideq.
  - Une seule tache de plus d'1 ha ressort, à 1,3 km du village. On garde son enveloppe convexe, parce que le centre du site, déjà terrassé en 2020, serait sinon exclu.
  - Résultat : 13,2 ha, proches des 15 ha annoncés par la presse.
  - Images Sentinel-2 de 2020 et 2025 : `reports/figures/04_zones_activites_2020_2025.png`, produite par `python -m src.viz.plot_zones_activites`.
  - **À confirmer à l'œil** : le terrassement est visible dès l'été 2020, alors que la presse date le lancement des travaux de fin 2021. Champ `validee = false` dans le fichier tant que ce n'est pas fait.
- **Fichier :** `data/processed/zones_activites.geojson`, produit par `src/collect/zones_activites.py`.

## D14 (23/11/2026, Adam) : Black Marble mensuel (VNP46A3) comme test de robustesse

- **Ce qui change par rapport à D1 :** D1 écartait Black Marble pour garder un seul outil (Earth Engine). On l'ajoute maintenant, **uniquement comme test de robustesse**. L'indicateur principal reste VIIRS NOAA `VCMSLCFG`.
- **Pourquoi :** même capteur, mais traitement NASA indépendant (correction de la lune, de l'atmosphère, de l'angle de visée et de la neige). Si la chute de Fnideq après octobre 2019 se retrouve dans les deux séries, elle ne vient pas du traitement NOAA.
- **Produit :** VNP46A3, collection 2 (archiveSet 5200), variable `NearNadir_Composite_Snow_Free` : composite mensuel, 15 secondes d'arc, comme NOAA. Extrait de 2014-01 à 2026-07, dernier mois publié par la NASA le 23/11/2026 (151 mois, 3 473 lignes).
- **Mensuel plutôt que quotidien (VNP46A2) :** l'analyse est mensuelle ; le quotidien coûterait des dizaines de Go pour des nuits bruitées qu'on moyennerait de toute façon. Le quotidien reste une piste pour dater la rupture à la semaine près (septembre-décembre 2019, via Earth Engine).
- **Outil :** `blackmarblepy` (Banque mondiale), dans un environnement séparé `vbm/`, car il exige pandas < 3 alors que le projet est en pandas 3.1.1 (`requirements-blackmarble.txt`).
- **Calcul :** somme des radiances par commune, pixels pondérés par leur part de surface (exactextract), sans masque des pixels éclairés. Le masque NOAA de D2 pourra être appliqué ensuite à partir des rasters mensuels conservés.
- **Qualité :** les pixels de qualité 255 (pas de valeur) sont retirés. Les parts de pixels de qualité faible (1) et comblés par l'historique (2) sont gardées en colonnes, pour filtrer les mois douteux. Un pixel comblé recopie le passé et peut masquer une rupture.
- **Volume :** 3 tuiles par mois (h17v05, h16v06, h17v06), 60 à 80 Mo chacune, environ 30 Go au total. Elles sont effacées après chaque mois. Seuls le CSV (Git) et un petit raster découpé par mois (bucket du projet) sont gardés.
- **Résultat (calcul du 23/11/2026, indice corrigé de la saisonnalité de D7, moyenne par phase, non lissé) :**

  | Phase | Fnideq NOAA | Fnideq Black Marble | Médiane donneuses, Black Marble |
  |---|---|---|---|
  | Avant (2014-01 à 2019-09) | 100,4 | 99,5 | 101,2 |
  | Fin contrebande, frontière ouverte | 85,6 | 85,7 | 112,0 |
  | Frontière fermée | 78,5 | 88,1 | 116,1 |
  | Réouverture + zone d'activités | 66,2 | 72,8 | 137,5 |

  - **La chute de Fnideq se retrouve avec le traitement NASA** : −14 points juste après la fin de la contrebande dans les deux séries, pendant que les donneuses montent.
  - Corrélation mensuelle NOAA / Black Marble : 0,82 pour Fnideq, 0,98 sur toutes les communes.
  - **Nuance :** la chute est moins forte avec Black Marble pendant la frontière fermée (88 contre 78,5).
- **Qualité à filtrer :** 1 306 commune-mois sur 3 473 ont plus de la moitié de leurs pixels calculés avec 3 nuits ou moins (`part_qualite_faible` > 0,5). 24 ont plus de la moitié de leurs pixels comblés par l'historique (`part_comblee` > 0,5).
- **Robustesse du téléchargement :** le serveur LAADS renvoie parfois des erreurs passagères (404, connexion coupée). Le script réessaie jusqu'à 5 fois ; un 404 du catalogue signifie « mois pas encore publié ».

## D15 (27/11/2026, Zakariae) : donneuses élargies, avec une règle fixée avant le calcul

- **Pourquoi :** avec 15 donneuses, la p-valeur des placebos ne peut pas descendre sous 1/16 = 0,0625 (D8). Il faut au moins 20 donneuses pour passer sous 0,05 : 1/21 ≈ 0,048. C'est l'engagement pris dans la fiche de mi-parcours.
- **Pré-enregistrement :** la règle est écrite et commitée avant toute extraction de lumière pour les nouvelles communes. Elle n'utilise que la géographie (GADM) et le recensement 2014 (HCP), jamais l'indice. L'historique Git en fait foi.
- **La règle,** appliquée aux 1 515 communes de GADM 4.1 par `python -m src.collect.donneuses_elargies` :
  1. **Littorale :** à moins de 1 km du trait de côte.
     - Le trait de côte est le pourtour de GADM, de l'embouchure de l'oued Kiss (Saïdia) au point le plus au sud-ouest de GADM. La frontière algérienne et la limite sud de GADM en sont donc exclues.
     - 1 km plutôt que « touche la mer », car GADM laisse parfois une fine bande côtière entre une commune et la mer. Azemmour, par exemple, est à 0,3 km.
  2. **Hors de la zone du choc et des frontières terrestres.** On exclut quatre provinces, dans le découpage de 2009 qu'utilise GADM :
     - Tétouan, qui inclut M'diq-Fnideq ;
     - Fahs-Anjra (frontière de Sebta) ;
     - Nador, qui inclut l'actuelle Driouch (frontière de Melilla) ;
     - Berkane-Taourirt (frontière algérienne).

     D4 excluait déjà la ville de Tétouan pour contamination. La règle étend cette exclusion à toute sa province, donc **Oued Laou sort** ; D4 la signalait déjà comme « contamination possible ».
  3. **Commune urbaine** (municipalité au RGPH 2014), comme Fnideq, M'diq et Martil.
     - Dans une commune rurale, la lumière vient de villages épars, de routes et de cultures. L'indicateur, lui, suit une économie urbaine de commerce et de services.
     - L'électrification rurale a aussi fait croître la lumière rurale avant 2019, pour une raison sans lien avec l'activité. Source à trouver : bilan du programme PERG de l'ONEE.
     - **Moulay Bousselham, Oualidia et Mirleft sortent** à cause de ce critère.
  4. **Même fourchette de taille que les 15 donneuses de D4 :** population légale 2014 entre 8 162 (Mirleft) et 194 934 (El Jadida).
     - Un arrondissement, ou une ancienne commune fusionnée, prend la population de sa ville.
     - Casablanca, Rabat, Salé, Tanger, Agadir, Safi, Kénitra, Témara et Mohammedia (208 612) dépassent le plafond.
  5. **Série complète :** aucun mois vide (D7) de 2014-01 à 2026-09. C'est une condition technique du contrôle synthétique, vérifiée par `src.causal.controle_synthetique`.
- **Résultat de la règle :** critères 1 à 4, calcul du 27/11/2026, avant toute donnée de lumière.
  - Critère 1 : 145 communes. Critère 2 : il en reste 114. Critère 3 : 43. Critère 4 : **20 donneuses**.
  - **11 donneuses viennent de D4 :** Assilah, Larache, Al Hoceima, Mehdia, Skhirate, Harhoura, Bouznika, El Jadida, Azemmour, Essaouira, Sidi Ifni.
  - **9 sont nouvelles :** El Mansouria, Sidi Rahal Chatai, Dar Bouazza, Ain Harrouda, Sidi Bouknadel, Ain Attig, Lqliaa, Gueznaia, El Ouatia.
  - Si le critère 5 en retire une, il restera 19 donneuses (p minimum = 0,05). On ne changera pas la règle pour autant.
- **Pourquoi ne pas garder aussi les communes rurales (72 donneuses) :**
  - un ajustement prend environ 4 minutes avec 71 donneuses, contre moins d'une seconde avec 15 (essai du 27/11/2026 sur des séries simulées) ;
  - les placebos demanderaient donc plus de 5 heures ;
  - surtout, les communes rurales sont moins comparables (critère 3).
- **Correspondance GADM → HCP :** `config/correspondance_hcp_littoral.csv`, qui couvre les 114 communes des critères 1 et 2.
  - Chaque nom est vérifié ; la méthode est notée dans la colonne `verification`.
  - Les arrondissements et anciennes communes fusionnées pointent vers leur ville.
  - **Trois correspondances incertaines** ne changent aucune décision : Charrate et Soualem Trifiya sont rurales de toute façon ; Gueznaia reste dans la fourchette, même si son unité GADM couvre aussi deux communes rurales voisines.
- **Ce qu'on présentera, quel que soit le résultat :**
  - pour Fnideq, M'diq et Martil : le rang et la p-valeur aux deux tests (D8, D11), les écarts par phase et les poids ;
  - **la spécification de base (15 donneuses) reste dans le rapport.** Pour la question « l'écart peut-il venir du hasard ? », on citera d'abord la spécification élargie, la seule où p peut passer sous 0,05 ;
  - toute variante ajoutée après avoir vu les résultats (retirer une donneuse, par exemple) sera étiquetée « exploratoire ».
- **Ce qu'on sait déjà (D11) :** sans Oued Laou, Larache dépassait Fnideq au test bilatéral (3ᵉ sur 15). Un rang 1 sur 21 n'est donc pas acquis ; on publiera le rang obtenu.
- **Contrôle de reproductibilité :** les 11 donneuses de D4 sont extraites une deuxième fois. Le script compare leurs lumières à celles du fichier de base ; l'écart attendu est nul.
- **Fichiers :**
  - `data/processed/selection_donneuses.csv` : les 145 communes littorales, critère par critère ;
  - `data/raw/viirs/viirs_mensuel_elargi.csv` et `data/processed/indice_mensuel_elargi.csv` ;
  - `reports/tables/sc_*_elargi.csv` et la figure `02_controle_synthetique_fnideq_elargi.png`.

  Les fichiers de base (D7 à D14) ne changent pas.

**Résultats** (calcul du 27/11/2026, après le commit de la règle `7e85a0c`, environnement de référence) :

- **Le critère 5 ne retire aucune commune.** Aucun mois n'est vide : il y a donc 20 donneuses, et la p-valeur minimale est 1/21 ≈ 0,048.
- **Contrôle de reproductibilité :** les 11 donneuses extraites deux fois ont la même lumière dans les deux fichiers. L'écart maximal de `sol_masque` vaut 5 × 10⁻¹², un simple arrondi de calcul.
- **Inférence** (deux tests, comme en D8 et D11) :

  | Commune | RMSPE avant | Ratio RMSPE | Rang bilatéral (p) | Écart standardisé | Rang unilatéral (p) |
  |---|---|---|---|---|---|
  | Fnideq | 4,3 | 12,8 | **1/21 (0,048)** | −11,9 | **1/21 (0,048)** |
  | M'diq | 4,8 | 10,9 | 2/21 (0,095) | −9,8 | **1/21 (0,048)** |
  | Martil | 4,1 | 12,3 | **1/21 (0,048)** | −11,4 | **1/21 (0,048)** |

  - **Au test bilatéral, l'avance de Fnideq est étroite.** Son ratio vaut 12,8 ; vient ensuite El Mansouria, à 11,6, une donneuse dont la lumière **monte** nettement (écart de +30,7 points). C'est elle qui passe devant M'diq.
  - **Au test unilatéral, l'avance est large.** La baisse la plus forte parmi les placebos est celle de Larache (−7,0), comme en D11, contre −9,8 à −11,9 pour les trois traitées.
  - **Placebo dans le temps** (faux choc en 2017T4) : ratio de 0,94 et écart standardisé de −0,4. La méthode ne crée pas d'effet avant le vrai choc.
- **Écart de Fnideq à sa synthétique, par phase,** comparé à la spécification de base (D8) :

  | Phase | Élargie (20 donneuses) | Base (15 donneuses) |
  |---|---|---|
  | Fin contrebande, frontière ouverte | −17,0 pts (−17 %) | −15,3 pts (−15 %) |
  | Frontière fermée | −32,3 pts (−29 %) | −21,1 pts (−21 %) |
  | Réouverture + zone d'activités | −64,3 pts (−49 %) | −40,6 pts (−38 %) |

  - Pour M'diq, les poids et les écarts sont identiques à ceux de la base. Aucune des donneuses qui ont changé ne pesait dans sa synthétique.
  - Martil : −15 %, −25 %, puis −43 %.
- **La Fnideq synthétique repose sur Ain Harrouda (0,60), Essaouira (0,24) et Gueznaia (0,16).**
  - Ain Harrouda est une commune de la périphérie de Casablanca et Mohammedia ; Gueznaia, de celle de Tanger.
  - Leur croissance après 2019 peut refléter l'étalement de ces métropoles, que Fnideq n'aurait pas connu sans le choc. **L'écart de −49 % est donc plutôt un haut de fourchette.**
  - Fnideq observée est la même dans les deux spécifications : la différence vient entièrement de la synthétique.
- **Variante exploratoire, ajoutée après avoir vu les résultats :** sans Ain Harrouda (`--donneuses elargies --exclure "Ain Harrouda"`, 19 donneuses, p minimum = 0,05).
  - Nouvelle synthétique : Essaouira 0,36, Gueznaia 0,27, Assilah 0,19, Ain Attig 0,14, Harhoura 0,05.
  - Écart en phase 4 : **−49,0 %, inchangé.** L'ampleur ne dépend donc pas d'Ain Harrouda.
  - Rang unilatéral : 1/20 (p = 0,05). Rang bilatéral : 2/20 (p = 0,10), derrière El Mansouria.
- **Conclusion à reprendre dans le rapport :**
  - **la règle fixée à l'avance place Fnideq au premier rang sur 21 aux deux tests (p = 0,048)** ; elle fait de même pour Martil ;
  - l'écart à la synthétique va de −38 % (base) à −49 % (élargie) depuis la réouverture, selon les donneuses ;
  - au test unilatéral, Fnideq est 1ʳᵉ dans la base, dans la spécification élargie et dans la variante sans Ain Harrouda. Seule la variante de base sans Oued Laou (D11) la classe 2ᵉ, derrière Larache ;
  - le test bilatéral est le plus fragile, car il est sensible à une donneuse en forte hausse (El Mansouria) ;
  - **la réserve des LED reste entière :** ces résultats viennent tous du même capteur.

## D16 (28/11/2026, Zakariae) : deuxième indicateur, les dépôts et crédits bancaires par localité (Bank Al-Maghrib)

- **Pourquoi :**
  - Les lumières VIIRS peuvent baisser sans baisse d'activité, à cause du passage aux LED. Black Marble (D14) ne lève pas ce doute, car c'est le même capteur.
  - Il faut donc une mesure qui ne dépend pas de l'éclairage. La recherche de sources du 28/11/2026 (`docs/Sources de données activité Fnideq.md`) en trouve une seule qui remplit les trois critères : avant et après le choc, mêmes données pour les donneuses, au moins le niveau de la préfecture.
  - C'est la série de Bank Al-Maghrib (BAM) **« Répartition par localités, des guichets, des dépôts et des crédits des banques »**.
- **La source :**
  - 138 PDF mensuels, de 2014-01 à 2026-06. **L'année 2015 est absente de la page.**
  - Pour chaque localité où sont installées au moins 3 banques : le nombre de guichets, les dépôts et les crédits (comptés au lieu de décaissement), en milliers de DH, en fin de mois.
  - Fnideq (code 726, écrit « FNIDEK » en 2014), M'diq (728) et Martil (727) sont séparées. Tétouan (720) aussi.
- **Extraction** (`python -m src.collect.bam`) :
  - Le script lit chaque case du PDF, son texte et sa position, avec la seule bibliothèque standard de Python : ni OCR, ni outil externe.
  - Le mois est lu dans l'en-tête du fichier, pas dans son nom : les noms de fichiers changent d'une année à l'autre.
  - **Contrôle :** pour chaque fichier, la somme des localités doit égaler la ligne « SOUS-TOTAL » au millier de DH près, pour les guichets, les dépôts et les crédits.
  - Un fichier qui n'est pas ce tableau, ou qui échoue au contrôle, est écarté et signalé. Son mois reste vide : on n'interpole pas.
- **La règle des donneuses**, fixée avant tout calcul :
  - Ce sont les 20 donneuses élargies de D15 qui ont **leur propre ligne, avec dépôts et crédits, chaque mois où les communes traitées en ont une**.
  - On ne rattache aucune commune à une autre localité. Par exemple, Mehdia n'est pas rattachée à Kénitra, qui dépasse le plafond de taille de D15.
  - **D'après deux fichiers** (janvier 2014 et janvier 2026), cela devrait donner 15 donneuses :
    - Aïn Harrouda, Al Hoceima, Assilah, Azemmour, Bouznika, Dar Bouazza, El Jadida, Essaouira, Harhoura, Sidi Ifni (« IFNI »), Larache, Lqliaa, Sidi Bouknadel, Sidi Rahal Chatai, Skhirate.
    - Sortent Mehdia et El Ouatia (absentes), El Mansouria et Gueznaia (regroupées dans « autres localités »), et Aïn Attig (regroupée en janvier 2014).
    - La liste exacte sortira de l'application de la règle à tous les mois.
  - Avec 15 donneuses, la p-valeur minimale est 1/16 = 0,0625. **Ce test corrobore celui des lumières ; il ne le remplace pas.**
- **L'indicateur :** la même formule que D7.
  - Indice = 100 × montant du mois ÷ moyenne du même mois calendaire sur les années de base 2014, 2016, 2017 et 2018 (2015 manque).
  - Moyenne trimestrielle, trimestres complets seulement.
  - **Pas de déflation :** les prix sont communs à toutes les communes, donc l'inflation change l'échelle de l'écart en points, mais à peu près pas son signe ni le rang des placebos.
- **Le contrôle synthétique :** identique à D8 et D11.
  - Pas trimestriel, début du traitement en 2019T4.
  - Prédicteurs : moyenne de la période avant, et moyennes annuelles 2014, 2016, 2017, 2018 et 2019.
  - Deux tests (ratio RMSPE et écart standardisé), et le placebo dans le temps en 2017T4.
- **Variables et sens des tests, fixés à l'avance :**
  - **Dépôts : variable principale, pour H1 et H2.** Le test unilatéral cherche une baisse.
  - **Crédits : variable secondaire, pour H3.** Le sens n'est pas fixé à l'avance : une reconversion ferait monter les crédits, un décrochage les ferait baisser. On ne lit que le test bilatéral.
  - **Guichets :** description seulement. Leur nombre baisse partout au Maroc après 2019.
- **Biais connus, à rappeler dans le rapport :**
  - Les dépôts sont comptés à l'agence, pas au domicile du titulaire : un habitant de Fnideq peut avoir son compte à Tétouan.
  - Les Marocains résidant à l'étranger (MRE) déposent selon leur propre calendrier, surtout l'été.
  - Les crédits sont comptés au lieu de décaissement, pas au lieu de l'investissement. Quelques gros dossiers peuvent peser lourd.
  - La « localité » bancaire n'est pas exactement la commune. La recherche du 28/11 note que les guichets de Fnideq, M'diq et Martil en décembre 2019 (36) égalent le total de la préfecture publié par le HCP pour 2019. C'est à revérifier.
- **Ce qu'on savait déjà en écrivant cette règle (transparence) :**
  - La recherche du 28/11 a lu quelques valeurs (décembre 2014, décembre 2019, avril 2026) et calculé des croissances brutes : dépôts de Fnideq +22 % puis +20 %, M'diq +40 % puis +55 %, Martil +66 % puis +76 %, ensemble du pays +23 % puis +45 %.
  - **Aucun contrôle synthétique n'avait été calculé.** La règle n'ignore donc pas la tendance brute. Ce qui est fixé à l'avance, ce sont les donneuses, la méthode et la lecture des tests.
- **Ce qu'on présentera, quel que soit le résultat :**
  - pour les dépôts et pour les crédits : rangs et p-valeurs, écarts par phase, poids ;
  - si les dépôts ne décrochent pas, on le dira : cela affaiblirait H1, ou montrerait que les lumières captent autre chose que l'activité ;
  - toute variante ajoutée après coup (retirer une donneuse, déflater…) sera étiquetée « exploratoire ».
- **Fichiers :**
  - `config/correspondance_bam.csv` : codes BAM de nos communes ;
  - `data/raw/bam/bam_localites_mensuel.csv` : toutes les localités, tous les mois ;
  - `data/raw/bam/bam_fichiers.csv` : chaque PDF, son mois et le résultat du contrôle ;
  - `data/processed/indice_bam.csv` ;
  - les tables `reports/tables/sc_*_bam_*.csv`.

  Les PDF eux-mêmes ne sont pas versionnés : ils restent dans `data/raw/bam/pdf/`, et `bam_fichiers.csv` garde leur adresse et leur empreinte.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `fcca532`, poussé sur GitHub avant le calcul) :

- **Extraction :** 137 PDF sur 138 passent le contrôle du sous-total. Celui de novembre 2020 est un autre tableau (20 « rayons d'action », pas des localités) et il est écarté. Il reste 45 trimestres complets : 2015 et 2020T4 manquent.
- **Donneuses :** la règle en retient **15**, exactement la liste attendue. Le p minimum est donc 1/16 = 0,0625.
- **Dépôts (variable principale) :**

  | Commune | RMSPE avant | Ratio RMSPE | Rang bilatéral (p) | Écart standardisé | Rang unilatéral (p) | Écart phase 2 / 3 / 4 |
  |---|---|---|---|---|---|---|
  | **Fnideq** | 1,3 | 24,1 | 2/16 (0,125) | −20,6 | 2/16 (0,125) | −2 % / −8 % / **−23 %** |
  | M'diq | 1,4 | 9,4 | 6/16 (0,375) | −7,9 | 3/16 (0,188) | +1 % / −3 % / −9 % |
  | Martil | 2,0 | 33,3 | 2/16 (0,125) | −28,1 | 2/16 (0,125) | −1 % / −14 % / **−28 %** |

  - **Une seule donneuse passe devant Fnideq et Martil : El Jadida** (ratio 33,6, écart standardisé −28,1). Ses dépôts croissent bien moins vite que ceux de sa synthétique. Comme c'est la plus grande des donneuses, les autres la reproduisent sans doute mal. À examiner.
  - **La Fnideq synthétique repose sur Al Hoceima (0,72), Skhirate (0,15) et Dar Bouazza (0,14).** L'écart se creuse lentement : environ −2 points jusqu'à mi-2020, puis −8 % pendant la fermeture, puis −23 % depuis la réouverture.
  - **Placebo dans le temps** (faux choc en 2017T4) : ratio de 4,6 et écart standardisé de −2,8, contre −20,6 après le vrai choc. Le ratio est gonflé par un ajustement presque parfait (RMSPE avant de 0,5 point). L'écart reste petit, sans être nul. Il est compatible avec les quotas de 2017-2018 au Tarajal, ou avec du bruit.
- **Crédits (variable secondaire, test bilatéral seulement) :**
  - **Fnideq : +5 % depuis la réouverture, rang 15/16 (p = 0,94).** Ses crédits suivent leur synthétique. La « hausse des crédits » vue en lecture brute par la recherche du 28/11 disparaît face à des communes comparables.
  - M'diq : −28 %, rang 8/16. Martil : −29 %, rang 4/16.
  - Les crédits sont très volatils chez les donneuses : ratios jusqu'à 70, écarts de ±150 points, sans doute à cause de gros dossiers. Cette variable informe peu. **Elle ne montre ni effondrement, ni reconversion par le crédit** : H3 n'y trouve pas d'appui.
- **Conclusion à reprendre dans le rapport :**
  - **Les dépôts confirment la direction du choc pour Fnideq et Martil**, avec une mesure qui ne doit rien à l'éclairage. Les deux communes ont le 2ᵉ plus fort décrochage sur 16, aux deux tests. Le passage aux LED ne peut donc pas expliquer à lui seul la baisse mesurée par les lumières à Fnideq.
  - **Ce n'est pas significatif au seuil de 5 %** (p = 0,125, rang 2/16) : c'est une corroboration indépendante, comme D16 l'avait prévu, pas une preuve.
  - **L'effet est plus faible et plus tardif dans les dépôts que dans les lumières :** −2 % contre −15 % dans la phase 2, et −23 % contre −38 % (base) ou −49 % (élargie) depuis la réouverture. On l'attend d'un stock d'épargne, qui réagit avec retard à une perte de revenu, alors que la lumière suit l'activité au jour le jour.
  - **M'diq décroche dans les lumières (−45 %) mais à peine dans les dépôts (−9 %, rang 6/16).** Pour M'diq, la baisse de lumière n'est pas confirmée : la piste LED, ou un effet propre au tourisme et aux MRE, y gagne du poids. **H2 est à revoir :** Fnideq et Martil sont touchées, M'diq beaucoup moins.
- **Mise à jour du 29/11/2026 (D27) :** avec 37 donneuses de même taille dans tout le pays, l'écart des dépôts depuis la réouverture n'est plus que de −8 % pour Fnideq (9ᵉ sur 38) et de −5 % pour Martil (19ᵉ sur 38). L'ampleur de D16 dépend donc du groupe côtier ; seule la direction tient. Voir D27.

## D17 (28/11/2026, Zakariae) : différence-de-différences et étude d'événement, sur les lumières et les dépôts

- **Pourquoi :**
  - C'est le résultat « de secours » promis dans la fiche de mi-parcours.
  - C'est aussi la version la plus lisible : un seul coefficient, « Fnideq face à la moyenne des donneuses », avec un intervalle de confiance.
  - L'étude d'événement montre, trimestre par trimestre, si Fnideq et les donneuses évoluaient en parallèle avant le choc. C'est la condition de validité de la DiD.
- **Données :** les mêmes que les contrôles synthétiques, au pas trimestriel (trimestres complets seulement).
  - **Lumières :** indice VIIRS de D7. Traitées : fichier de base. Témoins : les **20 donneuses élargies de D15** (statut `donneuse_elargie`).
  - **Dépôts :** indice Bank Al-Maghrib de D16. Témoins : les **15 donneuses de D16**.
- **Le modèle**, pour une commune traitée à la fois, face à toutes les donneuses :
  - ln(indice) = effet commune + effet trimestre + β × (commune traitée × après le choc) + erreur.
  - « Après le choc » commence en 2019T4.
  - β est en points de log ; on le traduit en pourcentage : 100 × (e^β − 1).
  - Une variante remplace β par trois coefficients, un par phase de D8 (fin de la contrebande, frontière fermée, réouverture).
- **L'étude d'événement :**
  - un coefficient par trimestre, avec 2019T3 (dernier trimestre avant le choc) comme référence ;
  - avant le choc, les coefficients doivent rester proches de 0.
  - **Test des tendances d'avant :** la pente de l'écart traitée − donneuses avant 2019T4, en % par an, comparée à la même pente pour chaque donneuse traitée à tort. Si la pente de Fnideq est parmi les plus extrêmes, la DiD n'est pas crédible pour Fnideq, et on le dira.
- **L'inférence :**
  - Avec une seule commune traitée, les écarts-types groupés par commune sous-estiment l'incertitude (Conley et Taber, 2011, *Review of Economics and Statistics* 93(1), 113-125). On donne l'intervalle de confiance à 95 % qu'ils produisent, **à titre indicatif seulement**.
  - **Le test retenu est par permutation, comme les placebos de D8.** On ré-estime β en traitant à tort chaque donneuse, avec les autres donneuses comme témoins.
  - p-valeur unilatérale, puisque H1 prédit une baisse : rang du β de la commune traitée, en partant du plus négatif, divisé par le nombre d'unités.
  - Le minimum est 1/21 ≈ 0,048 pour les lumières, et 1/16 = 0,0625 pour les dépôts.
- **Ce que la DiD ajoute, et sa limite :**
  - Le témoin est la moyenne simple des donneuses, sans pondération : c'est simple à expliquer, et cela ne dépend d'aucune optimisation.
  - Mais si Fnideq avait déjà une tendance différente avant 2019, la DiD prend cette tendance pour un effet. L'étude d'événement le montrera.
  - **Le contrôle synthétique reste la référence pour l'ampleur** (D8, D15, D16).
- **Ce qu'on présentera, quel que soit le résultat :**
  - pour Fnideq, M'diq et Martil, sur les lumières et sur les dépôts : β en %, l'intervalle indicatif, la p-valeur de permutation et les coefficients par phase ;
  - l'étude d'événement de Fnideq pour les deux indicateurs, avec le test des tendances d'avant.
- **Fichiers :**
  - `src/causal/did.py` ;
  - `reports/tables/did_effets.csv`, `did_placebos.csv` et `did_evenements.csv` ;
  - `reports/figures/05_did_etude_evenement_fnideq.png`.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `b01890e`, poussé sur GitHub avant le calcul) :

- **Effet moyen depuis 2019T4** (IC à 95 % indicatif ; test par permutation) :

  | Indicateur | Commune | Effet | IC indicatif | Rang (p) | Pente d'avant | Rang de la pente |
  |---|---|---|---|---|---|---|
  | Lumières | **Fnideq** | **−46 %** | −50 à −41 % | **1/21 (0,048)** | −4,5 % par an | 6/21 |
  | Lumières | M'diq | −40 % | −45 à −35 % | 1/21 (0,048) | −1,3 % par an | 18/21 |
  | Lumières | Martil | −38 % | −43 à −33 % | 2/21 (0,095) | −2,1 % par an | 14/21 |
  | Dépôts | **Fnideq** | **−24 %** | −31 à −16 % | 2/16 (0,125) | −1,9 % par an | 10/16 |
  | Dépôts | M'diq | −5 % | −14 à +5 % | 8/16 (0,50) | +0,5 % par an | 13/16 |
  | Dépôts | Martil | +7 % | −4 à +18 % | 12/16 (0,75) | +3,5 % par an | 3/16 |

- **Par phase, pour Fnideq :** lumières −28 %, −34 % puis −52 % ; dépôts −8 %, −14 % puis −29 %.
- **Les tendances d'avant, d'après l'étude d'événement (figure 05) :**
  - **Lumières de Fnideq :** l'écart aux donneuses baisse déjà avant le choc, de +23 % en 2014-2016 à +8 % en 2017-2018, puis −3 % en 2019. Fnideq croissait moins vite que la moyenne des donneuses. Le recul de 2017 coïncide avec les quotas du Tarajal (D15), mais ce lien n'est pas démontré.
  - Après 2019T4, la chute s'accélère nettement : −21 % en 2020, puis −55 % en 2026.
  - **La DiD des lumières (−46 %) gonfle donc l'effet**, puisqu'elle prend une partie de la tendance d'avant pour un effet. Le contrôle synthétique, qui reproduit cette tendance, reste la référence pour l'ampleur : −38 % (D8) à −49 % (D15). La pente de Fnideq (6ᵉ sur 21) n'est pas parmi les plus extrêmes : la DiD reste lisible, mais pas pour l'ampleur.
  - **Dépôts de Fnideq :** une légère pente avant (−1,9 % par an, 10ᵉ sur 16, pas extrême), puis une baisse qui s'accélère à partir de 2021. L'effet (−24 %) rejoint celui du contrôle synthétique (−23 %, D16). Seule Al Hoceima, placebo, fait plus bas (−25 %, avec sa propre pente de −4,4 % par an).
  - **Dépôts de Martil : la DiD n'est pas crédible.** Martil croissait plus vite que les donneuses avant le choc (+3,5 % par an, 3ᵉ pente sur 16), puis cette avance s'arrête. La DiD, qui compare à une moyenne simple, trouve +7 %. Le contrôle synthétique, qui reproduit la pente (Dar Bouazza pèse 0,66), trouve −28 % (D16). On retient le contrôle synthétique.
- **Variante exploratoire, ajoutée après avoir vu les résultats :** retirer à chaque unité sa propre tendance linéaire d'avant, prolongée après le choc.
  - Lumières : Fnideq −28 %, M'diq −35 %, Martil −30 %, toutes 2ᵉ sur 21.
  - Dépôts : Fnideq −15 % (2ᵉ sur 16), M'diq −8 %, Martil −14 % (3ᵉ sur 16).
  - **L'effet survit au retrait des tendances, avec une ampleur plus faible.** Cette variante reste fragile : prolonger une droite sur sept ans exagère les placebos à forte pente (Sidi Rahal Chatai, +11 % par an avant, tombe à −47 %).
- **Conclusion à reprendre dans le rapport :**
  - **la DiD confirme la rupture de fin 2019** dans les deux indicateurs. Fnideq a le plus fort décrochage des lumières sur 21 (p = 0,048), et le 2ᵉ des dépôts sur 16 ;
  - **pour l'ampleur, on retient le contrôle synthétique**, qui tient compte des tendances d'avant. La DiD sert de présentation simple et de contrôle ;
  - **pour M'diq, les deux méthodes concordent** : forte baisse des lumières (−40 %), faible baisse des dépôts (−5 % à −9 %). Cela renforce la lecture de D16 sur H2.

## D18 (28/11/2026, Zakariae) : contrôle synthétique sur Black Marble

- **Pourquoi :**
  - C'est un engagement de la fiche de mi-parcours.
  - Black Marble (D14) vient du même capteur que NOAA, mais avec un traitement NASA indépendant : correction de la lune, de l'atmosphère et de la neige. Si le contrôle synthétique trouve le même résultat, il ne vient pas du traitement NOAA.
  - **Rappel :** cela ne lève pas le doute sur les LED, puisque c'est le même capteur. Ce test-là revient au filtre de Kalman (tâche 28 du plan).
  - Le résultat dit aussi quelle série de lumière faire entrer dans le filtre de Kalman.
- **Données :**
  - `sol_bm`, la somme des radiances Black Marble par commune, de 2014-01 à 2026-07 (D14). Mêmes 23 communes que NOAA.
  - **Pas de filtre de qualité**, comme le tableau de D14. Les 24 commune-mois comblés par la NASA (`part_comblee` > 0,5) sont gardés et signalés.
  - Indice de D7 : 100 × `sol_bm` ÷ moyenne du même mois sur 2014-2018. Fichier `data/processed/indice_blackmarble.csv` (`python -m src.indicator.indice --jeu blackmarble`).
- **Donneuses :** les **15 donneuses de D4**. Black Marble n'a été extrait que pour elles. La comparaison se fait donc directement avec D8 (NOAA, mêmes donneuses), et le p minimum est 1/16 = 0,0625.
- **Méthode :** identique à D8 et D11.
  - Pas trimestriel (trimestres complets : jusqu'à 2026T2), début du traitement en 2019T4.
  - Mêmes prédicteurs, deux tests (ratio RMSPE et écart standardisé), placebo dans le temps en 2017T4.
  - Commande : `python -m src.causal.controle_synthetique --indicateur blackmarble`.
- **Lecture fixée à l'avance :**
  - si Fnideq garde le 1ᵉʳ rang et un écart du même ordre que D8 (−38 % depuis la réouverture), le résultat ne dépend pas du traitement NOAA ;
  - un écart moins profond pendant la fermeture de la frontière est attendu, puisque D14 le montrait déjà en moyenne par phase (88 contre 78,5) ;
  - si le rang ou l'écart change nettement, on le dira, et on cherchera d'où vient la différence entre les deux traitements.
- **Ce qu'on savait déjà (transparence) :** les moyennes par phase de Fnideq et de la médiane des donneuses sous Black Marble (D14). Aucun contrôle synthétique n'avait été calculé.
- **Fichiers :** `data/processed/indice_blackmarble.csv` ; `reports/tables/sc_*_blackmarble.csv` ; `reports/figures/02_controle_synthetique_fnideq_blackmarble.png`.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `20a1231`, poussé sur GitHub avant le calcul) :

| Commune | RMSPE avant (NOAA) | Écart phase 2 / 3 / 4, Black Marble | Même écart, NOAA (D8) | Rang bilatéral (p) | Rang unilatéral (p) |
|---|---|---|---|---|---|
| **Fnideq** | 7,2 (4,8) | −13 % / −15 % / **−33 %** | −15 % / −21 % / −38 % | 5/16 (0,31) | 2/16 (0,125) |
| M'diq | 5,3 (4,8) | −4 % / −7 % / −34 % | −10 % / −20 % / −45 % | 3/16 (0,19) | 2/16 (0,125) |
| Martil | 7,8 (4,0) | −10 % / −19 % / −41 % | −9 % / −15 % / −34 % | 4/16 (0,25) | 2/16 (0,125) |

- **L'ampleur et la date tiennent.** Avec le traitement NASA, Fnideq perd 13 % dès la fin de la contrebande (15 % avec NOAA), puis 33 % depuis la réouverture (38 % avec NOAA). Comme D14 l'annonçait, la baisse est moins profonde pendant la fermeture de la frontière.
- **Placebo dans le temps** (faux choc en 2017T4) : ratio de 1,5 et écart standardisé de +0,1. Aucun effet avant le vrai choc.
- **La significativité, elle, ne tient pas :** Fnideq passe 5ᵉ au test bilatéral et 2ᵉ au test unilatéral. **Le changement est net, et on le dit, comme D18 le prévoyait.** D'où vient la différence :
  - **Fnideq est moins bien reproduite avant le choc :** RMSPE de 7,2 points avec Black Marble, contre 4,8 avec NOAA. Pour un écart du même ordre après le choc, l'écart standardisé tombe de −7,0 à −3,9, et le ratio de 7,4 à 4,3. Les placebos, eux, ne sont pas plus bruités (RMSPE avant médian de 6,5 contre 7,4).
  - **Une explication probable : la série Black Marble n'a pas de masque des pixels éclairés** (D14). Elle additionne aussi le bruit des pixels sombres, alors que NOAA ne garde que les pixels éclairés (D2). La Banque mondiale (Roberts, 2021, tableau 1) trouve justement qu'une lumière non masquée n'a aucun lien significatif avec le PIB, et qu'une lumière masquée en a un. Corrélation mensuelle entre les deux indices de Fnideq : 0,80.
  - **Au test unilatéral, seul Larache passe devant les trois traitées** (écart standardisé −5,7). C'était déjà le placebo le plus fort avec NOAA (D11) : sa lumière baisse sans cause connue. À examiner, avec la piste LED.
  - **Au test bilatéral,** Skhirate et Moulay Bousselham passent devant, avec des hausses (+28 et +52 points).
- **Conclusion à reprendre dans le rapport :**
  - le traitement NASA confirme **la date et l'ampleur** de la rupture (−33 % contre −38 %) ;
  - il ne confirme pas **la significativité**, sans doute parce que la série Black Marble n'est pas masquée. C'est la série NOAA masquée, la seule nettoyée comme le recommande la Banque mondiale, qui reste l'indicateur principal ;
  - **conséquence pour le filtre de Kalman :** la lumière NOAA y entre comme mesure principale. Black Marble pourra entrer comme seconde mesure bruitée : le filtre lui donnera un poids plus faible s'il est moins fiable ;
  - **suite à donner :** appliquer le masque de D2 aux rasters mensuels de Black Marble, conservés par Adam (D14), puis refaire ce test (exploratoire, puisque ajouté après ce résultat).

## D19 (28/11/2026, Zakariae) : filtre de Kalman, un indice d'activité qui fusionne lumières et dépôts

- **Pourquoi :**
  - On a deux mesures bruitées de la même activité, chacune avec ses défauts. Les lumières sont exposées aux LED et au bruit (D10, D18). Les dépôts forment un stock, qui réagit lentement, et il leur manque des mois (D16).
  - Le filtre de Kalman, utilisé en navigation (GPS, centrales inertielles), estime un **état caché** à partir de plusieurs mesures, en donnant à chacune un poids qui dépend de sa fiabilité.
  - Il permet aussi de séparer ce que la lumière fait « en plus » de l'activité : passage aux LED, halo, capteur.
  - Il se met à jour chaque mois, quand une nouvelle donnée arrive : c'est l'outil du « temps quasi réel » de la thématique 05.
- **Communes :**
  - Fnideq, M'diq, Martil, et les **15 donneuses de D16**, les seules qui ont à la fois lumières et dépôts.
  - Tétouan est ajoutée pour la description seulement.
- **Séries mensuelles,** de 2014-01 à 2026-09 :
  - lumière : y₁ = 100 × ln(indice VIIRS NOAA ÷ 100). L'indice est celui de D7 ; la série NOAA masquée est retenue d'après D18 ;
  - dépôts : y₂ = 100 × ln(indice des dépôts ÷ 100), l'indice de D16 ;
  - les mois sans dépôts (2015, novembre 2020, après juin 2026) restent vides : le filtre les traite sans interpolation.
- **Le modèle :** le même pour chaque commune, avec **les mêmes paramètres pour toutes**.

  | Équation | Lecture |
  |---|---|
  | aₜ = aₜ₋₁ + bruit | Activité, état caché, marche aléatoire |
  | sₜ = sₜ₋₁ + bruit | Composante propre à la lumière (LED, halo, capteur) |
  | dₜ = ρ dₜ₋₁ + (1 − ρ) λ aₜ₋₁ + bruit | Dépôts : un stock qui rejoint lentement le niveau d'activité, à la vitesse 1 − ρ |
  | y₁ = aₜ + sₜ + bruit | Mesure de la lumière |
  | y₂ = dₜ + bruit | Mesure des dépôts |

  - Il y a sept paramètres : cinq variances, ρ entre 0 et 1, et λ.
  - Ils sont estimés en maximisant la somme des vraisemblances **des donneuses**, qui n'ont pas subi le choc. Chaque commune est toujours estimée sans elle-même : les traitées et Tétouan avec les 15 donneuses, chaque donneuse avec les 14 autres. Le traitement est donc le même pour toutes, placebos compris.
  - On part de trois points de départ, et on garde la meilleure vraisemblance (statsmodels et scipy).
  - **Pourquoi des paramètres communs :** un premier essai sur des données simulées, avec des paramètres propres à chaque commune, a échoué. On avait injecté une fausse baisse « propre à la lumière » à M'diq, et le modèle l'a attribuée à l'activité : une commune pouvait « détacher » ses dépôts de son activité, et la séparation n'était plus identifiable.
  - **Avec des paramètres communs, le test sur données simulées réussit** (valeurs inventées, aucun calcul sur les vraies données) :
    - la fausse baisse propre à la lumière de M'diq (−30) est retrouvée à −16, 1ʳᵉ sur 16. Le test est donc prudent : il en voit environ la moitié ;
    - la fausse baisse d'activité de Fnideq (−25) est attribuée à l'activité, 1ʳᵉ sur 16, et sa composante lumière reste banale ;
    - Martil, sans choc simulé, se classe au milieu.
  - **Pourquoi cette équation des dépôts :** si on les reliait directement à l'activité du mois, leur lenteur ferait passer la chute brutale de la lumière en octobre 2019 pour un effet « propre à la lumière ».
- **Les trois usages :**
  1. **Indice d'activité filtré,** aₜ|ₜ. Il n'utilise que les mois passés : l'après-choc ne remonte pas dans l'avant. Il est remis en base 100 : 100 × exp(a ÷ 100). C'est aussi l'indicateur de temps réel du tableau de bord.
  2. **Contrôle synthétique sur cet indice,** avec les mêmes règles que D8 et D11 et les 15 donneuses de D16 (p minimum = 0,0625) : `--indicateur kalman`.
  3. **Test de la piste LED :** pour chaque commune, la variation de la composante propre à la lumière, lissée (sₜ|T), entre l'avant (2014-01 → 2019-09) et la réouverture (2022-05 → 2026-06). Rang des traitées parmi les donneuses, du plus négatif.
- **Lecture fixée à l'avance :**
  - si le contrôle synthétique sur l'indice filtré trouve un décrochage de Fnideq du même ordre que D8 et D16, avec un rang élevé, la fusion confirme les deux résultats ;
  - si la composante propre à la lumière baisse parmi les plus fortement à M'diq, mais pas à Fnideq, la baisse de lumière de M'diq vient en partie d'un facteur qui touche la lumière sans toucher les dépôts. Le test ne dit pas lequel : LED, ou une activité peu bancarisée (tourisme, dépôts des MRE). On le dira ;
  - si une estimation ne converge pas, ou donne un ρ collé à 0 ou à 1, on le signale, et toutes les communes restent dans l'analyse : pas de tri après coup.
- **Limites :**
  - les paramètres sont estimés sur toute la période : les états sont filtrés sans regarder l'avenir, mais pas l'estimation des variances ;
  - la séparation entre activité et composante propre à la lumière repose entièrement sur les dépôts et sur la forme d'ajustement choisie ;
  - la composante lissée utilise les mois d'avant et d'après : elle étale une rupture brutale sur un ou deux ans, des deux côtés. On ne lit donc pas la date d'un passage aux LED sur cette courbe, seulement l'écart entre les deux périodes ;
  - le filtre part d'un état connu : la première lumière et le premier dépôt observés. Un départ « diffus » créait un pic artificiel sur les premiers mois, constaté sur les données simulées ;
  - les dépôts gardent leurs propres biais (D16).
- **Fichiers :**
  - `src/indicator/kalman.py` ;
  - `data/processed/indice_kalman.csv` ;
  - `reports/tables/kalman_parametres.csv` et `kalman_led.csv` ;
  - `reports/figures/06_kalman_fnideq_mdiq.png` ;
  - les tables `reports/tables/sc_*_kalman.csv`.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `9b0b14f`, poussé sur GitHub avant le calcul) :

- **Paramètres :** les 16 estimations convergent, et elles sont stables d'une donneuse retirée à l'autre. Avec toutes les donneuses :
  - le bruit de mesure de la lumière est grand (écart-type d'environ 10 points de log par mois), celui des dépôts petit (0,6). D'un mois à l'autre, le filtre fait donc surtout confiance aux dépôts ;
  - ρ = 0,985 : les dépôts rejoignent l'activité très lentement, avec une demi-vie d'environ 4 ans. À court terme, c'est la lumière qui informe l'activité ; à long terme, ce sont les dépôts ;
  - λ = 2,2 : un point d'activité correspond à 2,2 points de dépôts à long terme. Une partie de ce chiffre vient sans doute de la croissance nominale des dépôts, en dirhams courants (D16), alors que la lumière n'a pas d'inflation.
- **Contrôle synthétique sur l'activité filtrée** (15 donneuses de D16, p minimum = 0,0625) :

  | Commune | RMSPE avant | Écart phase 2 / 3 / 4 | Rang bilatéral (p) | Rang unilatéral (p) |
  |---|---|---|---|---|
  | **Fnideq** | 3,7 | −19 % / −31 % / **−35 %** | 2/16 (0,125) | **1/16 (0,0625)** |
  | M'diq | 3,5 | −8 % / −13 % / −20 % | 5/16 (0,31) | 3/16 (0,19) |
  | **Martil** | 2,4 | −8 % / −15 % / **−26 %** | **1/16 (0,0625)** | **1/16 (0,0625)** |

  - Au test bilatéral, seule Dar Bouazza, placebo en forte **hausse**, passe devant Fnideq.
  - **Placebo dans le temps** (faux choc en 2017T4) : ratio de 3,6, écart standardisé de −2,7 contre −12,6 après le vrai choc. Petit, sans être nul, comme pour les dépôts (D16).
  - La Fnideq synthétique repose sur Aïn Harrouda (0,80) et Sidi Ifni (0,15).
- **Test de la piste LED, tel que fixé à l'avance :**
  - la composante propre à la lumière baisse davantage dans les trois traitées que dans toutes les donneuses : Martil −49, M'diq −43, Fnideq −38 points de log, contre −36 pour la donneuse la plus basse (Essaouira). Les trois sont 1ʳᵉ sur 16. Tétouan fait −47 ;
  - **mais la figure 06 montre que cette composante baisse régulièrement depuis 2014** dans les traitées, d'environ −4 à −6 points par an, avant comme après le choc. Ce n'est pas une rupture en 2019 : la lumière de la zone de Tétouan croît moins vite que ses dépôts depuis le début de la série.
- **Variante exploratoire, ajoutée après avoir vu la figure :** l'écart de la composante lumière à sa propre tendance d'avant 2019, pendant la réouverture.
  - M'diq −14,5 (2ᵉ sur 16), Fnideq −10,1 (3ᵉ), Martil −7,1 (3ᵉ). Une donneuse, Sidi Rahal Chatai, fait −19,5.
  - **Après le choc, il n'y a donc pas de chute nette propre à la lumière.**
- **Conclusion à reprendre dans le rapport :**
  - **la fusion des deux mesures confirme le décrochage de Fnideq (−35 %) et de Martil (−26 %)**, avec le meilleur rang possible à 15 donneuses au test unilatéral (p = 0,0625). M'diq reste moins touchée (−20 %), comme en D16 et D17 ;
  - **l'ampleur fusionnée (−35 %) se place entre la lumière (−38 % à −49 %) et les dépôts (−23 %)** ;
  - **la lumière de la zone de Tétouan décroche de ses dépôts depuis 2014, pas depuis 2019.** C'est ce qui gonfle l'ampleur mesurée par la lumière, dans les trois traitées et à Tétouan. Trois causes possibles, que ce test ne départage pas :
    - un passage progressif aux LED ;
    - des dépôts portés par autre chose que l'activité locale (MRE, bancarisation) ;
    - une économie peu bancarisée : la contrebande se payait en espèces, et les dépôts en voient mal la perte ;
  - **la lecture fixée à l'avance ne se vérifie pas.** On attendait une composante lumière en baisse à M'diq seulement. On trouve une dérive qui touche toute la zone, et qui commence avant le choc.

## D20 (28/11/2026, Zakariae, tâche 16 d'Adam) : dater le passage aux LED, ce que documentent les sources publiques

- **Pourquoi :** les lumières peuvent baisser sans baisse d'activité quand l'éclairage public passe aux LED, que le capteur VIIRS voit mal (D10, D18, D19). Il faut savoir **quand** nos communes ont changé leur éclairage, pour savoir quelles phases ce biais peut toucher.
- **Nature :** un constat documentaire, pas un test statistique. Il n'y a donc pas de règle à fixer avant le calcul.
- **Méthode :** recherche le 28/11/2026, en français et en arabe, dans la presse locale et sur les sites des communes, pour Fnideq, M'diq, Martil et Tétouan, et pour deux donneuses dont la lumière baisse (Essaouira, Larache). Les pages retenues ont été ouvertes et lues.
- **Ce qui est documenté :**

  | Commune | Date | Ce qui est fait | Statut | Source |
  |---|---|---|---|---|
  | **Fnideq** | 1ᵉʳ novembre 2022 | Lancement du renouvellement de l'éclairage en **LED** sur les avenues Hassan II et Mohammed V et sur la corniche. Environ 5,7 MDH, convention entre la commune et le conseil préfectoral de M'diq-Fnideq | Travaux lancés ; fin non rapportée | [Halainfo, 02/11/2022](https://halainfo.ma/2022/11/02/%D8%AA%D8%AC%D8%AF%D9%8A%D8%AF-%D8%B4%D8%A8%D9%83%D8%A9-%D8%A7%D9%84%D8%A5%D9%86%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D8%B9%D9%85%D9%88%D9%85%D9%8A%D8%A9-%D8%A7%D9%84%D9%85%D9%86%D8%AE%D9%81%D8%B6%D8%A9/) |
  | **Martil** | Juin 2023 | Toutes les lampes de la route nationale 13 et de plusieurs grands axes remplacées par des **LED**, avec un financement du ministère de l'Intérieur | En cours : « jusqu'à présent » les grands axes | [Commune de Martil, 30/06/2023](https://martil.gov.ma/2023/06/30/%D8%AC%D9%85%D8%A7%D8%B9%D8%A9-%D9%85%D8%B1%D8%AA%D9%8A%D9%84-%D8%AA%D8%B3%D8%AA%D8%A8%D8%AF%D9%84-%D9%85%D8%B5%D8%A7%D8%A8%D9%8A%D8%AD-%D8%A7%D9%84%D8%B7%D8%B1%D9%8A%D9%82-%D8%A7%D9%84%D9%88%D8%B7/) |
  | **Martil** | Août 2024 | Plus de 120 points lumineux à renouveler dans les quartiers Rmilat et Souani, par des lampes « à basse consommation » (le texte écrit « LEED », probablement LED) | Annoncé | [Press Tétouan, 23/08/2024](https://presstetouan.com/%D9%85%D8%B1%D8%AA%D9%8A%D9%84-%D8%A7%D9%84%D9%85%D8%B1%D8%A7%D8%A8%D8%B7-%D9%8A%D8%AA%D9%88%D8%A7%D8%B5%D9%84-%D9%85%D8%B9-%D8%B3%D8%A7%D9%83%D9%86%D8%A9-%D8%A7%D9%84%D8%B1%D9%85%D9%8A%D9%84%D8%A7/) |
  | **Tétouan** | Août 2016 | Projet de réduire la facture d'éclairage public (26 MDH par an) avec des lampes « à basse consommation ». Le mot LED n'apparaît pas, et aucun chantier n'est décrit | Intention seulement | [Aujourd'hui le Maroc, 04/08/2016](https://aujourdhui.ma/economie/eclairage-public-a-tetouan-le-defi-de-la-ville-pour-reduire-sa-consommation) |
  | **M'diq** | — | Aucun programme LED daté trouvé | — | — |
  | **Essaouira, Larache** (donneuses) | — | Aucun programme LED trouvé. Pour Larache, seulement des lampadaires solaires dans des zones mal équipées, sans date | — | — |

- **Ce que cela implique :**
  - **La rupture de fin 2019 ne vient pas des LED.** Les premiers changements documentés datent de novembre 2022 (Fnideq) et de juin 2023 (Martil), après les phases 2 et 3. Or Fnideq perd déjà 15 % de lumière face à sa synthétique en octobre 2019-février 2020, et 21 % pendant la fermeture (D8).
  - **La phase 4 (depuis mai 2022) peut être en partie gonflée par les LED à Fnideq et à Martil.** C'est une raison de plus de lire son ampleur dans les dépôts (−23 %, D16) ou dans l'activité fusionnée (−35 %, D19), plutôt que dans la lumière seule.
  - **Ces dates n'expliquent pas la dérive de la lumière face aux dépôts constatée en D19,** qui commence dès 2014. Cette dérive reste à expliquer : autres changements d'éclairage non documentés, dépôts portés par les MRE ou la bancarisation, ou économie en espèces.
  - **Pour M'diq, rien ne documente un passage aux LED.** Une absence de trace n'est pas une preuve d'absence, mais la piste LED n'y a aucun appui documentaire.
- **Limite :** seules les sources publiées en ligne ont été consultées. Les dates d'achèvement et l'étendue réelle des chantiers ne sont pas connues. Les services d'éclairage des communes pourraient les donner ; ce serait une demande à faire via la préfecture.

## D21 (28/11/2026, Zakariae, tâches 9 et 35 d'Adam) : la zone d'activités a-t-elle relancé l'activité (H3) ? Règle fixée avant le calcul

- **Pourquoi :** H3 n'a pas encore été testée.
  - À l'échelle de la commune, D17 montre que l'écart de Fnideq se creuse après 2022 au lieu de se refermer : lumières −34 % puis −52 %, dépôts −14 % puis −29 % (phase 3 puis phase 4). La commune entière ne s'est donc pas redressée.
  - Mais la zone a pu créer de l'activité **sur place**, trop petite pour changer le total de la commune. D'où trois analyses, de la plus large à la plus locale.
- **A. Bâti par commune (tâche 9) : Fnideq a-t-elle continué à construire au rythme de ses donneuses après 2019 ?**
  - **Données :** Dynamic World de D12, variable `part_bati`.
    - Traitées : fichier de base.
    - Témoins : les **20 donneuses de D15**, extraites avec le même script (`--jeu elargi`) jusqu'en 2026-09. C'est le même groupe que la DiD des lumières (D17), et il permet p < 0,05.
    - Variante : les 15 donneuses de D4, déjà extraites.
  - **Nettoyage, d'après les constats de D12 :** un mois est mis à vide si `part_observee` < 0,5. La période va de 2017-01 à 2026-09.
  - **Indice, avec la formule de D7 :** 100 × `part_bati` du mois ÷ moyenne du même mois calendaire en 2017-2018 (mois valides seulement).
    - Le trimestre est la moyenne des mois valides, avec au moins un mois valide.
    - Panel cylindré : une donneuse à qui il manque un trimestre est retirée, et le script le signale. Au 28/11/2026, les 23 communes du fichier de base ont tous leurs trimestres.
    - **Ajout du 28/11/2026, après l'extraction et avant tout résultat** (le script s'est arrêté sur un logarithme impossible). Deux cas que la règle n'avait pas prévus :
      - **Référence nulle :** si la moyenne 2017-2018 d'un mois calendaire vaut 0, l'indice de ce mois n'est pas défini (division par 0). Le mois est mis à vide. Cas trouvé : **El Ouatia** (donneuse de D15), dont la part bâtie de juillet vaut 0 en 2018 (juillet 2017 est nuageux). Ses mois de juillet sont donc vides ; elle reste donneuse.
      - **Trimestre d'indice nul :** un indice de 0 n'a pas de logarithme. Le trimestre compte comme manquant, et la règle du panel cylindré s'applique. Cas trouvé : **Sidi Ifni** (donneuse de D4 et de D15), dont la part bâtie mesurée vaut 0 % sur 6 trimestres entiers. Elle est retirée des deux groupes ; elle était déjà signalée comme bruitée (Points ouverts).
      - Ces deux communes ont une part bâtie très basse (médianes de 0,9 % et 4,9 %) : au seuil de 0,5, Dynamic World y classe parfois toute la commune en non bâti.
      - Écarté : ajouter une petite constante avant le log, ce qui serait arbitraire.
      - **Conséquence :** 19 donneuses de D15 (le plus petit p possible est 1/20 = 0,05, atteint seulement au 1ᵉʳ rang) et 14 donneuses de D4 (plus petit p : 1/15 ≈ 0,067).
  - **Test :** la DiD et l'étude d'événement de D17, avec le même code.
    - On calcule β après 2019T4, β par phase et la pente d'avant.
    - Le test est par permutation, unilatéral : le choc prédit une construction plus lente, donc un β négatif.
  - **Lecture fixée d'avance, d'après D12 :**
    - β de Fnideq négatif avec p ≤ 0,05 : Fnideq construit moins que ses donneuses après 2019. Le choc est alors visible dans la structure de la ville, indépendamment de l'éclairage.
    - Sinon : pas de décrochage détectable du bâti. Ce n'est **pas** une preuve que la baisse de la lumière vient des LED, car l'activité par bâtiment peut avoir baissé (locaux vides).
    - Le creux commun de 2022 (D12) s'annule dans la comparaison, grâce à l'effet trimestre.
- **B. Bâti des zones et de leurs abords : quand se sont-ils construits ?** Analyse descriptive, sans test.
  - **Polygones :**
    - la ZAEF et Haidara (D13) ;
    - un anneau de 0 à 1 km et un anneau de 1 à 2 km autour de chaque zone, sans la zone, découpés dans la commune de Fnideq (la mer et Sebta sont donc exclues) ;
    - le reste de Fnideq, à plus de 2 km des deux zones.
    - Les deux zones sont à 4,6 km l'une de l'autre : leurs anneaux ne se chevauchent pas.
  - **Calcul :** le même que D12, de 2017-01 à 2026-09. On présente `part_bati` par trimestre et par polygone.
  - **Haidara :** son contour n'est pas validé (`validee = false`). Ses résultats restent provisoires.
- **C. Lumière selon la distance aux zones (tâche 35) : la lumière a-t-elle augmenté autour des zones, plus qu'ailleurs, après leur ouverture ?**
  - **Données :** les pixels VIIRS natifs de D1 (environ 375 × 463 m, soit 17 ha). On garde ceux dont le centre est dans une des quatre communes traitées de D4 : Fnideq, M'diq, Martil, Alliyene.
    - Masque des pixels éclairés de D2.
    - `avg_rad`, avec les valeurs négatives mises à 0, et `cf_cvg`.
    - Période : 2014-01 à 2026-09.
    - Une zone (11 à 13 ha) est plus petite qu'un pixel. On compare donc des **bandes** de pixels.
    - **Ajout du 28/11/2026, à l'extraction, avant tout résultat :** les contours GADM de communes voisines se chevauchent par endroits (11 ha entre Alliyene et M'diq, 4,5 ha entre M'diq et Martil). Un pixel dont le centre tombe dans un chevauchement va à la commune qui couvre la plus grande part de sa surface. Cela concerne 2 pixels sur 1 079, tous deux à plus de 10 km des zones : ils ne servent qu'aux fausses zones. Pixels éclairés retenus : Fnideq 159, M'diq 295, Martil 179, Alliyene 446.
  - **Bandes, pour une zone Z :**
    - **proche :** pixels dont le centre est à 1 km ou moins du contour de Z ;
    - **loin :** pixels de la même commune à plus de 2 km de Z, sans ceux qui sont à 1 km ou moins de l'autre zone ;
    - les pixels entre 1 et 2 km sont écartés : la lumière d'un pixel déborde sur 1 à 2 km.
  - **Série de chaque bande :**
    - somme des radiances ;
    - un mois est mis à vide si plus de la moitié des pixels de la bande n'ont aucune observation (`cf_cvg` = 0), comme en D7 ;
    - indice de D7 : base 2014-2018, même mois calendaire.
  - **Statistique :** G = [moyenne de ln(indice proche) − ln(indice loin)] **après** − [même moyenne] **avant**.
    - **Après :** 2022-05 à 2026-09 (réouverture et zones).
    - **Avant :** 2019-10 à 2022-03. C'est la période après la contrebande et avant les zones : la situation que la zone devait corriger.
    - **Variante fixée d'avance :** « avant » = 2014-01 à 2019-09.
    - H3 prédit G > 0 : la lumière progresse plus près de la zone.
  - **Inférence : placebos dans l'espace.** Chaque pixel des quatre communes devient le centre d'une fausse zone : un disque de 11 ha, de rayon 187 m. Ses bandes sont mesurées depuis le disque, avec les mêmes règles. Une fausse zone n'est gardée que si :
    - son centre est à plus de 3 km des deux vraies zones ;
    - sa bande proche a au moins 5 pixels et sa bande loin au moins 10 pixels, dans la même commune.
    - Les pixels à 1 km ou moins des vraies zones sont retirés de toutes ses bandes.
    - p unilatéral = rang de G de la vraie zone, en partant du plus grand, ÷ (nombre de placebos + 1).
  - **Ce qui brouille le test, fixé d'avance :**
    - **Haidara est le test principal :** elle est à 6,2 km de la frontière de Sebta (contour GADM).
    - **La ZAEF est à 0,95 km de la frontière.** Sa période « après » mêle l'ouverture de la zone (avril 2022) et la réouverture de Bab Sebta (mai 2022). Un G positif à la ZAEF ne pourra donc pas être attribué à la zone seule.
    - **Les LED de Fnideq** (novembre 2022 : avenues Hassan II et Mohammed V, corniche, D20) sont en ville. Si ces rues tombent dans la bande « loin », les LED y font baisser la lumière après 2022, donc gonflent G : ce serait un biais **en faveur** de H3.
    - **Variante fixée d'avance contre ce biais :** « après » = 2022-05 à 2022-10, avant les LED documentées. Elle est courte (6 mois) et se lit avec prudence.
  - **Lecture fixée d'avance :**
    - G > 0 à Haidara avec p ≤ 0,05 : gain local de lumière autour de la zone. C'est compatible avec une reconversion partielle (H3).
    - Sinon : pas de gain local détectable à la résolution de VIIRS.
- **Ce qu'on présentera, quel que soit le résultat :**
  - A : β, intervalle indicatif, rang et p pour les trois communes traitées, avec les deux groupes de donneuses, et l'étude d'événement de Fnideq ;
  - B : les séries de bâti des zones et de leurs anneaux ;
  - C : G et p pour les deux zones, avec la période de base et les deux variantes.
- **Fichiers :**
  - `src/collect/anneaux_zones.py` → `data/processed/anneaux_zones.geojson` (gitignoré, car découpé dans GADM) ;
  - `src/collect/dynamicworld_gee.py`, options `--jeu elargi` et `--jeu zones` ;
  - `src/collect/viirs_pixels_gee.py` → `data/raw/viirs/viirs_pixels_traitees.csv` ;
  - `src/causal/bati.py` (A) et `src/causal/proximite.py` (B et C) ;
  - figures `07_bati_etude_evenement_fnideq.png`, `08_bati_zones_fnideq.png`, `09_lumiere_distance_zones.png`.

**Résultats** (calcul du 28/11/2026). La règle a été poussée sur GitHub avant le calcul (commit `38c07a8`), ainsi que ses deux ajouts (`ef427d7` et `d9d8fb8`) :

- **A. Bâti par commune : pas de décrochage détectable en 2019, mais une dérive depuis 2017.**

  | Donneuses | Commune | Effet depuis 2019T4 | IC indicatif | Rang (p) | Pente d'avant | Rang de la pente |
  |---|---|---|---|---|---|---|
  | 19 de D15 (référence) | **Fnideq** | **−11 %** | −16 à −7 % | 2/20 (0,10) | −5,3 % par an | 11/20 |
  | 19 de D15 | M'diq | −7 % | −12 à −2 % | 5/20 (0,25) | −3,6 % par an | 15/20 |
  | 19 de D15 | Martil | 0 % | −5 à +5 % | 10/20 (0,50) | −4,1 % par an | 14/20 |
  | 14 de D4 (variante) | Fnideq | −5 % | −17 à +9 % | 3/15 (0,20) | −5,4 % par an | 13/15 |

  - **Selon la lecture fixée d'avance, il n'y a pas de décrochage détectable du bâti** : p = 0,10 avec les donneuses de D15, 0,20 avec celles de D4.
  - **Ce que montre l'étude d'événement (figure 07) :**
    - L'écart de Fnideq aux donneuses baisse **dès 2017**, sans rupture en 2019. En moyenne annuelle, face à 2019T3, il passe de +23 % en 2017 à +12 % en 2019, puis +2 % en 2021 et −2 % en 2025.
    - Fnideq construit donc un peu moins vite que ses donneuses depuis 2017, de façon continue. Cela rappelle la dérive de la lumière face aux dépôts, elle aussi antérieure à 2019 (D19).
    - La DiD transforme cette pente en « effet », d'où les −11 %. La pente de Fnideq n'est pas parmi les plus extrêmes (11ᵉ sur 20), car le bâti des petites donneuses est très bruité.
  - **Placebos :** devant Fnideq, seule Lqliaa fait plus bas (−26 %, avec une pente d'avant de −18 % par an). Avec les donneuses de D4, Mirleft (−57 %) et Oued Laou (−10 %) font plus bas.
  - **Par phase, pour Fnideq (donneuses de D15) :** −3 %, puis −7 %, puis −14 %. L'écart grandit avec le temps, comme une pente, pas comme une marche.
  - **Rappel de D12 :** ce n'est pas une preuve que la baisse de la lumière vient des LED. L'activité par bâtiment peut avoir baissé, avec des locaux vides.
- **B. Les zones sont construites, leurs abords non.** Part bâtie annuelle moyenne (tableau `proximite_bati_zones.csv`, figure 08) :

  | Polygone | 2017-2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
  |---|---|---|---|---|---|---|
  | ZAEF | 1 à 5 % | 15 % | 40 % | 55 % | 50 % | 44 % |
  | Haidara | 0 % | 3 % | 8 % | 22 % | 30 % | 22 % |
  | Anneau ZAEF 0-1 km | 23 à 25 % | 23 % | 22 % | 25 % | 24 % | 24 % |
  | Anneau Haidara 0-1 km | 9 à 12 % | 10 % | 10 % | 11 % | 11 % | 9 % |
  | Reste de Fnideq | 20 % | 20 % | 18 % | 20 % | 20 % | 20 % |

  - **ZAEF :** le bâti apparaît au 4ᵉ trimestre 2021 (52 %), avant la création officielle d'avril 2022.
  - **Haidara :** le bâti apparaît au 4ᵉ trimestre 2021 (7 %) et surtout à partir de 2023. C'est cohérent avec des travaux lancés fin 2021 (D13). Le terrassement visible dès 2020 compte comme sol nu, pas comme bâti.
  - **Forte saisonnalité dans les zones :** le bâti détecté est haut en hiver et bas en été. Pour la ZAEF, 58 à 87 % aux 1ᵉʳ et 4ᵉ trimestres de 2023-2024, contre 21 à 40 % aux 2ᵉ et 3ᵉ. La baisse des moyennes annuelles après 2023 n'est donc pas une démolition : l'image Sentinel-2 de l'été 2025 (figure 04) montre les bâtiments en place.
  - **Aucune construction autour des zones :** les anneaux de 0-1 km et de 1-2 km restent au même niveau de 2017 à 2026. Le reste de Fnideq reste autour de 20 %.
- **C. Lumière selon la distance aux zones** (913 fausses zones, figure 09) :

  | Zone | Fenêtres | G | Rang (p) |
  |---|---|---|---|
  | **Haidara** (test principal) | base | **−4 %** | 579/914 (0,63) |
  | Haidara | avant = 2014-2019 | +5 % | 496/914 (0,54) |
  | Haidara | après = mai-oct. 2022 | +1 % | 480/914 (0,53) |
  | ZAEF | base | +29 % | 92/914 (0,10) |
  | ZAEF | avant = 2014-2019 | +48 % | 82/914 (0,09) |
  | ZAEF | après = mai-oct. 2022 | +25 % | 56/914 (0,06) |

  - **Haidara : pas de gain local de lumière.** Selon la lecture fixée d'avance, aucun effet n'est détectable à la résolution de VIIRS, dans aucune variante.
  - **ZAEF :** la lumière à moins d'1 km progresse de 25 à 48 % de plus qu'à plus de 2 km, mais le test n'atteint pas le seuil de 5 % (p de 0,06 à 0,10).
    - Comme fixé d'avance, ce gain ne peut pas être attribué à la zone seule : il commence au moment de la réouverture de Bab Sebta, à 0,95 km.
    - La carte va dans ce sens : les plus fortes hausses sont au nord de la commune, y compris à l'ouest de la ZAEF, à plus d'1 km d'elle et près de la frontière. Le centre et le sud de la commune perdent de la lumière.
    - Le gain tient avant les LED documentées (+25 % de mai à octobre 2022) : il ne vient donc pas seulement des LED de la bande « loin ».
- **Conclusion pour H3, à reprendre dans le rapport :**
  - **Les zones ont bien été construites**, à partir de fin 2021 : l'investissement physique est visible depuis l'espace.
  - **Mais aucun effet d'entraînement n'est mesurable autour d'elles** : pas de construction dans leurs abords, pas de gain de lumière autour de Haidara. Autour de la ZAEF, le gain de lumière se confond avec la réouverture de la frontière.
  - **À l'échelle de la commune, l'écart se creuse après 2022** dans les lumières, les dépôts (D17) et l'activité fusionnée (D19). Le bâti de Fnideq, lui, croît un peu moins vite que celui des donneuses depuis 2017.
  - **H3 n'est donc soutenue que dans sa version la plus faible.** Les zones existent, mais elles n'ont pas refermé l'écart, et leur effet ne se voit pas au-delà de leur périmètre avec nos capteurs. Une mesure de l'activité dans les zones elles-mêmes (emplois, entreprises installées, électricité) reste à obtenir : c'est la demande d'établissements économiques et d'électricité faite au HCP et à la préfecture.

## D22 (28/11/2026, Zakariae, tâche 5) : test du halo de Sebta, règle fixée avant le calcul

- **Pourquoi :** c'est un engagement de la fiche de mi-parcours, et un point ouvert depuis D2.
  - Un pixel VIIRS fait environ 375 × 463 m, et la lumière « bave » sur 1 à 2 km. Les pixels de Fnideq proches de la frontière captent donc une partie de la lumière de Sebta.
  - Le jury peut demander si la chute de Fnideq vient en partie de Sebta.
  - **Le sens du biais n'est pas connu d'avance.** Si la lumière de Sebta est restée stable, elle a pu amortir la chute mesurée à Fnideq : l'estimation serait alors prudente. Mais le quartier du Tarajal, côté Sebta, était le centre du commerce de la contrebande, et sa lumière a pu baisser aussi.
- **Frontière :** le segment de la limite GADM de Fnideq (D3) qui n'est partagé avec aucune commune marocaine et qui n'est pas sur la côte.
  - GADM le trace comme une seule ligne droite de 3,4 km, entre deux sommets du contour de Fnideq : environ (−5,3764 ; 35,8833) et (−5,3412 ; 35,8743).
  - Le script recale ces deux points sur les sommets du contour GADM (tolérance de 150 m) et affiche le décalage.
  - La vraie clôture n'est pas droite : l'erreur sur la distance est de l'ordre de quelques centaines de mètres, plus petite qu'un pixel.
- **Données :** les pixels éclairés de Fnideq du fichier pixel par pixel de D21 (159 pixels, 2014-01 à 2026-09).
  - Une variante de Fnideq est la somme des radiances (valeurs négatives mises à 0) d'un sous-ensemble de ses pixels.
  - Un mois est mis à vide si plus de la moitié des pixels n'ont aucune observation. Ensuite, indice de D7 (base 2014-2018) et trimestres complets.
- **Variantes, fixées d'avance :**

  | Variante | Pixels gardés | Rôle |
  |---|---|---|
  | Toute la commune, pixel par pixel | 159 | Contrôle de construction : doit retrouver le résultat de D15 |
  | **Sans la bande de 2 km** | 119 | **Test principal** (plan, tâche 5) |
  | Sans la bande de 1 km | 140 | Sensibilité |
  | Sans la bande de 3 km | 100 | Sensibilité |
  | La bande de 2 km seule | 40 | Description : où la lumière a-t-elle baissé ? |

  - Un pixel est dans la bande si son centre est à la distance indiquée ou moins de la frontière.
  - La bande de 2 km contient la ZAEF (à 0,95 km) et le poste de Bab Sebta.
- **Méthode : le contrôle synthétique de D15, sans changement.**
  - Mêmes 20 donneuses, même début du traitement (2019T4), même ajustement.
  - Mêmes deux tests : le ratio RMSPE après/avant (bilatéral) et l'écart moyen après ÷ RMSPE avant (unilatéral).
  - **Les placebos sont ceux de D15** (`reports/tables/sc_placebos_elargi.csv`). Fnideq n'étant pas une donneuse, ils ne dépendent pas d'elle. Le script le vérifie en réajustant d'abord la Fnideq de D15 : il doit retrouver exactement son ratio.
  - Rang sur 21, donc p minimum = 1/21 ≈ 0,048.
- **Lecture fixée d'avance, pour la variante « sans la bande de 2 km » :**
  - **Si elle reste 1ʳᵉ sur 21 aux deux tests,** le résultat principal résiste au halo.
  - On compare ensuite son écart moyen après 2019T4 (en % de la synthétique) à celui de la variante « toute la commune, pixel par pixel » :
    - un écart plus grand veut dire que le halo amortissait la chute : notre estimation était prudente ;
    - un écart plus petit veut dire que la chute est plus forte près de la frontière. **On ne pourra pas dire si cela vient de la lumière de Sebta ou de l'économie frontalière de Fnideq elle-même**, puisque la bande contient le poste de Bab Sebta et les dépôts de la contrebande. On le dira tel quel.
  - Si elle perd le 1ᵉʳ rang, on le dira, avec son rang et son p.
- **Ce qu'on présentera, quel que soit le résultat :** pour les cinq variantes, le nombre de pixels, l'écart moyen après 2019T4 et par phase (en % de la synthétique), les deux rangs et les deux p.
- **Fichiers :** `src/causal/halo.py` → `reports/tables/halo_effets.csv`, `halo_trajectoires.csv`, figure `10_halo_sebta.png`.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `253acc7`, poussé sur GitHub avant le calcul) :

- **Contrôles :** la Fnideq de D15, réajustée, retrouve exactement son ratio publié (12,7856). La variante « toute la commune, pixel par pixel » retrouve le résultat de D15 : −41,9 % contre −42,2 %, mêmes rangs.
- **Écart à la synthétique, en % de la synthétique :**

  | Variante | Pixels | Depuis 2019T4 | Phase 2 | Phase 3 | Phase 4 | Rang bilatéral (p) | Rang unilatéral (p) |
  |---|---|---|---|---|---|---|---|
  | Fnideq de D15 (contour pondéré) | — | −42 % | −17 % | −29 % | −49 % | 1/21 (0,048) | 1/21 (0,048) |
  | Toute la commune, pixel par pixel | 159 | −42 % | −17 % | −29 % | −49 % | 1/21 (0,048) | 1/21 (0,048) |
  | **Sans la bande de 2 km** | 119 | **−46 %** | −18 % | −31 % | −55 % | **1/21 (0,048)** | **1/21 (0,048)** |
  | Sans la bande de 1 km | 140 | −44 % | −17 % | −29 % | −51 % | 1/21 (0,048) | 1/21 (0,048) |
  | Sans la bande de 3 km | 100 | −48 % | −20 % | −32 % | −56 % | 1/21 (0,048) | 1/21 (0,048) |
  | Bande de 2 km seule | 40 | −15 % | −8 % | −16 % | −16 % | 7/21 (0,33) | 3/21 (0,14) |

- **Selon la lecture fixée d'avance, le résultat principal résiste au halo :** sans la bande de 2 km, Fnideq reste 1ʳᵉ sur 21 aux deux tests.
- **Son écart est même plus grand** (−46 % contre −42 %), et il grandit à mesure qu'on s'éloigne de la frontière : −44 % sans 1 km, −46 % sans 2 km, −48 % sans 3 km.
  - La bande frontalière amortissait donc la chute mesurée : **notre estimation principale était prudente**.
  - L'écart plus grand se voit dès la phase 2 (−18 % contre −17 %), avant la fermeture et avant les LED de novembre 2022 (D20). Il ne vient donc pas seulement des LED du centre-ville, qui sont hors de la bande.
- **La bande de 2 km a moins baissé** (−15 %, 7ᵉ sur 21), et elle suit la frontière elle-même. Son écart est faible à la fin de la contrebande (−2 % en 2019T4). Il se creuse pendant la fermeture (−20 à −24 % en 2020T3-T4), puis se resserre au trimestre de la réouverture (−3 % en 2022T2), avant de revenir entre −12 et −20 %. La série est bruitée.
  - Comme prévu, **on ne peut pas dire si cette moindre baisse vient de la lumière de Sebta ou de l'activité du côté marocain** : le poste de Bab Sebta, la ZAEF (+29 % de lumière autour d'elle, D21) et les dépôts sont dans la bande.
- **Conclusion à reprendre dans le rapport :** le décrochage de Fnideq n'est pas un effet de la lumière de Sebta. Il est même plus fort dans la ville, à plus de 2 km de la frontière, que dans la bande frontalière. La lumière de Sebta, si elle déborde, rend notre mesure prudente.

## D23 (28/11/2026, Zakariae, tâche 4) : H4, pauvreté et population 2014 → 2024 face aux donneuses, règle fixée avant le calcul

- **Pourquoi :** H4 dit que le choc doit se voir dans la pauvreté multidimensionnelle et dans l'emploi entre les deux recensements. C'est un engagement de la fiche de mi-parcours (30/11).
  - **L'emploi par commune n'est pas disponible :** il est demandé au HCP. Cette décision ne traite donc que la pauvreté et la démographie.
  - **Ce qui était déjà connu :** les valeurs 2014 et 2024 de nos communes sont dans `hcp_communes.csv` depuis D9, et D10 a utilisé la population et les ménages. **Ce qui est nouveau :** la comparaison avec les 20 donneuses de D15, qu'on n'a pas encore extraites.
- **Données :** les trois fichiers du HCP de D9 (population légale RGPH 2014 et 2024, cartographie de la pauvreté multidimensionnelle 2014 et 2024).
  - Les 20 donneuses de D15 sont extraites par le même script (`python -m src.collect.hcp --jeu elargi`), avec le code HCP 2014 de `selection_donneuses.csv`.
  - Vérifié le 28/11/2026, sans regarder les valeurs : ce code et le nom attendu se retrouvent dans les trois fichiers pour les 20 communes, toutes urbaines.
- **Variables, de 2014 à 2024 :**
  - **Principale : la variation relative du taux de pauvreté multidimensionnelle**, ln(taux 2024 ÷ taux 2014), présentée en %. On prend la variation relative plutôt qu'en points, parce que la pauvreté baisse partout. Une commune partie de plus haut perd mécaniquement plus de points.
  - **Secondaires, fixées d'avance :**
    - la variation du taux en points ;
    - la variation relative du taux de vulnérabilité et celle du MPI ;
    - la croissance de la population et celle du nombre de ménages, en %.
- **Test :** le rang de Fnideq parmi les 21 unités (Fnideq et les 20 donneuses). Cela revient à traiter à tort chaque donneuse, comme les placebos de D8. p unilatéral = rang ÷ 21, donc 0,048 au minimum.
  - **Sens prédit par H4 :** la pauvreté baisse moins (ou monte), donc la variation est la plus grande, rang 1. La population et les ménages croissent moins, donc la croissance est la plus faible, rang 1.
  - Même calcul pour M'diq et Martil (H2), chacune face aux 20 donneuses.
  - On donne aussi l'écart de chaque traitée à la médiane des donneuses.
  - **Variante :** les 15 donneuses de D4 (fichier `hcp_communes.csv`), rang sur 16.
  - Tétouan est montrée pour comparaison, sans rang.
- **Lecture fixée d'avance :**
  - **Pauvreté, rang 1 avec p ≤ 0,05 :** le choc se voit dans la pauvreté multidimensionnelle.
  - **Sinon : on ne détecte rien dans la pauvreté multidimensionnelle.** Ce n'est pas une preuve d'absence de choc social.
    - Le MPI mesure des privations durables (éducation, logement, accès à l'eau et à l'électricité), pas le revenu ni l'emploi. Une perte de revenu de contrebande peut ne pas y apparaître en cinq ans.
    - La différence 2014 → 2024 contient cinq années d'avant le choc (2014-2019). Le recensement ne permet pas de les séparer.
  - **Population et ménages :** même lecture. Une croissance la plus faible des 21 serait compatible avec des départs ou moins d'arrivées après le choc, sans prouver la cause.
  - **Les deux tests principaux sont lus séparément.** Avec deux tests, un seul p de 0,048 se lit avec prudence.
- **Limites :**
  - deux points dans le temps seulement ;
  - les limites communales ont pu changer entre 2014 et 2024 : le HCP publie chaque recensement dans les limites de son année ;
  - un rang ne dit rien sur la cause.
- **Fichiers :**
  - `src/collect/hcp.py`, option `--jeu elargi` → `data/processed/hcp_communes_elargi.csv` ;
  - `src/causal/h4.py` → `reports/tables/h4_pauvrete_population.csv` et figure `11_h4_pauvrete_population.png`.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `f3041e5`, poussé sur GitHub avant le calcul). Les 20 donneuses de D15 se retrouvent toutes dans les trois fichiers du HCP.

- **Variations de 2014 à 2024 et rang dans le sens de H4, face aux 20 donneuses de D15** (rang 1 = la pauvreté qui baisse le moins, ou la population qui croît le moins) :

  | Variable | Fnideq | M'diq | Martil | Médiane des donneuses | Rang de Fnideq (p) |
  |---|---|---|---|---|---|
  | **Taux de pauvreté, en % (principale)** | **−30 %** | −30 % | −27 % | −37 % | **8/21 (0,38)** |
  | Taux de pauvreté, en points | −2,0 | −2,0 | −1,2 | −1,6 | 15/21 (0,71) |
  | Taux de vulnérabilité, en % | −34 % | −62 % | −55 % | −55 % | 3/21 (0,14) |
  | MPI, en % | −33 % | −32 % | −29 % | −39 % | 8/21 (0,38) |
  | Population, en % | −0,2 % | +20 % | +49 % | +42 % | 3/21 (0,14) |
  | Ménages, en % | +8 % | +30 % | +62 % | +58 % | 3/21 (0,14) |

  - Avec les 15 donneuses de D4 (variante) : pauvreté 9ᵉ sur 16 (p = 0,56), population et ménages 2ᵉ sur 16 (p = 0,125).
  - M'diq et Martil ne sortent dans aucune variable : leurs meilleurs rangs sont 6ᵉ (Martil, pauvreté) et 8ᵉ (M'diq).
  - Tétouan, pour comparaison : pauvreté −38 %, population +11 %.
  - Les variations de pauvreté de Fnideq et de M'diq sont presque identiques (−30,4 % et −30,3 %). Ce sont bien les chiffres du HCP pour deux communes distinctes, aux niveaux très proches en 2014 et en 2024 (`hcp_communes.csv`).
- **Pauvreté multidimensionnelle : selon la lecture fixée d'avance, on ne détecte rien.**
  - La pauvreté de Fnideq a baissé d'un tiers, un peu moins que la médiane des donneuses (−30 % contre −37 %). Fnideq est 8ᵉ sur 21, loin du seuil.
  - Comme prévu, ce n'est pas une preuve d'absence de choc social : le MPI mesure l'éducation, le logement et les services, pas le revenu ni l'emploi.
  - **La vulnérabilité de Fnideq a beaucoup moins baissé** que celle des donneuses (−34 % contre −55 %, 3ᵉ sur 21 derrière Sidi Ifni et Sidi Rahal Chatai). C'est une variable secondaire et p = 0,14 : c'est une piste, pas un résultat.
- **Population et ménages : Fnideq stagne, sans être significative.**
  - De 2014 à 2024, sa population ne bouge pas (−0,2 %), alors que celle de M'diq croît de 20 % et celle de Martil de 49 %, dans la même préfecture.
  - Parmi les 21 unités, seules Al Hoceima (−11 %) et Ain Harrouda (−3 %) font moins bien. Ain Harrouda est une anomalie à vérifier, dans la banlieue de Casablanca où presque toutes les communes croissent ; un changement de limites communales est possible.
  - **Limite propre à la population :** plusieurs donneuses de D15 sont des banlieues en forte croissance (Ain Attig +195 %, Gueznaia +276 %, Dar Bouazza, Skhirate et Mehdia autour de +100 %). Leur médiane (+42 %) n'est pas un bon contrefactuel démographique pour une ville frontalière. Les donneuses de D4, moins périurbaines, donnent une médiane de +20 %, et Fnideq y est 2ᵉ sur 16.
  - Comme fixé d'avance, cette stagnation est compatible avec des départs ou moins d'arrivées après le choc, sans prouver la cause. Le recensement ne dit pas si elle date d'avant ou d'après 2019.
- **Conclusion pour H4, à reprendre dans le rapport :**
  - **H4 n'est pas confirmée par la pauvreté multidimensionnelle** : elle a baissé à Fnideq presque autant qu'ailleurs.
  - **Deux signes vont dans le sens de H4, sans être significatifs :** une population qui stagne en dix ans, à rebours de ses voisines et de presque toutes les donneuses, et une vulnérabilité qui baisse deux fois moins que la médiane.
  - Pour conclure sur l'impact social, il faut l'emploi et le chômage par commune du RGPH 2024, demandés au HCP.

## D24 (28/11/2026, Zakariae, tâche 12 d'Adam) : dater la rupture avec Black Marble quotidien, règle fixée avant le calcul

- **Pourquoi :**
  - C'est un engagement de la fiche de mi-parcours.
  - D5 date le traitement à octobre 2019, d'après la presse : le passage Tarajal II est fermé le **9 octobre 2019**, l'entrée de produits alimentaires à Sebta bloquée le **16 octobre** ([Arnet Rodríguez 2024, e-RIPS](https://revistascientificas.us.es/index.php/erips/article/download/24988/22888/125155)).
  - Une autre source parle d'une suspension du commerce « dès fin août 2019 » ([Bladi, 24/04/2021](https://en.bladi.net/ceuta-economy-plummets-drop-imports-amid-border-closure-and-pandemic,82128.html)). Elle pourrait confondre la rupture avec la fin de l'opération Marhaba.
  - La lumière nuit par nuit peut trancher.
- **Source :** `NASA/VIIRS/002/VNP46A2` dans Earth Engine (Black Marble quotidien, 500 m, de 2012-01-19 à 2026-11-02 ; vérifié dans le catalogue le 28/11/2026). Citation : Román et al. (2018), *Remote Sensing of Environment* 210, 113-143, doi:10.1016/j.rse.2018.03.017.
  - **Bande :** `DNB_BRDF_Corrected_NTL`, corrigée de la lune. On n'utilise **pas** la bande comblée (`Gap_Filled_…`) : elle recopie des valeurs passées et peut masquer une rupture, comme noté en D14.
  - **Pixels gardés chaque nuit :** `Mandatory_Quality_Flag` à 0 ou 1 (haute qualité), et bits 6-7 de `QF_Cloud_Mask` à 0 ou 1 (« confident clear » ou « probably clear »).
- **Communes et nuits extraites :**
  - Fnideq, M'diq, Martil et les 20 donneuses de D15.
  - Trois fenêtres : du 20 juillet au 20 mars de 2017-2018, de 2018-2019 et de 2019-2020.
  - Pour chaque commune et chaque nuit : la radiance moyenne des pixels valides et la part de pixels valides.
  - Une nuit compte si au moins la moitié des pixels de la commune sont valides.
- **Série analysée, nuit par nuit, du 1ᵉʳ août 2019 au 12 mars 2020 :** la veille de la fermeture totale de la frontière, le 13 ou le 14 mars 2020 selon les sources ([autre article e-RIPS](https://revistascientificas.us.es/index.php/erips/article/download/21163/20197/97045)).
  1. **Comparaison aux années d'avant :** pour chaque commune, ln(radiance de la nuit) − ln(moyenne des nuits valides à ±7 jours de la même date en 2017 et en 2018). Il faut au moins 5 nuits de référence. Ce calcul retire la saisonnalité propre à la commune, dont le pic de l'été (Marhaba).
  2. **Spécification principale :** cet écart pour Fnideq, moins la **médiane** du même écart parmi les donneuses valides cette nuit-là, avec au moins 10 donneuses. La médiane retire les variations communes au capteur et au pays.
  3. **Variante fixée d'avance :** l'écart de Fnideq seul, sans les donneuses.
- **Date de rupture :** un modèle avec une seule rupture de la moyenne, estimée par les moindres carrés.
  - Dates candidates : chaque jour du 15 août au 31 décembre 2019, avec au moins 14 nuits valides de chaque côté.
  - **Incertitude :** bootstrap par blocs mobiles de 7 nuits valides sur les résidus, 999 tirages, graine 42. On donne l'intervalle à 90 % de la date.
  - On donne aussi la somme des carrés des résidus aux trois dates des sources (31 août, 9 octobre, 16 octobre 2019), et l'ampleur du saut en %.
- **Lecture fixée d'avance, sur la spécification principale :**
  - **Date estimée en octobre 2019, et intervalle sans aucun jour d'août :** la lumière date la rupture de la fermeture du passage (9 et 16 octobre). D5 est confirmée.
  - **Date estimée avant octobre, et intervalle sans aucun jour d'octobre :** la rupture précède la fermeture officielle, ce qui va dans le sens de la source « fin août ». Nos estimations par trimestre (début en 2019T4) seraient alors prudentes, puisque 2019T3 serait déjà touché. On le notera.
  - **Intervalle couvrant à la fois août et octobre :** les nuits sont trop bruitées pour dater mieux que D5. On gardera la date de D5 et on le dira.
- **Limites :**
  - le pixel de 500 m mêle Fnideq et le halo de Sebta (voir D22) ;
  - les nuits nuageuses de l'automne réduisent le nombre de nuits valides ;
  - un seul saut est cherché : une baisse en deux temps (9 octobre puis janvier 2020) serait résumée par une seule date.
- **Fichiers :**
  - `src/collect/blackmarble_quotidien_gee.py` → `data/raw/blackmarble/blackmarble_quotidien.csv` ;
  - `src/causal/rupture_quotidienne.py` → `reports/tables/rupture_quotidienne_serie.csv`, `rupture_quotidienne_resultats.csv`, figure `12_rupture_quotidienne_fnideq.png`.

**Résultats** (calcul du 28/11/2026, après le commit de la règle `1446f25`, poussé sur GitHub avant le calcul) :

- **Données :** 733 nuits extraites et 23 communes. Selon le mois, 47 à 80 % des commune-nuits ont au moins la moitié de leurs pixels valides. Sur la période analysée, il reste 120 nuits valides pour la spécification principale et 136 pour Fnideq seule.
- **Date de rupture :**

  | Spécification | Rupture estimée | Intervalle à 90 % | Avant la rupture* | Après* | Saut |
  |---|---|---|---|---|---|
  | **Principale** (Fnideq − médiane des donneuses) | **26 octobre 2019** | 25 septembre – 12 décembre 2019 | −17 % | −25 % | **−9 %** |
  | Fnideq seule (variante) | 30 octobre 2019 | 2 octobre – 30 novembre 2019 | −10 % | −22 % | −13 % |

  \* Écart moyen de Fnideq aux mêmes dates de 2017-2018.

  - **Somme des carrés des résidus aux dates des sources, rapportée au minimum (spécification principale) :** 1,021 au 9 octobre, 1,027 au 16 octobre, 1,058 au 31 août. Les deux dates d'octobre ajustent presque aussi bien que la meilleure date ; la « fin août » est la moins bonne des trois.
- **Selon la lecture fixée d'avance, D5 est confirmée.** La date estimée tombe en octobre 2019, et l'intervalle à 90 % ne contient aucun jour d'août, dans les deux spécifications.
- **Ce que montre la figure 12 :**
  - De début août à fin octobre 2019, la lumière de Fnideq reste stable, déjà sous son niveau de 2017-2018 (−17 % face aux donneuses).
  - Elle descend d'un cran entre la fin octobre et début novembre, puis reste basse jusqu'en février 2020.
  - **La rupture suit donc la fermeture du passage avec deux à trois semaines de retard,** pas la fin de l'été. Un effet progressif est plausible : blocage des produits alimentaires le 16 octobre, épuisement des stocks. Mais l'intervalle est trop large pour séparer le 9 octobre, le 16 octobre et la fin octobre.
  - Début mars 2020, juste avant la fermeture totale, la lumière de Fnideq remonte dans les deux spécifications. Ce n'est pas expliqué.
- **Deux nuances à dire dans le rapport :**
  - **Fnideq était déjà sous ses niveaux de 2017-2018 avant la rupture** (−17 % face aux donneuses, −10 % seule). C'est cohérent avec le déclin progressif vu en D17 et avec les quotas de 2017-2018, qui touchent aussi l'année de référence.
  - **Le saut nuit par nuit (−9 % à −13 %) est plus petit que la chute mensuelle de D6** (indice NOAA de 102 en octobre à 73 en novembre 2019). Les deux produits diffèrent : Black Marble est corrigé de la lune et de l'angle de visée, et D14 et D18 trouvaient déjà des baisses plus faibles avec Black Marble. **Cette analyse sert à dater la rupture, pas à mesurer son ampleur,** qui reste celle du contrôle synthétique (D15, D18).

## D25 (28/11/2026, Zakariae, tâche 17 d'Adam) : cartes des écarts par commune et pixel par pixel

- **Pourquoi :** c'est un engagement de la fiche de mi-parcours (« cartes des écarts par commune, figures finales », 30/11). Les cartes servent au rapport, aux slides et au tableau de bord.
- **Nature :** des figures descriptives, construites sur des résultats déjà publiés ou sur des données déjà versionnées. **Aucun nouveau test**, donc aucune règle à pousser avant le calcul.
- **Carte 1, écart par commune (figure 13) :** trois panneaux, un par mesure de l'activité.
  - **Lumières :** contrôle synthétique de D15 (20 donneuses).
  - **Dépôts bancaires :** contrôle synthétique de D16 (15 donneuses).
  - **Activité fusionnée :** contrôle synthétique sur l'indice du filtre de Kalman (D19).
  - **Valeur montrée :** l'écart à la synthétique pendant la phase 4 (réouverture et zones d'activités, depuis mai 2022), en % de la synthétique. C'est la question « six ans après ». On y ajoute le rang au test unilatéral, tel que publié.
  - Fnideq, M'diq et Martil sont colorées. Alliyene (traitée, sans contrôle synthétique) et Tétouan (voisine exclue, D4) sont en gris, marquées « non estimée ».
  - Les tables `sc_phases_*.csv` et `sc_placebos_*.csv` sont relues, rien n'est recalculé.
- **Carte 2, pixel par pixel (figure 14) :** les 1 079 pixels éclairés des quatre communes traitées (D21).
  - Pour chaque pixel : indice de D7 (base 2014-2018, même mois calendaire). Un mois sans observation (`cf_cvg` = 0) est vide.
  - Ensuite, ln(moyenne de l'indice de mai 2022 à septembre 2026 ÷ moyenne de janvier 2014 à septembre 2019). On retire la médiane de la même quantité chez les 20 donneuses de D15, calculée sur leur indice par commune.
  - Résultat : l'écart de chaque pixel à l'évolution médiane des donneuses, en %.
  - **Limite :** un pixel est comparé à des communes entières. La carte montre **où** la lumière a le plus baissé, pas un effet causal par pixel. Le halo de Sebta (D22) et les LED (D20) y sont visibles sans être corrigés.
- **Couleurs :** palette divergente, orange pour une baisse, bleu pour une hausse, gris au centre (0).
- **Fichiers :** `src/viz/cartes_ecarts.py` → `reports/figures/13_carte_ecarts_communes.png`, `14_carte_ecarts_pixels.png` et `reports/tables/carte_ecarts_communes.csv`.

**Ce que montrent les cartes** (28/11/2026) :

- **Par commune, phase 4 :** relecture des résultats déjà publiés.

  | Commune | Lumières (D15) | Dépôts (D16) | Activité fusionnée (D19) |
  |---|---|---|---|
  | Fnideq | −49 %, 1ʳᵉ sur 21 | −23 %, 2ᵉ sur 16 | −35 %, 1ʳᵉ sur 16 |
  | M'diq | −45 %, 1ʳᵉ sur 21 | −9 %, 3ᵉ sur 16 | −20 %, 3ᵉ sur 16 |
  | Martil | −43 %, 1ʳᵉ sur 21 | −28 %, 2ᵉ sur 16 | −26 %, 1ʳᵉ sur 16 |

  - Fnideq est la plus touchée dans les lumières et dans l'activité fusionnée. Martil la dépasse dans les dépôts.
  - M'diq est la moins touchée dès qu'on sort de la lumière seule. C'est la lecture de H2 retenue en D16 et D17.
- **Pixel par pixel :** la lumière médiane des 20 donneuses progresse de 35 % entre 2014-2019 et mai 2022-septembre 2026.
  - Face à cette évolution, le pixel médian recule de 41 % à Fnideq, de 42 % à Martil et de 28 % à M'diq.
  - **Il progresse de 20 % à Alliyene**, la commune rurale de l'intérieur. La cause n'est pas connue.
  - **À Fnideq, les baisses les plus fortes sont dans le centre et le sud de la ville.** Le nord, près de la ZAEF et de la frontière, mêle baisses et hausses, comme en D21 et D22.
  - À M'diq, la baisse suit la côte. À Martil, elle couvre toute la ville.
- **Reste de la tâche 17 :** la validation du contour de Haidara (`validee = false`) revient à l'équipe. Sur l'image Sentinel-2 de l'été 2025 (figure 04), les bâtiments sont à l'intérieur du contour.

## D26 (28/11/2026, Zakariae, tâche 3) : réplication à la frontière de Melilla (Nador, Beni Ansar), règle fixée avant le calcul

- **Pourquoi :** c'est un test de validité externe. Si la même méthode détecte un décrochage là où un choc comparable a eu lieu, l'outil n'est pas taillé pour Fnideq seule. D4 a gardé Nador et Beni Ansar hors des donneuses pour cette raison.
- **Chronologie de Melilla :**
  - **Fin juillet – début août 2018 :** le Maroc ferme la douane commerciale de Beni Ensar. El Faro de Melilla donne le 1ᵉʳ août ([El Faro de Melilla](https://elfarodemelilla.es/?p=465605)), Bladi le 31 juillet ([Bladi](https://www.bladi.net/fermeture-des-douanes-commerciales-par-le-maroc-melilla-en-paie-le,72279.html)).
  - **11 mars 2020 :** la Délégation du gouvernement espagnol suspend le commerce « atypique » et ferme le passage du Barrio Chino, à cause du Covid ([Público](https://www.publico.es/sociedad/coronavirus-adelanta-porteadoras-melilla.html)). Le Maroc avait annoncé la fin du portage à Melilla après celle de Sebta, sans date (même source).
  - **17 mai 2022 :** réouverture des frontières terrestres, comme à Sebta (D24).
  - **Différence avec Fnideq :** à Melilla, la fin du portage et la fermeture de la frontière tombent le même mois (mars 2020). Le premier choc, en 2018, touche le commerce déclaré par camions, pas le portage.
- **Date du traitement :**
  - **Principale : 2018T3**, le trimestre de la fermeture de la douane (règle de D5 : le trimestre qui contient le choc).
  - **Variante : 2020T2**, le premier trimestre complet après la fin du portage (11 mars 2020).
- **Indicateurs et donneuses :** les mêmes que pour Fnideq, sans changement.
  - **Lumières :** l'indice de D7 de `indice_mensuel.csv`, face aux 20 donneuses de D15.
  - **Dépôts :** l'indice de D16, calculé pour Nador (localité BAM 500) et Beni Ansar (511) avec la même formule et les mêmes années de base. Les deux séries ont les 137 mois de Fnideq. On les compare aux 15 donneuses de D16.
  - **Limite :** les années de base des indices (2014-2018 pour les lumières ; 2014, 2016-2018 pour les dépôts) contiennent les cinq derniers mois de 2018, après la fermeture de la douane. Ce n'est qu'une constante par mois calendaire, et on garde les indices publiés pour rester comparable à D15 et D16.
- **Méthode :** le contrôle synthétique de D15 et D16 (`ajuster`), avec la nouvelle date.
  - Les placebos sont **recalculés** pour chaque date : chaque donneuse traitée à tort, face aux autres donneuses.
  - Deux tests, comme en D11 : le ratio RMSPE après/avant (bilatéral) et l'écart moyen après ÷ RMSPE avant (unilatéral, le choc prédit une baisse). Rang sur 21 pour les lumières, sur 16 pour les dépôts.
  - On donne aussi l'écart moyen après le traitement et par phase, en % de la synthétique. Les phases : douane fermée (2018T3-2020T1), frontière fermée (2020T2-2022T1), réouverture (depuis 2022T2), d'après le mois du milieu du trimestre.
- **Lecture fixée d'avance, sur la date principale :**
  - **Nador ou Beni Ansar 1ʳᵉ au test unilatéral** (p = 0,048 pour les lumières, 0,0625 pour les dépôts) : la méthode détecte aussi le choc de Melilla. C'est un argument de validité externe.
  - **Sinon :** la méthode ne détecte pas de décrochage comparable à Melilla. Cela ne réfute pas le résultat de Fnideq. Plusieurs raisons sont possibles : Nador est une ville plus grande et plus diversifiée, le premier choc ne touchait pas le portage, et la fin du portage s'est confondue avec la fermeture Covid. On le dira tel quel.
  - Les deux communes et les deux indicateurs sont lus séparément.
- **Limite :** Beni Ansar touche Melilla, comme Fnideq touche Sebta : le halo de Melilla y joue (voir D22).
- **Fichiers :** `src/causal/melilla.py` → `reports/tables/melilla_effets.csv`, `melilla_trajectoires.csv`, `melilla_placebos.csv` et figure `15_melilla_nador_beni_ansar.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `5a446e5`, poussé sur GitHub avant le calcul) :

- **Écart à la synthétique depuis le début du traitement, en % de la synthétique, et rangs** (bilatéral, puis unilatéral) :

  | Indicateur | Date | Nador | Beni Ansar |
  |---|---|---|---|
  | Lumières | **2018T3 (principale)** | −1 %, rangs 17 et 10 sur 21 (p = 0,48) | −4 %, rangs 19 et 8 sur 21 (p = 0,38) |
  | Lumières | 2020T2 (variante) | −5 %, rangs 15 et 8 sur 21 | −6 %, rangs 14 et 6 sur 21 |
  | Dépôts | **2018T3 (principale)** | −8 %, rangs 2 et 2 sur 16 (p = 0,125) | −19 %, rangs 5 et 4 sur 16 (p = 0,25) |
  | Dépôts | 2020T2 (variante) | −5 %, rangs 7 et 3 sur 16 | −13 %, rangs 7 et 5 sur 16 |

  - **Depuis la réouverture (phase 4, date principale) :** lumières −5 % (Nador) et −6 % (Beni Ansar) ; dépôts −11 % (Nador) et −25 % (Beni Ansar).
  - Pour comparaison, à Fnideq : lumières −42 % depuis 2019T4, 1ʳᵉ sur 21 (D15) ; dépôts −23 % depuis la réouverture, 2ᵉ sur 16 (D16).
- **Selon la lecture fixée d'avance, la méthode ne détecte pas de décrochage comparable à Melilla :** aucune des deux communes n'est 1ʳᵉ au test unilatéral, avec aucun des deux indicateurs ni aucune des deux dates.
- **Ce que montre la figure 15 :**
  - **Lumières :** ni Nador ni Beni Ansar ne décrochent de leur synthétique, ni en 2018, ni en 2020.
  - **Dépôts :** les deux communes s'écartent peu à peu de leur synthétique à partir de 2020, Beni Ansar plus nettement.
    - Le 2ᵉ rang de Nador vient d'un ajustement d'avant presque parfait (RMSPE de 0,3 point), qui gonfle l'écart standardisé d'un écart pourtant modeste (−8 %).
    - La synthétique de Beni Ansar monte fortement en 2024-2025, sous l'effet d'une donneuse. Son écart de phase 4 (−25 %) en dépend : il est à lire avec prudence.
- **Comme fixé d'avance, cela ne réfute pas le résultat de Fnideq.** Les raisons possibles, données avant le calcul, restent ouvertes :
  - Nador est une ville plus grande et plus diversifiée ;
  - le premier choc (2018) touchait le commerce déclaré par camions, pas le portage ;
  - la fin du portage s'est confondue avec la fermeture Covid.
- **Lecture ajoutée après le calcul, à présenter comme telle :** le décrochage de la lumière n'est pas un trait de toutes les villes frontalières. Deux communes voisines d'une autre enclave, avec des chocs réels mais d'une autre forme, ne décrochent pas dans les lumières. Le décrochage de Fnideq tient donc à son choc à elle, pas à sa seule situation frontalière.
  - **Mais la réplication échoue comme test de validité externe :** on ne peut pas dire que la méthode retrouverait un choc semblable ailleurs.

## D27 (29/11/2026, Zakariae, tâche 29) : donneuses bancaires au-delà du littoral, règle fixée avant le calcul

- **Pourquoi :** avec les 15 donneuses de D16, le test placebo des dépôts ne descend pas sous p = 1/16 = 0,0625. Fnideq et Martil y sont 2ᵉ (p = 0,125). Bank Al-Maghrib publie 246 localités : on peut choisir les donneuses dans tout le pays, avec une règle écrite avant le calcul, comme D15 l'a fait pour les lumières.
- **Candidates :** les 246 localités de `bam_localites_mensuel.csv`, sauf les trois traitées.
- **Critères, appliqués dans cet ordre :**
  1. **Rattachement à une commune GADM**, pour connaître sa province et son type. On prend la correspondance manuelle de `config/correspondance_bam.csv` (D16) si elle existe. Sinon, le nom de la localité, sans accents ni signes, doit être identique au nom d'une seule commune GADM.
     - Les localités non rattachées sont écartées. Ce sont surtout les grandes villes découpées en arrondissements dans GADM (Fès, Marrakech, Meknès) et des noms écrits autrement.
  2. **Commune urbaine** dans GADM (`TYPE_4` = `CommuneUrbaine`).
  3. **Hors des zones frontalières à contrebande :** on écarte la région de l'Oriental (frontières de Melilla et de l'Algérie) et les provinces GADM de Tétouan et de Fahs-Anjra (voisines de Sebta).
  4. **Même taille bancaire que les traitées, à 50 % près :** dépôts mensuels moyens de 2014 à 2018 entre le plus petit des trois traités divisé par 1,5 et le plus grand multiplié par 1,5.
     - Mesuré seulement sur 2014-2018, avant le choc.
     - Les dépôts moyens de ces années vont de 0,80 à 1,45 milliard de DH pour les traitées (M'diq, Martil, Fnideq) ; la bande va donc d'environ 0,53 à 2,17 milliards de DH.
  5. **Série complète :** une ligne avec dépôts et crédits chaque mois où les traitées en ont une (137 mois), comme D16.
- **Liste des donneuses, fixée avant tout résultat :** la règle retient **37 localités**, dans 13 régions. Elles sont dans `data/processed/selection_donneuses_bam.csv`, poussé avec cette règle. Ce fichier ne contient que des dépôts d'avant 2019.
  - Écartées, au premier critère manqué : 69 non rattachées à GADM, 58 rurales, 12 en zone frontalière, 67 hors de la bande de taille.
  - Avec 37 donneuses, le plus petit p possible est 1/38 ≈ 0,026.
  - Le calcul est plus long : compter environ une heure pour tous les placebos.
- **Indice :** la formule de D16 (base 2014, 2016-2018), calculée par `src/indicator/indice_bam.py --jeu elargi` → `data/processed/indice_bam_elargi.csv`. Le fichier de D16 ne change pas.
- **Test :** le contrôle synthétique de D16 sur les dépôts, avec ces donneuses (`--indicateur bam_depots_elargi`).
  - Début en 2019T4, mêmes deux tests, mêmes phases.
  - Placebos : chaque donneuse traitée à tort, face aux autres.
- **Lecture fixée d'avance :**
  - Fnideq, Martil ou M'diq avec un p ≤ 0,05 au test unilatéral : le décrochage des dépôts est significatif avec des donneuses de tout le pays.
  - Sinon, on garde la lecture de D16 : décrochage de Fnideq et de Martil, 2ᵉ sur 16, non significatif. On donnera le nouveau rang.
  - **Si l'ampleur change nettement par rapport à D16** (écart de phase 4 de −23 % pour Fnideq et −28 % pour Martil), on le dira, avec les poids des nouvelles donneuses.
- **Ce qui n'est pas fait ici :** refaire le filtre de Kalman (D19) avec ces donneuses demande leurs lumières, donc une nouvelle extraction Earth Engine. Ce sera une décision séparée.
- **Limites :**
  - Les villes de l'intérieur ont d'autres moteurs économiques que les villes côtières : on gagne en puissance de test, on perd en ressemblance.
  - Les provinces frontalières de l'Algérie hors de l'Oriental (Tata, Assa-Zag) ne sont pas écartées.
- **Fichiers :**
  - `src/collect/donneuses_bam.py` → `data/processed/selection_donneuses_bam.csv` (toutes les candidates, avec chaque critère) ;
  - `src/indicator/indice_bam.py --jeu elargi` → `data/processed/indice_bam_elargi.csv` ;
  - `src/causal/controle_synthetique.py --indicateur bam_depots_elargi` → `reports/tables/sc_*_bam_depots_elargi.csv` et figure `02_controle_synthetique_fnideq_bam_depots_elargi.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle et de la liste `18240fe`, poussé sur GitHub avant le calcul) :

- **Écart à la synthétique, en % de la synthétique, et rangs sur 38 :**

  | Commune | Depuis 2019T4 | Phase 2 | Phase 3 | Phase 4 | Rang bilatéral (p) | Rang unilatéral (p) | D16 (15 donneuses côtières), phase 4 |
  |---|---|---|---|---|---|---|---|
  | Fnideq | −5 % | +0,5 % | +2 % | **−8 %** | 13 (0,34) | **9 (0,24)** | −23 %, 2ᵉ sur 16 |
  | M'diq | −4 % | −0,4 % | −2 % | −5 % | 28 (0,74) | 14 (0,37) | −9 %, 3ᵉ sur 16 |
  | Martil | −4 % | +4 % | −2 % | −5 % | 34 (0,89) | 19 (0,50) | −28 %, 2ᵉ sur 16 |

  - Placebo dans le temps (faux choc en 2017T4, Fnideq) : ratio de 4,6 et écart standardisé de −2,6, contre −9,1 après le vrai choc.
- **Selon la lecture fixée d'avance, rien n'est significatif :** aucune commune n'a un p ≤ 0,05. Fnideq est 9ᵉ sur 38 au test unilatéral.
- **L'ampleur change nettement**, comme la règle demandait de le signaler. Depuis la réouverture, l'écart des dépôts passe de −23 % à −8 % pour Fnideq, et de −28 % à −5 % pour Martil.
  - **Poids des nouvelles donneuses :**
    - **Fnideq** synthétique : Bni Bouayach (72 %), Tit Mellil (8 %), Mediouna (7 %), El Hajeb (7 %), Nouaceur (6 %). Une seule petite ville du Rif porte la comparaison.
    - **Martil** : Biougra (59 %), Tit Mellil (26 %), El Borouj (15 %).
  - **Ce que montre la figure :** les dépôts de Fnideq suivent leur synthétique jusqu'en 2022, un peu au-dessus pendant la fermeture. Ils décrochent ensuite peu à peu (−16 points d'indice en 2026).
  - **Les placebos classés devant Fnideq sont des villes de l'intérieur** (Errachidia, Khénifra, Tiflet, Kasba Tadla, Sidi Bennour, Bejaad, El Borouj, Ben Slimane). Beaucoup de villes de l'intérieur décrochent aussi de leur synthétique après 2022 : avec ce groupe, l'écart de Fnideq n'a rien d'exceptionnel.
- **Conclusion à reprendre dans le rapport :**
  - **Le décrochage des dépôts dépend du groupe de comparaison.** Face aux villes côtières (D16), il est net (−23 %, 2ᵉ sur 16). Face à des villes de même taille de tout le pays (D27), il est faible (−8 %) et ordinaire (9ᵉ sur 38).
  - **Ce qui tient dans les deux cas :** les dépôts de Fnideq passent sous leur trajectoire attendue après la réouverture de 2022, pas avant.
  - **Les dépôts confirment donc la direction, pas l'ampleur.** Le résultat principal reste celui des lumières (D15 : 1ʳᵉ sur 21, confirmé sans la bande frontalière en D22).
  - **Le filtre de Kalman (D19) a été estimé avec les donneuses côtières de D16.** Son ampleur (−35 %) est à lire avec la même prudence tant qu'il n'est pas refait avec ces donneuses.
- **Lecture ajoutée après le calcul :** les villes côtières de D16 et les villes de l'intérieur de D27 n'ont pas eu la même évolution bancaire après 2022. On ne sait pas lequel des deux groupes est le meilleur contrefactuel d'une ville côtière et frontalière comme Fnideq. Le choix côtier de D15-D16 reste défendable, mais l'ampleur des dépôts doit être donnée comme une fourchette (−8 % à −23 %).

## D28 (29/11/2026, Zakariae, tâches 33 et 6) : robustesse du résultat principal aux saisons et à la fin de période, règle fixée avant le calcul

- **Pourquoi :** le résultat principal est le contrôle synthétique des lumières de D15 (Fnideq 1ʳᵉ sur 21 aux deux tests). Trois sources de bruit propres à la zone pourraient le porter.
  - **Juin :** Roberts (2021) retire les mois autour du solstice, où la lumière parasite gêne les mesures nocturnes (tâche 33).
  - **L'été :** la haute saison touristique de M'diq et de Martil, et l'opération Marhaba, qui fait passer les Marocains de l'étranger par Bab Sebta, sauf les étés 2020 et 2021 où la frontière était fermée (Points ouverts). Ces étés-là ne touchent que la zone traitée, pas les donneuses.
  - **La fin de 2026 :** un média rapporte une crise migratoire à Ceuta à l'été 2026 ([El Observador, 04/08/2026](https://www.elobservador.com.uy/espana/actualidad/marruecos-espio-dos-satelites-militares-el-ingreso-mas-60000-inmigrantes-ceuta-n6052981)), un fait **non vérifié** qui tombe dans la fenêtre VIIRS (jusqu'en septembre 2026) (tâche 6).
- **Méthode :** le contrôle synthétique de D15 sans aucun autre changement (20 donneuses, début en 2019T4, deux tests, placebos dans l'espace et dans le temps). Seul le passage du mois au trimestre change :
  - **Sans juin :** les mois de juin sont retirés. Le 2ᵉ trimestre est la moyenne d'avril et de mai.
  - **Sans l'été :** les mois de juin à septembre sont retirés. Le 2ᵉ trimestre est la moyenne d'avril et de mai, et le 3ᵉ trimestre disparaît.
  - **Fin en juin 2026 :** la série s'arrête en 2026T2.
  - Un trimestre n'est gardé que si tous ses mois non retirés ont une valeur, comme dans D15.
  - L'indice mensuel de D7 ne change pas.
- **Lecture fixée d'avance :**
  - **Fnideq reste 1ʳᵉ sur 21 aux deux tests dans les trois variantes :** le résultat principal ne vient ni de juin, ni de l'été, ni de la fin de 2026.
  - Sinon, on donne le rang et le p de chaque variante, et on dira laquelle fait perdre le premier rang.
  - On donne aussi l'écart par phase, à comparer à D15 (phase 4 : −49 %).
  - M'diq et Martil sont présentées de la même façon.
- **Fichiers :** options `--sans-mois` et `--fin` de `src/causal/controle_synthetique.py` → tables `sc_*_elargi_sans-mois-6.csv`, `sc_*_elargi_sans-mois-6-7-8-9.csv`, `sc_*_elargi_fin-2026T2.csv` et les figures `02_controle_synthetique_fnideq_…` correspondantes.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `4ad8542`, poussé sur GitHub avant le calcul). Sans option, le chargement des données est identique à l'octet près à celui de D15.

| Variante | Trimestres | Fnideq depuis 2019T4 | Fnideq phase 4 | Rangs de Fnideq sur 21 (p) | M'diq, rangs | Martil, rangs |
|---|---|---|---|---|---|---|
| D15 (référence) | 51 | −42 % | −49 % | 1 et 1 (0,048) | 2 et 1 | 1 et 1 |
| Sans juin | 51 | −44 % | −51 % | **1 et 1 (0,048)** | 3 et 1 | 2 et 1 |
| Sans l'été (juin à septembre) | 38 | −45 % | −52 % | **1 et 1 (0,048)** | 1 et 1 | 1 et 1 |
| Fin en juin 2026 | 50 | −42 % | −49 % | **1 et 1 (0,048)** | 2 et 1 | 1 et 1 |

Rangs : test bilatéral (ratio RMSPE), puis test unilatéral (écart standardisé).

- **Selon la lecture fixée d'avance, le résultat principal tient :** Fnideq reste 1ʳᵉ sur 21 aux deux tests dans les trois variantes.
  - **Juin et l'été ne portent pas le résultat :** sans eux, l'écart est même un peu plus grand (−44 % et −45 % contre −42 %).
  - **La fin de 2026 ne le porte pas non plus :** en s'arrêtant en juin 2026, l'écart reste de −42 %.
- **M'diq et Martil restent 1ʳᵉ au test unilatéral** dans les trois variantes. Leurs écarts sont stables : −36 % à −38 % depuis 2019T4.
- **Placebo dans le temps** (faux choc en 2017T4) : ratio de 0,9 à 1,1 et écart standardisé de −0,4 à −0,6 dans les trois variantes, contre −11 à −13 après le vrai choc. Aucun faux effet.
- **Poids :** Ain Harrouda reste la donneuse principale de Fnideq (60 % à 88 %). Sans elle, en D15, l'écart de phase 4 restait de −49 %, et Fnideq restait 1ʳᵉ au test unilatéral (2ᵉ au test bilatéral, variante exploratoire).

## D29 (29/11/2026, Zakariae, tâche 31, partie 1) : traduire l'écart de lumière en « équivalent PIB » avec l'élasticité publiée par la Banque mondiale

- **Pourquoi :** un décideur comprend mieux « l'économie est environ 15 % sous sa trajectoire » que « la lumière est 42 % sous sa trajectoire ». La lumière ne suit pas le PIB un pour un. Roberts (2021) a mesuré, pour le Maroc, de combien le PIB varie quand la lumière varie de 1 %.
- **Source :** Roberts, M. (2021), « Tracking economic activity in response to the COVID-19 crisis using nighttime lights – The case of Morocco », *Development Engineering* 6, 100067, p. 5 (doi:10.1016/j.deveng.2021.100067). Chiffres relus dans l'article le 29/11/2026 :
  - élasticité du PIB réel trimestriel à la somme des lumières (après retrait de la tendance) : **0,295** avec le masque EOG, **0,262** avec le masque « cluster », sur 2012T3-2020T1 ;
  - sur **2014T1-2020T1**, la période de nos données : **0,35 à 0,36** selon le masque ;
  - le R² n'est que de 0,35 à 0,37. L'auteur en conclut que les lumières nettoyées servent mieux à indiquer la **direction** de l'activité qu'à en donner une estimation précise.
- **Nature :** une conversion de résultats déjà publiés, sans nouveau test. Il n'y a pas de règle à pousser avant le calcul.
- **Calcul :** pour un écart de lumière e (en % de la synthétique), l'équivalent PIB est 100 × [(1 + e/100)^ε − 1], avec ε = 0,262, 0,295 et 0,36.
  - Écarts convertis : ceux du contrôle synthétique de D15 (lumières, 20 donneuses), depuis 2019T4 et en phase 4, pour Fnideq, M'diq et Martil.
  - Pour Fnideq, on ajoute la fourchette des robustesses (D22 sans la bande de 2 km, D28 sans juin, sans l'été, fin en juin 2026).
- **Limites, à dire dans le rapport :**
  - l'élasticité a été estimée sur les fluctuations trimestrielles du PIB **national** autour de sa tendance. L'appliquer à l'écart **durable** d'une **commune** est une extrapolation ;
  - c'est un ordre de grandeur, pas une mesure du PIB de Fnideq, que personne ne publie ;
  - la piste LED (D20) peut gonfler l'écart de lumière en phase 4, donc aussi son équivalent PIB.
- **Partie 2, pas encore faite :** estimer notre propre élasticité sur les 11 régions disponibles dans geoBoundaries (Earth Engine, sans Dakhla-Oued Ed-Dahab). Elle demande les comptes régionaux du HCP de chaque année : le rapport 2024 ne donne que 2023 et 2024, et les années anciennes sont peut-être en base 2007.
- **Fichiers :** `src/causal/equivalent_pib.py` → `reports/tables/equivalent_pib.csv`.

**Résultats** (calcul du 29/11/2026) :

| Commune | Période | Écart de lumière (D15) | Équivalent PIB, ε = 0,262 | ε = 0,295 | ε = 0,36 |
|---|---|---|---|---|---|
| **Fnideq** | depuis 2019T4 | −42 % | **−13 %** | −15 % | **−18 %** |
| **Fnideq** | phase 4 (depuis mai 2022) | −49 % | −16 % | −18 % | −22 % |
| M'diq | depuis 2019T4 | −37 % | −11 % | −13 % | −15 % |
| Martil | depuis 2019T4 | −37 % | −11 % | −13 % | −15 % |

- **Fourchette pour Fnideq sur toutes les robustesses** (D15, D22 sans la bande de 2 km, D28 sans juin, sans l'été, fin en juin 2026) : **−13 % à −20 %** depuis 2019T4, et −16 % à −25 % en phase 4.
- **Phrase à reprendre dans le rapport :** avec l'élasticité mesurée pour le Maroc par la Banque mondiale, l'écart de lumière de Fnideq correspond à une activité environ **13 à 20 % plus basse** que sa trajectoire attendue depuis fin 2019. C'est un ordre de grandeur, pas une mesure.
- **Cohérence avec les dépôts :** cet ordre de grandeur se situe dans la fourchette des dépôts bancaires depuis la réouverture (−8 % avec les donneuses de tout le pays en D27, −23 % avec les donneuses côtières en D16). Deux mesures indépendantes de l'éclairage aboutissent ainsi à la même zone.

## D30 (29/11/2026, Zakariae, tâche 34) : la lumière et les dépôts vont-ils dans le même sens ? Concordance des retournements, règle fixée avant le calcul

- **Pourquoi :** le rapport répète, après Roberts (2021), que la lumière donne la **direction** de l'activité mieux que son **ampleur**. Roberts l'a montré au niveau national avec le PIB. On le vérifie à l'échelle de nos communes, avec la seule autre mesure locale qu'on a pour chaque trimestre : les dépôts bancaires.
- **Méthode de Roberts (2021, *Development Engineering* 6, 100067, p. 5) :** retirer séparément la tendance du log du PIB et du log de la lumière (tendance linéaire ou effets d'année), puis compter les passages « au-dessus → en dessous » de la tendance (ou l'inverse).
  - Avec le masque EOG, un passage du PIB est accompagné d'un passage de la lumière **le même trimestre dans 10 cas sur 23 (43,5 %)**, et à un trimestre près dans les 13 autres.
  - Avec le masque cluster : 7 sur 23 (30,4 %).
- **Données :** les indices trimestriels déjà publiés, trimestres complets seulement.
  - Lumières : indice de D7 (`indice_mensuel.csv` pour les traitées, `indice_mensuel_elargi.csv` pour les donneuses).
  - Dépôts : indice de D16 (`indice_bam.csv`).
  - Communes : les 15 donneuses de D16, qui ont les deux séries, et les trois traitées.
  - Trimestres communs aux deux séries, de 2014 à 2026T2 (BAM ne publie pas 2015, et novembre 2020 manque).
- **Écart à la tendance :** pour chaque commune et chaque série, le résidu de ln(indice) sur une tendance linéaire du temps.
  - **Variante :** le résidu sur des effets d'année (écart à la moyenne de l'année).
- **Mesures :**
  - **Principale, C, la concordance des signes :** la part des trimestres où la lumière et les dépôts sont du même côté de leur tendance, sur les 15 donneuses regroupées.
  - **Secondaire, S, la mesure de Roberts :** parmi les passages des dépôts d'un côté à l'autre de leur tendance (entre deux trimestres consécutifs disponibles), la part accompagnée d'un passage de la lumière le même trimestre (S0) ou à un trimestre près (S1).
  - Les traitées sont présentées à part : leur rupture de 2019 touche les deux séries à la fois et gonflerait la concordance.
- **Test : est-ce plus que le hasard ?** On apparie la lumière d'une donneuse aux dépôts d'une autre (permutation sans point fixe des 15 donneuses), 999 fois, graine 42. p = part des appariements au hasard dont C (ou S0) est au moins aussi grand que l'observé.
- **Lecture fixée d'avance :**
  - **C avec p ≤ 0,05 :** dans nos communes, la lumière et les dépôts vont dans le même sens plus souvent que par hasard. C'est notre propre appui à « la direction, pas l'ampleur ».
  - **Sinon :** on ne peut pas dire, avec nos données, que la lumière suit la direction des dépôts. On le dira tel quel.
  - On compare S0 aux 43,5 % et 30,4 % de Roberts. La comparaison reste indicative : les dépôts sont un stock qui réagit avec retard, pas un flux comme le PIB.
- **Fichiers :** `src/causal/concordance.py` → `reports/tables/concordance_communes.csv`, `concordance_test.csv` et figure `16_concordance_lumiere_depots.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `61bbed6`, poussé sur GitHub avant le calcul). 45 trimestres communs par commune.

| Tendance | Mesure | 15 donneuses (observé) | Au hasard (moyenne) | 95ᵉ centile du hasard | p |
|---|---|---|---|---|---|
| **Linéaire (principale)** | **C** | **56 %** | 54 % | 57 % | **0,10** |
| Linéaire | S0 | 38 % | 36 % | 41 % | 0,38 |
| Linéaire | S1 | 68 % | 68 % | 72 % | 0,57 |
| Effets d'année | C | 51 % | 51 % | 54 % | 0,43 |
| Effets d'année | S0 | 55 % | 54 % | 57 % | 0,51 |

- **Selon la lecture fixée d'avance, on ne peut pas dire, avec nos données, que la lumière suit la direction des dépôts trimestre après trimestre.** Chez les communes ordinaires (les donneuses), les écarts à la tendance des deux séries ne vont dans le même sens que 56 % du temps, à peine plus qu'au hasard.
- **S0 vaut 38 %,** entre les 30,4 % et 43,5 % de Roberts. Mais deux séries sans lien en donnent déjà 36 % dans nos données. **Lecture ajoutée après le calcul :** la mesure de Roberts n'a pas de point de comparaison avec le hasard dans l'article ; sur nos séries, elle ne distingue pas un vrai lien d'une coïncidence.
- **Les traitées sont plus concordantes** (C = 71 % pour Fnideq, 67 % pour M'diq, 69 % pour Martil), comme prévu : la rupture de 2019 pousse les deux séries sous leur tendance en même temps.
- **Ce que montre la figure 16 :** la lumière bouge beaucoup d'un trimestre à l'autre, alors que les dépôts, un stock, évoluent lentement. Leurs petites fluctuations n'ont donc pas de raison de coïncider.
- **Conclusion à reprendre dans le rapport :**
  - **Les fluctuations courtes de la lumière ne suivent pas celles des dépôts,** dans les communes sans choc. La lumière trimestrielle est un indicateur bruité, ce que disait déjà Roberts (R² de 0,35 avec le PIB national).
  - **Ce qui se retrouve dans les deux séries, c'est un choc grand et durable,** comme celui de Fnideq : les deux mesures passent sous leur trajectoire (D15, D16, D27).
  - C'est pourquoi le projet s'appuie sur des écarts moyens sur plusieurs années (contrôle synthétique), et non sur des variations d'un trimestre à l'autre. Pour le tableau de bord, la lumière d'un trimestre isolé ne doit pas être lue comme un signal.

## D31 (29/11/2026, Zakariae, tâches 18 et 19) : le choc vu de Sebta, la lumière des deux enclaves et le port de Ceuta

- **Pourquoi :** tout le projet regarde le choc depuis le côté marocain. Les séries de Sebta donnent l'autre point de vue.
  - Le choc doit aussi se voir à Sebta : la contrebande faisait vivre des commerces et des entrepôts du côté espagnol (le Tarajal).
  - Le port de Ceuta recevait les marchandises qui repartaient ensuite vers le Maroc à dos de porteurs. Son trafic mesure le « premier étage » du choc : l'arrêt du flux lui-même.
- **Nature :** des séries **descriptives**, sans test. Sebta a subi le choc elle aussi : elle ne peut pas servir de comparaison. Il n'y a pas de règle à pousser avant le calcul.
- **Lumière :**
  - **Contours :** geoBoundaries v6.0.0, niveau ADM1 (« Ciudad Autónoma de Ceuta », « Ciudad Autónoma de Melilla »), dans Earth Engine (`WM/geoLab/geoBoundaries/600/ADM1`), licence CC BY 4.0. Ils sont enregistrés dans `data/processed/enclaves.geojson`.
  - **Calcul :** le même que pour nos communes. Composites mensuels NOAA (D1), masque des pixels éclairés (D2), de 2014-01 à 2026-09, puis indice corrigé de la saisonnalité de D7 (base 2014-2018).
  - **Comparaisons montrées :** Fnideq et la médiane des 20 donneuses de D15.
  - **Melilla** sert de deuxième enclave. Elle a connu ses propres chocs : fermeture de la douane de Beni Ensar en août 2018, fin du portage en mars 2020 (D26).
- **Port de Ceuta :** trafic mensuel de l'Autorité portuaire de Ceuta (Puertos del Estado), en particulier la marchandise générale et les camions roulants (Ro-Ro). Le fichier est à trouver et son téléchargement à valider (voir les résultats).
- **Lecture, donnée avant de regarder les séries :**
  - si la lumière de Sebta baisse à partir de la fin 2019, plus que Melilla et que les donneuses, le choc se voit des deux côtés de la frontière ;
  - si le trafic du port baisse au même moment, on tient le premier étage : le flux s'arrête, puis l'activité de Fnideq décroche.
  - Pour Sebta, l'ampleur est à lire avec prudence, comme pour Fnideq (LED, halo). Le halo joue dans les deux sens : une partie de la lumière de Fnideq déborde sur Sebta.
- **Fichiers :**
  - `src/collect/enclaves.py` → `data/processed/enclaves.geojson` ;
  - `src/collect/viirs_gee.py --jeu enclaves` → `data/raw/viirs/viirs_mensuel_enclaves.csv` ;
  - `src/indicator/indice.py --jeu enclaves` → `data/processed/indice_mensuel_enclaves.csv` ;
  - `src/viz/sebta.py` → figure `17_sebta_melilla_fnideq.png`.

**Résultats** (29/11/2026) :

- **Port de Ceuta, données :** 108 bulletins mensuels Excel de Puertos del Estado (2014-01 à 2022-12), téléchargés avec l'accord de Zakariae le 29/11/2026. Leur adresse, leur nom d'origine et leur empreinte sont dans `data/raw/puertos/puertos_fichiers.csv` ; les classeurs eux-mêmes restent hors Git.
  - **Contrôle :** pour 96 mois, la valeur lue dans le bulletin de l'année a été comparée à celle que le bulletin de l'année suivante donne pour « l'an passé ». 95 sont identiques, la dernière diffère de 3,7 % (révision).
  - Le nombre de remorques et de camions n'existe que dans les bulletins de 2017 à 2022.
- **Le premier étage du choc est visible : les camions de marchandises vers Ceuta chutent dès octobre 2019.**

  | Trafic Ro-Ro, variation sur un an | Oct. 2019 | Nov. 2019 | Déc. 2019 | Janv. 2020 | Févr. 2020 |
  |---|---|---|---|---|---|
  | **Port de Ceuta** | **−12 %** | **−24 %** | **−23 %** | **−32 %** | **−33 %** |
  | Port de Melilla | +26 % | +1 % | +10 % | +0,4 % | +8 % |
  | Ensemble des ports espagnols | +7 % | +1 % | +2 % | +0,4 % | +4 % |

  - Ces cinq mois précèdent la fermeture Covid (13 mars 2020). Pendant ce temps, Melilla, l'autre enclave, et l'ensemble des ports espagnols continuent de progresser.
  - **Par an** (Ro-Ro en tonnes, 100 = moyenne 2014-2018) :

    | Port | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 |
    |---|---|---|---|---|---|---|
    | Ceuta | 93 | 89 | 89 | 60 | 64 | 60 |
    | Melilla | 114 | 93 | 97 | 68 | 66 | 64 |
    | Ensemble des ports | 105 | 114 | 120 | 104 | 120 | 131 |

  - **Le trafic de Ceuta ne se redresse pas après la réouverture de 2022** (60), alors que l'ensemble des ports dépasse son niveau d'avant la crise (131). La perte du flux est durable, comme le décrochage de Fnideq.
  - **Le choc a commencé avant 2019 :** sur la figure 17 (somme mobile sur 12 mois), le Ro-Ro de Ceuta baisse déjà en 2017-2018, au moment des quotas du Tarajal (D15, « Sources de données »), puis remonte en 2019. C'est cohérent avec le léger déclin de Fnideq avant 2019 (D17).
  - **Melilla** décroche après la fermeture de sa douane (août 2018 : de 114 à 93), puis en 2020. C'est la chronologie de D26.
- **Lumière des enclaves : elle ne permet pas d'isoler le choc.** Ceuta et Melilla perdent de la lumière de façon régulière depuis 2014 (indice annuel : Ceuta 109 en 2014, 84 en 2019, 70 en 2020 ; Melilla 106, 88, 73), bien avant octobre 2019, puis encore en 2020.
  - Leur baisse d'avant 2019 n'a pas d'équivalent à Fnideq, stable jusqu'en 2018. Une explication possible est un renouvellement de l'éclairage public des villes espagnoles, mais elle n'est pas sourcée : source à trouver.
- **Conclusion à reprendre dans le rapport :**
  - **Le choc se voit des deux côtés de la frontière.** Côté Sebta, le flux de marchandises qui alimentait la contrebande s'effondre dès octobre 2019 (−24 % à −33 % sur un an en novembre-février). Côté Fnideq, l'activité décroche fin octobre (D24).
  - Le port donne le « premier étage » de la chaîne causale : le flux s'arrête, puis l'économie de Fnideq décroche.
  - **Les deux enclaves ont perdu durablement un tiers à 40 % de leur trafic de camions,** alors que les ports espagnols ont dépassé leur niveau d'avant la crise.

## D32 (29/11/2026, Zakariae) : le décrochage existe-t-il avant les LED ? Contrôle synthétique arrêté en 2022T3, règle fixée avant le calcul

- **Pourquoi :** le capteur VIIRS voit mal la lumière des LED blanches (Kyba et al., 2017, *Science Advances*, Points ouverts). Les seuls passages aux LED documentés datent de novembre 2022 à Fnideq et de juin 2023 à Martil (D20).
  - Les tests de D15 et de D28 vont jusqu'en 2026. Ils comptent donc des trimestres où les LED peuvent gonfler l'écart.
  - D20 note que l'écart existe dès les phases 2 et 3 (D8), mais sans rang ni p-valeur sur cette seule fenêtre.
  - C'est le principal doute ouvert du rapport d'étape du 29/11/2026.
- **Méthode :** le contrôle synthétique de D15 sans aucun autre changement : 20 donneuses, début en 2019T4, mêmes prédicteurs, deux tests, placebos dans l'espace et dans le temps. Seule la fin de la période change, avec l'option `--fin` de D28.
  - L'ajustement sur les trimestres d'avant 2019T4 ne change pas, donc les poids des donneuses non plus. Seuls les écarts, les ratios RMSPE et les rangs sont calculés sur une fenêtre plus courte.
  - **Variante principale, avant les LED :** fin en 2022T3 (septembre 2022), dernier trimestre complet avant les LED de Fnideq. Soit 12 trimestres après le choc : la fin de la contrebande, la fermeture de la frontière et les cinq premiers mois de la réouverture.
  - **Variante secondaire, avant la fermeture de la frontière :** fin en 2020T1. Soit 2 trimestres après le choc, la fin de la contrebande seule. À lire avec prudence : deux trimestres seulement, et 2020T1 contient la fin de mars 2020 (confinement, commun aux donneuses).
- **Lecture fixée d'avance,** sur le moins bon des deux rangs de Fnideq (test bilatéral et test unilatéral), pour la variante principale :
  - **1ᵉʳ sur 21 (p = 0,048) :** le décrochage et sa significativité ne doivent rien aux LED documentées.
  - **2ᵉ sur 21 (p = 0,095) :** la direction tient avant les LED, mais la significativité à 5 % dépend en partie des trimestres d'après novembre 2022. On le dira.
  - **3ᵉ ou au-delà :** le doute LED pèse sur le résultat principal, et le rapport le présentera ainsi.
  - La même lecture vaut pour la variante secondaire, avec la prudence dite plus haut.
  - On donne aussi l'écart en % depuis 2019T4 et par phase, à comparer à D15 (−42 % depuis 2019T4).
  - M'diq et Martil sont présentées de la même façon. Pour M'diq, aucun passage aux LED n'est documenté (D20).
- **Biais possible, dans le sens prudent :** si des donneuses sont passées aux LED avant 2022T3, leur lumière baisse, et la synthétique de Fnideq avec elle. L'écart serait alors sous-estimé. D20 n'a rien trouvé pour Essaouira ni pour Larache.
- **Fichiers :** aucun code nouveau. `python -m src.causal.controle_synthetique --donneuses elargies --fin 2022Q3`, puis `--fin 2020Q1` → tables `sc_*_elargi_fin-2022T3.csv` et `sc_*_elargi_fin-2020T1.csv`, et les figures `02_controle_synthetique_fnideq_elargi_fin-…` correspondantes.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `d42e431`, poussé sur GitHub avant le calcul). Les poids des donneuses, le RMSPE d'avant et le placebo dans le temps sont identiques à ceux de D15, à la décimale près : seule la fenêtre d'après change.

| Variante | Trimestres après le choc | Fnideq depuis 2019T4 | Rangs de Fnideq sur 21 (p) | M'diq : écart, rangs | Martil : écart, rangs |
|---|---|---|---|---|---|
| D15 (référence, jusqu'en 2026T3) | 28 | −42 % | 1 et 1 (0,048) | −37 % ; 2 et 1 | −37 % ; 1 et 1 |
| **Avant les LED (jusqu'en 2022T3)** | 12 | **−28 %** | **1 et 1 (0,048)** | −22 % ; 2 et 1 | −24 % ; 1 et 1 |
| Avant la fermeture (jusqu'en 2020T1) | 2 | −17 % | 2 (0,095) et 1 (0,048) | −10 % ; 7 et 4 | −15 % ; 1 et 1 |

Rangs : test bilatéral (ratio RMSPE), puis test unilatéral (écart standardisé).

- **Selon la lecture fixée d'avance, le décrochage et sa significativité ne doivent rien aux LED documentées.** Arrêtée en septembre 2022, avant les LED de Fnideq et de Martil, Fnideq reste 1ʳᵉ sur 21 aux deux tests (p = 0,048). Son écart moyen vaut −28 % (−31 points d'indice).
- **L'écart grandit avec le temps, et les LED peuvent en porter une partie :** phase 2 −17 %, phase 3 −29 %, puis −36 % sur les deux premiers trimestres de la réouverture (2022T2-2022T3). Sur toute la phase 4 (jusqu'en 2026), D15 donne −49 %. La hausse d'après 2022T3 peut venir des LED, ou d'un décrochage qui continue : ce test ne sépare pas les deux. **Pour l'ampleur, le chiffre le plus prudent est donc −28 % (2019T4-2022T3)** ; −42 % reste le chiffre de la période entière.
- **Avant la fermeture de la frontière (2 trimestres) :** l'écart de Fnideq est déjà de −17 %, 1ᵉʳ au test unilatéral (p = 0,048). Au test bilatéral, Fnideq est 2ᵉ (p = 0,095) : seule Dar Bouazza la devance, de très peu (ratio 3,964 contre 3,959), et par une **hausse** de sa lumière (écart standardisé +4,0). Selon la lecture fixée d'avance, la direction tient avant la fermeture, mais la significativité à 5 % au test bilatéral demande les trimestres suivants. Deux trimestres seulement : à lire avec prudence.
- **Martil décroche dès la fin de 2019 :** 1ʳᵉ aux deux tests dans les deux variantes, même sur deux trimestres (−15 %).
- **M'diq décroche plus tard :** rien de détecté avant la fermeture (7ᵉ et 4ᵉ sur 21, −10 %), puis 2ᵉ et 1ʳᵉ jusqu'en 2022T3 (−22 %). C'est la chronologie de D8 : son écart se creuse surtout avec la fermeture de la frontière.
- **Conclusion à reprendre dans le rapport :** le doute LED ne touche pas l'existence du décrochage, ni sa date, ni sa significativité ; il touche seulement son ampleur après 2022. On présentera −28 % avant les LED et −42 % sur toute la période.

## D33 (29/11/2026, Zakariae, tâche 30 d'Adam) : Black Marble avec le masque des pixels éclairés, règle fixée avant le calcul (exploratoire)

- **Pourquoi :** avec Black Marble (D18), Fnideq garde la date et l'ampleur du décrochage, mais perd la significativité (5ᵉ et 2ᵉ sur 16). D18 l'attribue « sans doute » à l'absence de masque des pixels éclairés, et annonce ce test. On vérifie maintenant cette explication.
  - **Exploratoire :** le test est décidé après le résultat de D18. On le dit dans le rapport.
- **Changement de source, et pourquoi :** les rasters mensuels de D14 (VNP46A3) sont restés sur le poste d'Adam. Earth Engine n'a pas VNP46A3, seulement le produit quotidien VNP46A2 (`NASA/VIIRS/002/VNP46A2`, vérifié le 29/11/2026, de 2012 à octobre 2026). On fabrique donc le composite mensuel nous-mêmes, sans aucun téléchargement :
  - **bande** `DNB_BRDF_Corrected_NTL` (corrigée de la lune), et non la bande comblée, qui recopie le passé ;
  - **nuit valide,** comme dans D24 : `Mandatory_Quality_Flag` à 0 ou 1, et bits 6-7 de `QF_Cloud_Mask` à 0 ou 1 ;
  - **valeur du mois pour un pixel :** la moyenne de ses nuits valides du mois. Un pixel sans aucune nuit valide est vide ce mois-là.
  - Ce composite diffère de VNP46A3, qui ne garde que les vues proches du nadir. C'est pourquoi on calcule **les deux versions, sans et avec masque, sur la même série** : leur différence isole l'effet du masque.
- **Le masque de D2 sur la grille de Black Marble :** les deux grilles ont des pixels de même taille (15 secondes d'arc), mais décalés d'un demi-pixel dans les deux sens (vérifié dans Earth Engine). Chaque pixel Black Marble chevauche donc quatre pixels NOAA pour un quart chacun.
  - **Choix :** chaque pixel Black Marble reçoit la **part de sa surface couverte par des pixels éclairés** de D2 (0, ¼, ½, ¾ ou 1), et sa radiance est pondérée par cette part. C'est le même principe que la pondération des pixels de bord par leur part dans la commune.
  - **Contrôle technique fait avant le calcul,** sans regarder aucune radiance : sur un rectangle autour de Fnideq, la somme des parts (977,6 pixels) égale le nombre de pixels éclairés NOAA (977,5).
- **Variables par commune et par mois,** avec les noms de NOAA pour réutiliser l'indice de D7 sans le changer :
  - `sol_brut` : somme des radiances sur toute la commune, sans masque, comme `sol_bm` de D18 ;
  - `sol_masque` : somme des radiances positives, pondérées par la part éclairée ;
  - `part_sans_obs` : part de la surface éclairée sans aucune nuit valide dans le mois ;
  - `nuits_moy` : nombre moyen de nuits valides par pixel éclairé.
  - **Filtre de qualité de D2 :** un mois est mis à vide si `part_sans_obs` > 0,5, dans les deux versions. On dira combien de mois sont retirés.
- **Période :** 2014-01 à 2026-09, comme NOAA. Pas trimestriel, début du traitement en 2019T4, mêmes prédicteurs, deux tests et placebo dans le temps en 2017T4, comme D8, D15 et D18.
- **Trois spécifications, fixées d'avance :**
  - **A0, sans masque, 15 donneuses de D4 :** la reprise de D18 sur notre composite ;
  - **A1, avec masque, 15 donneuses de D4 :** le test de l'explication de D18 ; le p minimum est 1/16 = 0,0625 ;
  - **B, avec masque, 20 donneuses de D15 :** la spécification de référence ; le p minimum est 1/21 = 0,048.
- **Lecture fixée d'avance :**
  - **A1 met Fnideq 1ʳᵉ aux deux tests et A0 non :** le masque explique la perte de significativité de D18.
  - **A0 et A1 mettent tous deux Fnideq 1ʳᵉ aux deux tests :** ce n'est pas le masque, mais le produit VNP46A3 (composite proche du nadir) qui explique D18.
  - **A1 ne met pas Fnideq 1ʳᵉ aux deux tests :** même masqué, le traitement NASA ne confirme pas la significativité. La série NOAA masquée reste l'indicateur principal, et on le dira.
  - **B met Fnideq 1ʳᵉ sur 21 aux deux tests (p = 0,048) :** le traitement NASA masqué confirme le résultat de référence de D15. Sinon, on donne son rang.
  - Dans tous les cas, on compare l'écart depuis 2019T4 à NOAA (D15 : −42 %) et à D18, et on donne la corrélation mensuelle de `sol_brut` avec `sol_bm` de D18, pour savoir si notre composite ressemble à VNP46A3.
  - M'diq et Martil sont présentées de la même façon.
- **Fichiers :** `src/collect/blackmarble_mensuel_gee.py` → `data/raw/blackmarble/blackmarble_gee_mensuel_communes.csv` et `blackmarble_gee_mensuel_elargi.csv` ; `python -m src.indicator.indice --jeu bm_gee`, `bm_gee_brut` et `bm_gee_elargi` → `data/processed/indice_bm_gee*.csv` ; `python -m src.causal.controle_synthetique --indicateur bm_gee_brut`, `bm_gee` et `bm_gee_elargi` → tables `sc_*_bm_gee*.csv` et figures `02_controle_synthetique_fnideq_bm_gee*.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `cfc7734`, poussé sur GitHub avant le calcul).

- **Extraction :** 153 mois, 2014-01 à 2026-09. Aucun commune-mois retiré par le filtre de qualité (`part_sans_obs` vaut au plus 0,02). Chaque pixel éclairé a en médiane 19 nuits valides par mois (au moins 5,5).
  - Une requête Earth Engine restée sans réponse a bloqué l'extraction sur 2022-03. Ce mois passe ensuite en moins d'une seconde : le script a maintenant un délai maximal de deux minutes par requête, et réessaie. Les mois déjà extraits, gardés en cache, ne changent pas.
- **Notre composite ressemble à VNP46A3 :** de 2014-01 à 2026-07, la corrélation mensuelle de `sol_brut` avec `sol_bm` (D18) vaut 0,86 pour Fnideq et 0,89 en médiane sur les 23 communes.
  - Il est un peu plus proche de NOAA que VNP46A3 ne l'est : corrélation médiane des indices avec NOAA de 0,81, contre 0,72.

| Spécification | Donneuses | Fnideq depuis 2019T4 | Fnideq, phase 4 | RMSPE avant de Fnideq | Rangs de Fnideq (p) | M'diq, rangs | Martil, rangs |
|---|---|---|---|---|---|---|---|
| D18 : VNP46A3, sans masque | 15 | −26 % | −33 % | 7,2 | 5 et 2 sur 16 | 3 et 2 | 4 et 2 |
| A0 : notre composite, sans masque | 15 | −32 % | −39 % | 4,4 | 2 et 2 sur 16 (0,125) | 1 et 1 | 1 et 1 |
| **A1 : avec masque** | 15 | −35 % | −41 % | 4,6 | **1 et 1 sur 16 (0,0625)** | 1 et 1 | 1 et 1 |
| **B : avec masque** | 20 (D15) | **−34 %** | −42 % | 3,0 | **1 et 1 sur 21 (0,048)** | 2 et 1 | 1 et 1 |
| NOAA, D15 (référence) | 20 (D15) | −42 % | −49 % | 4,3 | 1 et 1 sur 21 (0,048) | 2 et 1 | 1 et 1 |

Rangs : test bilatéral (ratio RMSPE), puis test unilatéral (écart standardisé). D18 s'arrête en 2026T2 (VNP46A3 publié jusqu'en juillet 2026).

- **Selon la lecture fixée d'avance, le masque explique la perte de significativité de D18 :** A1 met Fnideq 1ʳᵉ aux deux tests, A0 la met 2ᵉ aux deux tests.
- **Mais le masque n'explique pas tout, et la marge est mince :**
  - **Le composite compte aussi.** Sans masque, Fnideq passe déjà du 5ᵉ au 2ᵉ rang, et sa reproduction d'avant 2019 s'améliore nettement (RMSPE de 4,4 contre 7,2). Or à Fnideq tous les pixels sont éclairés (161 sur 161) : le masque ne change pas sa propre série. La mauvaise reproduction de Fnideq dans D18 venait donc du produit VNP46A3, pas de l'absence de masque.
  - **Le masque agit par les donneuses.** Il retire le bruit des pixels sombres des communes rurales (à Mirleft, 113 pixels éclairés sur 688), ce qui change la jumelle de Fnideq et les placebos.
  - **Seule Larache départage A0 et A1.** Dans A0, elle passe devant Fnideq aux deux tests (ratio 9,9 contre 9,4 ; écart standardisé −9,0 contre −8,5). Dans A1, Fnideq repasse devant de peu (10,1 contre 9,9 ; −9,3 contre −8,8). Larache est le placebo le plus fort depuis D11 : sa lumière baisse sans cause connue (Points ouverts).
- **B : le traitement NASA masqué confirme le résultat de référence de D15.** Fnideq est 1ʳᵉ sur 21 aux deux tests (p = 0,048).
  - Au test bilatéral, El Mansouria la suit de près, par une **hausse** de sa lumière (ratio 15,0 contre 15,6). Au test unilatéral, l'écart est net : −14,1 pour Fnideq, −10,0 pour Larache, la suivante.
  - Fnideq y est mieux reproduite avant 2019 qu'avec NOAA (RMSPE de 3,0 contre 4,3).
- **Ampleur :** −34 % depuis 2019T4 avec Black Marble masqué, contre −42 % avec NOAA. Par phase : −14 % (NOAA : −17 %), −19 % (−29 %), puis −42 % (−49 %). La date et la direction sont les mêmes ; l'ampleur est un peu plus faible avec le traitement NASA.
- **Placebo dans le temps** (faux choc en 2017T4) : ratio de 1,8 à 1,9 et écart standardisé de −0,8 à −1,2 dans les trois spécifications, contre −8,5 à −14,1 après le vrai choc. Aucun faux effet.
- **M'diq et Martil** sont 1ʳᵉˢ au test unilatéral dans les trois spécifications ; Martil l'est aussi au test bilatéral.
- **Conclusion à reprendre dans le rapport :** nettoyé comme NOAA, Black Marble confirme la date, la direction et la significativité du décrochage de Fnideq (1ʳᵉ sur 21), avec une ampleur de −34 %.
  - La perte de significativité de D18 venait du produit VNP46A3 non masqué : du composite pour la reproduction de Fnideq, du masque pour son classement face aux donneuses. Résultat exploratoire, décidé après D18.
  - NOAA masqué reste l'indicateur principal ; Black Marble masqué en devient une confirmation complète, et plus seulement de la date et de l'ampleur.
  - **Reste à faire :** appliquer le même masque à VNP46A3, à partir des rasters de D14 conservés par Adam, pour vérifier que le masque suffit aussi sur le produit NASA lui-même.

## D34 (29/11/2026, Zakariae, tâche 29, suite) : filtre de Kalman avec les donneuses bancaires de tout le pays, règle fixée avant le calcul

- **Pourquoi :** le filtre de Kalman (D19) a été estimé avec les 15 donneuses côtières de D16. D27 a montré que l'ampleur des dépôts dépend du groupe de comparaison (−23 % face aux villes côtières, −8 % face aux villes de tout le pays), et a renvoyé le Kalman à une décision séparée. On le refait avec les donneuses de D27.
- **Communes :** Fnideq, M'diq, Martil, et les **37 donneuses de D27** (`selection_donneuses_bam.csv`, `retenue` vrai). Tétouan, qui ne servait qu'à la description dans D19, n'est pas reprise.
- **Lumières des 37 donneuses :** NOAA `VCMSLCFG` avec le masque de D2 et l'indice de D7, extraits comme pour D15 (`viirs_gee.py`), sur les contours GADM des communes rattachées par D27 (`gid_4`).
  - **Critère fixé d'avance, comme le critère 5 de D15 :** une donneuse n'est gardée que si sa lumière est complète de 2014-01 à 2026-09, sans mois mis à vide par le filtre de qualité de D2. On dira combien en sortent.
- **Dépôts :** l'indice de D27 (`indice_bam_elargi.csv`), avec ses mois manquants, que le filtre traite sans interpolation comme dans D19.
- **Le modèle ne change pas :** mêmes équations, mêmes paramètres communs estimés par la somme des vraisemblances des donneuses, chaque donneuse estimée sans elle-même, trois points de départ, même départ connu.
- **Les trois usages de D19, avec ces donneuses :**
  1. l'indice d'activité filtré ;
  2. le contrôle synthétique sur cet indice, avec les règles de D8 et D11 (début en 2019T4, deux tests, placebo dans le temps en 2017T4). Le p minimum est 1/38 ≈ 0,026 ;
  3. le test de la piste LED : variation de la composante propre à la lumière entre l'avant (2014-01 → 2019-09) et la réouverture (2022-05 → 2026-06), rang des traitées parmi les 37 donneuses.
- **Lecture fixée d'avance :**
  - **Contrôle synthétique :** Fnideq, Martil ou M'diq avec un p ≤ 0,05 au test unilatéral (le critère de D27) : le décrochage de l'activité fusionnée est significatif face à des villes de tout le pays. Sinon, on donne le rang, et l'ampleur fusionnée se lira comme une fourchette entre D19 et D34.
  - **Ampleur :** on la compare à D19 (Fnideq −35 %, Martil −26 % en phase 4), et on dit si elle change nettement, avec les poids des donneuses.
  - **Test LED :** si la composante propre à la lumière des traitées baisse plus que celle de presque toutes les villes du pays (rang 1 ou 2 sur 38), la dérive lumière / dépôts de la zone de Tétouan (D19) est propre à la zone. Sinon, elle est courante dans le pays (passage aux LED généralisé, croissance nominale des dépôts), et ne dit rien de particulier sur la zone.
  - Si une estimation ne converge pas, ou donne un ρ collé à 0 ou à 1, on le signale, et toutes les communes restent dans l'analyse.
- **Limites :** celles de D19, et celles de D27 : les villes de l'intérieur ont d'autres moteurs économiques. On gagne en puissance de test, on perd en ressemblance.
- **Fichiers :**
  - `src/collect/contours_donneuses_bam.py` → `data/processed/communes_bam_elargi.geojson` (gitignoré, licence GADM) ;
  - `python -m src.collect.viirs_gee --jeu bam --fin 2026-09` → `data/raw/viirs/viirs_mensuel_bam.csv` ; `python -m src.indicator.indice --jeu bam` → `data/processed/indice_mensuel_bam.csv` ;
  - `python -m src.indicator.kalman --jeu elargi` → `data/processed/indice_kalman_elargi.csv`, `reports/tables/kalman_parametres_elargi.csv`, `kalman_led_elargi.csv`, figure `06_kalman_fnideq_mdiq_elargi.png` ;
  - `python -m src.causal.controle_synthetique --indicateur kalman_elargi` → tables `sc_*_kalman_elargi.csv` et figure `02_controle_synthetique_fnideq_kalman_elargi.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `5744f1a`, poussé sur GitHub avant le calcul).

- **Contrôle du code :** relancé sans option, le filtre redonne D19 à l'identique (`indice_kalman.csv`, tables et figure 06 inchangés).
- **Critère fixé d'avance : une donneuse sort, Tan Tan.** Son contour GADM ne contient aucun pixel éclairé du masque de D2 (`n_pix_eclaires` = 0), alors que sa radiance brute est positive : l'indice de D7 n'y est pas défini, ses 153 mois sont vides. Cause non examinée. Il reste **36 donneuses** : le p minimum devient 1/37 ≈ 0,027.
- **Paramètres :** les 37 estimations convergent, sans ρ collé à une borne (ρ de 0,975 à 0,984), et elles sont stables d'une donneuse retirée à l'autre.
  - Avec toutes les donneuses : ρ = 0,978, λ = 1,39 (D19 : 2,2). Le bruit de mesure des dépôts est plus grand qu'avec les villes côtières (variance de 2,3 contre 0,4) : les dépôts des villes de l'intérieur suivent moins bien la lumière.
- **Contrôle synthétique sur l'activité filtrée** (36 donneuses, p minimum 0,027) :

  | Commune | RMSPE avant | Depuis 2019T4 | Phase 2 / 3 / 4 | D19, phase 4 | Rang bilatéral (p) | Rang unilatéral (p) |
  |---|---|---|---|---|---|---|
  | **Fnideq** | 2,3 | **−20 %** | −9 % / −14 % / **−22 %** | −35 % | 7 sur 37 (0,19) | **1 sur 37 (0,027)** |
  | **M'diq** | 1,6 | −11 % | −3 % / −11 % / −12 % | −20 % | 7 sur 37 (0,19) | **1 sur 37 (0,027)** |
  | Martil | 1,9 | −9 % | −7 % / −8 % / −10 % | −26 % | 8 sur 37 (0,22) | 2 sur 37 (0,054) |

  - **Au test bilatéral, les six placebos classés devant Fnideq sont tous en hausse** (Harhoura, Aïn Harrouda, Ben Guerir, Skhirate, Biougra, Bouznika : écarts standardisés de +7 à +16). Aucune donneuse n'a une baisse plus marquée que Fnideq, relativement à sa reproduction d'avant 2019. La suivante est Oulad Teima (−9,6 contre −11,0).
  - Sur la figure, quelques donneuses descendent plus bas que Fnideq après 2024, en points d'indice. Leur reproduction d'avant 2019 est moins bonne : leur écart standardisé reste plus faible.
  - **Placebo dans le temps** (faux choc en 2017T4) : ratio de 4,9 et écart standardisé de −3,7, contre −11,0 après le vrai choc. Il n'est pas nul, comme dans D19 (−2,7) et D16 : à garder en tête.
  - **Fnideq synthétique :** Sefrou (24 %), Targuist (23 %), Asilah (20 %), Midelt (20 %), Aïn Taoujdate (14 %).
- **Test de la piste LED :** la composante propre à la lumière baisse de 68 points de log à Martil et de 58 à M'diq, les deux plus fortes baisses sur 37. Fnideq (−49) est 2ᵉ, derrière Essaouira (−52).
  - L'activité lissée de Fnideq est celle qui progresse le moins entre l'avant et la réouverture (+8 points de log, 1ʳᵉ sur 37).
- **Selon la lecture fixée d'avance :**
  - **le décrochage de l'activité fusionnée est significatif face à des villes de tout le pays pour Fnideq et M'diq** (p = 0,027 au test unilatéral). Martil est 2ᵉ (p = 0,054) ;
  - **l'ampleur change nettement :** en phase 4, Fnideq passe de −35 % (D19) à −22 %, M'diq de −20 % à −12 %, Martil de −26 % à −10 %. L'ampleur fusionnée de Fnideq se lit donc comme une fourchette, **−22 % à −35 % depuis la réouverture** ;
  - **la dérive lumière / dépôts est propre à la zone de Tétouan :** les trois traitées sont aux rangs 1 ou 2 sur 37. Elle n'est pas un trait courant des villes du pays. Le test ne dit toujours pas si elle vient des LED, des dépôts des MRE ou d'une économie peu bancarisée (D19).
- **Conclusion à reprendre dans le rapport :**
  - **Avec deux mesures et des villes de tout le pays, Fnideq reste la commune qui décroche le plus nettement** (1ʳᵉ sur 37 au test unilatéral), avec une ampleur plus faible qu'avec les villes côtières.
  - **Martil** ne décroche nettement que face aux villes côtières : son résultat dépend du groupe de comparaison, comme pour ses dépôts (D27).
  - L'ordre de grandeur de l'activité perdue par Fnideq depuis la réouverture va de −22 % (Kalman national) à −35 % (Kalman côtier). L'équivalent PIB de la lumière (−13 % à −20 %, D29) et les dépôts (−8 % à −23 %, D16 et D27) sont du même ordre.

## D35 (29/11/2026, Zakariae, tâche 11 d'Adam) : le radar Sentinel-1, une mesure du bâti sans rapport avec l'éclairage, règle fixée avant le calcul

- **Pourquoi :** le radar envoie son propre signal et mesure ce qui revient (la « rétrodiffusion »). Les murs et le sol forment des coins qui renvoient beaucoup de signal : plus une zone est bâtie et dense, plus la rétrodiffusion est forte. Le radar voit de nuit comme de jour et à travers les nuages, et il ne dépend ni de l'éclairage public ni des LED.
  - Il mesure, comme Dynamic World (D21), un **stock** (le bâti), pas une activité. Il sert de contrôle indépendant de D21, qui dépend d'images optiques et de nuages.
- **Données :** `COPERNICUS/S1_GRD` dans Earth Engine (vérifié le 29/11/2026). Le signal y est déjà calibré, débruité et corrigé du relief. On garde le mode IW, la polarisation VV, la résolution de 10 m. Images de 2015-01 à 2026-09 (une seule image en 2014).
  - **Orbite fixe par polygone :** l'angle de visée change la rétrodiffusion, et la panne de Sentinel-1B (décembre 2021) a changé les passages disponibles. Pour chaque polygone, on garde l'**orbite relative qui a le plus d'images** sur la période, choisie à partir du seul nombre d'images, sans regarder les valeurs. Elle reste la même tous les mois.
  - Constaté avant le calcul, sur le nombre d'images seulement : à Fnideq, trois orbites ont des images chaque année depuis 2015, environ 2 par mois en 2015 et en 2022-2024, environ 5 par mois les autres années. Ces variations viennent des satellites en service et touchent toutes les communes.
- **Valeur du mois pour un pixel :** la moyenne des images du mois, en unités linéaires (10^(dB ÷ 10)), pas en décibels.
- **Valeur de la commune :** la moyenne des pixels de la **zone éclairée de D2**, la même que pour les lumières. On ne mesure donc pas les champs, dont la rétrodiffusion suit l'humidité du sol et la végétation. Calcul à 20 m de résolution, pour la rapidité.
  - Un mois est mis à vide s'il n'a aucune image, ou si moins de la moitié de la zone éclairée a une valeur.
- **Indice et test, ceux de D21 (partie A), sans autre changement :**
  - indice de D7 : 100 × valeur du mois ÷ moyenne du même mois calendaire en **2015-2018** (mois valides seulement) ;
  - trimestre : moyenne des mois valides (au moins un) ; panel cylindré : une donneuse à qui il manque un trimestre est retirée, et le script le dit ;
  - DiD, étude d'événement et test par permutation de D17 (`src.causal.did`), unilatéral : le choc prédit une construction plus lente (β < 0) ;
  - deux groupes de donneuses : les **20 de D15** (référence) et les 15 de D4 (variante).
- **Lecture fixée d'avance, celle de D21 :**
  - **β de Fnideq négatif avec p ≤ 0,05 :** Fnideq a moins construit que ses donneuses après 2019, d'après une mesure qui ne doit rien à l'éclairage.
  - **Sinon :** pas de décrochage détectable du bâti au radar. Ce n'est pas une preuve que la baisse de la lumière vient des LED : l'activité par bâtiment peut avoir baissé (locaux vides).
  - On compare le résultat à D21 (Dynamic World : −11 %, 2ᵉ sur 20, p = 0,10). M'diq et Martil sont présentées de la même façon.
- **Partie descriptive, sans test :** la même valeur mensuelle sur les polygones de D21 (ZAEF, Haidara, leurs anneaux de 0-1 km et 1-2 km, reste de Fnideq), **sur tout le polygone**, avec l'orbite de Fnideq. Elle dit quand les zones se sont construites, comme D21 (partie B). Le contour de Haidara n'est pas validé : ses valeurs restent provisoires.
- **Limites :** la rétrodiffusion bouge aussi avec l'humidité des surfaces (pluie) et l'orientation des rues ; la correction par le même mois calendaire de 2015-2018 retire la saison, pas une année particulièrement humide dans une seule région. VH est extraite aussi, mais n'est pas testée.
- **Fichiers :** `src/collect/sentinel1_gee.py` → `data/raw/sentinel1/sentinel1_mensuel_communes.csv`, `sentinel1_mensuel_elargi.csv` et `sentinel1_mensuel_zones.csv` ; `src/causal/radar.py` → tables `reports/tables/radar_did_*.csv`, `radar_zones_trimestriel.csv` et figure `reports/figures/18_radar_etude_evenement_fnideq.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `f2b658e`, poussé sur GitHub avant le calcul).

- **Extraction :** 2015-01 à 2026-09, 39 polygones. Environ un mois sans image par polygone, surtout au début de 2015 (un seul satellite). Fnideq est suivie par l'orbite 74 (ascendante). Quelques erreurs passagères d'Earth Engine (« trop de calculs simultanés ») ont toutes réussi au nouvel essai.
- **Panel :** El Ouatia sort par la règle du panel cylindré (45 trimestres sur 47), comme elle était déjà fragile en D21. Restent **19 donneuses de D15** (p minimum 1/20 = 0,05) et 15 de D4.

| Commune | β après 2019T4, 19 donneuses de D15 | Rang (p) | β, 15 donneuses de D4 | Rang (p) | Pente d'avant (% par an, rang) |
|---|---|---|---|---|---|
| **Fnideq** | **−3,7 %** (IC indicatif −7,3 à −0,1) | 8 sur 20 (0,40) | −1,2 % | 9 sur 16 (0,56) | +0,7 (16ᵉ sur 20) |
| M'diq | −1,0 % | 11 sur 20 (0,55) | +1,6 % | 11 sur 16 (0,69) | +0,8 (14ᵉ) |
| Martil | +13,0 % | 19 sur 20 (0,95) | +16,0 % | 15 sur 16 (0,94) | +4,6 (1ʳᵉ) |

- **Par phase, Fnideq (donneuses de D15) :** −6 % (fin de la contrebande), −2 % (frontière fermée), −4 % (réouverture).
- **Selon la lecture fixée d'avance : pas de décrochage détectable du bâti au radar.** Fnideq est 8ᵉ sur 20. Ce n'est pas une preuve que la baisse de la lumière vient des LED : l'activité par bâtiment peut avoir baissé (locaux vides).
  - **Le radar confirme D21** (Dynamic World : −11 %, 2ᵉ sur 20, p = 0,10), avec un écart encore plus faible. Fnideq construisait déjà lentement avant 2019 (pente d'avant 16ᵉ sur 20).
  - **Martil** construit plus vite que ses donneuses, avant comme après 2019 (pente d'avant 1ʳᵉ sur 20) : son β positif prolonge cette tendance, ce n'est pas un effet du choc.
- **Zones d'activités (descriptif, indice annuel, base 100 = 2015-2018) :**

  | Polygone | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
  |---|---|---|---|---|---|---|---|
  | **ZAEF** | 92 | 97 | **222** | **465** | 495 | 465 | 448 |
  | **Haidara** (contour non validé) | 89 | 106 | 113 | **144** | **193** | **314** | 323 |
  | Anneaux de 0 à 2 km (4 polygones) | 89 à 92 | 95 à 99 | 96 à 106 | 90 à 95 | 92 à 96 | 91 à 94 | 95 à 100 |
  | Reste de Fnideq | 90 | 94 | 97 | 92 | 93 | 91 | 95 |

  - **La ZAEF se construit en 2021-2022, Haidara de 2022 à 2024** : le radar date les chantiers comme Dynamic World (D21, B), avec un signal beaucoup plus net (×4,6 pour la ZAEF).
  - **Leurs abords ne bougent pas :** les anneaux de 0 à 2 km restent au niveau du reste de Fnideq. Il n'y a pas de construction autour des zones, comme en D21.
  - **En 2026, tous les polygones montent** (104 à 116) : l'année est partielle (janvier à septembre, sans correction de la saison dans ce tableau) et Sentinel-1C est en service. À ne pas lire comme une construction.
- **Conclusion à reprendre dans le rapport :** une mesure qui ne doit rien à l'éclairage ni aux nuages confirme deux constats de D21. Le bâti de Fnideq n'a pas décroché en 2019 : la ville n'a pas été « démolie », c'est son activité qui a baissé. Les zones d'activités ont bien été construites, mais rien ne s'est construit autour d'elles (H3 dans sa version faible).

## D36 (29/11/2026, Zakariae, tâche 20 de Mouad) : le scraping d'annonces promis dans la candidature n'est pas fait, et pourquoi

- **Ce qui était promis :** la candidature annonçait un « scraping d'annonces commerciales et d'emploi » (CLAUDE.md, § 10), en comptes agrégés par ville, pour décrire la situation actuelle. On s'en écarte ; cette décision dit pourquoi.
- **Les conditions des sites l'interdisent ou le bloquent** (vérifié le 29/11/2026, avant toute collecte ; aucune annonce n'a été collectée) :
  - **Avito** (locaux, emplois) : son `robots.txt` ne vise pas les robots en général, mais la page « Propriétés intellectuelles » de ses conditions interdit de reproduire ou copier « l'un quelconque des éléments du site », base de données comprise, sans autorisation préalable ([aide.avito.ma, Propriétés intellectuelles, mise à jour du 17/10/2023](https://aide.avito.ma/proprietes-intellectuelles/)).
  - **Mubawab** (immobilier) : ses conditions interdisent les logiciels destinés à extraire « tout ou partie du Site Internet » et l'extraction de ses bases de données ([mubawab.ma, Conditions d'utilisation](https://www.mubawab.ma/fr/privacy)).
  - **Rekrute** (emplois) : son `robots.txt` interdit la page des offres (`/offres.html`) aux robots, Claude compris ([rekrute.com/robots.txt](https://www.rekrute.com/robots.txt)).
  - **Emploi.ma** (emplois) : une vérification Cloudflare bloque les robots. On ne la contourne pas.
  - Demander l'accord d'Avito prendrait plus de temps qu'il n'en reste avant le gel du 1er décembre.
- **Piste de remplacement testée, et écartée : OpenStreetMap** (licence ODbL, qui autorise l'extraction).
  - Requêtes Overpass du 29/11/2026, sur un rectangle autour de Fnideq (35,82° N à 35,87° N, 5,37° O à 5,33° O) : **22 commerces, cafés-restaurants et hébergements** cartographiés aujourd'hui, et **1 commerce** au 1er janvier 2019, pour une ville de 77 250 habitants (RGPH 2024).
  - Ces comptes mesurent le travail des cartographes bénévoles, pas l'activité commerciale : ils ne peuvent pas remplacer les annonces. L'API ohsome (historique d'OSM) était en panne ce soir-là ; elle n'aurait pas changé ce constat.
- **Conséquence pour le rapport et le pitch :** on le dit tel quel. La « situation actuelle » repose sur les sources qui le permettent : les lumières jusqu'en septembre 2026, les dépôts jusqu'en juin 2026, le radar et le bâti jusqu'en 2026. Ookla (tâche 25, licence CC BY-NC-SA 4.0) reste une piste de présence, de 2019T1 à 2026T3.

## D37 (29/11/2026, Zakariae, tâche 25 de Mouad) : la présence mesurée par Ookla, règle fixée avant le calcul

- **Pourquoi :** Ookla publie, chaque trimestre, le nombre de tests de débit mobile (application Speedtest) et le nombre d'appareils distincts qui les ont faits, par tuile d'environ 600 m. Le nombre d'appareils est un indicateur de **présence** (habitants et visiteurs), sans rapport avec l'éclairage ni avec les banques. C'est la seule source de présence non conventionnelle dont la licence permet l'usage (D36).
- **Données :** Ookla Open Data, « Speedtest by Ookla Global Fixed and Mobile Network Performance Maps », tuiles **mobiles**, 2019T1 à 2026T3 (31 fichiers Parquet, `ookla-open-data.s3.amazonaws.com`, licence CC BY-NC-SA 4.0). Téléchargement accepté par Zakariae le 29/11/2026 (environ 5 Go). Chaque fichier est effacé après extraction des tuiles du nord et du littoral du Maroc ; on garde la source, la taille et l'empreinte de chaque fichier.
- **Tuile → commune :** une tuile va à la commune GADM qui contient son centre. Communes : les traitées et les donneuses de D15 et de D4.
- **Mesure :** pour chaque commune et chaque trimestre, la somme des appareils (`devices`) de ses tuiles. Variante : la somme des tests (`tests`).
- **Point faible, dit d'avance :** Ookla commence en 2019T1. Il n'y a que **trois trimestres avant le choc**, et aucun quatrième trimestre avant octobre 2019. On ne peut donc ni faire un contrôle synthétique, ni vérifier une tendance d'avant.
- **Statistique :** pour chaque trimestre T1 à T3 à partir de 2020, y = ln(appareils du trimestre) − ln(appareils du même trimestre de 2019). La saison et le niveau propre à chaque commune s'annulent ainsi. Les quatrièmes trimestres sont écartés (pas de référence en 2019).
  - **Écart de phase** d'une commune = moyenne de y sur la phase, moins la moyenne des donneuses. Phase 3 (frontière fermée) : 2020T2 à 2022T1 ; **phase 4 (réouverture et zones) : 2022T2 à 2026T3, la statistique principale**.
  - **Test par permutation**, unilatéral (moins de présence) : chaque donneuse est traitée à tort face aux autres ; p = rang ÷ (nombre de donneuses + 1). Donneuses de D15 (référence) et de D4 (variante).
  - Une commune sans appareil un trimestre donné (log impossible) sort du panel, et le script le dit.
- **Lecture fixée d'avance :**
  - **Écart de phase 4 de Fnideq négatif avec p ≤ 0,05 :** depuis la réouverture, la présence à Fnideq a moins progressé qu'ailleurs par rapport à 2019. C'est un troisième indice, après la lumière et les dépôts, sans rapport avec eux.
  - **Sinon :** pas de différence de présence détectable. On le dira. La population de Fnideq est stable entre 2014 et 2024 (D23), et l'activité peut baisser sans que la présence baisse.
  - M'diq et Martil sont présentées de la même façon.
- **Limites :** les utilisateurs de Speedtest ne sont pas un échantillon représentatif ; leur nombre dépend de la popularité de l'application. Les tuiles de Fnideq proches de la frontière peuvent capter des appareils de Sebta. 2019T1 à T3 est déjà l'année des quotas de la contrebande (D31).
- **Fichiers :** `src/collect/ookla.py` → `data/raw/ookla/ookla_fichiers.csv` et `ookla_trimestriel_communes.csv` ; `src/causal/presence.py` → `reports/tables/presence_ookla_*.csv` et `reports/figures/19_presence_ookla.png`.

**Résultats** (calcul du 29/11/2026, après le commit de la règle `c616793`, poussé sur GitHub avant le calcul).

- **Téléchargement :** 31 fichiers, 6,05 Go, 2019T1 à 2026T3, effacés après extraction (adresses, tailles et empreintes dans `ookla_fichiers.csv`). Lecture avec `pyarrow`, ajouté à `requirements.txt`.
- **Volumes faibles :** Fnideq compte 42 appareils en 2019T1, 50 en 2019T2 et 143 en 2019T3 ; M'diq 47 à 300, Martil 120 à 491. Le bruit d'échantillonnage est donc fort.
- **Trou de données en 2022T1, constaté après l'extraction :** ce trimestre, nos communes n'ont que 165 tuiles et 195 appareils, contre environ 1 100 tuiles et 3 900 appareils les trimestres voisins, alors que le fichier mondial a une taille normale (191 Mo). Le creux touche toutes les communes. Il n'entre pas dans la statistique principale (la phase 4 commence en 2022T2), mais il fait sortir Sidi Bouknadel selon la règle (aucun appareil ce trimestre-là).
- **Panel :** sortent Azemmour, Mehdia et Sidi Bouknadel (donneuses de D15) ; Azemmour, Mehdia, Mirleft et Moulay Bousselham (D4). Restent **17 donneuses de D15** (p minimum 1/18 ≈ 0,056) et 11 de D4.

| Commune | Phase 4 (réouverture), appareils, D15 | Rang (p) | Phase 3 (fermeture), appareils, D15 | Rang (p) | Phase 4, appareils, D4 | Phase 4, tests, D15 |
|---|---|---|---|---|---|---|
| **Fnideq** | **+1 %** | 11 sur 18 (0,61) | −1 % | 8 sur 18 (0,44) | +9 % (8 sur 12) | +7 % (11 sur 18) |
| M'diq | +6 % | 12 sur 18 (0,67) | −11 % | 7 sur 18 (0,39) | +15 % (8 sur 12) | +51 % (14 sur 18) |
| Martil | −2 % | 10 sur 18 (0,56) | −29 % | 3 sur 18 (0,17) | +6 % (8 sur 12) | +5 % (11 sur 18) |

- **Selon la lecture fixée d'avance : pas de différence de présence détectable.** Depuis la réouverture, le nombre d'appareils à Fnideq a progressé comme chez les donneuses par rapport à 2019 (+1 %, 11ᵉ sur 18). Il en va de même pour M'diq et Martil, avec les deux groupes de donneuses et avec les tests.
  - Pendant la fermeture, Martil est la plus basse des trois (−29 %, 3ᵉ sur 18, non significatif), sans doute l'été sans opération Marhaba ni touristes espagnols.
- **Ce que ce résultat ajoute :** les habitants et les visiteurs sont toujours là. C'est cohérent avec la population stable du RGPH (D23, −0,2 % entre 2014 et 2024) et avec le bâti qui ne décroche pas (D21, D35). **Ce qui a baissé, c'est l'activité** (lumière, dépôts), pas la présence.
- **À garder en tête :** trois trimestres seulement avant le choc, de petits nombres d'appareils, un échantillon d'utilisateurs de Speedtest non représentatif. Ce test ne voit qu'une baisse de présence assez forte.

## D38 (29/11/2026, Zakariae, tâche 8) : pourquoi El Jadida est le placebo le plus fort des dépôts (analyse descriptive)

- **Pourquoi :** dans le contrôle synthétique des dépôts (D16), une seule donneuse passait devant Fnideq et Martil : El Jadida (ratio 33,6, écart standardisé −28,1). D16 notait « à examiner ». Analyse descriptive, sans test ni règle préalable. Script : `python -m src.causal.placebo_el_jadida`.
- **Trois explications vérifiées :**
  - **Un reclassement d'agences ? Non.** El Jadida perd 18 guichets entre juin 2019 et juin 2026 (de 96 à 78 puis 79), soit −18 % : c'est la même baisse que tout le Maroc (de 6 187 à 5 093, −18 %), et qu'Azemmour (de 14 à 10). Les localités voisines (Azemmour, Bir Jdid, Sidi Bennour, Sidi Smail, Loualidia, Jorf) ne gagnent ni agences ni dépôts de façon brutale. C'est la rationalisation des réseaux bancaires, pas un transfert.
  - **Un choc d'activité à El Jadida ? Non.** Sa lumière ne baisse pas face à ses donneuses : écart standardisé de +0,25, 15ᵉ sur 20 au test unilatéral (D15).
  - **Une jumelle mal choisie ? Oui, en grande partie.** Avant 2019, les dépôts d'El Jadida croissent vite (8,7 % par an de 2014 à 2018). Pour la reproduire, le contrôle synthétique prend **Bouznika (61 %) et Dar Bouazza (39 %)**, deux villes de l'axe Casablanca-Rabat. Après 2018, leurs dépôts accélèrent (Bouznika de 4,6 % à 8,5 % par an, Dar Bouazza de 14,2 % à 15,8 %), avec la croissance des banlieues. Ceux d'El Jadida ralentissent (5,1 % par an), le 2ᵉ plus fort ralentissement des 15 donneuses après Lqliaa.
  - L'écart s'ouvre en 2021 (−16 %) et atteint −42 % en 2026T2. Il mêle un vrai ralentissement d'El Jadida et une jumelle qui suit le boom des banlieues.
- **Le même biais touche les traitées dans D16 :** Dar Bouazza, dont l'indice des dépôts a plus que triplé depuis 2014, pèse :

  | Commune | Poids de Dar Bouazza | Part de Dar Bouazza dans le niveau de la synthétique, phase 4 |
  |---|---|---|
  | Fnideq | 14 % | 27 % |
  | M'diq | 16 % | 28 % |
  | **Martil** | **66 %** | **78 %** |

  - **L'écart des dépôts de Martil en D16 (−28 %) vient donc surtout du boom de Dar Bouazza.** C'est pourquoi il fond face aux villes de tout le pays (−5 %, D27) et dans le Kalman national (−10 %, D34).
  - Pour Fnideq, l'effet est plus limité, mais il gonfle aussi l'écart de D16 (−23 %), qui tombe à −8 % en D27.
- **Les lumières ne sont pas concernées de la même façon :** la Fnideq synthétique des lumières (D15) repose sur Aïn Harrouda, autre ville de la périphérie de Casablanca, mais sans elle l'écart de phase 4 reste de −49 % et Fnideq reste 1ʳᵉ au test unilatéral (D28).
- **Conclusion à reprendre dans le rapport :** le placebo d'El Jadida n'est pas un choc caché. Il révèle une limite des donneuses côtières pour les dépôts : les villes de la périphérie de Casablanca et de Rabat ont connu un boom bancaire après 2019, et une jumelle qui les utilise surestime la trajectoire attendue. C'est une raison de plus de donner l'ampleur des dépôts en fourchette (−8 % à −23 % pour Fnideq) et de ne pas retenir l'écart des dépôts de Martil en D16.

## D39 (29/11/2026, Zakariae) : les dates de la chronologie, sourcées ; la zone d'activités accueille ses commerçants en février 2022, son activité démarre en avril

- **Pourquoi :** le rapport et les slides citaient trois dates sans source (fermeture de 2020, zone d'activités, réouverture). D5 demandait déjà de sourcer la fermeture avant le rapport. Les pages ci-dessous ont été ouvertes et lues le 29/11/2026.
- **Fermeture totale de la frontière : 13 ou 14 mars 2020.** Un article de la revue *e-RIPS* donne les deux dates ([e-RIPS](https://revistascientificas.us.es/index.php/erips/article/download/21163/20197/97045), déjà cité en D24). Médias24 écrit que les points de passage de Sebta et Melilla « avaient été fermés lors de la première vague de la pandémie de coronavirus en mars 2020 » ([Médias24, 17/05/2022](https://medias24.com/2022/05/17/en-video-reouverture-du-point-de-passage-de-sebta/)). `DATE_FERMETURE_FRONTIERE` reste à 2020-03.
- **Réouverture : nuit du 16 au 17 mai 2022,** aux personnes et aux travailleurs reconnus, « et non les marchandises » ([Médias24, 17/05/2022](https://medias24.com/2022/05/17/en-video-reouverture-du-point-de-passage-de-sebta/)). `DATE_REOUVERTURE` reste à 2022-05.
- **Zone d'activités économiques de Fnideq (ZAEF) : deux étapes, février et avril 2022.**
  - Ce samedi-là, la ZAEF accueille ses 53 premiers commerçants, choisis après un appel à manifestation d'intérêt lancé en juin 2021 ([MAP, via Médias24, 13/02/2022](https://medias24.com/2022/02/13/les-premiers-commercants-accueillis-a-la-nouvelle-zone-dactivites-economiques-de-fnideq/)).
  - Tanger Med, qui gère la zone, le confirme dans une actualité datée du **5 avril 2022** : 10 ha et 76 entrepôts en première phase, 95 ha à terme ([Tanger Med, 05/04/2022](https://www.tangermed.ma/en/launch-of-the-new-fnideq-economic-activity-zone/)).
  - La douane (ADII) date le **démarrage** de la zone d'avril 2022 : « plus de 1.000 opérations d'importation depuis le démarrage de cette zone en avril 2022 », et 55 sociétés installées à fin décembre 2023 (plan stratégique 2024-2028 de l'ADII, cité par [Le360, A. Khattabi, 27/08/2024](https://fr.le360.ma/economie/fermeture-de-bab-sebta-et-de-bab-mellilia-a-la-contrebande-la-douane-fait-le-bilan_W4L7IWMEV5A4LAZCQR4O6VOLFM/)). Le « avril 2022 » du dossier projet n'était donc pas faux : il date le début des opérations, pas l'entrée des commerçants.
  - **Choix :** le trait des figures et la chronologie retiennent le 12 février 2022, première date documentée de la zone en service ; le rapport et les slides citent aussi le démarrage d'avril. Les deux dates précèdent la réouverture de mai 2022 de trois mois au plus : la conclusion de D21 (effets de la zone et de la réouverture confondus) ne change pas.
  - **Objectif annoncé :** « plus de 1.000 emplois stables et directs, et environ 2.000 emplois indirects » (même dépêche MAP). Un chiffre à suivre, que nos données ne mesurent pas.
- **Ce qui change :** aucun résultat.
  - `DATE_ZAE` (2022-04 → 2022-02) ne sert qu'au trait vertical des figures 01 et 02 ; aucune estimation ne l'utilise. La phase 4 commence à la réouverture (mai 2022), comme en D8.
  - Le trait est réétiqueté « Zone d'activités (février 2022) » ; la fin de la bande « Frontière fermée » marque la réouverture. Les figures 01 et 02 de référence (`02_controle_synthetique_fnideq_elargi.png`) sont régénérées ; les autres variantes de la figure 02 gardent l'ancien trait (avril 2022) jusqu'à leur prochain calcul.
  - D21 écrivait que le bâti de la ZAEF apparaît fin 2021, « avant la création officielle d'avril 2022 » : il apparaît en fait juste avant l'accueil des commerçants de février 2022, ce qui est cohérent avec un chantier achevé à ce moment-là.
  - Le tableau de bord, le rapport et les slides prennent ces dates et ces sources.

## D40 (30/11/2026, Zakariae, tâche 31, partie 2) : notre propre élasticité du PIB à la lumière, sur les régions du Maroc, règle fixée avant le calcul

- **Pourquoi :** D29 traduit l'écart de lumière de Fnideq en « équivalent PIB » avec l'élasticité de Roberts (2021), estimée sur les fluctuations trimestrielles du PIB **national**. Il manque une élasticité estimée sur des écarts **entre territoires** marocains, plus proche de notre usage (l'écart d'une commune à sa jumelle). Les comptes régionaux du HCP la permettent.
- **Régions :** les régions de geoBoundaries (Earth Engine, `WM/geoLab/geoBoundaries/600/ADM1`) dont le contour correspond à la région du HCP. Elles sont **10** :
  - Dakhla-Oued Ed-Dahab est absente de geoBoundaries ;
  - **Laâyoune-Sakia El Hamra est écartée :** son contour ne couvre que 7 771 km², sans la ville de Laâyoune (vérifié le 30/11/2026), alors que son PIB couvre toute la région ;
  - le contour de Guelmim-Oued Noun (40 811 km²) est un peu plus petit que la région ; ses villes y sont. On la garde, avec une variante sans elle.
- **Lumière :** pour chaque région et chaque année de 2014 à 2024, la moyenne des 12 mois de `sol_masque` (NOAA VCMSLCFG, radiance positive sur les pixels éclairés de D2), comme l'indicateur du projet. Un mois où plus de 50 % des pixels éclairés n'ont aucune observation est écarté (règle de D2).
- **PIB :** taux de croissance annuel du PIB régional **en volume** publié par le HCP. Pour 2015 à 2018, le tableau « Croissance du produit intérieur brut par région » de la base 2007 (`applications-web.hcp.ma/DCN`). Pour 2019 à 2024, les publications annuelles des comptes régionaux en base 2014 : chacune donne la croissance de son année. S'il n'y a que des valeurs aux prix courants pour une année, on les prend : avec les effets fixes année, un déflateur commun à toutes les régions s'annule.
- **Modèle principal :** Δln(PIB) = β · Δln(lumière) + effet fixe année + erreur, pour 10 régions et 10 années (2015 à 2024), soit 100 observations, par MCO sans pondération. **β est l'élasticité du PIB à la lumière**, comme chez Roberts. Les effets fixes année retirent le Covid et tout choc national : β vient des écarts **entre régions** une même année.
- **Inférence :** avec 10 régions, les écarts-types groupés classiques sont peu fiables.
  - **p-valeur :** wild cluster bootstrap par région avec l'hypothèse nulle imposée, poids de Rademacher. Les 2¹⁰ = 1 024 combinaisons de signes sont toutes énumérées : il n'y a aucun tirage aléatoire, donc pas de graine.
  - **Intervalle à 95 %** par le bootstrap-t non contraint, sur la même énumération. L'écart-type groupé classique (CR1) est donné à titre indicatif.
- **Variantes, toutes publiées :**
  - (a) avec des effets fixes région en plus (une tendance propre à chaque région) ;
  - (b) sans 2020 et 2021 ;
  - (c) années en base 2014 seulement (2019 à 2024) ;
  - (d) sans Tanger-Tétouan-Al Hoceima, qui contient Fnideq ;
  - (e) sans Guelmim-Oued Noun ;
  - (f) lumière des composites annuels « masqués » de la NOAA (VNL V2.1 et V2.2, `average_masked`) à la place de la moyenne des mois ;
  - (g) différence longue de 2014 à 2024, une observation par région (10 points) : ln(PIB 2024 / PIB 2014) en chaînant les taux de croissance, contre ln(lumière 2024 / lumière 2014).
- **Lecture fixée d'avance :**
  - **Si l'intervalle à 95 % du modèle principal exclut 0 et si β est entre 0 et 1 :** notre élasticité devient une référence de plus pour l'équivalent PIB. On convertit avec elle, et avec les bornes de son intervalle, les écarts de lumière de Fnideq de D29 (−42 % depuis 2019T4, −49 % en phase 4), à côté de ceux de Roberts.
  - **Sinon :** les données régionales ne donnent pas d'élasticité assez précise. Les élasticités de Roberts restent la seule référence de D29, et on le dit.
  - Les variantes disent si β tient. Aucune ne remplace le modèle principal.
- **Limites, dites d'avance :**
  - le bruit de mesure de la lumière biaise β vers 0. L'équivalent PIB qui en sort est donc plutôt prudent ;
  - une région n'est pas une commune : l'élasticité régionale mêle des villes et des campagnes ;
  - 2015 à 2018 et 2019 à 2024 viennent de deux bases des comptes (2007 et 2014), d'où la variante (c).
- **Téléchargements nécessaires :** les deux tableaux Excel de la base 2007 (33 Ko) et les six publications de 2019 à 2024, à faire accepter par Zakariae avant le téléchargement.
- **Fichiers prévus :** `src/collect/viirs_regions_gee.py` → `data/raw/viirs/viirs_annuel_regions.csv` ; `data/raw/hcp/comptes_regionaux/` (fichiers sources) ; `src/collect/comptes_regionaux.py` → `data/processed/pib_regions.csv` ; `src/causal/elasticite_regionale.py` → `reports/tables/elasticite_regionale*.csv`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `6fb7e5f`, poussé sur GitHub avant le calcul).

- **Téléchargement accepté par Zakariae le 30/11/2026 :** 8 fichiers, 21 Mo (adresses, tailles et empreintes dans `data/raw/hcp/comptes_regionaux/sources.csv`).
  - Les rapports 2020 et 2021 sont des fichiers Word 97-2003 (.doc). Leur texte est lu par `src/clean/texte_doc.py`, sans Word et sans exécuter aucune partie du fichier.
  - Celui de 2022 est servi comme « .doc », mais c'est un .docx.
- **Données :** 10 régions et 10 années, soit 100 observations. Aucun mois de lumière n'est écarté par la règle des 50 %.
  - **Contrôle de jonction :** pour 2019, le tableau de la base 2007 et la publication 2019 concordent à 0,05 point près pour les 12 régions.
- **Révisions, constatées en lisant les fichiers :** chaque publication révise l'année précédente, parfois beaucoup. Pour Tanger-Tétouan-Al Hoceima en 2020, la première estimation est −9,6 % et la révisée −11,1 %. La règle prend la première estimation ; la croissance révisée sert de contrôle, non prévu par la règle.

| Variante | Obs. | β | Écart-type CR1 | p (bootstrap) | Intervalle à 95 % |
|---|---|---|---|---|---|
| **Principal : effets fixes année** | 100 | **0,32** | 0,09 | **0,015** | **0,10 à 0,55** |
| (a) + effets fixes région | 100 | 0,34 | 0,10 | 0,021 | 0,13 à 0,55 |
| (b) sans 2020 et 2021 | 80 | 0,24 | 0,11 | 0,078 | −0,04 à 0,52 |
| (c) base 2014 seulement (2019-2024) | 60 | 0,39 | 0,11 | 0,006 | 0,15 à 0,64 |
| (d) sans Tanger-Tétouan-Al Hoceima | 90 | 0,27 | 0,11 | 0,033 | 0,05 à 0,49 |
| (e) sans Guelmim-Oued Noun | 90 | 0,29 | 0,09 | 0,027 | 0,06 à 0,52 |
| (f) composites annuels NOAA (VNL) | 100 | 0,26 | 0,08 | 0,023 | 0,08 à 0,44 |
| (g) différence longue 2014-2024 | 10 | 0,08 | 0,31 | 0,80 | −0,76 à 0,92 |
| Contrôle non prévu : croissance révisée (2018-2023) | 60 | 0,38 | 0,14 | 0,031 | 0,10 à 0,66 |

- **Selon la lecture fixée d'avance, notre élasticité est retenue :** l'intervalle exclut 0 et β = 0,32 est entre 0 et 1.
- **Elle tombe au milieu de celle de la Banque mondiale** (0,262 à 0,36, Roberts 2021). Deux estimations indépendantes concordent : l'une sur le PIB trimestriel national, l'autre sur les écarts entre régions d'une même année.
- **Les variantes :**
  - sept des huit variantes donnent β de 0,24 à 0,39 ;
  - sans 2020 et 2021, β = 0,24 reste dans la fourchette, mais l'intervalle touche 0 (p = 0,078). Les années Covid, très dispersées, apportent une bonne part de la précision ;
  - **la différence longue ne trouve rien** (β = 0,08 sur 10 points, intervalle de −0,76 à 0,92). Sur dix ans, la lumière d'une région ne dit presque rien de la croissance cumulée de son PIB : le lien porte sur les écarts d'une année à l'autre. Cela rejoint D30 : la lumière donne la direction plus que l'ampleur.
- **Équivalent PIB pour Fnideq** (écarts de lumière de D15, `reports/tables/elasticite_regionale_equivalent_pib.csv`) :

| Période | Écart de lumière | Roberts, 0,262 à 0,36 | **D40, β = 0,32** | D40, bornes de l'intervalle |
|---|---|---|---|---|
| Depuis 2019T4 | −42 % | −13 % à −18 % | **−16 %** | −5 % à −26 % |
| Phase 4 (depuis mai 2022) | −49 % | −16 % à −22 % | **−20 %** | −6 % à −31 % |

- **Phrase à reprendre dans le rapport :** avec notre propre élasticité, estimée sur les comptes régionaux du HCP (0,32, proche de celle de la Banque mondiale), l'écart de lumière de Fnideq correspond à une activité environ **16 % plus basse** que sa trajectoire depuis fin 2019. La fourchette de D29 (−13 % à −20 %) est confirmée ; c'est un ordre de grandeur, pas une mesure.
- **Limites, en plus de celles dites d'avance :**
  - l'intervalle de notre β est large (0,10 à 0,55) ;
  - la différence longue montre que l'élasticité vaut pour des écarts d'une année à l'autre. Appliquer β à un écart qui dure six ans, comme à Fnideq, reste une extrapolation, déjà signalée en D29.
- **Fichiers :**
  - `src/collect/viirs_regions_gee.py` → `data/raw/viirs/viirs_mensuel_regions.csv` et `viirs_annuel_regions.csv` ;
  - `src/collect/comptes_regionaux.py` → `data/raw/hcp/comptes_regionaux/` ;
  - `src/clean/comptes_regionaux.py` et `src/clean/texte_doc.py` → `data/processed/pib_regions.csv` ;
  - `src/causal/elasticite_regionale.py` → `reports/tables/elasticite_regionale*.csv` et `reports/figures/20_elasticite_regionale.png`.

## D41 (30/11/2026, Zakariae) : le gel des analyses du 1er décembre est levé

- **Ce que disait la fiche de mi-parcours :** « Gel des analyses, 01/12, Équipe ». CLAUDE.md le reprenait.
- **Décision de Zakariae, le 30/11/2026 :** pas de contrainte de temps. On continue toutes les analyses faisables du plan (CLAUDE.md, §9), une après l'autre. Seul le dépôt du 4 décembre est une échéance ; il ordonne le travail, il ne retire aucune tâche.
- **Ce qui ne change pas :** chaque test garde sa règle écrite et poussée avant le calcul. Un résultat déjà présenté qui change le dit dans le titre de la PR (`!`) et ici.

## D42 (30/11/2026, Zakariae, tâche 15) : le dioxyde d'azote (NO₂) vu par Sentinel-5P, règle fixée avant le calcul

- **Pourquoi :** le NO₂ vient surtout de la combustion (circulation, camions, chaudières, industrie). C'est une mesure d'activité prise dans l'atmosphère, sans rapport avec l'éclairage (pas de piste LED) ni avec les banques. Les files de voitures et de camions à Bab Sebta en faisaient partie avant 2019.
- **Données :** Sentinel-5P TROPOMI, NO₂ troposphérique, produit hors ligne de niveau 3 dans Earth Engine (`COPERNICUS/S5P/OFFL/L3_NO2`, bande `tropospheric_NO2_column_number_density`, en mol/m²).
  - Ce produit est disponible du 28/06/2018 au 19/11/2026 (vérifié le 30/11/2026).
  - Une image par passage du satellite. Les pixels de mauvaise qualité sont déjà retirés.
- **Unités :** Fnideq, M'diq et Martil, face aux 20 donneuses de D15 (référence) et aux donneuses de D4 (variante).
- **Mesure :** pour chaque commune et chaque mois, la moyenne des images du mois sur le contour GADM de la commune (grille de 1,1 km), avec le nombre moyen de jours observés.
  - Un mois avec moins de 3 jours observés en moyenne est écarté pour cette commune.
  - Une commune avec une moyenne mensuelle négative ou nulle sort du panel (log impossible), et le script le dit.
- **Statistique, sur le modèle de D37 :**
  - **Année de référence :** octobre 2018 à septembre 2019, les 12 mois avant le choc. Chaque mois de l'année y figure une fois.
  - Pour chaque mois t à partir de novembre 2019 : y = ln(NO₂ du mois) − ln(NO₂ du même mois de l'année de référence). La saison et le niveau propre à chaque commune s'annulent ainsi.
  - **Écart de phase** d'une commune = moyenne de y sur la phase, moins la moyenne des donneuses.
  - Phases :
    - phase 2 (frontière ouverte, sans contrebande) : novembre 2019 à février 2020 ;
    - phase 3 (frontière fermée) : mars 2020 à mai 2022 ;
    - **phase 4 (réouverture et zones) : juin 2022 à octobre 2026, la statistique principale.**
  - **Test par permutation :** chaque donneuse est traitée à tort face aux autres. Test unilatéral (moins de NO₂) et test bilatéral (écart en valeur absolue) ; p = rang ÷ (nombre de donneuses + 1).
- **Variantes :**
  - (a) une zone de 5 km autour de chaque commune, sans Ceuta ni Melilla, à cause du pixel natif de TROPOMI (environ 5,5 × 3,5 km) plus grand que plusieurs communes ;
  - (b) les donneuses de D4.
- **Lecture fixée d'avance :**
  - **Écart de phase 4 de Fnideq négatif, avec p ≤ 0,05 au test unilatéral :** depuis la réouverture, le NO₂ de Fnideq a moins progressé qu'ailleurs par rapport à 2018-2019. C'est une quatrième mesure du décrochage, après la lumière, les dépôts et l'activité fusionnée, sans rapport avec elles.
  - **Sinon :** pas de différence de NO₂ détectable, et on le dira.
  - M'diq et Martil sont présentées de la même façon.
- **Limites, dites d'avance :**
  - le pixel natif est grand. Le NO₂ d'une ville de 77 000 habitants se mêle à celui des environs (Tétouan, Ceuta, la mer) ;
  - **une seule année avant le choc**, et c'était déjà l'année des quotas de la contrebande (D31) ;
  - les versions du traitement TROPOMI ont changé en 2021, avec des colonnes plus élevées ensuite. La comparaison aux donneuses retire ce changement s'il touche toutes les communes dans la même proportion ;
  - le Covid (phase 3) a fait baisser le NO₂ partout ; la phase 3 est donnée à titre descriptif.
- **Fichiers prévus :** `src/collect/no2_gee.py` → `data/raw/no2/no2_mensuel_communes.csv` ; `src/causal/no2.py` → `reports/tables/no2_*.csv` et `reports/figures/21_no2_tropomi.png`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `52e8dbd`, poussé sur GitHub avant le calcul).

- **Données :** 28 communes (les 4 traitées, les 15 donneuses de D4 et les 20 de D15, dont certaines communes en commun), 2 géométries, 100 mois de 2018-07 à 2026-10.
  - 27 jours observés par mois en moyenne (minimum 5,4) : aucun mois n'est écarté.
  - Aucune moyenne mensuelle n'est négative : aucune commune ne sort du panel.
- **Écart de NO₂ de chaque traitée face aux donneuses, par rapport à octobre 2018 - septembre 2019** (contour de la commune, donneuses de D15, 21 unités) :

| Commune | Phase 2 (frontière ouverte, sans contrebande) | Phase 3 (frontière fermée) | **Phase 4 (réouverture et zones)** | Rang unilatéral en phase 4 (p) |
|---|---|---|---|---|
| **Fnideq** | −6 % | −4 % (4ᵉ, p = 0,19) | **−1 %** | 11 sur 21 (0,52) |
| M'diq | +2 % | −1 % | −0 % | 12 sur 21 (0,57) |
| Martil | +2 % | −3 % | −3 % | 8 sur 21 (0,38) |

- **Variantes :** rien non plus. En phase 4, Fnideq est à +0,5 % avec les donneuses de D4 (11ᵉ sur 16) et à +0,2 % dans la zone de 5 km (13ᵉ sur 21). Aucune traitée n'a p ≤ 0,05, quelle que soit la phase, la géométrie ou le groupe de donneuses.
- **Selon la lecture fixée d'avance : pas de différence de NO₂ détectable.** Depuis la réouverture, le NO₂ au-dessus de Fnideq a évolué comme au-dessus des donneuses, par rapport à 2018-2019.
- **Ce que ce résultat dit, et ne dit pas :**
  - le NO₂ ne confirme pas le décrochage, mais il ne le contredit pas fortement. Le pixel natif de TROPOMI (environ 5,5 × 3,5 km) mêle le NO₂ de Fnideq à celui de Ceuta, de Tétouan et des routes. Les combustions d'une ville de 77 000 habitants y pèsent peu ;
  - le décrochage mesuré par la lumière et les dépôts est celui de l'activité marchande (commerce, revenus). Les sources de NO₂ (circulation de tous les jours, chauffage, centrales) en dépendent moins ;
  - la seule baisse visible de Fnideq va dans le sens attendu pendant la fermeture (−4 %, 4ᵉ sur 21, au plus bas en 2020-2021), sans être significative.
- **Fichiers :** `src/collect/no2_gee.py` → `data/raw/no2/no2_mensuel_communes.csv` ; `src/causal/no2.py` → `reports/tables/no2_ecarts.csv`, `no2_series.csv` et `reports/figures/21_no2_tropomi.png`.

## D43 (30/11/2026, Zakariae, tâche 32 d'Adam) : choisir le masque des lumières par les données, règle fixée avant le calcul

- **Pourquoi :** D2 ne somme la radiance que sur les pixels « éclairés » au moins une année (composites annuels de la NOAA). Roberts (2021) compare plusieurs masques et garde celui qui suit le mieux l'activité. Un masque de bâti retire aussi l'éclairage des routes, là où Martil et Fnideq sont passés aux LED (D20).
- **Trois masques**, sur la grille native VIIRS (environ 460 m) :
  - **D2 (référence) :** pixel éclairé au moins une année de 2014 à 2024 ;
  - **bâti :** pixel dont au moins 10 % de la surface est classée « bâti » par Dynamic World au moins une année de 2016 à 2024. Le classement d'une année est le classement le plus fréquent de ses images (mode). L'union des années garde les zones bâties après 2019, comme les zones d'activités ;
  - **population :** pixel qui compte au moins 50 habitants selon GHS-POP (JRC, GHSL P2023A) en 2015 ou en 2020.
  - Les deux nouveaux masques sont calculés une seule fois et enregistrés dans le projet Earth Engine, sur une zone qui couvre toutes les communes utilisées.
- **Lumière :** pour chaque masque, la somme mensuelle des radiances positives sur les pixels gardés (comme `sol_masque`, D2), de 2014-01 à 2026-09. Communes : celles de `communes.geojson`, les donneuses de D15 et les donneuses bancaires de D27.
- **Deux critères, calculés sur les donneuses seulement** (aucune traitée, aucun écart de Fnideq) :
  - **C1 :** corrélation de Spearman entre Δln(lumière) et Δln(ménages) de 2014 à 2024 (RGPH). Lumière : moyenne annuelle de 2014 et de 2024, comme D10. Donneuses de D4 et de D15 avec des données du HCP ;
  - **C2 :** corrélation de Spearman entre Δln(lumière) et Δln(dépôts bancaires) de 2014 à 2024 (moyennes annuelles). Donneuses bancaires de D16 et de D27.
  - **Note** d'un masque = moyenne de ses deux corrélations.
- **Choix fixé d'avance :** le masque à la meilleure note. S'il ne dépasse celle de D2 que de moins de 0,05, on garde D2, déjà utilisé partout.
- **Conséquence :**
  - **D2 gardé :** les données confirment le masque du projet. Rien d'autre ne change.
  - **Un autre masque gagne :** on construit l'indice avec lui (même chaîne que D7) et on refait le contrôle synthétique de D15 (20 donneuses) en variante. On donne l'écart de Fnideq depuis 2019T4 et en phase 4, et son rang aux deux tests. **D15 reste le résultat de référence** ; la variante dit si le masque change la conclusion.
- **Limites, dites d'avance :** Dynamic World commence en 2015 et classe mal les petites taches de bâti ; GHS-POP est une population modélisée, pas observée ; les seuils (10 %, 50 habitants) sont fixés sans les avoir essayés.
- **Fichiers prévus :** `src/collect/viirs_masques_gee.py` → `data/raw/viirs/viirs_masques_communes.csv` ; `src/indicator/choix_masque.py` → `reports/tables/masque_*.csv`.

- **Amendement du 30/11/2026, avant tout résultat :** le calcul du masque de bâti par Dynamic World a échoué trois fois dans Earth Engine. D'abord « Reprojection output too large » (passage direct de 10 m à la grille VIIRS), puis « User memory limit exceeded » après 115 heures-processeur, sur une grille intermédiaire de 100 m (mode annuel de toutes les images de neuf années). Ce chemin est donc infaisable.
  - **Le masque de bâti utilise la carte annuelle d'Esri** (10 m, classe 7 « bâti », déjà utilisée en D44) : pixel VIIRS dont au moins 10 % de la surface est bâtie au moins une année de 2017 à 2024.
  - Le passage de 10 m à la grille VIIRS se fait en deux exports (grille intermédiaire de 100 m), avec une seule image par année.
  - Le reste de la règle ne change pas (masque de population, critères, seuil de 0,05, conséquences). Aucune lumière masquée n'avait été extraite, aucun critère calculé.

- **Résultats** (calcul du 30/11/2026).
  - **Export :** les deux exports Earth Engine ont abouti (grille de bâti Esri à 100 m, puis les deux masques sur la grille VIIRS). Lumières extraites pour 62 communes, de 2014-01 à 2026-09 (9 486 lignes). **Contrôle :** sous le masque de D2, la lumière recalculée est identique à `sol_masque` du projet (écart relatif maximal de 10⁻¹⁵).
  - **Critères** (Spearman, donneuses seulement) :

    | Masque | C1 ménages (RGPH), n = 24 | C2 dépôts (BAM) | Note |
    |---|---|---|---|
    | D2, pixels éclairés | 0,664 (p < 0,001) | 0,195 (p = 0,20, n = 44) | 0,430 |
    | Bâti (Esri) | 0,645 (p < 0,001) | 0,187 (p = 0,24, n = 42) | 0,416 |
    | **Population (GHS-POP)** | **0,671 (p < 0,001)** | **0,291 (p = 0,068, n = 40)** | **0,481** |

  - **Choix selon la règle :** le masque de population dépasse D2 de 0,051, juste au-dessus du seuil de 0,05. Il est donc retenu pour la variante. L'écart vient surtout des dépôts (C2) ; avec les ménages (C1), les trois masques se valent.
  - **Variante du contrôle synthétique** (D15, 20 donneuses, masque de population) : **Fnideq −42,4 % depuis 2019T4** (−42,2 % avec D2) et −50,2 % en phase 4 (−49,2 %) ; **1ʳᵉ sur 21 aux deux tests (p = 0,048)**, comme avec D2. M'diq −36,0 % (2ᵉ au test bilatéral, 1ʳᵉ à l'unilatéral), Martil −31,8 % (1ʳᵉ aux deux tests).
  - **Lecture :** le masque le mieux validé par les données ne change ni le rang ni l'ampleur de Fnideq. Le résultat de référence (D15, masque D2) ne dépend pas du choix du masque.
  - **Fichiers :** `src/collect/viirs_masques_gee.py` → `data/raw/viirs/viirs_masques_communes.csv` ; `src/indicator/choix_masque.py` → `reports/tables/masque_criteres.csv` et `masque_unites.csv` ; `python -m src.indicator.indice --jeu pop` et `--jeu pop_elargi` → `data/processed/indice_pop.csv` et `indice_pop_elargi.csv` ; `python -m src.causal.controle_synthetique --indicateur pop_elargi` → `reports/tables/sc_*_pop_elargi.csv` et `reports/figures/02_controle_synthetique_fnideq_pop_elargi.png`.

## D44 (30/11/2026, Zakariae, tâche 10 d'Adam) : le bâti annuel d'Esri, contrôle de Dynamic World, règle fixée avant le calcul

- **Pourquoi :** D21 (Dynamic World) et D35 (radar) ne trouvent pas de décrochage du bâti de Fnideq après 2019. Esri publie une autre carte d'occupation du sol, annuelle, faite avec un autre modèle à partir des mêmes images Sentinel-2. Si elle dit la même chose, le constat « la ville ne se vide pas, c'est l'activité qui baisse » ne dépend pas d'un seul produit.
- **Données :** Esri, Impact Observatory et Microsoft, « 10m Annual Land Use Land Cover » (9 classes), de 2017 à 2025, dans le catalogue communautaire d'Earth Engine (`projects/sat-io/open-datasets/landcover/ESRI_Global-LULC_10m_TS`, vérifié le 30/11/2026). Classe 7 = bâti.
- **Mesure :** pour chaque commune et chaque année, la part de la surface classée « bâti » (`part_bati`), à 10 m, sur le contour GADM. Même calcul pour la ZAEF, Haidara et leurs anneaux (`anneaux_zones.geojson`, D21), à titre descriptif.
- **Unités :** Fnideq, M'diq et Martil, face aux 20 donneuses de D15 (référence) et aux donneuses de D4 (variante).
- **Statistique :** y = ln(`part_bati`).
  - Écart de différence-de-différences d'une commune = [moyenne de y de 2020 à 2025 − moyenne de 2017 à 2019], moins la même différence en moyenne chez les donneuses.
  - La carte de 2019 est faite avec les images de toute l'année, avant pour l'essentiel le choc d'octobre : elle compte « avant ».
  - **Test par permutation**, unilatéral (le choc prédit une construction plus lente, donc un écart négatif) : chaque donneuse traitée à tort face aux autres ; p = rang ÷ (donneuses + 1).
  - Une commune avec une part bâtie nulle une année (log impossible) sort du panel, et le script le dit.
- **Variantes :** (a) les donneuses de D4 ; (b) « après » limité à 2022-2025 (réouverture et zones).
- **Lecture fixée d'avance :**
  - **Écart de Fnideq négatif avec p ≤ 0,05 :** Esri voit un bâti qui progresse moins vite qu'ailleurs depuis 2019, contrairement à Dynamic World et au radar. On le dira, et D21 et D35 seront à relire.
  - **Sinon :** Esri confirme D21 et D35 : pas de décrochage du bâti détectable.
- **Limites, dites d'avance :** les cartes annuelles d'Esri changent d'une version du modèle à l'autre ; une part bâtie à 10 m varie avec la saison des images ; trois années seulement avant le choc.
- **Fichiers prévus :** `src/collect/esri_lulc_gee.py` → `data/raw/esri/esri_bati_annuel.csv` ; `src/causal/bati_esri.py` → `reports/tables/esri_*.csv`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `1d6ff21`, poussé sur GitHub avant le calcul).

- **Données :** 32 communes et 7 polygones de zones, de 2017 à 2025. Les nuages couvrent au plus 0,02 % d'un polygone ; aucune commune n'a une part bâtie nulle, aucune ne sort du panel.
- **Écart de Fnideq, face aux 20 donneuses de D15 : −10 %, 2ᵉ sur 21 (p = 0,095).** M'diq −6 % (6ᵉ), Martil −5 % (9ᵉ).
  - Variante (a), donneuses de D4 : Fnideq −7 %, 4ᵉ sur 16 (p = 0,25).
  - Variante (b), « après » limité à 2022-2025 : Fnideq −11 %, 2ᵉ sur 21 (p = 0,095).
  - Seule El Ouatia, une donneuse, fait plus bas (−31 %).
- **Selon la lecture fixée d'avance : Esri confirme D21 et D35, pas de décrochage du bâti détectable.**
  - Le chiffre est presque celui de Dynamic World (−11 %, 2ᵉ sur 20, p = 0,10, D21) ; le radar donne −4 % (D35). Les trois mesures du bâti disent la même chose : Fnideq construit un peu moins vite que ses donneuses, sans rupture nette.
- **Zones (descriptif), part bâtie en % :**

| Polygone | 2017 | 2019 | 2020 | 2021 | 2022 | 2025 |
|---|---|---|---|---|---|---|
| ZAEF | 8 | 10 | 20 | 71 | 100 | 100 |
| Anneau 0-1 km de la ZAEF | 40 | 44 | 43 | 45 | 43 | 45 |
| Haidara (contour non validé) | 6 | 10 | 41 | 52 | 75 | 91 |
| Anneau 0-1 km de Haidara | 25 | 31 | 32 | 28 | 29 | 28 |
| Reste de Fnideq | 40 | 41 | 39 | 39 | 36 | 40 |

  - La ZAEF est bâtie de 2020 à 2022, comme le disent Dynamic World et le radar.
  - **Haidara commence plus tôt chez Esri (2020) que chez Dynamic World et au radar (2022).** Le décapage d'un terrain peut être classé « bâti » par Esri avant que les bâtiments n'existent ; les indices Sentinel-2 de D45 diront quand le sol a été mis à nu.
  - Les anneaux ne bougent pas : rien ne se construit autour des zones, comme en D21 et D35.
- **Fichiers :** `src/collect/esri_lulc_gee.py` → `data/raw/esri/esri_bati_annuel.csv` ; `src/causal/bati_esri.py` → `reports/tables/esri_ecarts.csv` et `esri_zones.csv`.

## D45 (30/11/2026, Zakariae, tâche 13 d'Adam) : les chantiers des zones d'activités vus par les indices Sentinel-2 (descriptif)

- **Pourquoi :** Dynamic World (D21) et le radar (D35) datent la construction de la ZAEF (2021-2022) et de Haidara (2022-2024). Deux indices spectraux de Sentinel-2 suivent un chantier de plus près :
  - l'**indice de sol nu (BSI)** monte quand on décape le terrain ;
  - l'**indice de bâti (NDBI)** monte quand les toits et les surfaces dures remplacent le sol.
- **Nature :** une analyse descriptive, sans test. Elle date les étapes du chantier ; elle ne mesure pas un effet.
- **Données :** Sentinel-2 niveau 2A harmonisé (`COPERNICUS/S2_SR_HARMONIZED`), de 2017-04 à 2026-10. Nuages, ombres et neige retirés avec la classification de scène (SCL : on garde les classes 4, 5, 6, 7 et 11). Résolution 20 m.
  - NDBI = (B11 − B8) / (B11 + B8).
  - BSI = [(B11 + B4) − (B8 + B2)] / [(B11 + B4) + (B8 + B2)].
- **Polygones :** la ZAEF, Haidara, leurs anneaux de 0-1 km et de 1-2 km et le reste de Fnideq (`anneaux_zones.geojson`, D21). Le contour de Haidara n'est pas validé (`validee = false`) : ses résultats restent provisoires.
- **Calcul :** pour chaque polygone et chaque trimestre, la médiane des pixels valides de toutes les images du trimestre, puis la moyenne sur le polygone. Un trimestre est vide si moins de 30 % du polygone a un pixel valide.
- **Lecture :** pour chaque zone, le trimestre où le BSI dépasse son niveau de 2017-2018 de plus de deux écarts-types de cette période (début du décapage), puis celui où le NDBI le fait (bâtiments). On compare ces dates à celles de D21 et de D35, et aux anneaux : un anneau qui bouge en même temps qu'une zone signalerait des chantiers aux abords.
- **Fichiers prévus :** `src/collect/s2_indices_gee.py` → `data/raw/sentinel2/s2_indices_zones.csv` ; `src/causal/chantiers_zones.py` → `reports/tables/s2_chantiers.csv` et une figure.

**Résultats** (calcul du 30/11/2026, après le commit de la décision `1bc6028`).

- **Données :** 7 polygones, 38 trimestres (2017T2 à 2026T3), de 31 à 55 images par trimestre.
- **La lecture prévue ne date rien :** aucun polygone ne dépasse son niveau de 2017-2018 de plus de deux écarts-types, ni au BSI ni au NDBI.
  - **Pourquoi, constaté sur la figure :** les deux indices suivent d'abord la saison. La végétation verdit en hiver et sèche en été, si bien que l'écart-type de 2017-2018 est très grand et le seuil hors d'atteinte. La règle était mal choisie pour ce terrain.
- **Constat après coup, non prévu par la règle :** le **cycle saisonnier** disparaît quand un terrain est recouvert (dalle, bitume, toits), puisqu'il n'y a plus de végétation. On mesure donc, chaque année, l'écart entre le trimestre le plus haut et le plus bas du BSI (`reports/tables/s2_amplitude_saisonniere.csv`).

| Polygone | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| **ZAEF** | 0,21 | 0,24 | **0,04** | 0,02 | 0,03 | 0,02 | 0,03 | 0,03 |
| **Haidara** (contour non validé) | 0,23 | 0,13 | 0,14 | 0,12 | 0,12 | 0,09 | **0,04** | 0,04 |
| Anneaux 0-1 km (ZAEF ; Haidara) | 0,18 ; 0,22 | 0,17 ; 0,20 | 0,19 ; 0,21 | 0,15 ; 0,20 | 0,19 ; 0,23 | 0,19 ; 0,23 | 0,19 ; 0,19 | 0,19 ; 0,19 |
| Reste de Fnideq | 0,18 | 0,14 | 0,16 | 0,16 | 0,16 | 0,18 | 0,16 | 0,18 |

- **Lecture :**
  - **ZAEF :** décapée en 2020 (pic du sol nu au 3ᵉ trimestre 2020, le plus haut de la série), recouverte dès 2021. Cela concorde avec Esri (bâtie de 2020 à 2022, D44), Dynamic World et le radar (2021-2022, D21, D35), et avec l'accueil des commerçants en février 2022 (D39).
  - **Haidara :** le terrain change dès 2020 (le cycle est divisé par deux), puis il est recouvert peu à peu jusqu'en 2025. Cela réconcilie Esri (« bâti » dès 2020, sans doute le terrain décapé) et le radar (bâtiments de 2022 à 2024).
  - **Les anneaux et le reste de Fnideq gardent leur cycle :** aucun chantier autour des zones, comme en D21, D35 et D44.
- **Limites :** ce constat n'a pas été fixé d'avance ; il décrit, il ne teste rien. Le contour de Haidara n'est toujours pas validé.
- **Fichiers :** `src/collect/s2_indices_gee.py` → `data/raw/sentinel2/s2_indices_zones.csv` ; `src/causal/chantiers_zones.py` → `reports/tables/s2_chantiers.csv`, `s2_amplitude_saisonniere.csv` et `reports/figures/22_chantiers_zones_s2.png`.

## D46 (30/11/2026, Zakariae, tâche 25 de Mouad) : l'attention portée à Fnideq, mesurée par les consultations de Wikipédia (descriptif)

- **Pourquoi :** la tâche 25 demande des traces d'attention pour le tableau de bord. Les consultations mensuelles des articles de Wikipédia sont publiques et remontent à juillet 2015, donc avant le choc.
- **Nature :** une description, sans test. L'attention n'est pas l'activité : une crise fait lire l'article d'une ville sans y créer d'emploi (par exemple l'arrivée de milliers de personnes à Ceuta depuis Fnideq en mai 2021).
- **Données :** API publique de Wikimedia (`wikimedia.org/api/rest_v1/metrics/pageviews`), vues mensuelles des utilisateurs (sans les robots), tous accès, de 2015-07 à 2026-10. Interrogée le 30/11/2026, sans téléchargement de fichier.
  - Articles, en français, arabe, anglais et espagnol, d'après les liens entre langues de l'article français (vérifiés le 30/11/2026) : Fnideq, M'diq, Martil, Tétouan, et cinq villes de comparaison du littoral, toutes donneuses de D4 ou de D15 : Larache, Assilah, Al Hoceima, Essaouira, El Jadida.
  - Les vues d'une ville = la somme de ses quatre articles. Les redirections ne sont pas comptées (l'API compte un titre exact).
- **Présentation :** indice base 100 = moyenne de 2016 à 2018, moyenne glissante sur 3 mois, pour Fnideq, M'diq, Martil, Tétouan et la moyenne des cinq villes de comparaison. On marque la fin des porteurs (octobre 2019), la fermeture (mars 2020), mai 2021 et la réouverture (mai 2022).
- **Fichiers prévus :** `src/collect/wikipedia.py` → `data/raw/wikipedia/wikipedia_vues_mensuelles.csv` ; `src/viz/attention_wikipedia.py` → `reports/figures/23_attention_wikipedia.png`.

**Résultats** (calcul du 30/11/2026, après le commit de la décision `ff1698f`).

- **Données :** 9 villes, 4 langues, 2015-07 à 2026-10. Tous les articles existent depuis 2015, sauf deux de M'diq : l'article arabe depuis 2016-05 et l'article espagnol (« Rincón del Medik ») depuis 2021-07. **Une partie de la hausse de M'diq après 2021 vient donc de ce nouvel article**, pas d'un regain d'attention.
- **Moyenne annuelle de l'indice (base 100 = 2016-2018) :**

| Année | Fnideq | M'diq | Martil | Tétouan | 5 villes de comparaison |
|---|---|---|---|---|---|
| 2019 | 105 | 128 | 105 | 93 | 98 |
| 2020 | 100 | 99 | 83 | 85 | 86 |
| 2021 | 211 | 129 | 93 | 95 | 91 |
| 2022 | 168 | 188 | 123 | 102 | 103 |
| 2023 | 178 | 268 | 184 | 134 | 131 |
| 2024 | 182 | 181 | 128 | 112 | 122 |
| 2025 | 125 | 147 | 101 | 96 | 113 |
| 2026 (jusqu'en octobre) | 417 | 135 | 82 | 93 | 109 |

- **Lecture :**
  - **la fin de la contrebande n'a pas attiré l'attention :** rien ne bouge en 2019-2020 ;
  - l'attention portée à Fnideq monte par **crises** : mai 2021 (environ cinq fois le niveau habituel), puis un pic sans précédent en août 2026 (indice mensuel de 2 084). Leur cause n'est pas vérifiée dans ce travail ; la crise migratoire de l'été 2026 à Ceuta, évoquée dans le plan (tâche 6), reste « à vérifier » ;
  - **M'diq et Martil** ont des pics d'été, ceux du tourisme, plus marqués après la réouverture.
- **Conclusion :** cette mesure dit quand le monde regarde Fnideq, pas comment va son économie. Elle sert au tableau de bord comme contexte, pas comme preuve.
- **Fichiers :** `src/collect/wikipedia.py` → `data/raw/wikipedia/wikipedia_vues_mensuelles.csv` ; `src/viz/attention_wikipedia.py` → `reports/tables/wikipedia_indice.csv` et `reports/figures/23_attention_wikipedia.png`.

## D47 (30/11/2026, Zakariae, tâche 7) : les dépôts des résidents, sans ceux des MRE, règle fixée avant le calcul

- **Pourquoi :** les dépôts de D16 comptent aussi ceux des Marocains résidant à l'étranger (MRE), qui suivent leur propre calendrier et ne disent rien de l'activité locale. Bank Al-Maghrib publie, pour chaque localité et chaque fin d'année, les comptes de dépôt séparés entre **résidents**, **MRE** et **autres non-résidents**. On peut donc refaire le test des dépôts avec les résidents seuls.
- **Données :** « Ventilation par localités des comptes de dépôt de l'ensemble des banques », fin décembre 2014 à 2024 (11 PDF, 3,5 Mo, téléchargés le 30/11/2026 avec l'accord de Zakariae ; adresses et empreintes dans `data/raw/bam/bam_comptes_fichiers.csv`).
  - Section « Total des comptes » : pour chaque localité, nombre et montant (milliers de DH) des comptes en dirhams et en devises, pour les résidents, les MRE et les autres non-résidents, et le total.
  - **Contrôle :** le total doit égaler la somme des six montants, et des six nombres. Une ligne qui ne passe pas le contrôle est écartée et signalée.
  - **Vu avant la règle, en lisant la structure des fichiers :** les lignes de Fnideq, M'diq et Martil pour 2014, 2019 et 2024. Aucun calcul face aux donneuses n'a été fait.
- **Unités :** Fnideq, M'diq et Martil, face aux 15 donneuses bancaires de D16 (référence) et aux 37 de D27 (variante), par leur code de localité Bank Al-Maghrib.
- **Statistique :** y = ln(dépôts des résidents en fin d'année), dirhams et devises.
  - « Avant » = fin 2014 à fin 2018 ; « après » = fin 2019 à fin 2024. Fin 2019 vient deux mois après la fermeture du passage : elle compte « après ».
  - Écart d'une commune = [moyenne de y après − moyenne avant], moins la même différence en moyenne chez les donneuses.
  - **Test par permutation**, unilatéral (moins de dépôts) : chaque donneuse traitée à tort face aux autres ; p = rang ÷ (donneuses + 1).
- **Variantes :** (a) donneuses de D27 ; (b) « après » limité à fin 2022 - fin 2024 ; (c) dépôts totaux (même test, pour comparer avec D16) ; (d) dépôts des MRE seuls.
- **Description :** la part des MRE dans les dépôts de chaque traitée et des donneuses, chaque année.
- **Lecture fixée d'avance :**
  - **Écart des dépôts des résidents de Fnideq négatif, avec p ≤ 0,05 :** la baisse des dépôts ne vient pas des MRE ; c'est l'épargne des habitants qui a moins progressé.
  - **Sinon :** pas de différence détectable sur les dépôts des résidents, en fin d'année ; on le dira. Avec 11 points par commune au lieu de 140 mois, ce test est moins puissant que celui de D16.
  - M'diq et Martil sont présentées de la même façon.
- **Fichiers prévus :** `src/collect/bam_comptes.py` → `data/raw/bam/comptes/` et `bam_comptes_fichiers.csv` ; `src/clean/bam_comptes.py` → `data/processed/bam_comptes_localites.csv` ; `src/causal/depots_residents.py` → `reports/tables/depots_residents_*.csv`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `81d607f`, poussé sur GitHub avant le calcul).

- **Lecture des PDF :** de 228 à 406 localités par an (2017 compte aussi des localités plus petites) ; **toutes les lignes passent le contrôle des sommes**. Les trois traitées et toutes les donneuses ont leurs 11 années.
  - Deux défauts de lecture corrigés avant tout calcul : en 2016 et 2017, le code, le nom et les nombres d'une même ligne ne sont pas à la même hauteur (un point d'écart). On regroupe donc autour de chaque nom, à ±1,6 point.
- **Dépôts des résidents, « après » = fin 2019 à fin 2024 :**

| Commune | Donneuses de D16 (15) | Donneuses de D27 (37) | Phase 4 seule, D16 (variante b) |
|---|---|---|---|
| **Fnideq** | **−23 %, 1ʳᵉ sur 16 (p = 0,0625)** | −18 %, 2ᵉ sur 38 (p = 0,053) | −31 %, 1ʳᵉ sur 16 (p = 0,0625) |
| M'diq | −8 %, 7ᵉ sur 16 | −1 %, 19ᵉ sur 38 | −9 %, 8ᵉ |
| Martil | +13 %, 13ᵉ sur 16 | +21 %, 36ᵉ sur 38 | +13 %, 13ᵉ |

- **Selon la lecture fixée d'avance, le seuil de 0,05 n'est pas atteint, de justesse :** avec 15 donneuses, p ne peut pas descendre sous 1/16 = 0,0625, et Fnideq est 1ʳᵉ ; avec 37, elle est 2ᵉ (p = 0,053). On ne peut donc pas parler d'un écart significatif. On peut dire que **les dépôts des résidents de Fnideq ont moins progressé que ceux de toutes les villes côtières comparables**, et de presque toutes celles du pays.
- **Variantes :**
  - (c) dépôts totaux : Fnideq −22 %, 2ᵉ sur 16 (p = 0,125), le chiffre de D16 (−23 %, 2ᵉ sur 16) retrouvé avec une autre source et en fin d'année ;
  - (d) dépôts des MRE : Fnideq −16 %, 4ᵉ sur 16 (p = 0,25). Les MRE de Fnideq déposent un peu moins qu'ailleurs, mais moins nettement que les résidents.
- **Part des MRE dans les dépôts (%)** :

| Année | Fnideq | M'diq | Martil | Médiane des donneuses de D16 | Médiane de D27 |
|---|---|---|---|---|---|
| 2014 | 28,3 | 24,3 | 34,9 | 19,1 | 21,1 |
| 2019 | 27,1 | 26,3 | 33,8 | 19,0 | 22,0 |
| 2024 | 26,6 | 25,1 | 30,9 | 15,0 | 16,6 |

- **Ce que cela change :**
  - **la baisse des dépôts de Fnideq ne vient pas des MRE.** Leur part y reste stable (26 à 28 %) quand elle baisse chez les donneuses ; sans eux, l'écart est le même, voire un peu plus grand (−23 % contre −22 %). C'est l'épargne des habitants qui a moins progressé ;
  - **Martil :** ses dépôts de résidents progressent plus vite que ceux des donneuses (+13 %). L'écart de Martil en D16 (−28 %) venait du boom bancaire des banlieues de Casablanca dans sa jumelle (D38), pas d'un recul de l'épargne locale ;
  - **M'diq :** rien de net, comme en D16.
- **Fichiers :** `src/collect/bam_comptes.py` → `data/raw/bam/comptes/` (PDF, gitignorés) et `data/raw/bam/bam_comptes_fichiers.csv` ; `src/clean/bam_comptes.py` → `data/processed/bam_comptes_localites.csv` ; `src/causal/depots_residents.py` → `reports/tables/depots_residents_ecarts.csv` et `depots_residents_part_mre.csv`.

## D48 (30/11/2026, Zakariae, tâche 19 de Mouad, partie INE) : l'hôtellerie de Ceuta après la fin des porteurs, règle fixée avant le calcul

- **Pourquoi :** D31 montre le choc côté Sebta par le trafic de camions du port. L'hôtellerie de Ceuta est une deuxième mesure, de l'autre côté de la frontière : si la fin des porteurs a coupé une partie des échanges, Ceuta a pu perdre des clients avant même le Covid.
- **Données :** INE, Encuesta de Ocupación Hotelera, table 2074 « Viajeros y pernoctaciones por comunidades autónomas y provincias », mensuelle, par l'API JSON de l'INE (`servicios.ine.es/wstempus`), sans téléchargement de fichier. De 2014-01 au dernier mois publié.
  - Mesure principale : **nuitées** (pernoctaciones), total. Variantes : nuitées des résidents à l'étranger ; voyageurs (viajeros), total.
- **Comparaison :** les 50 provinces espagnoles. Melilla est mise à part : son propre choc date d'août 2018 (D26) ; on la montre sans la classer.
- **Statistique principale, phase 2 (après la fin des porteurs, avant le Covid) :** pour chaque unité, g = moyenne, de novembre 2019 à février 2020, de ln(nuitées du mois) − ln(nuitées du même mois un an plus tôt).
  - Écart de Ceuta = g de Ceuta − moyenne des g des provinces.
  - **Test par permutation**, unilatéral (moins de nuitées) : rang de Ceuta parmi les 51 unités (Ceuta et les 50 provinces) ; p = rang ÷ 51.
- **Description, phase 4 (juin 2022 au dernier mois) :** y = ln(nuitées du mois) − ln(nuitées du même mois d'octobre 2018 - septembre 2019), en moyenne, face aux provinces, avec le rang. Le Covid et la reprise ont touché les régions de façon différente : ce n'est pas un test du choc.
- **Lecture fixée d'avance :**
  - **Écart de phase 2 de Ceuta négatif, avec p ≤ 0,05 :** l'hôtellerie de Ceuta décroche dès la fin des porteurs, avant le Covid, comme son port (D31). Le choc se voit des deux côtés de la frontière, par deux mesures.
  - **Sinon :** pas de décrochage détectable de l'hôtellerie de Ceuta en phase 2 ; on le dira.
- **Limites, dites d'avance :** quatre mois seulement en phase 2 ; les hôtels de Ceuta accueillent surtout des voyageurs venus d'Espagne, que la fin des porteurs touche peu.
- **Fichiers prévus :** `src/collect/ine_hotels.py` → `data/raw/ine/ine_hotels_mensuel.csv` ; `src/causal/sebta_hotels.py` → `reports/tables/sebta_hotels_*.csv` et une figure.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `228eb99`, poussé sur GitHub avant le calcul).

- **Données :** 50 provinces, Ceuta et Melilla, 2014-01 à 2026-10 (les derniers mois sont provisoires). Aucune valeur nulle dans les mesures utilisées.
- **Phase 2 (test) : nuitées de Ceuta −7 % face aux provinces, 4ᵉ sur 51 (p = 0,078).** Voyageurs : −6 %, 4ᵉ (p = 0,078). Nuitées des résidents à l'étranger : −2 %, 23ᵉ (p = 0,45).
- **Selon la lecture fixée d'avance : pas de décrochage détectable de l'hôtellerie de Ceuta en phase 2.**
  - Ses nuitées varient de ±20 % d'une année sur l'autre dès 2017 (figure 24) ; le creux de décembre 2019 et janvier 2020 (−13 % et −12 %) reste dans ce bruit.
  - Le choc de 2019 se voit donc dans le port de Ceuta (D31), pas dans ses hôtels. C'est cohérent avec la limite dite d'avance : les clients des hôtels viennent surtout d'Espagne.
- **Phase 4 (description, pas un test) :** depuis juin 2022, les nuitées de Ceuta sont 22 % sous leur niveau de 2018-2019, par rapport aux provinces (2ᵉ sur 51) ; celles des résidents à l'étranger 33 % (1ʳᵉ sur 51). Melilla recule aussi (−12 % et −44 %). Les deux enclaves ont moins de visiteurs étrangers depuis la réouverture, mais cette comparaison mêle le Covid et la reprise ; elle ne mesure pas le choc de la contrebande.
- **Fichiers :** `src/collect/ine_hotels.py` → `data/raw/ine/ine_hotels_mensuel.csv` ; `src/causal/sebta_hotels.py` → `reports/tables/sebta_hotels_ecarts.csv` et `reports/figures/24_sebta_hotels.png`.

## D49 (30/11/2026, Zakariae, tâche 22 de Mouad) : la pêche débarquée, placebo sectoriel, règle fixée avant le calcul

- **Pourquoi :** la pêche ne dépend pas de la contrebande. Si les débarquements de M'diq (et de Fnideq et Martil, s'ils ont leur ligne) suivent ceux des autres ports, la baisse d'activité mesurée par la lumière et les dépôts ne vient pas de la pêche. C'est un **placebo sectoriel**.
- **Données :** les 12 rapports statistiques annuels de l'ONP, 2014 à 2025 (téléchargés le 30/11/2026 avec l'accord de Zakariae ; adresses et empreintes dans `data/raw/onp/onp_fichiers.csv`). Tableau « Produits commercialisés de la pêche côtière et artisanale par port » : poids (tonnes) et valeur (milliers de DH) de l'année N et de l'année N−1.
  - On prend l'année N dans le rapport N, comme en D40. Le rapport d'octobre 2026, partiel, n'est pas utilisé.
  - Les noms des ports sont harmonisés d'un rapport à l'autre (par exemple « M'DIQ » et « MDIQ »). Les lignes de sous-total (Méditerranée, Atlantique…) sont écartées.
  - **Vu avant la règle, en lisant la structure des fichiers :** les lignes de M'diq des rapports 2019 et 2024. Aucune comparaison n'a été calculée.
- **Unités :**
  - **traitées :** M'diq, et Fnideq et Martil s'ils ont une valeur positive dans les 12 rapports ;
  - **comparaison :** les ports et points de débarquement qui ont une valeur positive dans les 12 rapports, hors de la préfecture de M'diq-Fnideq et de la province de Tétouan (touchées par le choc, D10), et hors de Nador (choc de Melilla, D26).
- **Statistique :** y = ln(valeur débarquée de l'année).
  - Écart d'une unité = [moyenne de y de 2020 à 2025 − moyenne de 2014 à 2018], moins la même différence en moyenne chez les unités de comparaison. 2019 est écartée : la fermeture du passage tombe en octobre.
  - **Test par permutation**, unilatéral (moins de pêche) et bilatéral : p = rang ÷ (unités de comparaison + 1).
- **Variantes :** (a) le poids (tonnes) au lieu de la valeur ; (b) « après » limité à 2022-2025.
- **Lecture fixée d'avance :**
  - **Pas d'écart significatif à M'diq (p > 0,05) :** le placebo passe. La pêche, sans rapport avec la contrebande, n'a pas décroché ; elle n'explique pas la baisse de lumière.
  - **Écart négatif avec p ≤ 0,05 :** la pêche de M'diq a aussi décroché. Soit le choc a touché la demande locale de poisson, soit un facteur propre à la pêche pèse aussi sur la lumière de M'diq ; on le discutera.
- **Fichiers prévus :** `src/collect/onp.py` → `data/raw/onp/` ; `src/clean/onp.py` → `data/processed/onp_ports_annuel.csv` ; `src/causal/peche.py` → `reports/tables/peche_*.csv`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `c3657ad`, poussé sur GitHub avant le calcul).

- **Lecture des rapports :** toutes les lignes du tableau par port sont lues, sans rejet.
  - Trois défauts corrigés avant tout calcul : les rapports 2014 à 2016 écrivent les nombres sans séparateur de milliers ; pour les petits ports, l'arrondi des tonnages décale le pourcentage affiché de plus d'un point (la tolérance suit donc l'arrondi de chaque nombre) ; quelques noms changent d'orthographe (ASILAH et ASSILAH, NTIRIFT et NTIREFT…).
  - 66 ports et points de débarquement, dont 56 présents les 12 années ; M'diq, Fnideq et Martil y sont. **49 ports de comparaison** une fois retirés Belyounech, Oued Laou, Kaa Asras et Nador.
- **Écart de la valeur débarquée, 2020-2025 face à 2014-2018 :**

| Unité | Valeur | Rang unilatéral (p) | Poids (variante a) | Valeur, 2022-2025 (variante b) |
|---|---|---|---|---|
| **M'diq** | **−31 %** | 8ᵉ sur 50 (p = 0,16) | −47 %, 7ᵉ (p = 0,14) | −36 %, 9ᵉ (p = 0,18) |
| Fnideq | −13 % | 20ᵉ (p = 0,40) | −18 %, 16ᵉ | −22 %, 16ᵉ |
| Martil | +21 % | 36ᵉ (p = 0,72) | +28 %, 36ᵉ | +9 %, 29ᵉ |

- **Selon la lecture fixée d'avance : le placebo passe.** Aucun écart n'est significatif, au test unilatéral comme au test bilatéral.
  - À M'diq, la valeur débarquée reste stable en dirhams courants (entre 65 et 95 millions de DH par an), quand celle des autres ports augmente : d'où l'écart de −31 %. Mais 7 ports font pire, et les débarquements varient beaucoup d'un port à l'autre : ce n'est pas un écart inhabituel.
  - Fnideq et Martil sont de petits points de débarquement (3 à 14 millions de DH par an), sans écart.
- **Ce que cela dit :** la pêche, sans rapport avec la contrebande, n'a pas décroché de façon inhabituelle. La baisse d'activité mesurée par la lumière et les dépôts ne s'explique pas par elle.
- **Fichiers :** `src/collect/onp.py` → `data/raw/onp/` (PDF, gitignorés) et `onp_fichiers.csv` ; `src/clean/onp.py` → `data/processed/onp_ports_annuel.csv` ; `src/causal/peche.py` → `reports/tables/peche_ecarts.csv`.

## D50 (30/11/2026, Zakariae, tâche 17 d'Adam) : valider le contour de Haidara, règle fixée avant la mesure

- **Pourquoi :** le contour de la zone industrielle de Haidara (D13) vient d'une détection Dynamic World (bâti et sol nu de 2020-2021 à 2025, enveloppe convexe), sans source officielle. Il porte `validee = false`, et tous les résultats qui l'utilisent restent provisoires (D21, D35, D44, D45). Adam devait le confirmer (fiche de mi-parcours, 27/11) ; Zakariae le fait à sa place.
- **Ce que disent les sources publiques**, lues le 30/11/2026 :
  - « S'étendant sur une superfine [sic] de 15 hectares », travaux annoncés par les autorités locales de Fnideq ([Bladi.net, 25/12/2021](https://www.bladi.net/contrebande-ceuta-fnideq,89140.html)) ;
  - travaux « initiés à la fin de l'année 2021 », zone « située dans la commune de Fnideq », deuxième tranche de 27 unités ([Le360, revue de presse de Challenge, 03/04/2025](https://fr.le360.ma/economie/fnideq-une-deuxieme-tranche-pour-la-zone-dactivites-industrielles_5VSAIAIOIND7PPZRGA6NCMIAUU/)).
  - Aucune source lue ne donne de plan ni de coordonnées. SNRTnews et Le Desk, qui traitent aussi de la zone, ont refusé la lecture automatique.
- **Trois critères, tous nécessaires pour valider :**
  1. **Surface :** celle du contour (13,2 ha) est à ±25 % des 15 ha annoncés, soit entre 11,25 et 18,75 ha.
  2. **Emplacement :** le contour est dans la commune de Fnideq et à moins de 2 km du village de Haïdra (OpenStreetMap, nœud 9118269280).
  3. **Le contour couvre le chantier :** sur la carte annuelle d'Esri (10 m, D44), on prend les pixels devenus « bâti » entre 2019 et 2025, dans un rayon de 1 km autour du contour. Au moins **70 %** de leur surface doit tomber dans le contour élargi de 50 m. Sinon, une partie du chantier est hors du contour.
- **Conséquence :**
  - **les trois critères passent :** `validee = true` dans `data/processed/zones_activites.geojson`. Le contour ne change pas : les résultats de D21, D35, D44 et D45 restent les mêmes ; seule la mention « provisoire » tombe ;
  - **un critère échoue :** le contour reste non validé, et on dit lequel. Si c'est le critère 3, on propose un contour corrigé, sans l'utiliser dans les résultats déjà publiés.
- **Fichiers prévus :** `src/collect/haidara_validation.py` → `reports/tables/haidara_validation.csv`.

**Résultats** (mesure du 30/11/2026, après le commit de la règle `7827ccd`, poussé sur GitHub avant la mesure).

| Critère | Mesure | Seuil | Verdict |
|---|---|---|---|
| 1. Surface | 13,2 ha | 11,25 à 18,75 ha | passe |
| 2. Emplacement | à 963 m du village de Haïdra, dans la commune de Fnideq | moins de 2 km | passe |
| 3. Le contour couvre le chantier | 55 % des 25,2 ha devenus « bâti » dans un rayon de 1 km sont dans le contour élargi de 50 m | au moins 70 % | **échoue** |

- **Selon la règle fixée d'avance, le contour de Haidara reste non validé** (`validee = false`), à cause du critère 3.
- **Ce que montre le nouveau bâti autour du contour** (Esri, non bâti en 2019 et bâti en 2025, taches d'au moins 0,3 ha) :
  - **une tache de 15,3 ha touche le contour**, au même endroit. C'est presque exactement la surface annoncée par la presse (15 ha). Le contour de D13 en couvre 10,7 ha, soit 70 % : il est **trop petit**, pas mal placé ;
  - une tache de 3,9 ha à 110 m au sud-ouest, dont aucune source ne dit si elle fait partie de la zone (deuxième tranche annoncée en 2025 ?) ;
  - le reste (environ 6 ha) est fait de petites taches dispersées jusqu'à 900 m, sans doute la croissance du village et des routes. Le critère 3 les compte avec la zone : il était plus strict que nécessaire, mais il est appliqué tel quel.
- **Contour proposé** (`data/processed/haidara_contour_propose.geojson`) : la tache de 15,3 ha. Comme prévu par la règle, **il n'est pas utilisé dans les résultats déjà publiés** (D21, D35, D44, D45), qui gardent le contour de D13. Ces résultats restent provisoires pour Haidara ; ils décrivent environ 70 % de la zone.
- **Pour aller plus loin :** une vérification sur le terrain, ou un plan de la zone demandé à la commune ou à la préfecture, trancherait. Les conclusions de D21 et D45 (rien ne se construit autour des zones) ne dépendent pas de ce détail : les anneaux restent stables avec les deux contours, à quelques hectares près.
- **Fichiers :** `src/collect/haidara_validation.py` → `reports/tables/haidara_validation.csv` et `data/processed/haidara_contour_propose.geojson`.

## D51 (30/11/2026, Zakariae, tâche 14 d'Adam) : les camions en mouvement vus par Sentinel-2, règle fixée avant le calcul

- **Pourquoi :** la lumière, les dépôts et le bâti sont des stocks ou des niveaux. Un camion en mouvement est un **flux** : la marchandise qui circule. Les biens de la contrebande quittaient Fnideq par la route vers Tétouan et le reste du pays. Si ce trafic a baissé, on doit voir moins de camions sur les routes de Fnideq après 2019, sans rapport avec l'éclairage (piste LED).
- **Méthode publiée :** Fisser, Khorsandi, Wegmann et Baier (2022), « Detecting Moving Trucks on Roads Using Sentinel-2 Data », *Remote Sensing* 14(7), 1595 ([doi:10.3390/rs14071595](https://doi.org/10.3390/rs14071595)).
  - Les bandes bleue, verte et rouge de Sentinel-2 sont prises à quelques fractions de seconde d'écart : un camion qui roule apparaît comme une suite bleu, vert, rouge le long de la route.
  - Une forêt aléatoire classe chaque pixel de route en fond, bleu, vert ou rouge, à partir de sept variables : les quatre bandes (bleu, vert, rouge, proche infrarouge) centrées sur leur moyenne, deux rapports normalisés (rouge/bleu, vert/bleu) et la variance des trois bandes visibles.
  - Validation des auteurs : 84 % de pixels bien classés ; en Allemagne, corrélation de 0,82 avec les comptages routiers. Un camion sous 54 à 72 km/h n'est pas détecté ; la qualité varie selon le pays (F1 de 0,88 en Pologne, 0,36 au Kenya).
- **Ce que nous reprenons :**
  - **les données d'entraînement des auteurs** (10 000 pixels étiquetés, téléchargés le 30/11/2026 avec l'accord de Zakariae), **sans exécuter leur code** ;
  - leurs hyperparamètres (`hyper_parameter_tuning.csv` : 800 arbres, profondeur maximale 90, 5 échantillons au moins par division) ;
  - le masque routier : OpenStreetMap, routes `motorway`, `trunk` et `primary`, élargies de 20, 15 et 10 m ;
  - les moyennes de centrage calculées sur les pixels du masque routier de chaque zone et de chaque image.
- **Contrôle avant tout comptage :** notre forêt, appliquée aux 3 500 pixels de validation des auteurs, doit bien classer **au moins 75 %** d'entre eux (84 % dans le papier). Sinon, la méthode n'est pas reproduite et on s'arrête là.
- **Ce que nous approchons, faute de détails publiés exploitables :**
  - un **objet** = un groupe de pixels voisins classés bleu, vert ou rouge, qui contient **les trois couleurs**, compte **de 3 à 25 pixels**, et dont le score S = moyenne + maximum de la probabilité de la classe retenue atteint **1,2** (notre lecture de l'équation 6 du papier) ;
  - l'ordre bleu, vert, rouge le long de la route et la vitesse ne sont pas vérifiés.
- **Images :** Sentinel-2 niveau 2A (`COPERNICUS/S2_SR_HARMONIZED`), d'avril 2017 à octobre 2026. Une image compte pour une commune si au moins 80 % des pixels de son masque routier sont sans nuage ni ombre (classification de scène).
- **Unités :** Fnideq, M'diq et Martil, face aux 20 donneuses de D15 ; chaque commune avec ses routes `motorway`, `trunk` et `primary` à l'intérieur de son contour GADM. Une commune sans de telles routes sort, et le script le dit.
- **Mesure :** pour chaque commune, le nombre moyen de camions par image claire et par 10 km de route.
- **Statistique :**
  - « avant » = avril 2017 à septembre 2019 ; « après » = juin 2022 à octobre 2026 (réouverture et zones, comme D37 et D42) ;
  - écart d'une commune = ln(après ÷ avant), moins la moyenne de ce logarithme chez les donneuses. Une commune sans aucun camion « avant » sort (logarithme impossible) ;
  - **test par permutation**, unilatéral (moins de camions) : p = rang ÷ (donneuses + 1).
- **Variante :** « après » = novembre 2019 à février 2020 (fin des porteurs, avant le Covid), avec peu d'images.
- **Lecture fixée d'avance :**
  - **Fnideq négatif, avec p ≤ 0,05 :** moins de camions sur les routes de Fnideq qu'ailleurs depuis la réouverture. C'est un flux de marchandises en baisse, mesuré sans la lumière ni les banques ;
  - **sinon :** pas de baisse détectable du trafic de camions ; on le dira, avec les limites de la méthode au Maroc.
- **Fichiers prévus :** `src/collect/camions_entrainement.py` → `data/raw/camions/` ; `src/collect/routes_osm.py` → `data/processed/routes_communes.geojson` ; `src/collect/camions_gee.py` → `data/raw/camions/camions_par_image.csv` ; `src/causal/camions.py` → `reports/tables/camions_*.csv`.

- **Résultats** (calcul du 30/11/2026).
  - **Contrôle de la forêt :** 84,6 % des pixels de validation des auteurs bien classés (84 % publiés), au-dessus du seuil de 75 %. Le fichier de validation compte 1 400 pixels, et non 3 500 comme écrit plus haut.
  - **Routes :** 21 communes sur 23 ont des routes `motorway`, `trunk` ou `primary` dans leur contour. Azemmour et Mehdia n'en ont pas et sortent, comme prévu.
  - **Calcul, sans changer la règle :** une année d'images dans une seule requête dépasse la mémoire d'Earth Engine. Le script calcule d'abord la part claire de toutes les images, puis n'applique la forêt qu'aux images retenues par la règle (au moins 80 % de route claire, la plus claire de chaque jour), par lots de 10. 11 038 images retenues de 2017 à 2026 (entre 85 et 244 « avant » par commune).
  - **Mesure :** camions par image claire et par 10 km de route. Avant le choc, Fnideq en compte 0,90 ; M'diq 0,67 ; Martil 1,29. El Ouatia (0,01) et Sidi Ifni (0,04) n'en voient presque aucun.
  - **Référence, juin 2022 - octobre 2026 :** Fnideq 0,91 camion, pratiquement comme avant, quand la donneuse médiane progresse de 22 %. **Écart de Fnideq : −14 %, 7ᵉ sur 19 au test unilatéral (p = 0,37).** M'diq −13 % (7ᵉ, p = 0,37), Martil −20 % (6ᵉ, p = 0,32).
  - **Variante, novembre 2019 - février 2020** (une quinzaine d'images par commune) : Fnideq +33 %, 14ᵉ sur 17 ; El Ouatia et Sidi Ifni sortent (aucun camion « après »).
  - **Lecture fixée d'avance :** **pas de baisse détectable du trafic de camions.** Les routes de Fnideq ne gagnent pas de camions quand celles des donneuses en gagnent, mais l'écart reste dans la dispersion des placebos. Limites : une quinzaine de camions au plus par image, la méthode n'a été validée qu'en Europe (et au Kenya, F1 de 0,36), l'ordre bleu, vert, rouge n'est pas vérifié, et les routes nationales voient d'abord le transit, pas le commerce de la ville.
  - **Fichiers :** `src/collect/camions_entrainement.py` → `data/raw/camions/camions_fichiers.csv` (les fichiers des auteurs, dont la licence n'est pas précisée, ne sont pas versionnés ; leurs empreintes sont gardées) ; `src/collect/routes_osm.py` → `data/processed/routes_communes.geojson` ; `src/collect/camions_gee.py` → `data/raw/camions/camions_par_image.csv` ; `src/causal/camions.py` → `reports/tables/camions_communes.csv` et `camions_ecarts.csv`.

## D52 (30/11/2026, Zakariae, tâche 25 de Mouad) : l'historique d'OpenStreetMap par commune (descriptif)

- **Pourquoi :** D36 a écarté OpenStreetMap comme mesure de la situation actuelle (22 commerces cartographiés à Fnideq). La tâche 25 demande aussi son **historique** : la carte s'est-elle enrichie à Fnideq comme ailleurs depuis 2014 ?
- **Nature :** une description, sans test. Le nombre d'objets cartographiés dépend d'abord des contributeurs (campagnes de cartographie, imports), pas de l'économie.
- **Données :** API ohsome (HeiGIT, historique complet d'OpenStreetMap, © contributeurs d'OpenStreetMap, ODbL), sans téléchargement de fichier ; nombre d'objets au 1er de chaque mois, de janvier 2014 à octobre 2026, dans le contour GADM de chaque commune.
  - **Bâtiments :** `building=*` (polygones).
  - **Commerces et services :** `shop=*` ou `amenity=*` (points et polygones).
- **Unités :** Fnideq, M'diq, Martil et les 20 donneuses de D15.
- **Présentation :** pour chaque commune, le nombre d'objets en janvier 2019 et en octobre 2026, et sa croissance ; la courbe des trois traitées face à la médiane des donneuses, en indice (base 100 = janvier 2019).
- **Fichiers prévus :** `src/collect/osm_historique.py` → `data/raw/osm/osm_historique_communes.csv` ; `src/viz/osm_historique.py` → `reports/tables/osm_historique.csv` et une figure.
- **Amendement du 30/11/2026, avant tout calcul :** l'API ohsome répond « 503 » à toute requête de calcul les 29 et 30/11/2026 (ses métadonnées répondent, et ses données s'arrêtent au 27/07/2026). On passe par l'**historique d'Overpass** (requêtes datées, dites « attic », sur `overpass-api.de`), sans téléchargement de fichier.
  - **Dates :** le 1er janvier de chaque année de 2014 à 2026, et le 1er juillet 2026, au lieu de chaque mois : une requête Overpass datée prend près d'une minute, et la tendance pluriannuelle suffit à une description.
  - **Contours :** une requête par commune sur son rectangle, puis le contour GADM exact appliqué en local au centre de chaque objet (un premier essai avec des contours simplifiés dans la requête dépassait le délai d'Overpass ; aucun compte n'en est sorti).
  - **Mesures inchangées** (bâtiments ; commerces et services), mêmes 23 communes. La présentation prend le 1er janvier 2019 comme base 100.

- **Résultats** (extraction terminée le 01/12/2026 : 644 comptes, 23 communes, 2 mesures, 14 dates ; serveur `maps.mail.ru` en premier, `overpass-api.de` en secours, mêmes requêtes).
  - **Bâtiments, janvier 2019 → juillet 2026 :** Fnideq de 435 à 2 680 (+516 %, 8ᵉ sur 18 communes à 10 objets ou plus en 2019) ; M'diq +433 % (9ᵉ) ; Martil de 25 à 2 120 (2ᵉ). Médiane des donneuses : +291 %. Les sauts viennent d'imports en bloc (El Jadida de 177 à 10 816 ; Fnideq et M'diq en 2023).
  - **Commerces et services :** Fnideq de 48 à 102 (+113 %, 9ᵉ sur 19) ; M'diq +92 % (11ᵉ) ; Martil de 42 à 289 (+588 %, 2ᵉ, surtout au premier semestre 2026). Médiane des donneuses : +91 %.
  - **Lecture :** la carte de Fnideq s'enrichit au rythme des autres villes ; rien dans l'historique d'OpenStreetMap ne montre de décrochage, ni n'en exclut un : les comptes suivent l'effort des contributeurs. OSM reste une source de contexte (D36), pas une mesure d'activité.
  - **Fichiers :** `src/collect/osm_historique.py` → `data/raw/osm/osm_historique_communes.csv` ; `src/viz/osm_historique.py` → `reports/tables/osm_historique.csv` et `reports/figures/25_osm_historique.png`.

## D53 (30/11/2026, Zakariae, tâche 19 de Mouad, partie SEPE et Seguridad Social) : le marché du travail de Ceuta après la fin des porteurs, règle fixée avant le calcul

- **Pourquoi :** D31 montre le choc côté Sebta par le port, D48 ne le voit pas dans les hôtels. Le chômage inscrit et les affiliés à la Sécurité sociale disent si l'emploi de Ceuta a décroché, lui aussi, dès la fin des porteurs.
- **Données** (téléchargement accepté par Zakariae le 30/11/2026) :
  - **SEPE**, « Paro registrado por municipio », un CSV par année de 2014 à 2026 (`sede.sepe.gob.es`, catalogue datos.gob.es) : chômeurs inscrits par commune et par mois. On additionne les communes de chaque province. Les fichiers bruts sont effacés après extraction ; adresses, tailles et empreintes sont gardées ;
  - **Seguridad Social**, « Afiliados medios por sexo, provincia y régimen » (`w6.seg-social.es`, requête PXWeb publiée par datos.gob.es) : affiliés moyens par province et par mois, tous régimes, hommes et femmes.
- **Comparaison :** les 50 provinces espagnoles. Melilla est montrée sans être classée (son propre choc, D26).
- **Statistique principale, phase 2 (novembre 2019 à février 2020) :** pour chaque unité, g = moyenne sur ces mois de ln(valeur du mois) − ln(valeur du même mois un an plus tôt) ; écart de Ceuta = g de Ceuta − moyenne des provinces.
  - **Test par permutation**, unilatéral dans le sens du choc : plus de chômeurs, moins d'affiliés ; p = rang ÷ 51.
- **Description, phase 4 (juin 2022 au dernier mois) :** ln(valeur du mois) − ln(valeur du même mois d'octobre 2018 - septembre 2019), en moyenne, face aux provinces, avec le rang.
- **Lecture fixée d'avance :**
  - **chômage de Ceuta en hausse, ou affiliés en baisse, avec p ≤ 0,05 en phase 2 :** l'emploi de Ceuta décroche dès la fin des porteurs, comme son port (D31) ;
  - **sinon :** pas de décrochage détectable de l'emploi de Ceuta en phase 2 ; on le dira.
- **Limites, dites d'avance :** quatre mois en phase 2 ; les travailleurs frontaliers marocains qui perdent leur emploi à Ceuta ne s'inscrivent pas au chômage espagnol ; la phase 4 mêle le Covid et la reprise.
- **Fichiers prévus :** `src/collect/espagne_emploi.py` → `data/raw/espagne/` ; `src/causal/sebta_emploi.py` → `reports/tables/sebta_emploi_ecarts.csv`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `6e22804`, poussé sur GitHub avant le calcul).

- **Téléchargement :** 13 fichiers du SEPE (127 Mo, effacés après lecture ; adresses, tailles et empreintes dans `data/raw/espagne/espagne_fichiers.csv`) et le fichier de la Seguridad Social (2,2 Mo, gardé sur le disque mais non versionné : il est publié avec des fins de ligne Windows). 52 provinces, de 2012-01 (affiliés) ou 2014-01 (chômage) à 2026-10. Le fichier 2020 du SEPE n'a que 11 mois.
- **Phase 2 (test), Ceuta face aux 50 provinces :**
  - chômage inscrit : **+2,5 %**, 7ᵉ sur 51 dans le sens du choc (p = 0,14) ;
  - affiliés : **−0,9 %**, 9ᵉ sur 51 (p = 0,18).
- **Selon la lecture fixée d'avance : pas de décrochage détectable de l'emploi de Ceuta en phase 2.**
  - Octobre 2019, le mois de la fermeture du passage, marque un à-coup : chômage +6,4 % sur un an, affiliés −1,5 %. Il se résorbe dès décembre.
  - Comme pour les hôtels (D48), le choc ne se voit pas dans l'emploi de Ceuta : les porteurs étaient marocains et ne figuraient ni parmi les affiliés ni parmi les chômeurs inscrits de Ceuta. Il se voit dans les flux de marchandises (port, D31).
- **Phase 4 (description) :** depuis juin 2022, par rapport à 2018-2019, les affiliés de Ceuta progressent 4 % de moins que la moyenne des provinces (6ᵉ sur 51) ; le chômage baisse 4 % de moins (19ᵉ). Melilla est dans le même cas (−5 % et +10 %).
- **Fichiers :** `src/collect/espagne_emploi.py` → `data/raw/espagne/emploi_provinces_mensuel.csv`, `espagne_fichiers.csv` (et `ss_afiliados_brut.csv`, non versionné) ; `src/causal/sebta_emploi.py` → `reports/tables/sebta_emploi_ecarts.csv`.

## D54 (30/11/2026, Zakariae, tâche 19 de Mouad, partie Comext) : les exportations de l'Espagne vers Ceuta, règle fixée avant le calcul

- **Pourquoi :** une grande part des marchandises de la contrebande arrivait d'abord à Ceuta, depuis l'Espagne et l'Europe, avant de passer à pied au Maroc. Si la fin des porteurs a coupé ce débouché, l'Espagne a dû exporter moins vers Ceuta dès la fin de 2019. C'est le **premier étage** du choc, comme le port (D31), mesuré en euros.
- **Données :** Eurostat, Comext, « EU trade since 1988 by HS2-4-6 and CN8 » (DS-045409), par l'API publique, sans téléchargement de fichier. Déclarant : Espagne ; flux : exportations ; produits : total ; valeur en euros ; mensuel, de janvier 2014 au dernier mois publié. Ceuta et Melilla sont hors de l'union douanière : Comext les traite comme des partenaires à part (codes XC et XL).
- **Unités :**
  - **traitée :** Ceuta (XC) ;
  - **montrés sans être classés :** Melilla (XL, son propre choc, D26) et le Maroc (MA, où la contrebande a pu devenir du commerce déclaré) ;
  - **comparaison :** les pays partenaires de l'Espagne hors de l'Union européenne (et hors Royaume-Uni, qui la quitte pendant la période), avec au moins 100 millions d'euros d'exportations espagnoles en 2018 et une valeur positive chaque mois de novembre 2017 à février 2020. Les codes qui ne sont pas des pays (agrégats, avitaillement, pays non déterminés) sont écartés.
- **Statistique principale, phase 2 (novembre 2019 à février 2020) :** g = moyenne sur ces mois de ln(exportations du mois) − ln(exportations du même mois un an plus tôt) ; écart de Ceuta = g de Ceuta − moyenne des pays de comparaison.
  - **Test par permutation**, unilatéral (baisse) : p = rang ÷ (pays de comparaison + 1).
- **Description, phase 4 (juin 2022 au dernier mois) :** ln(exportations du mois) − ln(même mois d'octobre 2018 - septembre 2019), en moyenne, face aux pays de comparaison, avec le rang.
- **Lecture fixée d'avance :**
  - **écart de Ceuta négatif, avec p ≤ 0,05 en phase 2 :** les exportations espagnoles vers Ceuta décrochent dès la fin des porteurs. Le premier étage du choc se voit dans le commerce, comme dans le port (D31) ;
  - **sinon :** pas de décrochage détectable des exportations vers Ceuta en phase 2 ; on le dira.
- **Limites, dites d'avance :** quatre mois en phase 2 ; les exportations vers Ceuta comprennent aussi la consommation de ses habitants ; les biens venus d'autres pays de l'Union via l'Espagne peuvent être déclarés par leur pays d'origine.
- **Fichiers prévus :** `src/collect/comext.py` → `data/raw/comext/comext_espagne_partenaires.csv` ; `src/causal/sebta_commerce.py` → `reports/tables/sebta_commerce_ecarts.csv`.

**Résultats** (calcul du 30/11/2026, après le commit de la règle `decd004`, poussé sur GitHub avant le calcul).

- **Données :** 252 partenaires, de 2014-01 à 2026-09. **69 pays de comparaison** passent la règle.
- **Exportations de l'Espagne vers Ceuta, glissement sur un an :** −12 % en octobre 2019, puis **−30 %, −26 %, −35 % et −40 %** de novembre 2019 à février 2020, avant le Covid.
- **Phase 2 (test) : −33 % face aux 69 pays, 5ᵉ sur 70 (p = 0,071).**
- **Selon la lecture fixée d'avance, le seuil de 0,05 n'est pas atteint.** La chute est forte, et du même ordre que celle du trafic de camions du port de Ceuta (−24 % à −33 %, D31). Mais quatre pays font pire, chacun pour une raison qui lui est propre : le Liban (−49 %, crise financière de l'automne 2019), le Panama (−49 %), l'Algérie (−37 %) et les Bahamas (−34 %). On ne peut donc pas dire que la baisse de Ceuta est inhabituelle au seuil de 5 %.
- **Montrés sans être classés :** Melilla −4 % en phase 2 ; le Maroc +10 %.
- **Phase 4 (description) :** depuis juin 2022, par rapport à 2018-2019, les exportations vers Ceuta restent 30 % sous l'évolution des pays de comparaison (9ᵉ sur 70), et celles vers Melilla 32 %. Celles vers le Maroc progressent de 35 % de plus. C'est compatible avec un commerce déclaré qui remplace en partie la contrebande, mais cette comparaison n'est pas un test : elle mêle le Covid, la reprise et la croissance propre du Maroc.
- **Fichiers :** `src/collect/comext.py` → `data/raw/comext/comext_espagne_partenaires.csv` ; `src/causal/sebta_commerce.py` → `reports/tables/sebta_commerce_ecarts.csv`.

## D55 (30/11/2026, Zakariae, tâche 25 de Mouad) : la richesse relative de Meta, une photo après le choc (descriptif)

- **Pourquoi :** la tâche 25 cite le Relative Wealth Index de Meta. C'est une estimation de la richesse relative des ménages, maille par maille, faite à partir d'images satellite et de données de connectivité, validée sur les enquêtes démographiques et de santé.
- **Nature :** une description, sans test. Il n'existe qu'une date (vers 2021), après le choc : on ne peut pas mesurer d'évolution.
- **Données :** Meta (Data for Good), « Relative Wealth Index », fichier du Maroc (`morocco_relative_wealth_index.csv`, 2,1 Mo, data.humdata.org, licence CC BY 4.0), téléchargé le 30/11/2026 avec l'accord de Zakariae. Une ligne par maille d'environ 2,4 km : latitude, longitude, indice (`rwi`, centré sur le pays) et son erreur.
- **Calcul :** pour chaque commune, la moyenne de l'indice des mailles dont le centre est dans son contour GADM, et le nombre de mailles. Fnideq, M'diq et Martil face aux 20 donneuses de D15, avec leur rang.
- **Contrôle :** corrélation de Spearman, sur ces 23 communes, entre l'indice moyen et le taux de pauvreté multidimensionnelle de 2024 du HCP (D23). Une corrélation nettement négative dirait que l'indice classe les communes comme le HCP.
- **Fichiers prévus :** `src/collect/meta_rwi.py` → `data/raw/meta/morocco_relative_wealth_index.csv` ; `src/viz/richesse_rwi.py` → `reports/tables/rwi_communes.csv`.

**Résultats** (calcul du 30/11/2026).

- **Données :** 42 047 mailles au Maroc ; de 1 à 40 mailles par commune. Mehdia n'a aucune maille dont le centre soit dans son contour : elle sort.
- **Indice moyen vers 2021 :** Martil 1,03 (1ʳᵉ sur 22), **Fnideq 0,71 (7ᵉ)**, M'diq 0,43 (13ᵉ) ; médiane des donneuses 0,55.
- **Contrôle : l'indice ne classe pas les communes comme le HCP.** La corrélation de Spearman avec la pauvreté multidimensionnelle de 2024 n'est que de −0,15 (p = 0,52, 22 communes). L'erreur moyenne de l'indice (environ 0,55) dépasse la plupart des écarts entre communes.
- **Lecture :** à l'échelle de nos communes, cet indice n'est pas assez précis pour décrire leur richesse relative. On ne s'en sert ni dans le rapport ni dans le tableau de bord. Une photo d'après le choc n'aurait de toute façon rien dit de son effet.
- **Fichiers :** `src/collect/meta_rwi.py` → `data/raw/meta/morocco_relative_wealth_index.csv` (fins de ligne converties en LF ; SHA-256 du fichier d'origine : `1e1f0c00f00c03f9e28cc84d4604f14c6dd605fdcd9c220029e0dcd21a4a1b63`) ; `src/viz/richesse_rwi.py` → `reports/tables/rwi_communes.csv`.

## D56 (30/11/2026, Zakariae, tâche 21 de Mouad) : les archives d'annonces (Wayback Machine) ne sont pas exploitées

- **L'idée :** retrouver, dans les pages d'Avito archivées par la Wayback Machine, un nombre d'annonces par ville avant 2019, pour avoir un historique que le scraping actuel ne donne pas (D36).
- **Ce qui existe** (index CDX de la Wayback Machine, interrogé le 30/11/2026 ; aucune page d'annonces téléchargée) : la page `www.avito.ma/fr/fnideq/` a 15 captures valides de mars 2015 à juillet 2017, à peu près tous les deux mois. Après, l'adresse ne renvoie qu'une redirection (code 301) jusqu'en 2019. Il n'y a donc pas de série avant et après le choc à cette adresse.
- **Pourquoi on ne va pas plus loin :** les pages archivées restent le contenu d'Avito. Ses conditions interdisent de reproduire ou de copier les éléments du site, base de données comprise, sans autorisation (D36). Archivées ou non, en extraire des comptes d'annonces revient à extraire sa base.
- **Ce qui resterait possible :** demander l'accord d'Avito, ou ses statistiques agrégées par ville. C'est une démarche de l'équipe auprès de l'entreprise ; rien n'est envoyé sans l'accord de Zakariae.
- **Conséquence :** aucun résultat ne dépend des annonces. Le rapport le dit avec D36.

## D57 (30/11/2026, Zakariae, livrable) : le dataset final, un panel commune × mois et une table par commune

- **Pourquoi :** le concours demande « un dataset propre avec son dictionnaire des variables ». Les séries propres existent déjà, mais dans une quinzaine de fichiers, une par mesure et par groupe de donneuses. Le dataset final les réunit en deux fichiers, sans rien recalculer.
- **`data/processed/dataset_final_mensuel.csv` :** une ligne par commune et par mois, de 2014-01 à 2026-10 (9 808 lignes, 64 communes). Colonnes : lumière NOAA VIIRS (somme masquée et indice, D2, D7), Black Marble masqué (indice, D33), Bank Al-Maghrib (guichets, dépôts, crédits et leurs indices, D16, D27), activité fusionnée par le filtre de Kalman face aux villes du pays (D34), radar Sentinel-1 (VV, D35), bâti Dynamic World (part bâtie, D12), NO₂ Sentinel-5P (D42). Une case vide veut dire que la mesure n'existe pas pour cette commune ce mois-là (période non couverte, commune hors du groupe de la mesure, mois retiré par un filtre de qualité).
- **`data/processed/dataset_final_communes.csv` :** une ligne par commune (64 communes) : son rôle (traitée, voisine, autre frontalière, comparaison), son appartenance aux groupes de donneuses de D4, D15, D16, D27 et D34, et les chiffres du HCP quand nous les avons (RGPH 2014 et 2024, pauvreté et vulnérabilité multidimensionnelles, D9, D23).
- **Contrôle :** quand une commune figure dans plusieurs fichiers d'une même mesure (par exemple la lumière de Bouznika dans les fichiers de D4, D15 et D27), le script vérifie que les valeurs sont identiques avant d'en garder une. C'est le cas pour toutes les mesures.
- **Ce qui n'y est pas :** les mesures annuelles ou trimestrielles (Esri, Ookla, pêche, Ceuta), les résultats des tests (dans `reports/tables/`) et les séries des zones d'activités. Chacune garde son propre fichier, décrit dans le dictionnaire.
- **Fichiers :** `src/clean/dataset_final.py` → les deux fichiers ci-dessus.

## D58 (30/11/2026, Adam) : modèle 3D de Fnideq pour le pitch, sources et règles

- **Pourquoi :** le pitch montre la ville en 3D, de jour (vérifier) et de nuit (le récit : fenêtres allumées selon la lumière VIIRS). Le modèle doit être réel, reproductible et utilisable hors ligne. Il ne produit aucun chiffre : c'est une illustration des résultats D15 à D39.
- **Pas d'images Apple Plans ni Google 3D :** Apple n'exporte pas la 3D, et les conditions de Google interdisent de stocker les tuiles photoréalistes et de s'en servir hors ligne. Google Earth sert seulement de référence visuelle.
- **Sources** (`python -m src.viz.pitch.ville`, `python -m src.viz.pitch.lacunes`, puis Blender avec `src/viz/pitch/blender_ville.py`) :
  - bâtiments : Overture Maps, qui fusionne OpenStreetMap, Microsoft ML Buildings, Google Open Buildings et l'IGN espagnol ; 20 313 empreintes sur Fnideq, Belyounech et Ceuta ;
  - limites : divisions Overture (Ceuta ES-CE, préfecture de M'diq-Fnideq). La frontière terrestre mesure 7,9 km, contre 4,6 km avec les contours geoBoundaries et GADM, trop grossiers à cette échelle. Les 525 bâtiments de l'IGN situés côté marocain sont bien au Maroc : l'IGN cartographie aussi les abords de Ceuta ;
  - routes, clôtures, postes frontière, miradors et minarets : Overture (OpenStreetMap) ;
  - relief : Copernicus DEM GLO-30, version 2024, à 20 m ; sol : médiane Sentinel-2 de mai à septembre 2025, à 10 m.
- **Hauteurs, dans l'ordre :**
  1. la hauteur ou le nombre d'étages OSM et Overture (5 735 bâtiments, surtout à Ceuta) ;
  2. une valeur par type de bâtiment (175 bâtiments) ;
  3. sinon, la hauteur moyenne GHSL 2018 de la maille de 100 m, en étages de 3 m, plus ou moins un étage au hasard (graine fixe), et 2 étages au plus sous 40 m².
  - Toits-terrasses avec un parapet de 1 m ; édicules de toit sur 30 % des bâtiments d'au moins deux étages (graine fixe). Ces détails sont décoratifs.
- **Bâti récent absent des empreintes (`lacunes.py`) :** côté marocain, 78 % des mailles de 10 m que Dynamic World voit bâties en 2025 (probabilité moyenne ≥ 0,65) sont couvertes par une empreinte ou une route.
  - Les taches non couvertes de 300 à 20 000 m², dans Fnideq ou dans une zone d'activités, reçoivent des bâtiments « complétés » : 1 411 bâtiments, 0,12 km², soit environ 9 % de surface bâtie en plus.
  - Ils sont **illustratifs** : ils montrent que la ville déborde des empreintes, pas où se trouve chaque bâtiment. Ils sont rangés à part dans Blender (collection « Bâti complété »), avec une part fixe et faible de fenêtres allumées la nuit.
  - Écarté : combler toutes les mailles au seuil de 0,5. Cela ajoutait 1,5 km² à Fnideq, plus que les empreintes existantes (1,3 km²), parce que Dynamic World compte aussi les sols nus, les chantiers et les parkings.
- **Zones d'activités :**
  - la ZAEF est cartographiée dans OpenStreetMap : 7 grands blocs d'entrepôts, cohérents avec les 10 ha et les 76 entrepôts de la première phase ([Tanger Med, 05/04/2022](https://www.tangermed.ma/en/launch-of-the-new-fnideq-economic-activity-zone/)). Rien n'est inventé ;
  - Haidara n'a que 9 empreintes. Le comblement y ajoute des hangars de 9 m sur ce que Dynamic World voit bâti ; le contour reste à confirmer (`validee = false`, D13).
- **Lumière de nuit :** la part de fenêtres allumées d'un bâtiment de Fnideq est la radiance moyenne de son pixel VIIRS (D21) divisée par 160 nW/cm²/sr, environ le 99ᵉ centile de 2018, pour 2018 et pour 2025. La radiance médiane des bâtiments passe de 68 à 37. Ceuta n'a pas de pixel dans nos données : part fixe, en bleu froid. Les bâtiments hors des pixels mesurés (Belyounech, bâti complété) ont une part fixe et faible.
- **Crédits à afficher :** © contributeurs OpenStreetMap (ODbL), Overture Maps Foundation, Microsoft, Google, IGN España, Copernicus (DEM et Sentinel-2), JRC GHSL, Dynamic World (Google et WRI).

## D59 (30/11/2026, Adam) : maquette de nuit « lumière et indicateurs », données mesurées seules

- **Pourquoi :** la nuit est le cœur du récit. Règle fixée par Adam : **rien de généré**, chaque élément vient d'une mesure ou d'une table du dépôt. La version de nuit de D58 ne la respectait pas.
- **Retiré de la maquette, et désactivé par défaut dans celle de D58** (option `--illustratif` de `blender_ville.py` pour le remettre) :
  - les 1 411 bâtiments « complétés » ;
  - les fenêtres allumées au hasard, les édicules de toit, les parapets, les teintes au hasard ;
  - l'étage tiré au hasard (± 1) et les hauteurs par type de bâtiment ;
  - les parts de lumière fixées pour Ceuta et Belyounech ;
  - les minarets de 26 m ;
  - les routes qui brillent, les clôtures et les miradors à hauteur supposée.
  - **Hauteurs de la maquette de jour aussi :** la règle de D58 (type de bâtiment, ± 1 étage au hasard) est remplacée par celle ci-dessous. La maquette de jour est reconstruite : 20 313 bâtiments, 5 735 hauteurs OSM, 14 577 GHSL brut, médiane 5,2 m (6,5 m avant).
- **Emprise :** la préfecture de M'diq-Fnideq entière et Ceuta (5,47° O – 5,26° O, 35,595° N – 35,925° N), parce que les indicateurs portent sur Fnideq, M'diq et Martil. Couches de `python -m src.viz.pitch.ville --emprise prefecture` : 48 386 bâtiments Overture, routes OSM, relief GLO-30 2024 à 20 m, Sentinel-2 2025 à 15 m (limite de taille d'Earth Engine).
- **Hauteurs :**
  - hauteur ou étages OSM pour 5 786 bâtiments ;
  - sinon la hauteur GHSL 2018 brute de la maille de 100 m (42 600) ;
  - **au moins 3 m**, une convention d'affichage : 27 647 bâtiments n'ont ni hauteur OSM ni hauteur GHSL (maille GHSL à 0) et sont montrés sur un niveau.
- **Lumière :** `python -m src.viz.pitch.lumiere_mesuree` extrait les 3 547 pixels éclairés de l'emprise. C'est la même collection, la même grille et le même masque que D1, D2 et D21 : sur les 629 pixels communs avec D21, l'écart est de 0,0.
  - Chaque bâtiment brille à la radiance moyenne annuelle de son pixel, de 2014 à 2026 (2026 jusqu'en septembre), avec une émission proportionnelle et sans motif de fenêtres.
  - Bâtiment hors des pixels éclairés : éteint (818 sur 48 386).
  - Entre deux années, la lumière passe en ligne droite d'une moyenne mesurée à l'autre.
  - Contrôle : l'attribut d'un bâtiment est égal à la moyenne recalculée dans le CSV brut.
- **Indicateurs, une collection Blender chacun.** Ils sont lus par `python -m src.viz.pitch.indicateurs` dans les tables, jamais recalculés :
  1. **colonnes VIIRS :** le carré exact de chaque pixel, hauteur proportionnelle à la radiance de l'année ;
  2. **variation 2018 → 2025 par pixel :** le rapport des deux moyennes ; gris si la radiance de 2018 est sous 1 nW/cm²/sr, où le rapport ne veut rien dire (864 pixels sur 3 547) ; l'échelle de couleur sature à ± 60 % ;
  3. **écart à la jumelle :** barres observé et synthétique de chaque phase (`sc_phases_elargi.csv`, D15), étiquette avec l'écart de la phase 4, le rang et le p unilatéral (`carte_ecarts_communes.csv`, D25) ;
  4. **indice de Kalman :** un pilier par commune, hauteur = `indice_activite` du mois (D19), plaque au niveau 100 ;
  5. **Black Marble nuit par nuit, septembre à décembre 2019 :** une barre par nuit valide avec la règle de D24 (71 nuits sur 122) ; nuit sans mesure, pas de barre ; mât sur la date de rupture de `rupture_quotidienne_resultats.csv` (26 octobre 2019).
- **Animation :** ligne droite entre deux mesures (années, mois) ; marche d'escalier pour les nuits et les phases. Les marqueurs de la ligne de temps séparent les cinq segments.
- **Limites :**
  - moyennes annuelles pour les bâtiments : la rupture d'octobre 2019 se lit dans le segment Black Marble, pas dans l'animation annuelle ;
  - un pixel VIIRS fait environ 375 × 463 m : tous les bâtiments d'un pixel ont la même lumière, ce n'est pas la lumière de chaque bâtiment ;
  - hauteurs GHSL de 2018 ;
  - les échelles visuelles (m par nW, intensité par nW) sont des choix d'affichage, linéaires et les mêmes partout.
- **Ce qui change :** aucun résultat. Nouveau fichier `data/raw/viirs/viirs_pixels_maquette.csv` (MANIFEST, DICTIONNAIRE).

## D60 (30/11/2026, Adam) : plan-séquence du pitch dans la maquette de nuit

- **Pourquoi :** le pitch raconte le choc en un seul mouvement de caméra sur la maquette mesurée (D59), plutôt qu'en images fixes.
- **Quatre segments**, dans `presentation/blender/fnideq_lumiere.blend` (24 images par seconde, 810 images, environ 34 s) :

  | Images | Plan | Indicateur |
  |---|---|---|
  | 1 – 289 | vue d'ensemble, puis descente sur Fnideq | lumière des bâtiments, 2014 → 2026, une année par seconde |
  | 340 – 461 | graphique des nuits, sur la mer à l'est de Fnideq | Black Marble, une nuit par image, rupture du 26/10/2019 (D24) |
  | 500 – 652 | les trois communes | indice de Kalman, un mois par image (D19) |
  | 690 – 810 | les trois communes, recul final | observé / synthétique par phase, étiquettes de la phase 4 (D15, D25) |

- **Règles :**
  - la caméra suit des courbes douces : ce n'est pas une donnée ;
  - les indicateurs gardent leurs règles de D59 (ligne droite entre deux mesures, marche d'escalier pour les nuits et les phases) ;
  - chaque indicateur n'est visible que pendant son segment. Les clés `hide_render` n'étant pas suivies au rendu par Blender 5, chaque collection est rattachée à un interrupteur sous le socle, d'échelle 0 ou 1.
- **Sorties :** `--film` donne un aperçu (`pitch_apercu.mp4`, 960 × 540, 8 échantillons) ; `--film-final` donne la vidéo en 1920 × 1080 (`pitch_plan_sequence.mp4`), à garder comme vidéo de secours de la finale.
- **Limite :** les titres de segment et la date affichée ne sont pas dans la vidéo. Le texte de Blender ne s'anime pas sans script ; ils seront posés par le deck, au-dessus de la vidéo.

## D61 (30/11/2026, Adam) : récit 3D interactif du pitch, dans le navigateur

- **Pourquoi :** le format en diapositives à puces (Quarto) a été écarté par l'équipe. Le pitch reprend le prototype immersif du 30/11 (`presentation/prototype_v0.html`) : une maquette 3D plein écran, un récit en 15 scènes, du texte posé par-dessus. Il y ajoute la maquette mesurée (D58, D59) et les indicateurs.
- **Fichiers :**
  - `presentation/index.html` : le récit (three.js r160) ;
  - `src/viz/pitch/recit.py` : écrit `presentation/donnees/recit/` (`relief.bin`, `batiments.json`, `recit.json`) à partir des tables du dépôt ;
  - `presentation/vendor/` : three.js et ses modules, polices Cormorant Garamond et Inter, avec leurs licences (MIT, SIL OFL). Le récit tourne **hors ligne**, sans CDN.
- **Aucun chiffre écrit à la main.** Les valeurs affichées (écarts, rangs, p, date de rupture, fourchettes des dépôts et du PIB, H1 à H4) sont lues dans `recit.json`, lui-même produit par `recit.py` depuis `reports/tables/` et `data/processed/`. Chaque scène cite sa source et sa décision.
- **Ce qui est montré, et comment :**
  - bâtiments : empreintes Overture et hauteurs mesurées de D59 ; chaque bâtiment brille à la radiance VIIRS annuelle de son pixel, en ligne droite d'une année mesurée à la suivante (règle de D59) ;
  - colonnes VIIRS (une par pixel) et leur niveau de 2018 en bleu ;
  - Black Marble nuit par nuit (D24) : une barre par nuit valide, aucune barre pour une nuit sans mesure ;
  - écart à la jumelle par phase (D15), indice de Kalman mois par mois (D19), en ligne droite d'un mois mesuré au suivant ;
  - graphiques SVG : trajectoire observée / synthétique par commune, placebos, neuf spécifications de robustesse.
- **Écart à D59 (à signaler) :** dans la scène du verdict, la barre passe d'une phase à la suivante en une transition d'environ 0,6 s, puis reste à la valeur de la phase. Les hauteurs vues pendant la transition ne sont pas des données ; seules les hauteurs au repos le sont.
- **Conventions d'affichage, pas des données :** exagération du relief (× 1,3), couleurs, lueur (bloom), mouvements de caméra, colonne d'au moins 0,05 nW pour rester visible.
- **Interactions :** points de progression cliquables ; flèches, espace, `?scene=N` ; `L` pour tourner librement autour de la maquette ; survol des graphiques (valeurs par trimestre, nom et ratio de chaque donneuse, détail de chaque spécification) ; boutons Fnideq / M'diq / Martil sur la trajectoire ; clic sur une barre de commune pour ses trois mesures (lumière, dépôts, Kalman, D25).
- **Lancement :** `cd presentation`, puis `python -m http.server 8766`, puis ouvrir `http://127.0.0.1:8766/index.html` (un serveur local est nécessaire, car le navigateur bloque la lecture de fichiers JSON ouverts directement depuis le disque). Vidéo de secours : `presentation/blender/pitch_plan_sequence.mp4` (D60).
- **Limite :** le contour de Haidara reste non validé (D13, D50) et il est affiché en pointillé.

## D62 (01/12/2026, Zakariae, H4) : chômage et emploi du RGPH 2014 et 2024 par commune, règle écrite avant le calcul, exploratoire

- **Données :** fichiers envoyés par le HCP (forumdata@hcp.ma) le 01/12/2026 en réponse à notre demande du 30/11, téléchargés avec l'accord de Zakariae : « Résultats du RGPH 2014 TTA.xlsx » (feuille `Ensemble`) et « Indicateurs démographiques et socioéconomiques de la région TTA selon le RGPH 2024.xlsx » (feuille `Population`). Une ligne par collectivité de la région Tanger-Tétouan-Al Hoceima seulement.
- **Pourquoi exploratoire :** en ouvrant les fichiers pour repérer les colonnes, nous avons vu les taux de chômage de 2014 et de 2024 de plusieurs communes, dont Fnideq (18,2 % puis 34,5 %). La règle ci-dessous est écrite avant tout calcul d'écart ou de rang, mais pas à l'aveugle. Elle reprend les exclusions de D15 pour ne pas choisir les comparaisons.
- **Unités :** les municipalités de la région présentes aux deux recensements. Traitées : Fnideq, M'diq et Martil. Comparaison : toutes les autres municipalités, **sauf** celles de la province de Tétouan (Tétouan, Oued Laou : zone du choc, comme D4 et D15) et Tanger (commune à arrondissements, au-dessus du plafond de taille de D15). Elles sont 11 : Al Hoceima, Bni Bouayach, Imzouren, Targuist, Ajdir, Chefchaouen, Ksar El Kebir, Larache, Ouezzane, Assilah, Gueznaia.
- **Mesures :**
  - **chômage :** taux de chômage, ensemble des deux sexes (2014 : « Taux de chômage » ; 2024 : « Taux de chômage (%) », 15 ans et plus) ;
  - **emploi :** actifs occupés (2014 : population active × (1 − taux de chômage) ; 2024 : « Population active occupée de 15 ans et plus »).
  - Les définitions changent entre les deux recensements (âge minimal, taux net d'activité en 2014). Elles sont les mêmes pour toutes les communes d'une année : on compare donc chaque commune à la moyenne des communes de comparaison, la même année.
- **Statistiques :**
  - **chômage :** écart d'une commune = (son taux 2024 − son taux 2014) − la même variation en moyenne chez les 11 communes de comparaison, en points ;
  - **emploi :** écart = ln(actifs occupés 2024 ÷ 2014) − la moyenne de ce logarithme chez les communes de comparaison.
  - **Test par permutation**, unilatéral dans le sens du choc (plus de chômage, moins d'emploi) : chaque commune de comparaison traitée à tort face aux 10 autres ; p = rang ÷ 12 (minimum 0,083).
- **Lecture fixée d'avance :** Fnideq au rang 1 sur 12 pour le chômage → le choc se voit dans le marché du travail de la ville (H4), avec la réserve d'un test exploratoire et d'un p minimum de 0,083 ; sinon, H4 reste non tranchée par le chômage.
- **Fichiers prévus :** `src/collect/hcp_reponse.py` → `data/raw/hcp/reponse_2026-12-01/` ; `src/causal/emploi_rgph.py` → `reports/tables/emploi_rgph_communes.csv` et `emploi_rgph_ecarts.csv`.

- **Résultats** (calcul du 01/12/2026).
  - **Chômage :** Fnideq passe de 18,2 % en 2014 à **34,5 % en 2024**, soit +16,3 points, contre +2,2 points en moyenne chez les 11 municipalités de comparaison. **Écart : +14,1 points, 1ʳᵉ sur 12 (p = 0,083, le minimum possible).** Martil +9,2 points (écart +7,0, 1ʳᵉ ex aequo, p = 0,083) ; M'diq +6,2 points (écart +4,0, 2ᵉ, p = 0,17).
  - **Emploi :** les actifs occupés de Fnideq passent d'environ 23 500 à 16 061, soit **−33 % face à la comparaison, 1ʳᵉ sur 12 (p = 0,083).** M'diq −6 % (10ᵉ) ; Martil +21 % (11ᵉ), portée par sa croissance démographique (+49 % d'habitants).
  - **Lecture fixée d'avance :** Fnideq est au rang 1 pour le chômage : **le choc se voit dans le marché du travail de la ville (H4)**, ce que la pauvreté multidimensionnelle ne montrait pas (D23). Réserves : test exploratoire (règle écrite après avoir vu des niveaux) ; 12 communes seulement, toutes de la région ; définitions de 2014 et 2024 différentes, mais communes à toutes les communes d'une même année. En 2024, le chômage de Fnideq est le plus élevé des municipalités de la région de plus de 15 000 habitants.
  - **Fichiers :** `src/collect/hcp_reponse.py` → `data/raw/hcp/reponse_2026-12-01/fichiers.csv` ; `src/causal/emploi_rgph.py` → `reports/tables/emploi_rgph_communes.csv` et `emploi_rgph_ecarts.csv`.

## D63 (01/12/2026, Zakariae, H3) : les établissements économiques de 2023 (CEE), une photo après le choc, règle fixée avant de voir les communes de comparaison

- **Données :** « CEE2023_emploi permanent_LUP_Lucratif_par_commune.xlsx », cartographie des établissements économiques 2023/2024 du HCP, toutes les communes du pays, envoyée le 01/12/2026. Établissements géoréférencés, établissements à but lucratif (hors agriculture), leurs emplois permanents, leur répartition par secteur et par date de création. Seule la ligne de Fnideq et celle de Martil ont été vues avant cette règle.
- **Nature :** une photo de 2023, après le choc ; on ne mesure pas d'évolution, sauf par la date de création des établissements.
- **Unités :** Fnideq, M'diq et Martil face aux 20 donneuses de D15 (toutes au CEE, toutes au RGPH 2024 de leur région).
- **Mesures, rapportées à la population légale du RGPH 2024 de la commune :**
  - **M1 :** établissements à but lucratif pour 1 000 habitants ;
  - **M2 :** emplois permanents de ces établissements pour 1 000 habitants ;
  - **M3 :** part des établissements à but lucratif créés en 2020 ou après (dynamisme récent ; un établissement fermé n'est plus compté, ce qui favorise les créations récentes partout de la même façon) ;
  - **M4 :** part du commerce parmi ces établissements (la contrebande alimentait surtout le commerce).
- **Statistique :** rang de Fnideq parmi les 23 communes pour chaque mesure, sans p-valeur (une seule date). La population légale 2024 des donneuses hors de la région TTA vient du fichier RGPH 2024 national déjà utilisé en D23 (`data/processed/hcp_communes_elargi.csv`).
- **Lecture fixée d'avance :** M3 de Fnideq au-dessus de la médiane des donneuses → des créations récentes, signe d'une reconversion en cours (H3) ; au-dessous → pas de rebond des créations. M1 et M2 décrivent le tissu économique d'après le choc, sans conclusion causale.
- **Fichiers prévus :** `src/viz/cee_communes.py` → `reports/tables/cee_communes.csv`.

- **Résultats** (calcul du 01/12/2026), 23 communes, toutes trouvées au CEE comme municipalités.

  | Mesure | Fnideq | Rang sur 23 | Médiane des donneuses |
  |---|---|---|---|
  | M1 : établissements à but lucratif pour 1 000 habitants | 46,7 | 4ᵉ | 30,8 |
  | M2 : emplois permanents pour 1 000 habitants | 78,4 | 16ᵉ | 129,4 |
  | M3 : part des établissements créés en 2020 ou après | 41,4 % | 12ᵉ | 41,4 % |
  | M4 : part du commerce | 64,5 % | 1ʳᵉ | 49,1 % |

  - **Lecture fixée d'avance :** M3 de Fnideq est exactement à la médiane des donneuses : **pas de rebond des créations d'établissements depuis 2020**, ni de retard. Fnideq garde un tissu de petits établissements, d'abord commerciaux (la plus forte part des 23 communes), qui emploient peu (78 emplois permanents pour 1 000 habitants, contre 129 pour la donneuse médiane).
  - M'diq : M1 31,2 (13ᵉ), M3 40,1 % (13ᵉ) ; Martil : M3 55,4 % (4ᵉ).
  - **Fichier :** `src/viz/cee_communes.py` → `reports/tables/cee_communes.csv`.

## D64 (01/12/2026, Zakariae, H4) : le chômage de 2024 de Fnideq face aux 20 villes côtières, règle fixée avant de voir les données

- **Pourquoi :** D62 compare Fnideq aux seules municipalités de sa région (12 communes, p minimum 0,083, exploratoire). Le HCP publie le RGPH 2024 de tout le pays par commune, mais pas celui de 2014 hors de la région TTA. On peut donc comparer Fnideq aux 20 villes côtières de D15 sur le **niveau** de 2024, pas sur l'évolution.
- **Données :** « Indicateurs démographiques et socioéconomiques du Royaume du Maroc selon les résultats du RGPH 2024 » (HCP, fichier Excel national, [page du HCP](https://www.hcp.ma/Indicateurs-demographiques-et-socioeconomiques-du-Royaume-du-Maroc-selon-les-resultats-du-RGPH-2024_a4022.html), `https://www.hcp.ma/file/242671/`, 7,6 Mo), téléchargé le 01/12/2026 avec l'accord de Zakariae. Aucune valeur des villes de comparaison n'a été vue avant cette règle (le fichier n'était pas téléchargé).
- **Unités :** Fnideq, M'diq et Martil face aux 20 villes de D15. Feuille de l'ensemble (milieu urbain et rural), ensemble des deux sexes, ligne « Commune de … » de chaque municipalité.
- **Mesures, 15 ans et plus :**
  - **principale :** taux de chômage (%) ;
  - **secondaire :** taux d'emploi = actifs occupés ÷ population de 15 ans et plus (%).
- **Statistique :** rang de chaque traitée parmi elle et les 20 donneuses, dans le sens du choc (chômage le plus haut, emploi le plus bas) ; p = rang ÷ 21. M'diq et Martil sont classées chacune face aux 20 donneuses seulement.
- **Lecture fixée d'avance :**
  - **Fnideq 1ʳᵉ sur 21 pour le chômage (p = 0,048) :** en 2024, son chômage est le plus élevé des villes côtières comparables. Avec D62, cela concorde avec un choc sur l'emploi ;
  - **sinon :** le chômage de Fnideq en 2024 n'est pas exceptionnel parmi les villes côtières.
  - **Limite, dite d'avance :** un niveau de 2024 peut tenir à des différences anciennes, antérieures au choc. Seule l'évolution (D62, région TTA) parle du choc ; D64 dit si le niveau atteint est hors norme.
- **Fichiers prévus :** `src/collect/rgph2024_national.py` → `data/raw/hcp/rgph2024_indicateurs_royaume.xlsx` ; `src/causal/chomage_2024.py` → `reports/tables/chomage_2024_communes.csv`.

- **Résultats** (calcul du 01/12/2026), 23 communes toutes trouvées par leur code géographique 2024.
  - **Chômage : Fnideq 34,5 %, 1ʳᵉ sur 21 (p = 0,048).** La donneuse la plus touchée, Azemmour, est à 25,8 % ; la médiane des donneuses à 17,6 %. M'diq (25,6 %) et Martil (25,4 %) sont 2ᵉˢ sur 21 (p = 0,095).
  - **Taux d'emploi : Fnideq 29,5 % des 15 ans et plus, le plus bas des 21 (p = 0,048)** ; médiane des donneuses 37,3 %. M'diq 2ᵉ (32,3 %), Martil 5ᵉ (35,1 %).
  - **Lecture fixée d'avance :** en 2024, le chômage de Fnideq est le plus élevé des villes côtières comparables, et de loin. Avec D62 (+16 points depuis 2014, 1ʳᵉ sur 12 dans la région), le choc sur l'emploi est établi. Un niveau seul ne date pas le choc : c'est D62 qui montre que l'écart s'est creusé depuis 2014.
  - **Fichiers :** `src/collect/rgph2024_national.py` → `data/raw/hcp/rgph2024_indicateurs_royaume.xlsx` ; `src/causal/chomage_2024.py` → `reports/tables/chomage_2024_communes.csv`.

## D65 (01/12/2026, Zakariae, tâche 24 de Mouad, H4) : manifestations et émeutes (ACLED) dans la préfecture de M'diq-Fnideq, règle fixée avant de voir les données

- **Pourquoi :** H4 cherche l'impact social du choc. Le chômage (D62, D64) le montre dans le marché du travail ; ACLED dit si la contestation sociale a augmenté de façon inhabituelle dans la préfecture après la fin des porteurs.
- **Données :** ACLED (Armed Conflict Location & Event Data), export du Maroc, tous types d'événements, du 1er janvier 2016 au dernier jour disponible, téléchargé par Zakariae avec son compte gratuit. Aucune donnée d'ACLED n'a été vue avant cette règle. **Les conditions d'ACLED interdisent de redistribuer la base brute :** le fichier reste dans `data/raw/acled/` (ignoré par Git) ; seuls les comptes agrégés sont publiés, avec la citation demandée par ACLED.
- **Événements comptés :** types « Protests » et « Riots ».
- **Unités :** les préfectures et provinces du Maroc (niveau `admin2` d'ACLED). Traitée : M'diq-Fnideq. Toutes les autres unités du pays servent de comparaison, sans sélection.
- **Périodes :** avant = janvier 2016 – septembre 2019 ; frontière fermée = octobre 2019 – mai 2022 (phases 2 et 3) ; après = juin 2022 – dernier mois (phase 4).
- **Statistique :** pour chaque unité et chaque période après le choc, g = ln(événements par mois + 0,5) − ln(événements par mois avant + 0,5). Rang de M'diq-Fnideq dans le sens d'une hausse ; p = rang ÷ (nombre d'unités + 1). Principale : phases 2 et 3 ; secondaire : phase 4.
- **Lecture fixée d'avance :**
  - **M'diq-Fnideq avec p ≤ 0,05 :** la contestation y augmente plus qu'ailleurs après la fin des porteurs ; l'impact social du choc se voit aussi dans la rue ;
  - **sinon :** pas de hausse inhabituelle détectable ; on le dira.
- **Limites, dites d'avance :** ACLED code d'après la presse (une manifestation non couverte n'existe pas) ; le Covid réduit les rassemblements en 2020-2021 partout ; peu d'événements par préfecture, d'où le + 0,5. La liste des événements de Fnideq, avec leur date et leur source de presse, sera donnée en description.
- **Fichiers prévus :** `src/causal/acled.py` → `reports/tables/acled_prefectures.csv`.

- **Amendement du 01/12/2026, avant tout téléchargement : non fait.** Avec le compte gratuit de Zakariae, l'outil d'export d'ACLED ne donne que des **données agrégées par semaine et par région** (`admin1`) ; les événements un par un, et donc les préfectures (`admin2`), demandent une licence payante (« Request access to event-level data »), et les options avancées du mode agrégé ne proposent pas de filtre par préfecture. À l'échelle de la région, le test ne mesure plus Fnideq : la région TTA mêle Tanger, Tétouan et Al Hoceima (et le Hirak du Rif de 2016-2017 gonfle sa période « avant ») ; avec 12 régions, p ne descend pas sous 1 ÷ 13 = 0,077. Aucune donnée n'est téléchargée ; aucun chiffre n'a été vu.

## D66 (01/12/2026, Zakariae, tâche 23 de Mouad, H2) : nuitées touristiques de la destination de Tétouan-M'diq, règle fixée avant de voir les données

- **Pourquoi :** H2 dit que M'diq et Martil, plus touristiques, sont moins touchées que Fnideq. Les nuitées des hôtels classés disent si le tourisme de la côte de Tétouan a tenu après la fin de la contrebande.
- **Données :** Observatoire du tourisme (tableau de bord, compte gratuit de Zakariae) : nuitées et arrivées mensuelles dans les établissements d'hébergement touristique classés (EHTC), par destination. Aucune donnée de l'Observatoire n'a été vue avant cette règle. **Le site réserve ses données à un usage d'analyse interne :** le fichier brut reste dans `data/raw/tourisme/` (ignoré par Git) ; seuls les écarts agrégés sont publiés, avec la source.
- **Unités :** traitée = la destination la plus fine qui contient la préfecture de M'diq-Fnideq (M'diq si elle est publiée seule, sinon Tétouan). Comparaison : toutes les autres destinations publiées, sans sélection.
- **Mesure :** nuitées mensuelles. Pour chaque destination, écart = moyenne de ln(nuitées du mois) − ln(moyenne des nuitées du même mois de 2016 à 2018), sur la phase 4 (juin 2022 au dernier mois). Les mois de 2020 à mai 2022 (Covid, frontière fermée) sont exclus.
- **Statistique :** rang de la destination traitée dans le sens d'une baisse ; p = rang ÷ (nombre de destinations + 1).
- **Lecture fixée d'avance :**
  - **p ≤ 0,05 :** le tourisme de la côte de Tétouan décroche lui aussi ; H2 (M'diq et Martil protégées par le tourisme) est affaiblie ;
  - **sinon :** le tourisme y tient comme ailleurs ; cela concorde avec H2. Si les données commencent après 2018, on prendra comme base les mois disponibles avant octobre 2019, et on le dira.
- **Limites, dites d'avance :** seuls les hôtels classés sont couverts (pas les locations de vacances, nombreuses à M'diq et Martil) ; la destination mêle probablement Tétouan et la côte.
- **Fichiers prévus :** `src/causal/tourisme.py` → `reports/tables/tourisme_destinations.csv`.

- **Amendement du 01/12/2026, après ouverture du tableau de bord, sans relever de chiffre : non fait.** Le tableau de bord de l'Observatoire (Power BI, onglet « Fréquentation EHTC ») ne filtre les nuitées que **par région** et par mois, pas par destination ni par préfecture ; seules les années 2019 et 2023 à 2026 y figurent, sans 2016-2018. La destination de Tétouan-M'diq n'est pas isolable et la base de la règle n'existe pas : le test ne peut pas être fait. Seuls les totaux nationaux affichés par défaut ont été vus ; aucune valeur régionale n'a été lue. Le site interdit en outre tout usage autre qu'interne.

## D67 (04/12/2026, Zakariae avec Claude Code, livrable) : une seule échelle pour l'ampleur, et des slides générées depuis les tables

- **Pourquoi :** le résumé du rapport annonce « 13 % à 18 % » d'écart d'activité, alors que sa section 5 et le README annoncent « 16 % à 35 % ». Vérifié dans les tables le 04/12/2026 : **ce n'est ni une faute de frappe ni une erreur de calcul**, et rien n'est à relancer. Les deux fourchettes mesurent deux périodes différentes, et le résumé ne dit pas laquelle :
  - **13 % à 18 %** = équivalent PIB de l'écart de lumière **depuis fin 2019** (−42,2 %), avec l'élasticité de Roberts (2021), 0,262 à 0,36 : −13,4 % à −17,9 % (`reports/tables/equivalent_pib.csv`, D29) ;
  - **16 % à 35 %** = activité **depuis la réouverture de mai 2022** : du bas de l'équivalent PIB de la phase 4 (−16,3 %, même table) au haut de l'indice de Kalman face aux villes côtières (−34,8 %, `sc_phases_kalman.csv`, D19).
  - La fourchette « −13 % à −20 % » de D29 couvre en plus les variantes de robustesse (jusqu'à −20,1 % sans la bande de 2 km, D22) ; elle reste juste.
- **Règle d'écriture, pour le rapport, les slides, le pitch, le tableau de bord et le récit 3D :** l'ampleur se dit toujours avec sa période, sur cette échelle :
  - **lumière :** −42 % depuis fin 2019 ; −49 % depuis la réouverture ;
  - **activité :** −13 % à −18 % depuis fin 2019 (équivalent PIB) ; −16 % à −35 % depuis la réouverture (équivalent PIB et Kalman).
  - **Résumé du rapport corrigé dans le PDF lui-même** (sa source n'est pas dans le dépôt) : la ligne devient « En activité, l'écart vaut 13 % à 18 % de moins que sa trajectoire depuis fin 2019, méthode Banque mondiale. » La ligne suivante donne déjà la période d'après la réouverture (Kalman, −22 % à −35 %). Le texte a été remplacé avec PyMuPDF, dans la police déjà incluse dans le PDF, sans toucher au reste de la page. Si le rapport est régénéré depuis sa source, il faudra y reporter cette phrase.
- **Slides :** `python -m src.viz.slides --pdf` écrit `reports/slides/slides_fnideq.html` puis `reports/slides_fnideq.pdf` (15 diapositives, 16:9). Comme le récit 3D (D61), aucun chiffre n'est écrit à la main : chacun est relu dans `reports/tables/` ou dans `recit.json`. Les dates de la chronologie reprennent celles du rapport (D5, D39).
  - **Écart d'arrondi signalé :** le rapport arrondit l'arrêt en juin 2026 à −42 % ; la table donne −41,47 %, donc −41 % dans les slides.
  - **Robustesse :** les slides ajoutent la variante sans Aïn Harrouda (−41 % depuis fin 2019, 2ᵉ au test bilatéral et 1ʳᵉ au test unilatéral sur 20, exploratoire, D15), parce que le jury demandera pourquoi la jumelle pèse 60 % sur une banlieue de Casablanca.
  - **Pourquoi un PDF en plus du récit 3D :** le récit demande un serveur local et une carte graphique (D61). Le PDF est le support déposé ; il s'ouvre partout et sert de secours le jour de la finale.

## D68 (05/12/2026, Zakariae avec Claude Code, pitch) : la jumelle fantôme, une convention d'affichage du contrôle synthétique

- **Pourquoi :** dans le récit 3D (D61), le contrôle synthétique passe par des graphiques 2D posés sur une maquette voilée, et le verdict affiche −49 % (depuis la réouverture) quand le rapport et les slides disent −42 % depuis fin 2019 (D67). Le brief du 04/12 propose une image unique : à côté de la vraie Fnideq qui s'éteint, une jumelle translucide continue de s'allumer comme les villes comparables.
- **Fichier :** `presentation/fantome.html`, une page à part. **`presentation/index.html` n'est pas modifié** : c'est un prototype, pour que l'équipe juge sur image ; l'intégration au récit reste le choix d'Adam.
- **Aucun chiffre nouveau, aucun calcul nouveau.** La page lit `presentation/donnees/recit/recit.json`, inchangé : trajectoires observée et synthétique par trimestre (`reports/tables/sc_trajectoires_elargi.csv`, D15), écart depuis 2019T4 (`reports/tables/halo_effets.csv`, −42,2 %), rang et p de Fnideq (`sc_placebos_elargi.csv`, 1ʳᵉ sur 21, p = 0,048).
- **Ce qui est montré :**
  - **la vraie ville :** comme en D59 et D61, chaque bâtiment brille à la radiance VIIRS annuelle mesurée de son pixel ;
  - **la jumelle :** les bâtiments de la commune de Fnideq (7 112), copiés et décalés de 4,6 km vers l'est, sur la mer. Chaque bâtiment y garde la lumière moyenne de son pixel de 2014 à 2018 (la base 100 de l'indice), multipliée par l'indice synthétique de l'année, divisé par 100. L'indice de l'année est la moyenne de ses trimestres ; d'une année à la suivante, la lumière suit une ligne droite, au même pas que la vraie ville (règle de D59) ;
  - **les rubans :** indices observé et synthétique, trimestre par trimestre ; la surface rouge entre eux commence en 2019T4 ;
  - **le chiffre :** −42 % depuis fin 2019, avec le rang et la p-valeur (D15, D67). Les valeurs au bout des rubans sont celles du trimestre affiché.
- **La jumelle est une convention d'affichage, pas une mesure.** Le contrôle synthétique estime un indice pour la commune entière, pas la lumière de chaque bâtiment : répartir cet indice selon la lumière de 2014-2018 est un choix de dessin. C'est écrit à l'écran (« sa jumelle : même ville, lumière des villes comparables », et la ligne de source).
- **Autres conventions d'affichage :** le décalage vers la mer, le sol de verre (relief mesuré de la commune, en transparence), la teinte blanc-bleu de la jumelle (réglée à la même luminance que l'orangé de la vraie ville), la lueur (bloom), qui accentue à l'œil l'écart entre une ville claire et une ville sombre. Les états intermédiaires des animations ne sont pas des données ; seules les valeurs au repos le sont (D61).
- **Trois temps, au clavier :** la jumelle sort de la vraie ville (2014) ; les deux brillent pareil jusqu'en 2019T3 ; après, elles s'écartent jusqu'en 2026T3 et le chiffre apparaît.
- **Lancement :** comme D61, `cd presentation`, `python -m http.server 8766`, puis `http://127.0.0.1:8766/fantome.html`. `?etape=2&fige=1` pose directement l'état final (captures).
- **Limites :** vérifié dans Chromium sans carte graphique (captures en 1920 × 1080), pas encore sur un vidéoprojecteur. M'diq et Martil ne sont pas montrées, pour ne pas brouiller le message (H2 est à nuancer). Sebta garde son bleu de D59, proche du blanc-bleu de la jumelle : à départager si la scène est retenue.

## D69 (05/12/2026, Zakariae avec Claude Code, pitch) : deux autres mises en image de la jumelle, le plafond de verre et le rideau

- **Pourquoi :** la jumelle fantôme (D68) plaît ; l'équipe veut comparer plusieurs images avant de choisir celle du pitch. Deux prototypes de plus, très différents, sur la même convention et les mêmes chiffres.
- **Fichiers :** `presentation/fantome_tours.html` et `presentation/fantome_rideau.html`, deux pages à part ; leur socle commun est dans `presentation/commun/` (`maquette.js` : données, maquette de nuit, bâtiments, étiquettes, caméra ; `habillage.css`). **`presentation/index.html` et `presentation/fantome.html` ne sont pas modifiés.**
- **Aucun chiffre nouveau, aucun calcul nouveau** : les deux pages lisent `presentation/donnees/recit/recit.json`, inchangé, comme D68. Chiffre affiché : −42 % depuis fin 2019, 1ʳᵉ sur 21, p = 0,048 (D15, D67).
- **Le plafond de verre (`fantome_tours.html`) :** une seule ville. Au-dessus de chacun des 155 pixels VIIRS éclairés de Fnideq, une tour :
  - le plein orangé monte jusqu'à la radiance mesurée de l'année (D59) ;
  - un plafond blanc-bleu est posé à la hauteur de la jumelle : lumière moyenne 2014-2018 du pixel × indice synthétique de l'année / 100 (convention de D68) ;
  - le rouge remplit le vide entre les deux, quand le plafond est plus haut.
  - Trois temps, comme D68 : 2014, puis 2019T3, puis 2026T3 avec le chiffre. La légende donne les indices observé et synthétique du trimestre affiché.
- **Le rideau (`fantome_rideau.html`) :** une seule ville, coupée par un rideau de lumière nord-sud. À l'ouest, chaque bâtiment brille à la radiance mesurée de 2026 ; à l'est, à la lumière de la jumelle de 2026 (même convention). Le rideau se déplace à la souris (glisser) ou balaie la ville tout seul au troisième temps.
- **À dire à l'oral, pour les deux :** le contrôle synthétique estime un indice pour la commune entière. La répartition par pixel ou par bâtiment est un choix de dessin (D68) : la hauteur d'un plafond ou l'éclat d'un quartier de la jumelle n'est pas une estimation locale. C'est écrit dans la ligne de source des deux pages.
- **L'image de 2026 n'est pas le −42 % :** en 2026T3, les indices sont 58 (observé) et 141 (jumelle), soit un écart plus grand que la moyenne depuis 2019T4. Les deux indices sont affichés à côté du chiffre pour que la différence se lise.
- **Autres conventions d'affichage :** tours de 8 m de haut par nW/cm²/sr, pied de tour égal à la moitié du pixel, bâtiments atténués sous les tours pour laisser lire les tours, hauteur et va-et-vient du rideau, lueur (bloom). Les états intermédiaires des animations ne sont pas des données (D61).
- **Les versions côte à côte :** `presentation/versions.html` est un sommaire qui ouvre le récit d'Adam (`index.html`, version de référence, inchangée) et les trois prototypes de la scène de la jumelle (A : `fantome.html`, B : `fantome_tours.html`, C : `fantome_rideau.html`). Ses vignettes sont dans `presentation/commun/apercus/` : trois captures des prototypes et le rendu `presentation/blender/rendu_2018.png` d'Adam, réduits. Le sommaire ne contient aucun chiffre.
- **Lancement :** comme D61, puis `http://127.0.0.1:8766/versions.html`. `?etape=2&fige=1` pose l'état final (captures).
- **Fluidité mesurée (05/12/2026, PC de Zakariae, Chrome 158, 1920 × 1080) :** les trois scènes tournent sans erreur de console, à environ 90 à 110 images par seconde sur la puce intégrée Intel Arc (pire seconde : 75) et à environ 240 sur la NVIDIA RTX 4070 (plafond de l'écran). Par défaut, Chrome rend sur la puce Intel ; pour la carte NVIDIA, le lancer avec `--force_high_performance_gpu`. Trois passes sur la NVIDIA ont eu des à-coups non reproduits (cause non établie) ; la passe Intel n'en a eu aucun.
- **Réglages après ce test, dans les trois pages :** lueur réduite (force 0,42 au lieu de 0,65, seuil 0,8), parce que le centre de la jumelle saturait au blanc ; ligne de source et aide clavier agrandies ; tours recadrées ; étiquettes du rideau écartées.
- **Limites :** pas encore vu sur un vidéoprojecteur. Ce sont trois prototypes concurrents : un seul devrait entrer dans le récit.

## D70 (05/12/2026, Adam Daoudi avec Claude Code, pitch) : la jumelle entre dans le récit 3D par des rubans, sans ville fantôme ; le grand chiffre devient −42 % depuis fin 2019

- **Pourquoi :** l'équipe garde le récit d'Adam (`presentation/index.html`, D61) comme fil du pitch. Des trois prototypes de la jumelle (D68, D69), Adam retient les informations, pas la ville fantôme : la copie translucide de Fnideq sur la mer est écartée pour l'instant, comme le plafond de verre et le rideau. Le verdict affichait −49 % (depuis la réouverture), quand le rapport et les slides disent −42 % depuis fin 2019 (D67).
- **Ce qui entre dans le récit, en deux scènes nouvelles avant le graphique de la jumelle (15 scènes → 17) :**
  - **« Une jumelle, sans le choc » :** de 2014T1 à 2019T3, deux rubans 3D posés au-dessus de la mer, à l'est de Fnideq, tracent trimestre par trimestre l'indice de lumière observé (orangé) et celui de la jumelle (bleu), base 100 = moyenne 2014-2018. Les bâtiments de la vraie ville suivent le même calendrier : radiance annuelle mesurée de leur pixel, en ligne droite d'une année à l'autre (D59, inchangé) ;
  - **« Le vide » :** de 2019T3 à 2026T3, la surface rouge entre les deux rubans commence en 2019T4 ; à la fin, le chiffre : −42 % de lumière face à la jumelle depuis fin 2019, 1ʳᵉ sur 21, p = 0,048 (D15, D67). Les valeurs du trimestre affiché sont au bout des rubans (en 2026T3 : 58 et 141, un écart plus grand que la moyenne, comme le note D69).
  - Le graphique 2D interactif de la jumelle reste, renommé « Commune par commune » (boutons Fnideq, M'diq, Martil).
- **Chiffre du verdict :** −42 % depuis fin 2019 en grand ; −49 % depuis la réouverture de 2022 en dessous, avec le rang et la p-valeur. Les barres par phase et leurs étiquettes ne changent pas. La carte H1 de la scène finale suit (−42 % depuis fin 2019, −49 % depuis la réouverture). C'est un chiffre déjà présenté dans le récit qui change de période de référence : le titre de la PR porte un `!`.
- **Aucun chiffre nouveau, aucun calcul nouveau :** tout est lu dans `presentation/donnees/recit/recit.json`, inchangé (`trajectoires` : `reports/tables/sc_trajectoires_elargi.csv` ; `chiffres.depuis_2019` : `reports/tables/halo_effets.csv`). Aucun nombre n'est écrit à la main dans la page.
- **Conventions d'affichage :** position, taille et couleur des rubans ; les rubans s'arrêtent au dernier trimestre atteint (pas de valeur entre deux trimestres) ; la lueur (bloom). Les états intermédiaires des animations ne sont pas des données (D61) : en entrant dans la scène, les lumières de la ville reviennent en 1,4 s à l'année de départ.
- **Vérifié :** captures 1920 × 1080 dans Chrome sans écran (protocole DevTools), en avançant et en revenant d'une scène ; console sans erreur. Pas encore vu sur un vidéoprojecteur.
- **Fichiers :** `presentation/index.html` seulement. `fantome.html`, `fantome_tours.html`, `fantome_rideau.html` et `versions.html` (D68, D69) ne sont pas modifiés.

## D71 (05/12/2026, Zakariae, pitch et tableau de bord) : cinq aides à la lecture, sans chiffre nouveau (niveau de confiance, limites en deux familles, « mesuré » ou « pour voir », grille mois × année, carte de la jumelle)

- **Pourquoi :** en regardant des récits de données comparables (un récit sur l'îlot de chaleur de Hong Kong, le site du jeu de données UHI-Bench, la page du projet Constellation), cinq procédés de présentation répondent à des questions qu'un jury pose : « est-ce une vraie donnée ? », « à quel point en êtes-vous sûrs ? », « qui est la jumelle ? ». On les reprend, sans rien changer aux résultats.
- **Aucun chiffre nouveau, aucun test nouveau.** Tout est lu dans les tables déjà publiées. Les slides gardent leurs 15 pages et leurs chiffres.
- **1. Niveau de confiance, en trois pastilles** (vue d'ensemble du tableau de bord ; slides 6, 9, 12 et 15) :
  - **Solide :** règle fixée avant le calcul, et constat qui ne dépend pas du choix de la mesure ;
  - **Fourchette :** la direction tient, l'ampleur dépend de la mesure ou des villes de comparaison ;
  - **Exploratoire :** variante ou test décidé après un premier résultat, et dit exploratoire dans sa décision.
  - Classement retenu, d'après le titre et le texte de chaque décision : solide pour la lumière face à la jumelle (D15), l'arrêt avant les LED (D32), la présence Ookla (D37), le radar (D35) et le chômage de 2024 face aux villes côtières (D64) ; fourchette pour l'activité fusionnée (D34), l'équivalent PIB (D29, D40) et les dépôts (D16, D27, D38) ; exploratoire pour Black Marble masqué (D33) et le chômage 2014-2024 (D62). Le libellé est écrit dans la pastille : la couleur ne porte pas seule le sens.
- **2. Limites en deux familles** (slide 13, page « Méthode et limites ») : « ce que le satellite ne voit pas » (LED, ampleur) et « ce que la méthode ne démontre pas » (Melilla ; chômage exploratoire sur la slide, contour de Haidara sur le tableau de bord), puis « ce qui n'a pas été fait » (scraping). Les phrases sont celles d'avant, rangées autrement.
- **3. « Mesuré » ou « pour voir »** (`fantome.html`, `fantome_tours.html`, `fantome_rideau.html`) : deux lignes fixes, en haut à droite, disent ce qui est mesuré (lumière de la vraie ville, indices, chiffre et rang) et ce qui n'est qu'une image (la jumelle répartie par bâtiment ou par pixel, convention de D68). **`presentation/index.html` n'est pas modifié** : le récit est celui d'Adam (D70) ; la même étiquette peut y entrer s'il le souhaite (bloc `#nature` de `commun/habillage.css`).
- **4. Grille mois × année** (page « Lumière mois par mois ») : une case par mois, de 2014-01 au dernier mois, pour la commune choisie et pour la médiane des 20 villes côtières de D15. C'est l'indice de D7, sans lissage. Deux teintes autour d'un gris neutre à 100 ; l'échelle est bornée à 40 et 160, la même des deux côtés ; la case d'octobre 2019 est entourée (D5). Description, pas test.
- **5. « Qui est la jumelle ? »** (page « Fnideq face à sa jumelle ») : les poids de la variante choisie (`reports/tables/sc_poids_*.csv`), en barres, et sur une carte pour les variantes aux 20 villes côtières. Disque en couleur : ville de la jumelle, surface proportionnelle au poids. Gris : ville de comparaison au poids nul. Cercle vide : Nador et Beni Ansar (D26), jamais donneuses.
  - **Fichier nouveau :** `data/processed/communes_centroides.csv`, un point par commune (centre du contour GADM, arrondi à 0,01 degré, environ 1 km), produit par `python -m src.viz.centroides_communes`. Les contours eux-mêmes restent hors du dépôt (licence GADM) ; un point par commune ne permet pas de les reconstituer.
  - **Fond de carte :** tuiles Carto servies par Streamlit, donc pas de carte hors ligne. La vue est fixe (ni zoom ni déplacement) et cadrée d'El Ouatia à Fnideq. **À vérifier par l'équipe avant le pitch :** le tracé des frontières sur ce fond de carte.
- **6. Quatre scènes dans le style du récit** (`presentation/grille.html`, `donneuses.html`, `confiance.html`, `limites.html`, scènes D à G du sommaire `versions.html`) : les idées 1, 2, 4 et 5 deviennent des pages du pitch, au même habillage que les prototypes de D68 et D69. Chacune pose une planche 2D sur la maquette de nuit voilée (bâtiments à la radiance mesurée, D59), en trois temps au clavier.
  - **Données :** `presentation/donnees/scenes/scenes.json`, produit par `python -m src.viz.pitch.scenes` à partir des tables (indice mensuel, poids de la jumelle, centres des communes) et des chiffres des slides (`src.viz.slides.chiffres()`, D67). Aucun chiffre n'est écrit dans les pages.
  - **« Chaque mois, une case » :** l'éclat de la case suit l'indice, borné à 40 et 160 (orangé pour Fnideq, blanc-bleu pour la médiane des 20 villes). La médiane n'est pas la jumelle : c'est écrit dans la ligne de source, et le chiffre affiché reste l'écart à la jumelle (D15).
  - **« Qui est la jumelle ? » :** pas de fond de carte ; les villes sont placées par leur longitude et leur latitude, et dessinent elles-mêmes le littoral. Surface des disques proportionnelle au poids, épaisseur des liens aussi ; position des étiquettes, échelle et courbure des liens sont des conventions d'affichage.
  - **Classement ajouté pour la scène « Ce qui est sûr, ce qui l'est moins » :** la date de la rupture (D24, règle fixée avant le calcul) est rangée en solide.
  - **`presentation/index.html` n'est pas modifié.**
- **Vérifié :** tableau de bord lancé en local (Streamlit 1.67), captures des quatre pages touchées dans Chromium sans écran, aucune exception ; slides régénérées (`python -m src.viz.slides`) et relues en image (6, 9, 12, 13, 15) ; les trois pages 3D et les quatre scènes ouvertes à chaque étape (`?etape=N&fige=1`), en 1600 × 900, console sans erreur. Pas vu sur un vidéoprojecteur.
- **Limites :** le classement en trois niveaux est un jugement de l'équipe, à relire par le garant de la méthode. Le PDF des slides (`reports/slides_fnideq.pdf`) est régénéré avec `python -m src.viz.slides --pdf` (15 pages).

## D72 (05/12/2026, Zakariae, pitch) : deux scènes sur la mesure, « L'instrument » et « De la lumière brute à l'indice », sans chiffre nouveau

- **Pourquoi :** un jury demande d'abord « d'où vient cette lumière ? » puis « qu'en avez-vous fait ? ». Deux pages du pitch y répondent, dans le style des scènes de D71. Le procédé vient du même récit sur l'îlot de chaleur de Hong Kong (une page « l'instrument », une page de couches empilées).
- **Aucun chiffre nouveau, aucun test nouveau.** Les deux pages lisent `presentation/donnees/scenes/scenes.json` (`python -m src.viz.pitch.scenes`, clés `instrument` et `filtres`). Aucun chiffre n'est écrit dans les pages.
- **Scène H, `presentation/instrument.html`, en trois temps :**
  - deux photographies de la NASA, dans le domaine public : le satellite NPP en salle blanche en 2011, et la Terre de nuit vue par son capteur VIIRS en 2012. Crédits et liens dans `presentation/commun/images/CREDITS.md` ; les images sont recadrées et réduites, sans autre retouche ;
  - quatre repères : passage vers 1 h 30 du matin et lancement fin 2011 (`docs/GUIDE_PROJET.md`), pixel d'environ 375 × 463 m (D21, D59), 153 mois de 2014-01 à 2026-09 et 161 pixels pour Fnideq (`data/raw/viirs/viirs_mensuel_communes.csv`, colonne `n_pix_total` arrondie) ;
  - les sources et les outils du projet, par leur nom : mesures (VIIRS mensuel D1, Black Marble D24, Sentinel-1 D35, Dynamic World D12, Bank Al-Maghrib D16, HCP D62, Ookla D37), calcul (Earth Engine, Python, pysyncon), restitution (Streamlit, three.js, Blender).
- **Scène I, `presentation/filtres.html`, en quatre couches empilées :**
  - **Données :** les pixels mesurés du dernier mois (2026-09) sur le nord de l'emprise de la maquette (latitude ≥ 35,79 : Fnideq et Sebta), lus dans `data/raw/viirs/viirs_pixels_maquette.csv` (D59) ;
  - couche 1 : radiance `avg_rad` du mois (D1) ; couche 2 : nombre de nuits sans nuage `cf_cvg` (D1), et rappel de la règle des mois écartés (D2) ; couche 3 : pixels gardés par le masque de D2, ceux de Fnideq en clair ; couche 4 : pixels de Fnideq seuls, avec l'indice du mois (D7, `data/processed/indice_mensuel.csv`) ;
  - **Ce que l'on ne montre pas :** les pixels jamais éclairés. Le dépôt ne conserve que les pixels du masque : ils apparaissent comme des cases vides, dès la première couche. C'est écrit dans la ligne de source ;
  - **Constat lu dans les données, à dire à l'oral :** à Fnideq, `sol_brut` et `sol_masque` sont égaux tous les mois. Le masque n'y retire rien ; il compte pour d'autres communes ;
  - le premier filtre (nuits sans nuage) est fait par la NOAA dans son composite mensuel, pas par l'équipe : à dire à l'oral.
- **Conventions d'affichage :** inclinaison des couches ; teinte orangée pour la radiance (puissance 0,6, pour voir aussi les pixels faibles), bleutée pour les nuits ; cases aux proportions d'un pixel (375 × 463). Le choix du dernier mois est une règle simple, fixée sans regarder les valeurs.
- **Peu de texte, à la demande de l'équipe, dans les six scènes (D à I) :** une idée par étape. Dans les quatre scènes de D71, les définitions des trois niveaux, les phrases des limites et les renvois de décision sous chaque chiffre quittent l'écran : ils restent dans D71, dans le tableau de bord et dans les slides. Pour les deux scènes de cette décision : Chaque repère tient en un nombre, chaque couche en un nom, le récit en une phrase courte, la source en une ligne. Les explications de cette décision se disent à l'oral.
- **Sommaire :** `presentation/versions.html`, section « Deux scènes sur la mesure ». **`presentation/index.html` n'est pas modifié.**
- **Vérifié :** les deux pages ouvertes à chaque étape (`?etape=N&fige=1`) en 1600 × 900 dans Chromium sans écran, console sans erreur ; indice affiché (56) recalculé à la main : 2 526 / 4 487 × 100. Pas vu sur un vidéoprojecteur.
- **Limites :** septembre 2026 est après le passage aux LED de Fnideq (D20) : l'indice du mois affiché n'est pas le résultat du projet, qui reste l'écart à la jumelle (D15). La liste des outils est une présentation, pas un inventaire complet (`requirements.txt` fait foi).

## D73 (05/12/2026, Zakariae, pitch) : « Qui est la jumelle ? » et « Ce qui est sûr » refaites, sans cartes ni pastilles

- **Pourquoi :** relecture de l'équipe. La scène de la jumelle (villes placées sur le littoral, liens, anneaux) ne disait pas clairement ce qu'est la jumelle. La scène de confiance, en trois cartes à pastille, avait l'allure d'un tableau de bord générique.
- **Aucun chiffre nouveau.** Mêmes fichiers : `presentation/donnees/scenes/scenes.json` et `presentation/donnees/recit/recit.json`.
- **`presentation/donneuses.html`, la jumelle comme une recette, en trois temps :**
  - les 20 villes candidates de D15, écrites en toutes lettres ;
  - les villes du mélange et leur poids (`reports/tables/sc_poids_elargi.csv`), avec une barre partagée selon ces poids ; à côté, la courbe de Fnideq et celle de sa jumelle jusqu'au choc (indice trimestriel, `reports/tables/sc_trajectoires_elargi.csv`) : elles se suivent ;
  - les deux courbes jusqu'au dernier trimestre, l'écart en aplat, et le chiffre de D15.
  - **Retirés de cette scène :** la position des villes, les anneaux « témoin » et Melilla. Melilla reste dans la scène des limites ; le rang (1ʳᵉ sur 21) reste sous le chiffre.
- **`presentation/confiance.html`, le niveau de confiance porté par le dessin du chiffre :** chiffre plein pour « solide », segment sur un axe commun pour « en fourchette », chiffre en contour pour « exploratoire ». Le classement est celui de D71, inchangé.
  - **Convention d'affichage :** les trois fourchettes partagent un axe de baisse en %, pour montrer leur largeur. Elles ne portent pas sur la même période (équivalent PIB depuis fin 2019 ; dépôts, lumière et dépôts depuis la réouverture) : l'axe ne sert pas à les comparer entre elles. L'équivalent PIB, écrit « 13 à 18 % d'activité en moins » ailleurs, est placé en négatif.
- **Direction retenue pour l'habillage des scènes :** pas de cartes à coins ronds, pas de pastilles ; des filets fins, une composition asymétrique, et la donnée elle-même comme image. La palette et les caractères restent ceux du récit (D61). Les quatre autres scènes n'ont pas encore été reprises dans cette direction.
- **Vérifié :** les deux pages ouvertes à chaque étape (`?etape=N&fige=1`) en 1600 × 900, console sans erreur. Pas vu sur un vidéoprojecteur.

## D74 (05/12/2026, Zakariae, pitch) : une règle de style pour les six scènes, et un bas de page nu

- **Pourquoi :** l'équipe a retenu la direction de D73 pour toutes les scènes, et demandé de retirer le texte du bas de l'écran.
- **Règle, écrite dans `presentation/STYLE.md` :** pas de cartes à coins ronds, pas de pastilles, pas de petites majuscules espacées, pas de symétrie par défaut, pas de halo sur les chiffres ; des filets fins, une mise en page asymétrique, la donnée comme image. Elle vaut pour les scènes D à I ; le récit `presentation/index.html` garde son habillage (D61) et n'est pas modifié.
- **Ce qui change, sans chiffre nouveau :**
  - `grille.html` : cases sans arrondi ni lueur ; la grille de Fnideq domine, celle des villes comparables est plus petite ;
  - `limites.html` : trois rangs séparés par des filets (le satellite, la méthode, ce qui n'a pas été fait), au lieu de deux cartes ;
  - `instrument.html` : une grande photographie et une petite ; quatre repères en liste, séparés par des filets ; les sources et les outils en texte courant, sans pastilles ;
  - `filtres.html` : étiquettes des couches en italique ;
  - les six pages : titre courant en italique, chiffre rouge sans halo (`presentation/commun/scenes.css`).
- **Bas de page nu :** la ligne de source et le rappel des touches ne s'affichent plus dans les six scènes. Les sources restent dans l'en-tête de chaque page et dans les décisions D71 à D73 ; les touches restent au sommaire `versions.html`. **Conséquence à connaître :** à l'écran, une scène ne cite plus sa source ; c'est à l'orateur de la dire si on la demande.
- **Vérifié :** les six pages ouvertes à leur dernière étape en 1600 × 900, console sans erreur. Pas vu sur un vidéoprojecteur.

## D75 (06/12/2026, pitch) : une présentation principale, et les autres pages rangées en « concepts »

- **Pourquoi :** le 14 décembre, l'équipe déroule une seule présentation devant le jury, puis ouvre une simulation détaillée quand le jury demande d'expliquer une idée (le rideau, la jumelle, les filtres…).
- **Nouvelle page, `presentation/principal.html`.** C'est une nouvelle version du récit 3D. **`presentation/index.html` n'est pas modifié** : il reste au sommaire, parmi les concepts.
- **Sommaire, `presentation/versions.html` :** « Présentation principale » en haut, puis « Concepts » (la jumelle en trois images, lire le résultat, la mesure, la première version du récit).
- **Aucun chiffre nouveau, aucun test nouveau.** La page lit `donnees/recit/recit.json` et `donnees/scenes/scenes.json`. Deux grandeurs sont calculées à l'écran à partir de ces fichiers, pour l'image seulement :
  - la courbe « lumière de Fnideq, 2014 = 100 » : somme annuelle de la radiance des pixels de Fnideq de la maquette (D59), de 2014 à 2018 ;
  - les deux paliers de la scène « nuit par nuit » : moyenne des nuits valides de Black Marble avant et après la rupture de D24. Aucun pourcentage n'en est tiré.
- **22 scènes, dans l'ordre :** ouverture ; le territoire ; la lumière mesurée par satellite ; 2014-2018 ; octobre 2019 ; l'objectif et les défis ; nuit par nuit ; mars 2020 ; les deux zones d'activités ; l'instrument (scène H, D72) ; de la lumière brute à l'indice (scène I, D72) ; la construction de l'indice (D7) ; la recette de la jumelle (poids de D15) ; les rubans avant et après le choc (D70) ; les placebos ; le verdict ; la robustesse ; l'indice mensuel de Kalman ; le bilan ; limites et perspectives ; clôture.
- **Ce qui change à l'écran par rapport à `index.html` :**
  - plus de ligne de source ni de rappel des touches (comme D74) ; les sources restent dans le champ `source` de chaque scène, non affiché, et ici ;
  - le texte courant passe en Inter, les titres et les grands chiffres restent en Cormorant Garamond ; les étiquettes changent de couleur entre les scènes de jour et de nuit ;
  - le verdict n'affiche plus que le nom et le pourcentage de chaque commune ; le rang reste sous le grand chiffre, la p-valeur se dit à l'oral ;
  - la robustesse devient neuf barres avec un libellé en clair et la valeur au bout ;
  - « Commune par commune » et « Tout le littoral, pixel par pixel » ne sont pas reprises : elles restent dans `index.html`.
- **Conventions d'affichage et décors (aucun n'est une mesure) :**
  - *ville qui grandit* (scène 2014-2018) : la hauteur des bâtiments suit la lumière de leur pixel, rapportée à son maximum de 2014-2019. Ce ne sont pas des dates de construction ;
  - *chute des zones* : les bâtiments situés dans les contours de la ZAEF et de Haidara tombent à leur place. Le contour de Haidara reste en pointillé (non validé, D13) ;
  - *mur de fermeture*, *virus*, *ciel étoilé*, *balayage du satellite*, *éclair*, *frontière rouge*, *tour d'honneur* : décors. Les particules de virus sont dessinées dans la page, sans fichier externe ;
  - *épingles*, *étapes*, *compteur*, *courbe de lumière*, *avant / après* : mise en forme de valeurs déjà mesurées.
  - Chaque effet est repéré par le mot « EFFET » dans `principal.html`, pour le retirer seul.
- **Textes nouveaux, sans chiffre nouveau :** les quatre défis (recensement décennal, pas de PIB communal, activité informelle, Covid cinq mois après), le bilan (−42 % de D67 ; M'diq et Martil en phase 4, D15 ; chômage de D62 à D64 ; zones, D21 et D35), les limites (Roberts 2021, D29 ; LED, D32 ; Melilla, D26) et les perspectives (électricité à demander à la SRM ou à Amendis, D62 ; emploi déclaré par commune ; suivi mensuel).
- **Noms vérifiés :** les 20 donneuses affichées sont celles de `sc_poids_elargi.csv`. « El Ouatia » (province de Tan-Tan) est bien une donneuse de la règle élargie ; « Oualidia » appartient au premier groupe de 15 donneuses (D8) et n'apparaît donc pas dans ces scènes.
- **Vérifié :** les 22 scènes ouvertes à chaque étape (`?scene=N&etape=K&fige=1`) en 1600 × 900 dans Chromium sans écran, console sans erreur ; balayage, ville qui grandit et chute des zones regardés en mouvement. Pas vu sur un vidéoprojecteur.
- **Limite :** l'indice de Kalman affiche Fnideq près de 100 en fin de période alors que l'écart à la jumelle est de −42 % : un indice au-dessus de 100 peut encore être un retard (D34). À dire à l'oral, ou scène à ranger dans les concepts.

## D76 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : dans la maquette 3D, la mer est l'eau de Sentinel-2 reliée à la pleine mer, plus toute maille basse ; la maquette ne scintille plus

- **Pourquoi :** sur la maquette du récit (`presentation/index.html`, D58, D61), toute maille du relief à 0,6 m ou moins (Copernicus DEM, 40 m) était dessinée comme de la mer. Or la plaine humide de Smir derrière Restinga, des quartiers bas de Martil, le fleuve Martil et les plages sont des terres basses : sur l'image Sentinel-2 de la maquette, ce sont des prés, des champs, du sable et des rues. Ils passaient sous l'eau, avec des bâtiments à moitié noyés (signalé par Adam le 06/12/2026, captures comparées à Apple Plans). Et la terre à peine au-dessus de 0,6 m se trouvait à quelques décimètres de la surface de la mer : au loin, les deux se disputaient les mêmes pixels et la côte scintillait.
- **Règle :** une maille est de la mer si elle remplit trois conditions :
  - elle est basse au DEM (≤ 0,6 m, le seuil d'avant) ;
  - l'image Sentinel-2 de la maquette (`presentation/donnees/prefecture/sol.png`) y montre de l'eau : bleu plus fort que le rouge de 8 niveaux, luminosité moyenne sous 110 ;
  - elle est reliée, de proche en proche, à une maille d'eau du bord de la maquette (la pleine mer).
  - Une tache de terre basse de moins de 8 mailles (moins de 1,3 ha : bateau, écume) ne coupe pas la mer.
  - Toute autre maille est de la terre, posée à sa hauteur mesurée, au moins au niveau 0. La surface de la mer descend à 4 m sous ce niveau, ce qui laisse au moins 4 m entre la terre la plus basse et l'eau.
- **Effet :** 5 985 mailles (9,6 km²) qui étaient dessinées en mer redeviennent de la terre ; aucune maille ne devient de la mer. Le calcul est fait dans le navigateur, à partir des deux fichiers mesurés déjà chargés : `relief.bin` et `sol.png`, tous deux inchangés. Contrôle : la même règle écrite en Python sur les mêmes fichiers donne le même nombre de mailles de mer (153 137), affiché dans la console au chargement.
- **Écarté :** ajouter « très sombre » à la définition de l'eau, pour rendre aux canaux de Marina Smir et au fleuve Martil leur statut d'eau. L'essai ajoute surtout de l'eau ombrée au pied des falaises de la côte nord. Les canaux et le fleuve restent donc des terres basses ; leur couleur d'eau vient de l'image Sentinel-2 posée dessus.
- **Frontière avec Ceuta : tracé inchangé et vérifié.** La ligne vient des contours d'Overture Maps (Ceuta ES-CE et préfecture de M'diq-Fnideq, D58). Superposée à l'image Sentinel-2, elle suit la route de la clôture, de la plage d'El Tarajal à Benzú, sur la côte nord. Elle a le même tracé que la frontière d'Apple Plans. Seul son dessin change, pour être plus lisible : un trait violet bordé de clair, à la manière des frontières sur les cartes, au lieu du trait blanc bleuté ; l'étiquette « Frontière » passe au violet.
- **Rendu, sans effet sur les données :**
  - antialiasing ×4 dans la chaîne de post-traitement : avant, la lueur (bloom) rendait sans antialiasing, et les 48 386 bâtiments scintillaient quand la caméra bougeait ;
  - plan proche de la caméra à 100 m au lieu de 20 m, ce qui donne une profondeur environ 5 fois plus précise ;
  - le pincement du trackpad zoome la maquette, et non plus toute la page dans Safari. Il passe en exploration libre (L), et le zoom est lissé. Le pivot de l'exploration libre est le point de la maquette au centre de l'écran.
- **Vérifié :** captures avant et après, dans Chrome sans écran, à 1920 × 1080 et en Retina (×2) ; pincement simulé (molette + ctrl) ; console sans erreur. La part de pixels de la vue de jour qui changent fortement d'une image à l'autre passe de 0,72 % à 0,07 %. Le pincement propre à Safari (événements gesture) n'est vérifiable qu'à la main.
- **Reste :** les scripts Blender (`src/viz/pitch/blender_ville.py`, `blender_lumiere.py`) appliquent encore l'ancien seuil (`zz <= 0.6`) ; les fichiers `.blend` et les rendus qui en sortent gardent donc les zones noyées.

## D77 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : une épingle flottante sur chaque ville du récit 3D, posée au cœur du bâti

- **Pourquoi :** dans le récit 3D, les noms des villes étaient de petites capitales grises, visibles dans deux scènes seulement. Ils étaient posés au centre géométrique de chaque commune, qui tombe hors de la ville : M'diq à environ 5 km de la ville, dans les collines, et Martil à environ 3 km. Adam veut des villes repérables partout, à la manière des épingles des cartes.
- **Ce qui change :**
  - Quatre épingles : Fnideq, M'diq et Martil en rouge, Sebta en bleu, la couleur de Ceuta dans le récit. Chaque épingle a une tête qui flotte, une tige, un point au sol et le nom dans une pastille sombre, lisible de jour comme de nuit.
  - L'épingle de Fnideq, le sujet du récit, est un peu plus grande et porte une onde au sol.
  - Les anciens noms en petites capitales sont retirés ; l'étiquette « Frontière » et celles des zones d'activités restent.
- **Position, calculée et non écrite à la main :** le cœur du bâti de chaque ville. Le calcul se fait dans le navigateur, à partir des bâtiments déjà chargés (Overture, `presentation/donnees/recit/batiments.json`) :
  - on prend le carré de 750 m qui compte le plus de bâtiments dans la commune (à Ceuta, dans la zone Ceuta) ;
  - puis la moyenne des bâtiments à moins de 1,5 km de ce carré.
  - Contrôle en Python sur les mêmes fichiers : M'diq 35,682 N, 5,331 O ; Martil 35,624 N, 5,283 O ; Fnideq 35,840 N, 5,364 O ; Sebta 35,886 N, 5,334 O. Ces points tombent dans les villes.
- **Présentes dans toutes les scènes, avec quatre effacements :**
  - sur les barres de l'écart et de Kalman, les communes sont déjà nommées, leurs épingles s'effacent ;
  - sous les rubans de la jumelle, seule Fnideq reste ;
  - devant les barres nuit par nuit (Black Marble), aucune épingle ;
  - une épingle qui passerait sur le titre, le récit, le grand chiffre, un graphique, les cartes ou le voile s'efface, de même qu'une épingle qui ne tient pas entière à l'écran.
- **Convention d'affichage, pas une donnée :** l'épingle repère une ville ; elle ne mesure rien.

## D78 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : la présentation principale reçoit la maquette corrigée (D76) et les ancres des épingles (D77)

- **Pourquoi :** `presentation/principal.html` (D75) a sa propre copie du code 3D, reprise avant D76. Elle gardait donc la fausse mer (plaine de Smir, quartiers bas de Martil, plages), le scintillement, le zoom de toute la page au pincement dans Safari, et des épingles posées au centre géométrique des communes (M'diq à environ 5 km de la ville).
- **Ce qui est repris d'`index.html`, à l'identique :**
  - la règle de la mer de D76 (maille basse au DEM, eau sur Sentinel-2, reliée à la pleine mer) ; la console affiche le même compte que le récit : 153 137 mailles de mer ;
  - le rendu : MSAA ×4 dans l'EffectComposer et plan proche à 100 m ;
  - le pincement, qui zoome la maquette et non la page, avec un zoom lissé et un pivot posé sur la maquette ;
  - la frontière violette bordée de clair. Dans la scène du Covid, seul le trait violet passe au rouge, comme avant ;
  - les ancres de D77 (cœur du bâti) pour les épingles de Fnideq, M'diq, Martil et Sebta, et pour l'étiquette « Fnideq » des rubans.
- **Ce qui ne change pas :** les scènes, les textes et les chiffres ; l'allure des épingles de Zakariae (nom, tige, point, sans pastille, `presentation/STYLE.md`, D74). Seule la tige de l'épingle « Frontière » devient violette, comme le trait.
- **Vérifié :** captures avant / après (scènes du territoire et du Covid), console sans erreur, vérificateur.
- **Correctif (06/12/2026, avec D80) :** le portage de la PR #49 s'était arrêté au premier des quatre gestionnaires du zoom. Il manquait `gesturechange`, `gestureend` et `wheel` ; le pincement ne zoomait donc plus ni la page ni la maquette. Pire, la molette ne zoomait plus en exploration libre, puisque `controles.enableZoom = false` avait été repris. Les trois gestionnaires sont ajoutés ; le pincement simulé (Chrome sans fenêtre) zoome la maquette, jamais la page, et → reprend le récit.

## D79 (06/12/2026, pitch) : dans la présentation principale, les barres du verdict et de l'indice mensuel sont posées au cœur des villes

- **Pourquoi :** les épingles sont au cœur du bâti depuis D77 et D78, mais les barres des scènes « Le verdict » et « Un thermomètre mensuel » restaient au centre géométrique des communes, hors des villes (M'diq à environ 5 km).
- **Ce qui change, dans `presentation/principal.html` seulement :** les barres, leurs anneaux et leurs étiquettes prennent les ancres de D77 (`ANCRES`). Le calcul des ancres est déplacé plus haut dans le fichier, sans être modifié. Les deux vues sont recentrées pour garder Martil dans le cadre.
- **Aucun chiffre ne change.** `presentation/index.html` n'est pas modifié.
- **Vérifié :** les deux scènes ouvertes en 1600 × 900 dans Chromium sans écran, les trois communes dans le cadre, console sans erreur.

## D80 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : des maquettes détaillées de la ZAEF et de Haidara, faites dans Blender, pour la scène des zones d'activités

- **Pourquoi :** dans la scène « La réponse : deux zones d'activités » (`presentation/principal.html`), la caméra plonge sur chaque zone, mais de près la maquette générale est grossière (relief de 40 m, image Sentinel-2 de 15 m). Adam veut un modèle 3D des deux zones, fait dans Blender, à utiliser quand on se concentre sur elles.
- **Ce qui est fait :**
  - pour chaque zone, une maquette d'un carré de 1 600 m, au style « maquette d'architecte » : bâtiments blancs, sol clair avec courbes de niveau tous les 10 m (maîtresses tous les 50 m), routes grises, zone en vert, en pointillé pour Haidara (contour non validé, D13, D50) ;
  - `src/viz/pitch/zones_3d.py` prépare les couches à partir des fichiers du récit ; `src/viz/pitch/blender_zones.py` construit la maquette dans Blender. Le script rend une vue de dessus (Cycles, 0,78 m par pixel : sol, courbes, routes, emprise et ombre des bâtiments au soleil du récit), qui devient la texture du sol, puis exporte `presentation/donnees/zones3d/zaef.glb` et `haidara.glb` (2,3 Mo chacun) ;
  - dans la page, la maquette d'une zone apparaît à l'étape où la caméra plonge sur elle. Elle remplace la maquette générale dans un disque de 760 m, bordé d'un filet clair : le sol et les bâtiments de la maquette générale s'y effacent en fondu tramé. Les bâtiments de la zone tombent sur leur emprise en même temps que dans la maquette générale (chute de D75). Le contour pulsant de la zone s'efface, puisque la maquette le porte.
- **Données, toutes déjà dans le dépôt, rien d'inventé :**
  - relief : Copernicus DEM 2024 à 20 m, affiné à 8 m par spline cubique, puis lissé par une gaussienne de 16 m. Le DEM est un modèle de surface (arbres et toits compris), dont les bosses salissaient la maquette ; le lissage n'ajoute aucun détail ;
  - mer : règle de D76, recalculée en Python à l'identique, avec le même compte (153 137 mailles de 40 m) ;
  - bâtiments : empreintes Overture et hauteurs du récit (OSM, sinon GHSL 2018 brut, au moins 3 m : D59). Un bâtiment est « de la zone » si son centre est dans le contour : 14 à la ZAEF, 7 à Haidara ;
  - routes : segments Overture, avec une largeur fixée par classe (convention d'affichage).
- **Conventions d'affichage, pas des mesures :**
  - **Pente :** sur une pente, un bâtiment descend jusqu'au point le plus bas de son empreinte et monte à sa hauteur au-dessus du point le plus haut, comme sur une terrasse. Avant cette règle, posés sur leur point le plus bas, les entrepôts de la ZAEF étaient enterrés côté amont. Le récit, lui, pose chaque bâtiment sur l'altitude de son centre.
  - **Hauteur des entrepôts :** ceux de la ZAEF ne font que 3 à 4 m. Overture n'a pas de hauteur pour eux, et GHSL 2018 est antérieur à leur construction (2021-2022, D35, D44) ; ils prennent donc le minimum de 3 m de D59.
  - **Autres :** les couleurs, la largeur des routes, le soleil et la chute sont aussi des conventions.
- **Limite :** Haidara paraît presque vide parce qu'Overture n'y a que 7 empreintes ; les bâtiments plus récents que les images d'Overture manquent. C'est la donnée, pas un choix de la maquette.
- **Vérifié :** captures de la scène (vue d'ensemble, plongée sur chaque zone, transition), console sans erreur ; la scène suivante ne montre plus les maquettes.
- **Fichiers :** le chargeur glTF de three.js r160 (`GLTFLoader.js`, `BufferGeometryUtils.js`, licence MIT de `presentation/vendor/three/LICENSE`) est ajouté à `presentation/vendor/three/examples/jsm/`. Les couches intermédiaires (`data/raw/pitch/_zones3d/`) et les `.blend` ne sont pas versionnés ; deux commandes les refont (`docs/REPRODUIRE.md`, étape 45).
- **Remplacé pour la ZAEF par D81 :** les 14 empreintes blanches de 3 m y font place à une maquette détaillée. Haidara ne change pas.
- **Numéros :** sur la branche, cette décision et la suivante portaient les numéros D79 et D80. Elles deviennent D80 et D81 : `main` a reçu entre-temps le D79 de Zakariae (PR #50). Seuls les numéros changent.

## D81 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : une ZAEF détaillée, d'après le plan d'OpenStreetMap, la brochure de Tanger Med et les photos

- **Pourquoi :** Adam a fourni trois images de la ZAEF (une photo aérienne, une capture satellite d'Apple Plans, une photo de chantier prise par drone). Il demande une maquette « très détaillée et correcte », complétée par les sources du web et les cartes. Celle de D80 n'avait que 14 empreintes blanches de 3 m.
- **Sources :**
  - **Plan :** OpenStreetMap (contributeurs d'OpenStreetMap, licence ODbL), lu par l'API Overpass dans son état du 6 décembre 2026. La requête est datée, donc reproductible ; sa réponse est mise en cache dans `data/raw/pitch/_zones3d/osm_zaef.json`. On y prend les 7 blocs d'entrepôts (ways 1136596377 à 1136596383), le parking (1136596376) et les voies de service. Les empreintes des blocs, avec leurs redents, collent à l'image satellite. Elles totalisent environ 30 000 m², pour 28 000 m² d'entrepôts dans la brochure.
  - **Brochure :** Tanger Med, « Zone d'Activité Économique Fnideq : nouvelle offre logistique dédiée à la distribution régionale » (PDF du 19/04/2024), https://tangermed.ma/wp-content/uploads/2024/05/Brochure-ZAEF.pdf. Elle donne :
    - 76 entrepôts construits, soit 28 000 m² d'entrepôts ;
    - 10 ha en première phase ;
    - une hauteur libre de 6 m ;
    - la séparation des flux logistiques et des flux visiteurs ;
    - des Skydome et des murs coupe-feu entre entrepôts ;
    - des quais niveleurs et des portes sectionnelles.
  - **Nombre de bâtiments :** Bladi.net, « La zone économique de Fnideq avance », 28/04/2021, https://www.bladi.net/zone-economique-fnideq,82233.html, annonce « 33 entrepôts de 365 à 1 000 m², modulables en fonction des besoins des investisseurs ».
  - **76 entrepôts en première phase :**
    - Tanger Med, « Launch of the new Fnideq economic activity zone », 05/04/2022, https://www.tangermed.ma/en/launch-of-the-new-fnideq-economic-activity-zone/ ;
    - Le360 (Said Kadry), « La Zone d'activités économiques de Fnideq prend forme, pour contrer la contrebande à Bab Sebta », 30/05/2022, https://fr.le360.ma/economie/la-zone-dactivites-economiques-de-fnideq-prend-forme-pour-contrer-la-contrebande-a-bab-sebta-260950.
  - **Petits bâtiments :** les empreintes Overture (administration, loges), comme en D80.
  - **Images d'Adam :**
    - elles servent seulement à une lecture à l'œil : les couleurs, le nombre de bâtiments par bloc, les deux niveaux de l'administration, la place du portail. Rien n'en est copié dans la maquette ;
    - la capture satellite vient d'Apple Plans ;
    - la source de la photo aérienne et de la photo de chantier est à retrouver.
- **Ce que montre la maquette :**
  - **33 bâtiments.** Chaque bloc est coupé aux redents de son empreinte (les têtes de bloc), puis en travées égales : 6, 6, 5, 6, 6, 2 et 2 bâtiments, comptés sur la photo aérienne. Le total est celui de Bladi.net.
  - **Ouvertures :** 76 portes de quai côté voie centrale (flux logistiques) et 76 entrées vitrées avec auvent côté voies extérieures (flux visiteurs).
  - **Bâtiments :**
    - bardage bleu et blanc sur un socle de béton ;
    - toiture grise bordée d'un acrotère, avec 234 lanterneaux ;
    - murs coupe-feu qui dépassent du toit entre bâtiments voisins.
  - **Au sol :**
    - voies en enrobé, avec axe en tirets et lignes de rive ;
    - 51 passages piétons et 89 places de parking ;
    - cales jaunes devant les quais ;
    - pelouse à l'ouest, avec 44 palmiers.
  - **Équipements :**
    - 97 lampadaires ;
    - la clôture ;
    - l'administration (deux niveaux) et 6 petits bâtiments d'un niveau ;
    - l'auvent bleu du portail.
  - **Calque du sol :** une texture de 4 096 × 1 680 pixels, soit 0,18 m par pixel, fondue sur ses 15 derniers mètres. Le reste du carré garde la texture de D80 (0,78 m par pixel).
- **Conventions d'affichage, pas des mesures :**
  - **Lots :** le plan des 76 lots n'est pas publié. On en met 2 par travée courante, 3 par tête de bloc et 2 par bâtiment des petits blocs : 19 × 2 + 10 × 3 + 4 × 2 = 76, le compte de la brochure. La place des portes et des entrées découle de ce choix.
  - **Hauteurs :**
    - façade de 8,4 m et acrotère de 0,6 m, soit 9 m hors tout. C'est la hauteur libre de 6 m de la brochure, plus le quai (environ 1 m), la charpente et l'acrotère ;
    - aucune hauteur n'est mesurée. Open Buildings 2.5D Temporal est masqué sur la zone (tuile EPSG:32630), Overture n'en donne pas, et GHSL 2018 précède la construction ;
    - les entrepôts gardent leur vraie hauteur et sont posés sur le relief ×1,3.
  - **Plateforme :**
    - le site a été terrassé après le relevé du DEM. Son niveau suit le profil du DEM le long de l'axe de la zone : médiane par tranche de 10 m, lissée sur 30 m, de 68 à 88 m ;
    - chaque bâtiment est posé au niveau de son centre, d'où des gradins entre voisins ; les vraies terrasses ne sont pas mesurées ;
    - le relief rejoint le terrain naturel sur 32 m autour de la zone.
  - **Décor :**
    - couleurs prises sur les photos ;
    - écartement des lampadaires (36 m) et des palmiers (10 m) ;
    - clôture de 2,2 m ;
    - largeur des voies, de 6,5 à 9 m ;
    - auvent du portail de 40 × 6 m, placé à l'œil sur la capture satellite (position approximative).
- **Dans la page (`presentation/principal.html`) :**
  - les entrepôts tombent comme en D80 ;
  - la vue de l'étape ZAEF est rapprochée : 0,66 km, du sud-est, 32° au-dessus de l'horizon, la zone au-dessus et à droite du titre ;
  - la respiration de la caméra est réduite dans les vues de moins de 2 km. Sinon, elle déplacerait la vue rapprochée de 250 m ; les autres vues ne changent pas ;
  - en mode libre, la distance minimale passe de 0,8 à 0,4 km, pour pouvoir s'approcher des entrepôts.
- **Vérifié :**
  - le calcul donne 33 bâtiments, 76 portes et 76 entrées ;
  - captures des étapes ZAEF et Haidara, console sans erreur ;
  - gros plans rendus dans Blender, comparés aux photos.
- **Fichiers :**
  - `presentation/donnees/zones3d/zaef.glb` passe à 3,8 Mo ;
  - la première exécution de `zones_3d.py` demande un accès réseau (Overpass), puis lit le cache.

## D82 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : une zone industrielle de Haidara détaillée, mesurée sur Sentinel-2, complétée par OpenStreetMap

- **Pourquoi :** après la ZAEF (D81), Adam demande la même maquette pour Haidara : chercher des images et l'architecture de la zone sur le web, bien la délimiter avec les cartes, puis la construire en 3D. La maquette de D80 n'y montrait que des empreintes blanches dans un contour en pointillé.
- **Ce que dit la presse :**
  - **Annonce :** Le360 (Said Kadry), « Recyclage textile : bientôt une nouvelle Zone industrielle près de Fnideq », 19/12/2021, https://fr.le360.ma/economie/recyclage-textile-bientot-une-nouvelle-zone-industrielle-pres-de-fnideq-251549/. La zone couvre 15 ha au quartier Haidara, hors du périmètre urbain. Elle prévoit trois grandes unités pour le textile, que l'État construit et loue.
  - **Lancement des travaux :** MAP, reprise par La Vie éco, « Fnideq : lancement des travaux de la zone industrielle de Haidara », 24/12/2021, https://www.lavieeco.com/actualite-maroc/fnideq-lancement-des-travaux-de-la-zone-industrielle-de-haidara/. Le chantier comprend le terrassement, la voirie, l'eau, l'électricité, l'éclairage public et l'assainissement.
  - **Deuxième tranche :** L'Economiste, « Fnideq : 50 millions de DH pour la 2e tranche de la ZAI de Haidara », 03/04/2025, https://www.leconomiste.com/flash-infos/fnideq-50-millions-de-dh-pour-la-2e-tranche-de-la-zai-de-haidara. Elle annonce 27 unités de 180 à 300 m².
  - **État en décembre 2026 :** Hespress, « ورش صناعي ينتظر التمويل بالفنيدق », 03/12/2026, https://www.hespress.com/%d9%88%d8%b1%d8%b4-%d8%b5%d9%86%d8%a7%d8%b9%d9%8a-%d9%8a%d9%86%d8%aa%d8%b8%d8%b1-%d8%a7%d9%84%d8%aa%d9%85%d9%88%d9%8a%d9%84-%d8%a8%d8%a7%d9%84%d9%81%d9%86%d9%8a%d8%af%d9%82-1849380.html. Selon l'article, la viabilisation attend son financement et la zone ne fonctionne pas encore.
  - Aucune de ces sources ne publie de plan, de photo aérienne ni de hauteur des bâtiments.
- **Le plan vient de sources ouvertes seulement :**
  - **OpenStreetMap** (ODbL, état du 6 décembre 2026) a la gare routière (way 1223330255, étiqueté `building=yes`), ses voies de service, la route du sud-est, la voie latérale de l'autoroute et le pont. Il n'a ni les grands bâtiments ni la route de ceinture.
  - **Sentinel-2** (Copernicus, licence ouverte) donne le reste, par `src/collect/haidara_plan.py`. L'image est la médiane de 101 images de juin 2025 à novembre 2026, à moins de 10 % de nuages, lue sur sa grille native de 10 m.
  - **Overture** donne deux petits bâtiments.
  - **Google Maps** n'a servi qu'à des contrôles à l'œil. Aucune géométrie n'en est tirée, et le nom commercial qu'il affiche sur un bâtiment n'est pas repris.
  - **Gare routière :** OpenStreetMap ne dit pas ce qu'est ce bâtiment. Son usage est lu sur les libellés de Google Maps ; source ouverte ou de presse à trouver.
- **Mesure des toits :**
  - Une toiture de tôle grise a un spectre plat : le score −(B8 − B2) la sépare du béton, de l'enrobé, du sol nu et de la végétation.
  - Chaque toit est un rectangle orienté, ajusté sous le pixel : moindres carrés entre le score observé et la part de chaque pixel de 10 m que couvre le rectangle.
  - **Trois toits sont détectés**, ce qui concorde avec les « trois grandes unités » annoncées, sans que le lien soit confirmé :

    | Bâtiment | Dimensions | Surface |
    |---|---|---|
    | Nord-est | 75,7 × 38,0 m | 2 878 m² |
    | Centre | 72,6 × 54,0 m | 3 924 m² |
    | Sud-ouest | 80,4 × 60,5 m | 4 862 m² |

  - **Contrôle :** le même ajustement, appliqué au terrain de football voisin, retrouve le rectangle d'OpenStreetMap (way 1149227802) à 2,5 m près pour le centre, 2,8 m pour la longueur, 0,2 m pour la largeur et 1,3° pour l'angle. D'où la précision de 3 m retenue.
- **Mesure des voies :**
  - La route de ceinture (751 m) et la route diagonale (175 m) sont le plus court chemin sur une carte de coût « enrobé » au pas de 2 m, entre des nœuds d'OpenStreetMap et un point lu sur Sentinel-2, puis une spline lissante. Précision : environ 5 m.
  - **Une chaussée ne mord pas sur un bâtiment.** Le plus court chemin serre l'intérieur des virages et le lissage coupe les angles : la première version passait sur le coin du bâtiment du centre. L'axe est donc tenu à 7 m au moins des toits (demi-chaussée et accotement). Cette règle l'a déplacé de 2,9 m au plus ; il passe à 7,3 m du toit le plus proche.
- **Plateforme :**
  - C'est la surface fermée par la route de ceinture, la route du sud-est et la voie latérale de l'autoroute, close au sud-ouest à 10 m du dernier bâtiment. Elle fait **6,92 ha**.
  - C'est moins que les 15 ha annoncés et que les 15,3 ha de nouveau bâti d'Esri (D50). L'écart n'est pas expliqué : le reste peut être hors des voies, par exemple le terrassement nu au sud-ouest.
  - C'est un contour d'affichage, non validé (`validee = false`).
- **Ce que montre la maquette :**
  - les trois grands bâtiments, avec 16 portes de quai et 65 lanterneaux ;
  - la gare routière (deux niveaux, façade vitrée courbe, d'après son empreinte) et son parvis, avec 82 lignes de places ;
  - 2 petits bâtiments ;
  - 8 voies en enrobé, avec axe en tirets, lignes de rive et 13 passages piétons ;
  - 51 lampadaires et les clôtures des cours ;
  - la plateforme en terre nue ;
  - un calque du sol de 4 096 × 1 872 pixels, soit 0,14 m par pixel.
- **Conventions d'affichage, pas des mesures :**
  - **Hauteurs :** 9 m hors tout pour les grands bâtiments, comme à la ZAEF ; 8 m pour la gare ; 3,5 m pour les petits bâtiments. Aucune n'est mesurée.
  - **Niveaux :** le DEM (Copernicus GLO-30) date d'avant le terrassement, donc les niveaux réels ne sont pas connus.
    - La plateforme suit le profil du DEM le long de son axe, comme à la ZAEF. Elle rejoint le relief sur 60 m.
    - Les deux bâtiments voisins, dont la cour touche une voie, partagent un palier plat, voies comprises. Il est à 73,2 m, à mi-hauteur du profil sous eux.
    - Le bâtiment du nord-est, isolé, a une terrasse locale à 46,5 m, bordée d'un talus qui s'arrête avant les voies.
    - La gare suit la pente de son parvis, sur un socle de béton.
  - **Façades et toits :** bardage gris clair et lanterneaux en rangées. Sentinel-2 ne montre qu'un toit gris uniforme.
  - **Portes de quai :** une tous les 12 m, sur la façade la plus proche d'une voie parmi celles qui gardent 8 m de cour devant elles. La vraie place des portes n'est pas connue.
  - **Abords :** cours bétonnées de 10 m, clôture de 2,2 m, places de car de 4 × 12 m le long des voies de la gare.
  - **Voies :** largeurs de 6,5 à 9 m et marquage, comme à la ZAEF.
  - **Lampadaires :** un tous les 36 m. L'éclairage public fait partie de la viabilisation annoncée (MAP, 2021) ; sa pose n'est pas vérifiée.
- **Dans la page (`presentation/principal.html`) :**
  - la vue de l'étape Haidara est rapprochée : 0,6 km, du sud-est, 33° au-dessus de l'horizon, visée sur la plateforme mesurée, à environ 110 m du centre du contour de D13 ;
  - le contour pointillé de D13 s'efface quand la maquette apparaît, comme pour la ZAEF. Il continuait d'écrire dans le tampon de profondeur et trouait les toits : les contours des zones ne l'écrivent plus ;
  - la ligne de source de la scène cite D81 et D82 ;
  - **pose des bâtiments, pour les deux zones :** ils descendent de 300 m en 1,5 s, en ralentissant jusqu'au sol, et apparaissent en fondu sur le premier tiers. Avant, ils tombaient de 14 km avec rebonds, comme les bâtiments de la maquette générale (D75). Cette chute est faite pour la vue lointaine : dans la vue rapprochée, sur l'enregistrement d'écran d'Adam, ils traversaient le cadre en deux images, en ressortaient au rebond (3,5 km), puis revenaient. Cela remplace « les entrepôts tombent comme en D80 » de D81 ;
  - **préchauffage :** chaque maquette est dessinée quelques images dès son chargement, invisible, pour que ses shaders et ses textures soient prêts avant le plongeon. Sous Chrome sans écran, aucune image ne dépasse 17 ms pendant la transition, avant comme après ; l'effet sous Safari n'est pas mesuré.
- **Aucun résultat ne change.** Le contour de D13 et la vérification de D50 restent tels quels ; le plan de D82 ne sert qu'à l'affichage.
- **Vérifié :**
  - la ZAEF sort identique de `zones_3d.py`, au numéro de décision près dans sa ligne de source ; son `.glb` n'est pas refait ;
  - captures des étapes ZAEF et Haidara, console sans erreur ;
  - gros plans rendus dans Blender ;
  - plan superposé à l'image, à l'œil.
- **Fichiers :**
  - `data/processed/haidara_plan.geojson` (nouveau, dans le manifeste et le dictionnaire) ;
  - `presentation/donnees/zones3d/haidara.glb` passe à 3,0 Mo ;
  - `blender_zones.py` accepte le nom d'une zone après `--`, pour ne refaire qu'elle.

## D83 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : lisibilité de la présentation principale, couverture et graphique des nuits

- **Pourquoi :** après relecture de `presentation/principal.html`, Adam demande des tailles de texte identiques d'une scène à l'autre, une couverture, des noms de villes stables, une nuit moins noire, plus d'éclair blanc avant octobre 2019 et un graphique des nuits plus net. Aucun chiffre ni résultat ne change.
- **Une seule échelle de tailles**, en variables CSS, pour toutes les scènes :

  | Type de texte | Taille |
  |---|---|
  | Titre de scène, grands chiffres des planches | 34 à 74 px |
  | Chiffres clés | 28 à 52 px |
  | Sous-titres | 22 à 42 px |
  | Texte courant, noms des lieux et des séries | 18 à 27 px |
  | Axes, légendes, mentions | 15 à 21 px |

  - Plus aucun texte sous 15 px ; avant, certains faisaient 12 à 14 px.
  - Le compteur d'année, le grand chiffre de droite et le titre de la couverture gardent une taille à part.
  - Les polices restent Cormorant Garamond et Inter (D74).
- **Couverture (nouvelle scène 0) :**
  - la maquette vue du dessus, le nord à droite, remplit tout l'écran : selon la forme de la fenêtre, une bande est rognée au sud (le bord nord reste au bord de l'écran, Sebta est entière), ou à l'est et à l'ouest ; le titre du projet au centre, l'équipe en bas ;
  - la caméra y est immobile : sa respiration lente aurait montré le bord de la maquette, et faisait basculer l'image de 180° quand elle passait de l'autre côté de la verticale ;
  - trois emplacements de logo vides en haut : logos et mentions du concours à fournir ;
  - les numéros de scène de l'adresse (`?scene=N`) sont décalés d'un : la présentation compte 23 scènes.
- **Épingles :**
  - les noms sont blancs avec une ombre noire, de jour comme de nuit ; la tige garde sa couleur ;
  - les étiquettes sont posées au pixel entier, et seulement quand leur ancre a bougé d'un pixel. Avant, leur position fractionnaire changeait à chaque image avec la respiration de la caméra : le texte tremblait.
- **Nuit moins noire :** fond bleu profond, sol et mer éclaircis, bâtiments éteints en ardoise ombrée par la lune, brume réduite. Le relief et la côte restent lisibles ; les pixels éclairés gardent leur intensité. Modèle : la vue de nuit d'Apple Plans, fournie par Adam.
- **Éclair retiré :** l'éclair blanc à l'entrée de la scène « Octobre 2019 » est supprimé. La frontière passe toujours au rouge.
- **Graphique des nuits (« La nuit où tout bascule », D24) :**
  - les barres en 3D, vues en perspective, font place à un graphique en 2D posé sur la ville voilée ;
  - axe des valeurs gradué, en nW/cm²/sr : l'unité de la bande `DNB_BRDF_Corrected_NTL` du produit VNP46A2 (D24) ;
  - axe des dates avec un repère par semaine et le nom des mois ;
  - la rupture du 26 octobre 2019, son intervalle à 90 % (25 septembre – 12 décembre), la moyenne des nuits valides avant et après (33,1 et 25,8), et le nombre de nuits valides (71 sur 122) : tout est lu dans `recit.json` ;
  - la baisse en pourcentage entre les deux moyennes n'est pas affichée : ce serait un chiffre de plus, différent de l'écart à la jumelle (−42 %), qui reste le résultat ;
  - au survol, la date et la valeur de chaque nuit.
- **Vérifié :** les 23 scènes capturées à leur dernière étape en 1920 × 1080 (Chrome sans écran), console sans erreur, avant et après ; vérificateur.

## D84 (06/12/2026, Adam Daoudi avec Claude Code, pitch) : les filtres en quatre feuilles à plat, empilées, une par étape

> Dessin révisé le 07/12/2026 (D85) : couches découpées à la forme de Fnideq et de Sebta, sans cadre, une couleur par couche.

- **Pourquoi :** sur la planche « De la lumière brute à l'indice » de `presentation/principal.html` (D72), les quatre couches étaient des rectangles de pixels inclinés. On n'y reconnaissait pas Fnideq, et on ne voyait pas ce que chaque filtre retire. Adam demande des couches à plat, lisibles, empilées comme avant, qui montrent les étapes.
- **Ce qui ne change pas :** les quatre étapes, leurs données (septembre 2026) et l'indice (56). Aucun résultat ne change.
- **La place de chaque pixel :** `src/viz/pitch/scenes.py` ajoute à `scenes.json` la clé `filtres.coins`, les coins de la grille VIIRS (15 secondes d'arc) en mètres de la maquette : UTM 30N, même origine que `ville.py`.
  - Contrôle : le centre de chaque pixel tombe à moins de 0,6 m de sa position dans `recit.json`, calculée à part (`indicateurs.py`).
  - Le reste de `scenes.json` est identique après régénération.
- **Le dessin :** quatre feuilles à plat, empilées de haut en bas et inclinées, vues du sud-est comme les vues de Fnideq ; une feuille de plus à chaque étape, son nom et sa légende à droite.
  - Cadre : Fnideq et Sebta, 12,4 km d'ouest en est, toute la hauteur de la grille (1 089 cases).
  - Sur chaque feuille : le trait de côte (partage terre-mer de la maquette, D76). Ni contour de commune ni frontière, à la demande d'Adam : les noms « Fnideq » et « Sebta » sont épinglés sur la première feuille, et la dernière montre la commune par ses pixels.
  - Les pixels sont dessinés à la taille de l'écran : les joints entre pixels restent nets.
- **Ce que montre chaque feuille :**

  | Feuille | En couleur | En gris | Légende, lue dans les données |
  |---|---|---|---|
  | Lumière brute | la radiance de chaque pixel du dépôt | | taille d'un pixel |
  | Filtre 1, nuits sans nuage | le nombre de nuits claires (14 à 19) | un pixel sans nuit claire | aucun pixel écarté ce mois-ci |
  | Filtre 2, pixels allumés | la radiance des pixels gardés | case barrée : pixel jamais éclairé | 57 cases écartées sur 1 089 ; sans effet à Fnideq (`sol_brut` = `sol_masque`, D72) |
  | Filtre 3, Fnideq base 100 | les 155 pixels de Fnideq | tous les autres pixels | 2 526 ÷ 4 487 × 100 = 56 (D7) |

- **Limites, à dire à l'oral (déjà dans D72) :**
  - le dépôt ne conserve que les pixels du masque de D2. Les cases jamais éclairées sont donc vides dès la première feuille ; la troisième les barre, sans montrer leur radiance ;
  - le premier filtre est fait par la NOAA dans son composite mensuel, pas par l'équipe.
- **Conventions d'affichage, pas des mesures :** le cadre, l'inclinaison des feuilles, les couleurs (orangé pour la radiance, puissance 0,5 ; bleuté pour les nuits), la mer assombrie pour que la terre ressorte.
- **Versions écartées par Adam :** une pile de quatre couches en relief (trop loin d'une carte, on n'y lisait pas les étapes), puis quatre cartes côte à côte (il préfère l'empilement).
- **Limite :** la page `presentation/filtres.html` (D72) garde l'ancien dessin.
- **Vérifié :** la scène capturée en 1920 × 1080 et en 1440 × 900 (Chrome sans écran), étape par étape au clavier, console sans erreur ; vérificateur.

## D85 (07/12/2026, Adam Daoudi avec Claude Code, pitch) : retouches de la présentation principale après relecture

Quatre retouches demandées par Adam sur `presentation/principal.html`. Aucun chiffre ne change.

- **Couverture sans logos.** Les organisateurs du datathon ont indiqué à Adam qu'il ne faut pas de logos : les trois emplacements « logo à fournir » de D83 sont retirés. Le titre, le sous-titre et les noms restent.
- **Noms des villes.** Dans les vues de jour, l'ombre noire derrière les noms épinglés (Martil, M'diq, Fnideq, Sebta, Frontière) est renforcée, pour qu'ils se détachent du relief clair.
- **Planche « la question ».** Le voile sombre posé sur la maquette passe de 90 % à environ 50 % d'opacité sur cette planche seulement : la maquette de nuit se devine derrière le texte. La mention « la question » en haut est agrandie de 40 %. Les autres planches gardent leur voile.
- **« La nuit où tout bascule » revient sur la maquette.**
  - Le dessin d'avant D83 revient : une barre par nuit valide posée sur la mer de la maquette, qui monte nuit après nuit, avec la rupture et les deux paliers de moyenne. Le graphique gradué en 2D de D83 est retiré de la présentation, à la demande d'Adam.
  - Deux informations du graphique 2D sont reprises : la valeur de chaque moyenne (avant et après la rupture, en nW/cm²/sr) et le nombre de nuits valides.
  - Au survol d'une barre, une bulle donne la date de la nuit et sa radiance, comme sur le graphique 2D.
  - Mêmes données (`recit.json`, Black Marble, D24). La hauteur des barres est proportionnelle à la radiance ; il n'y a plus d'axe gradué, les valeurs se lisent dans les moyennes et au survol.
- **Planche « nos outils ».** Mise en page refaite sur une grille de quatre colonnes égales : les deux photos de la NASA à la même taille (4:3, sans recadrage), les quatre repères en carré avec le chiffre au-dessus de sa légende, et les outils alignés sur les mêmes colonnes. Le contenu ne change pas.
- **Planche des filtres : des couches à la forme de Fnideq et de Sebta, une couleur par couche** (révise le dessin de D84 ; les données et les quatre étapes ne changent pas).
  - Adam ne veut plus de feuilles rectangulaires, mais des silhouettes nettes, comme sur la page de référence (`hk-heat-island-story.vercel.app`).
  - Chaque couche est découpée à l'aire qui nous intéresse : la commune de Fnideq (contour GADM, déjà dans `recit.json`) et Sebta (la terre au nord-est de la frontière d'Overture Maps, D58), limitées à la terre par le partage terre-mer de la maquette (D76). Ni cadre ni trait de côte. À la demande d'Adam, la frontière entre Fnideq et Sebta est tracée en noir sur chaque couche.
  - Convention d'affichage : le satellite mesure aussi la mer et le reste du territoire ; ces pixels ne sont plus montrés. Un pixel à cheval sur la côte ou sur le contour est coupé. Ceux de Fnideq entrent tous dans l'indice, coupés ou non.
  - Plus de grille : les pixels ne sont plus séparés par des joints, et les teintes des trois premières couches sont lissées d'un pixel au suivant (interpolation bilinéaire à l'affichage). C'est un choix d'affichage : aucune valeur n'est recalculée, la mesure reste d'une valeur par pixel de 375 × 463 m. La dernière couche n'est pas lissée, l'appartenance à Fnideq étant un oui ou un non.
  - Une rampe de couleurs par couche : lumière brute du violet sombre au jaune pâle (la rampe « inferno » de la page de référence), nuits claires en bleu, pixels allumés en vert, indice de Fnideq en ambre sur la silhouette grise de Sebta.
  - Étiquettes allégées, à la couleur de leur couche : un nom et une ligne (le mois, « 14 à 19 nuits claires », le nombre de pixels écartés, « 56, base 100 »). La taille du pixel, la formule de l'indice et le nombre de pixels de Fnideq passent dans la ligne de source.
  - Dans cette aire, le filtre 2 n'écarte aucun pixel (« aucun pixel écarté ici »), ce que D72 disait déjà pour Fnideq. Le compte est calculé par la page sur les cases dont le centre est dans l'aire.
- **Vérifié** dans Chrome sans écran, à 1920 × 1080, sans erreur dans la console. Safari reste à vérifier.

## D86 (07/12/2026, Adam Daoudi avec Claude Code, livrable) : un rapport scientifique de 7 pages, à côté du rapport de 9 pages

- **Pourquoi :** le rapport du 01/12 (`reports/rapport_fnideq.pdf`) est écrit comme un article de presse, et sa source n'est pas dans le dépôt (D67). Le jury attend un rapport de 5 à 10 pages ; une version au format d'article scientifique (question, données, identification, résultats, limites) le rend plus facile à évaluer.
- **Fichiers :** source `reports/rapport/rapport_scientifique.tex`, PDF `reports/rapport_scientifique.pdf`. Compilation : `cd reports/rapport && pdflatex rapport_scientifique.tex`, deux fois (TeX Live, sans paquet supplémentaire). L'ancien rapport est gardé tel quel : l'équipe choisit lequel déposer.
- **Aucun chiffre nouveau :** chaque nombre est relu dans `reports/tables/` ou dans ce journal, et porte son numéro de décision en exposant. Un script a vérifié que chaque nombre du `.tex` se retrouve dans une table ou dans ce journal.
- **Échelle de l'ampleur de D67 :** lumière −42 % depuis 2019T4 et −49 % depuis la réouverture ; activité −13 % à −18 % depuis 2019T4 (équivalent PIB) et −16 % à −35 % depuis la réouverture.
- **Choix d'écriture :**
  - les équations de l'indice (D7), du contrôle synthétique (D8, D15), du test par permutation et de l'élasticité (D40) sont données ; le filtre de Kalman (D19) est décrit en une phrase ;
  - trois tableaux de résultats (phases, robustesse, ampleur) et deux figures déjà produites (`02_controle_synthetique_fnideq_elargi.png`, `12_rupture_quotidienne_fnideq.png`) ; aucune nouvelle figure ;
  - les variantes décidées après un premier résultat restent marquées *exploratoires* (Black Marble masqué, D33 ; sans Aïn Harrouda, D15 et D67 ; chômage 2014-2024, D62) ;
  - les analyses qui ne trouvent rien et ne changent pas la conclusion (NO₂, camions, pêche, Wikipédia, OSM, Meta RWI) ne sont pas reprises, faute de place ; elles restent dans ce journal et dans le rapport de 9 pages.
- **Contrôle de cohérence (08/12/2026) :** `python3 -m pytest tests/test_rapport_scientifique.py` recalcule chaque chiffre du rapport depuis `reports/tables/` (114 contrôles) et échoue si un nombre du texte n'est couvert par aucun contrôle. Il a trouvé et fait corriger :
  - Ro-Ro de Ceuta : −12,5 % en octobre 2019 (le texte arrondissait à 12 %), et **−23 % à −33 %** de novembre à février (le texte disait −24 %, comme D31, le README, CLAUDE.md et le rapport de 9 pages ; `sebta_port_glissements.csv` donne −23,4 % en décembre 2019). Ces autres documents ne sont pas modifiés ici ;
  - p = 0,237 au lieu de 0,24 pour les dépôts face aux 37 villes, pour garder trois décimales partout.
- **Relecture « jury » (08/12/2026) :** termes définis au premier usage (jumelle, donneuses, placebo, RMSPE, tests uni- et bilatéral, élasticité, Ro-Ro, MRE, GADM) ; l'élasticité de Roberts (13 à 18 %) et la nôtre (16 %) distinguées dans le résumé ; le Covid ne neutralise pas la fermeture de la frontière, propre à Fnideq ; hypothèses du contrôle synthétique dites ; l'argument de H3 s'appuie sur −28 % avant les LED ; la part de l'écart due à la croissance de la jumelle (+31 %) et celle due à Fnideq (−34 %) sont données ; « confirment le sens » au lieu de « la réalité » ; le suivi mensuel sert aux écarts durables (D30).
- **Vérification complète (08/12/2026) :** toutes les analyses du rapport ont été relancées dans une copie isolée du dépôt, sous macOS avec les versions de `requirements.txt` (`tests/relancer_analyses.sh`, `tests/comparer_tables.py`). 97 tables sur 190 sont identiques à l'octet ; les autres dépendent de l'optimiseur du contrôle synthétique et varient de quelques dixièmes de point (−42,0 % au lieu de −42,2 %), sans changer aucun rang ni aucune p-valeur des tests cités, hors la p-valeur de l'élasticité (0,015 → 0,016). Le rapport garde les tables versionnées. Détail dans `docs/VERIFICATION_RAPPORT.md`.
- **Relecture finale (08/12/2026) :** le rapport scientifique devient le rapport final et passe à 8 pages. Aucun chiffre n'était faux ; les corrections disent ce que le texte taisait ou affirmait trop fort, avec des chiffres déjà dans les tables :
  - **robustesse :** le tableau 3 reçoit les deux tests fixés d'avance où Fnideq n'est pas 1ʳᵉ aux deux tests, l'arrêt en 2020T1 (2ᵉ et 1ʳᵉ, D32) et Black Marble non masqué (5ᵉ et 2ᵉ sur 16, D18) ; « le rang 1 tient dans sept des neuf contrôles fixés à l'avance » ;
  - **ampleur :** les rangs bilatéraux de l'indice fusionné et des dépôts sont donnés (D11 : toujours les deux tests) ; « 13 à 18 % » sépare deux élasticités et n'est pas un intervalle de confiance, qui va de 5 à 26 % avec l'incertitude de D40 ; la limite de D29 (extrapolation) est écrite ; les dépôts des résidents (D47) ne se comparent pas ligne à ligne aux dépôts totaux ;
  - **date :** « à l'automne 2019 », estimation centrale le 26 octobre, intervalle de onze semaines, saut de −9 % ; plus de « au jour près » ;
  - **H3 :** « n'est pas confirmée telle qu'énoncée », l'écart se creuse (−29 %, puis −49 %, et −36 % avant les LED documentées). les slides prennent la même formulation (slide 11), « 17 mai 2022 » (slide 2) et −12,5 % pour le Ro-Ro d'octobre 2019 (slide 7) ;
  - **H4 :** la population stagne quand la médiane des donneuses gagne 42 % ; les actifs occupés reculent de 32 % (la moyenne de comparaison de D62 est tirée par Gueznaia) ;
  - **limites ajoutées :** faux choc de 2017T4 non nul pour l'indice fusionné et les dépôts (D16, D19, D34), Tétouan qui baisse autant que Fnideq et opération Marhaba (Points ouverts), « LED documenté » partout ;
  - **forme :** « Tableau » au lieu de « Table », légende de la figure 2, sources ajoutées au tableau 1 (établissements de 2023, Sentinel-2), référence Kyba et al. (2017), adresses des références de presse, métadonnées du PDF ;
  - **résumé et conclusion :** le chômage du recensement est présenté comme la deuxième mesure, officielle et indépendante de la lumière, à côté des −42 % : 18,2 % en 2014, 34,5 % en 2024, niveau de 2024 le plus haut des 21 villes (rang 1 sur 21, p = 0,048, D64). Le texte précise que ce rang porte sur le niveau de 2024, pas sur l'évolution (D62, exploratoire). Aucun chiffre nouveau ; le rapport reste à 8 pages et le test passe à 140 contrôles ;
  - le test du rapport suit : 137 contrôles, puis 140 avec le point précédent. Le README et les slides renvoient au rapport final (`src/viz/slides.py`, HTML et PDF régénérés ; hors ces trois retouches et les deux renvois, le HTML régénéré est identique au précédent).
- **Ce qui ne change pas :** aucun résultat.

## D87 (08/12/2026, Zakariae, livrable) : trois ajouts au rapport après une relecture externe (exploratoire)

- **Pourquoi :** un enseignant a relu le rapport, les slides et le journal. Trois remarques : (1) comment l'erreur de la jumelle avant le choc est-elle calculée, et la jumelle est-elle testée sur des trimestres qu'elle n'a pas vus ; (2) les villes de la jumelle sont-elles vraiment comparables, ou l'une d'elles a-t-elle connu un choc propre après 2019 (variable omise) ; (3) peut-on borner l'effet des LED avec un chiffre publié.
- **Statut : exploratoire.** Tout est décidé après avoir vu les résultats de D15. Aucune règle n'a été fixée avant le calcul ; le rapport le dit à chaque ajout. Aucun résultat déjà présenté ne change.
- **Fichiers :** `scripts/remarques_prof.py` (retiré du dépôt le 08/12/2026, lisible dans l'historique Git au commit 6543535 ; réutilise `src.causal.controle_synthetique` sans le modifier) → `reports/tables/remarques_prof/*.csv` ; `python -m src.viz.validation_hors_echantillon` → figure `26_validation_hors_echantillon_fnideq.png`.
- **1. Validation hors échantillon.** Les 4,3 points du rapport sont une erreur en échantillon : `rmspe` la calcule sur les trimestres qui ont servi à l'ajustement (2014T1-2019T3). Le faux choc de 2017T4 (D8, D15) est déjà un test hors échantillon : les poids sont réajustés sur 2014T1-2017T3, puis la jumelle prédit 2017T4-2019T3. On le détaille et on ajoute une coupure en 2017T1.

  | | Coupure 2017T4 | Coupure 2017T1 |
  |---|---|---|
  | Poids | Aïn Harrouda 0,63 ; Essaouira 0,20 ; Dar Bouazza 0,16 | Aïn Harrouda 0,58 ; Essaouira 0,23 ; Gueznaia 0,16 ; Ain Attig 0,03 |
  | RMSPE à l'ajustement | 4,72 | 4,79 |
  | RMSPE hors échantillon | 4,42 | 3,87 |
  | Écart moyen hors échantillon | −1,8 point (−1,7 %) | −0,9 point (−0,9 %) |
  | RMSPE hors échantillon médian des 20 placebos | 10,3 | 9,2 |
  | Rang de Fnideq pour cette erreur (1 = la plus grande) | 20ᵉ sur 21 | 21ᵉ sur 21 |
  | Mêmes poids prolongés après le choc, écart depuis 2019T4 | −43,2 % | −42,9 % |

  - **Réserve :** les quatre derniers trimestres d'avant le choc (2018T4-2019T3) sont tous sous la jumelle, de −1,5 à −8,7 points.
- **2. Composition de la jumelle : 30 combinaisons** (`combinaisons_jumelle.csv`). Référence ; chacune des 20 donneuses retirée tour à tour ; les trois villes de la jumelle retirées par paires, puis toutes les trois ; les cinq villes de la périphérie de Casablanca retirées ensemble (Aïn Harrouda, Dar Bouazza, Bouznika, El Mansouria, Sidi Rahal Chatai ; province lue dans le code HCP de 2014) ; moyenne simple et médiane des 20 villes ; Fnideq face à son seul passé (niveau moyen 2014T1-2019T3, puis quatre derniers trimestres).
  - **L'ampleur tient :** avec une jumelle, l'écart depuis 2019T4 va de −41,0 % (sans Aïn Harrouda ; sans la périphérie de Casablanca) à −48,7 % (sans Aïn Harrouda ni Essaouira). Sans jumelle : −29,3 %, un plancher, car la hausse commune aux autres villes n'est pas retirée.
  - **Le test unilatéral tient partout :** Fnideq est 1ʳᵉ dans les 30 combinaisons, sur toute la période et jusqu'en 2022T3.
  - **Le test bilatéral est fragile :** Fnideq n'est pas 1ʳᵉ dans 7 combinaisons sur 30. Elle est 2ᵉ sans Aïn Harrouda (déjà en D15), sans les trois villes de la jumelle, avec la moyenne simple, et face à ses quatre derniers trimestres ; 3ᵉ sans Aïn Harrouda ni Gueznaia et avec la médiane ; 5ᵉ face à son niveau moyen d'avant. Des villes en hausse passent devant.
  - **Sans la périphérie de Casablanca :** −41,0 %, 1ʳᵉ sur 16 aux deux tests (p = 0,0625, le minimum avec 15 donneuses).
  - **Aïn Harrouda et l'éco-cité Zenata.** Sources ouvertes et lues le 08/12/2026 :
    - Construction21, fiche « Eco-Cité Zenata » (modifiée le 27/07/2016), https://www.construction21.org/city/ma/eco-cite-zenata-en.html : un projet de 1 830 ha situé dans la commune d'Aïn Harrouda ;
    - Médias24, « Eco-cité de Zenata : la vente des premiers appartements démarre », 18/07/2019, https://medias24.com/2019/07/18/eco-cite-de-zenata-la-vente-des-premiers-appartements-demarre/ : 10 milliards de dirhams investis sur les 23 prévus, et la vente des premiers logements lancée en juillet 2019.
    - La lumière d'Aïn Harrouda accélère après 2019 : +2,0 % par an avant, +5,8 % après, 4ᵉ accélération des 20 villes (`croissance_avant_apres.csv`). Sa hausse de niveau (+32 %) est au milieu des 20 villes (rang 10). Le lien avec Zenata est une hypothèse, pas un résultat : aucune donnée ne sépare l'éco-cité du reste de la commune.
- **3. Borne LED** (`borne_led.csv`). Source ouverte et lue le 08/12/2026 : Barentine et al. (2018), « Skyglow changes over Tucson, Arizona, resulting from a municipal LED street lighting conversion », *Journal of Quantitative Spectroscopy and Radiative Transfer* 212, 10-23, arXiv 1802.03474. Les auteurs écrivent que le capteur VIIRS-DNB sous-estime la lumière des LED blanches de l'éclairage public d'un facteur d'environ 1,16, et que l'éclairage public faisait 56 % des lumens installés de Tucson avant la conversion.
  - **Calcul :** l'indice de Fnideq est multiplié, à partir de 2022T4 (premier trimestre après les LED documentées, D20), par 1 / (1 − s × (1 − 1/1,16)), où s est la part de la lumière convertie. Rien n'est corrigé chez les donneuses, ce qui est défavorable au résultat. Écarts et rangs sont recalculés avec la jumelle et les placebos de la référence.

  | Cas | Facteur | Depuis 2022T2 | Depuis 2019T4 | Rangs sur 21 |
  |---|---|---|---|---|
  | Sans correction (D15) | 1 | −49,2 % | −42,2 % | 1 et 1 |
  | s = 56 % (éclairage public de Tucson) | 1,084 | −45,5 % | −39,7 % | 1 et 1 |
  | s = 100 % (toute la lumière) | 1,16 | −42,1 % | −37,3 % | 2 et 1 |
  | Borne interne : toute la baisse de 2022 à 2023 attribuée aux LED | 1,09 | −45,2 % | −39,5 % | 1 et 1 |

  - **Borne interne :** la lumière de Fnideq ne baisse que de 8 % entre 2022 et 2023 (indice annuel de 73,1 à 67,1).
  - **Ce n'est pas une mesure :** la part de l'éclairage public dans la lumière de Fnideq n'est pas connue, et le facteur corrige la sensibilité du capteur, pas une éventuelle baisse de la puissance installée (à Tucson, les lumens installés ont aussi été réduits).
- **Sensibilité numérique constatée :** les poids dépendent un peu du nombre de fils de calcul de la bibliothèque d'algèbre. Avec un seul fil, la référence donne 0,566 / 0,264 / 0,170 et −41,7 % au lieu de 0,597 / 0,242 / 0,161 et −42,2 % ; sur les 30 combinaisons, l'écart depuis 2019T4 bouge d'au plus 0,7 point, et un seul rang change (sans les trois villes de la jumelle : 1ʳᵉ au lieu de 2ᵉ au test bilatéral). C'est du même ordre que la relance sous macOS (D86). Les résultats cités sont ceux du réglage qui retrouve les tables du dépôt ; l'autre jeu est dans `reports/tables/remarques_prof/variante_blas_1_fil/`.
- **Dans le rapport** (`reports/rapport/rapport_scientifique.tex`, 10 pages au lieu de 8) : la phrase sur le placebo dans le temps (section 3) ; « erreur en échantillon », un paragraphe et la figure 2 (section 4.1) ; un paragraphe « Borne LED », une ligne au tableau 3, un paragraphe et le tableau 4 « Combinaisons de jumelle » (section 4.3) ; les limites « LED » et « Composition de la jumelle » (section 5) ; trois références. `tests/test_rapport_scientifique.py` contrôle les nouveaux chiffres depuis les tables.
- **Ce qui ne change pas :** aucun résultat de D15 à D86. Les slides ne sont pas modifiées.

## Points ouverts

- **Halo de Sebta :** les pixels VIIRS font environ 460 m et la lumière « bave » sur 1 à 2 km. Les pixels de Fnideq proches de la frontière captent donc une partie de la lumière de Sebta.
  - Effet probable : un écart Fnideq-synthétique sous-estimé, donc un biais conservateur.
  - **Fait (D22) :** sans la bande de 2 km, Fnideq reste 1ʳᵉ sur 21 aux deux tests, avec un écart plus grand (−46 % contre −42 %). Le biais est bien conservateur.
- **Validation de l'indicateur :** faite avec la population et les ménages (D10). Reste à la refaire avec les actifs occupés et le chômage du RGPH par commune, pas encore récupérés.
- **Passage à l'éclairage LED (confusion possible) :** le capteur VIIRS DNB capte mal la lumière bleue des LED blanches (Kyba et al., 2017, *Science Advances*). Remplacer l'éclairage public au sodium par des LED fait donc baisser la radiance mesurée, même à activité égale.
  - Si les communes du nord ont changé leur éclairage public entre 2019 et 2025, une partie de la baisse observée viendrait de là.
  - **Fait (D20) :** les seuls passages aux LED documentés datent de novembre 2022 (Fnideq) et de juin 2023 (Martil), après la rupture de 2019. Rien n'est documenté pour M'diq.
  - **Bâti Dynamic World : fait (D21).** Pas de décrochage du bâti de Fnideq en 2019 (p = 0,10), mais une croissance un peu plus lente que celle des donneuses depuis 2017.
  - **Contrôle synthétique arrêté avant les LED : fait (D32).** Jusqu'en 2022T3, Fnideq reste 1ʳᵉ sur 21 aux deux tests (p = 0,048), avec un écart de −28 % au lieu de −42 %. Les LED ne peuvent toucher que l'ampleur d'après 2022.
- **Opération Marhaba (confusion propre à Fnideq, signalée par Adam) :** chaque été, les Marocains résidant à l'étranger transitent par Bab Sebta. Les étés 2020 et 2021, il n'y a eu aucun transit par Bab Sebta, puisque la frontière était fermée. Cela touche les étés de Fnideq, mais pas ceux des donneuses : à prendre en compte dans l'interprétation de la phase « frontière fermée ».
- **Tétouan baisse autant que les traitées.** Moyenne annuelle de `sol_masque`, base 100 = 2014-2018, calcul du 22/11/2026 :

  | | 2019 | 2022 | 2025 |
  |---|---|---|---|
  | Fnideq | 98 | 73 | 65 |
  | M'diq | 108 | 77 | 75 |
  | Martil | 106 | 80 | 80 |
  | Tétouan Al Azhar | 98 | 65 | 57 |
  | Tétouan Sidi Al Mandri | 120 | 75 | 73 |
  | Médiane des 15 donneuses | 115 | 124 | 140 |

  - Cela confirme qu'il faut exclure Tétouan des donneuses (D4).
  - Il faut ensuite trancher entre deux explications : un choc qui touche toute l'aire de Tétouan, ou un effet local comme les LED (point précédent).
- **Deux donneuses bruitées :**
  - Sidi Ifni : 24 mois s'écartent de plus de 50 % sous sa médiane mobile de 13 mois, surtout de mai à septembre. La cause n'est pas vérifiée.
  - Mehdia : 15 écarts de ce type ; la commune ne fait que 22 pixels.
  - À surveiller dans les poids du contrôle synthétique ; prévoir un test de robustesse sans elles.
