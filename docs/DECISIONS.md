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

## Points ouverts

- **Halo de Sebta :** les pixels VIIRS font environ 460 m et la lumière « bave » sur 1 à 2 km. Les pixels de Fnideq proches de la frontière captent donc une partie de la lumière de Sebta.
  - Effet probable : un écart Fnideq-synthétique sous-estimé, donc un biais conservateur.
  - Test prévu : retirer une bande tampon de 2 km autour de Sebta.
- **Validation de l'indicateur :** la comparer aux variations RGPH 2014→2024 (population, actifs occupés) commune par commune. C'est l'étape suivante, une fois les tables HCP récupérées.
