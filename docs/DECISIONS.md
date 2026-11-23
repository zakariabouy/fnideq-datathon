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
- **À sourcer avant le rapport :** le mois exact de la fermeture totale de la frontière (Covid). Il est provisoirement fixé à 2020-03 dans `src/config.py`.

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

## D9 (23/11/2026, Adam) : bâti mensuel par commune avec Dynamic World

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

## Points ouverts

- **Halo de Sebta :** les pixels VIIRS font environ 460 m et la lumière « bave » sur 1 à 2 km. Les pixels de Fnideq proches de la frontière captent donc une partie de la lumière de Sebta.
  - Effet probable : un écart Fnideq-synthétique sous-estimé, donc un biais conservateur.
  - Test prévu : retirer une bande tampon de 2 km autour de Sebta.
- **Validation de l'indicateur :** la comparer aux variations RGPH 2014→2024 (population, actifs occupés) commune par commune. C'est l'étape suivante, une fois les tables HCP récupérées.
- **Passage à l'éclairage LED (confusion possible) :** le capteur VIIRS DNB capte mal la lumière bleue des LED blanches (Kyba et al., 2017, *Science Advances*). Remplacer l'éclairage public au sodium par des LED fait donc baisser la radiance mesurée, même à activité égale.
  - Si les communes du nord ont changé leur éclairage public entre 2019 et 2025, une partie de la baisse observée viendrait de là.
  - **À faire :** chercher les programmes d'éclairage LED de Fnideq, M'diq, Martil et Tétouan, avec leurs dates, et croiser avec le bâti (GHSL) et Ookla, que la technologie d'éclairage n'affecte pas.
  - **Piste du catalogue d'Adam ([SOURCES_DONNEES.md](SOURCES_DONNEES.md)) :** Dynamic World donne une probabilité de bâti à 10 m à chaque passage de Sentinel-2, depuis mi-2015. On peut en tirer une série mensuelle du bâti par commune, indépendante de l'éclairage. Si le bâti ne décroche pas mais que la lumière décroche, la piste LED se renforce.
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
