# Guide du projet « Fnideq après la contrebande »

**À qui il s'adresse :** toute l'équipe (Zakariae, Adam, Mouad), et toute personne qui reprend le repo.
**Ce qu'il contient :** le projet expliqué de A à Z, simplement : le problème, la question, la méthode, les données, les outils, ce qui est fait, les premiers résultats et les limites.
**Mis à jour le :** 23/11/2026 au soir, après le contrôle synthétique, les données du HCP et la validation (DECISIONS.md, D8 à D11).

> **Guide provisoire.** Ce document décrit le projet tel qu'il est prévu au 23/11/2026. Il n'est pas figé. On le modifie quand :
> - le résultat d'une étape l'impose (par exemple, une validation RGPH décevante ou une confirmation de l'effet LED) ;
> - une nouvelle idée, une source de données ou une méthode est retenue en cours de route.
>
> Chaque changement de méthode est d'abord noté, daté et justifié, dans [DECISIONS.md](DECISIONS.md). Ce guide est ensuite mis à jour pour rester cohérent.

Pour relancer le code, voir le [README](../README.md). Le détail daté de chaque choix est dans [DECISIONS.md](DECISIONS.md).

---

## 0. Le projet en une phrase

On mesure, avec des images satellite des lumières la nuit, si l'économie de Fnideq, M'diq et Martil s'est effondrée après la fin de la contrebande avec Sebta en 2019. On la compare à des villes côtières marocaines qui n'ont pas subi ce choc.

---

## 1. Le problème : ce qui s'est passé à Fnideq

**La situation de départ.** Pendant des décennies, la région autour de Sebta (Ceuta) a vécu en grande partie d'une contrebande dite « vivrière ». Des milliers de porteurs, souvent des femmes, traversaient chaque jour le poste frontière de Bab Sebta (Tarajal) à pied. Ils rapportaient d'Espagne des ballots de marchandises (textile, alimentation, produits ménagers) revendus ensuite au Maroc. Autour de ce flux vivait toute une économie : commerces de gros à Fnideq, transport, entrepôts, cafés, logement.

**Le choc, en trois temps :**

| Date | Événement | Effet attendu |
|---|---|---|
| Octobre 2019 | Le Maroc ferme le passage des porteurs (Tarajal II, 9 octobre 2019). Fin de la contrebande. | Perte brutale de revenus |
| Mars 2020 | Covid : la frontière ferme complètement, pour les personnes aussi | Perte des travailleurs frontaliers et des visiteurs |
| Avril-mai 2022 | Ouverture de la zone d'activités économiques de Fnideq (environ 10 ha), puis réouverture de la frontière aux personnes, sans la contrebande | Début de reconversion ? |

La date d'octobre 2019 est sourcée dans [DECISIONS.md](DECISIONS.md) (D5). Le mois de la fermeture Covid (mars 2020) reste à sourcer.

**Pourquoi c'est un cas unique.** Peu de territoires au Maroc ont perdu d'un coup leur activité principale, qui était en plus informelle et invisible dans les statistiques. La seule situation comparable est celle de Nador avec Melilla. C'est pour cela qu'on l'exclut des comparaisons : elle a subi le même type de choc.

---

## 2. La question et pourquoi elle compte

**Question centrale :** six ans après, l'économie de ces communes s'est-elle reconvertie, ou a-t-elle durablement décroché par rapport à des communes comparables ?

**Les quatre hypothèses du dossier :**
- **H1, décrochage :** après 2019, Fnideq passe sous la trajectoire qu'elle aurait eue sans le choc.
- **H2, hétérogénéité :** Fnideq est la plus touchée. M'diq et Martil, plus touristiques, le sont moins.
- **H3, reconversion partielle :** la zone d'activités de 2022 n'a refermé qu'une partie de l'écart.
- **H4, impact social :** le choc se voit dans la pauvreté et l'emploi entre les recensements de 2014 et de 2024.

**Pourquoi le sujet est pertinent :**
1. **Il est invisible dans les moyennes.** La région Tanger-Tétouan-Al Hoceima croît fortement grâce à Tanger et Tanger Med. Un effondrement local à Fnideq disparaît dans la moyenne régionale. Le jury demande justement un constat qui va au-delà de la moyenne nationale.
2. **Les statistiques officielles sont trop lentes.** Le recensement (RGPH) n'a lieu que tous les 10 ans (2014, puis 2024). Entre les deux, on ne sait rien, commune par commune. Les lumières nocturnes, elles, donnent un chiffre chaque mois.
3. **Il sert à des décideurs.** La préfecture, le Conseil régional, le CRI, l'ANAPEC et le gestionnaire de la zone d'activités ont besoin de savoir si la reconversion marche, et où.
4. **Il colle aux critères du jury :**
   - une question précise ;
   - un croisement entre les données officielles du HCP et une source non conventionnelle (le satellite) ;
   - une utilité pour les décideurs ;
   - un travail reproductible.

---

## 3. L'idée centrale : mesurer l'économie depuis l'espace

### Pourquoi les lumières de nuit ?
Là où il y a de l'activité économique, il y a de l'éclairage :
- des rues éclairées ;
- des commerces ouverts le soir ;
- des logements habités ;
- des ports, des usines, des chantiers.

Quand l'activité baisse (commerces fermés, logements vides, moins de travaux), la lumière baisse aussi. C'est une idée connue en économie depuis Henderson, Storeygard et Weil (2012, *American Economic Review*), qui ont montré que les lumières suivent la croissance du PIB des pays. La Banque mondiale l'a appliquée au Maroc pendant le Covid (Roberts, 2021, WPS 9538).

### Le satellite et l'instrument
- Le satellite **Suomi NPP** (NASA/NOAA), lancé fin 2011, porte un capteur appelé **VIIRS**.
- Ce capteur a une bande spéciale, la **DNB** (*Day/Night Band*). Elle est assez sensible pour mesurer de faibles lumières la nuit.
- Le satellite passe au-dessus du Maroc vers 1 h 30 du matin, heure locale.
- Chaque **pixel** fait environ 460 m de côté. Il donne une **radiance**, c'est-à-dire une quantité de lumière émise, exprimée en nW/cm²/sr. Retenez simplement que plus la valeur est grande, plus c'est éclairé.

### Les composites mensuels
Une seule nuit est inutilisable : il peut y avoir des nuages, la lune, des incendies. La NOAA fabrique donc des **composites mensuels**. Pour chaque pixel, elle fait la moyenne de toutes les nuits sans nuage du mois. On utilise la version `VCMSLCFG`. Elle est corrigée de la *lumière parasite* (*stray light*), un défaut du capteur qui abîme les mois d'été à nos latitudes.

Chaque image mensuelle contient deux informations :
- `avg_rad` : la radiance moyenne du mois ;
- `cf_cvg` : le nombre de nuits sans nuage utilisées pour la calculer, qui indique la qualité de la mesure.

### Ce que les lumières ne mesurent PAS directement
La contrebande se faisait **le jour**, à pied : le satellite ne la voit pas. On mesure ses **conséquences indirectes**. Moins de revenus, c'est moins de commerces ouverts, moins de constructions, des gens qui partent. Il faut le dire clairement au jury.

---

## 4. Le vrai défi : prouver une cause

### Le problème fondamental
Supposons que la lumière de Fnideq baisse de 35 %. Est-ce à cause de la fin de la contrebande ? Peut-être pas :
- le Covid a pu faire baisser l'activité partout ;
- l'éclairage public a pu changer ;
- tout le Maroc a pu ralentir.

Ce qu'il faudrait vraiment savoir, c'est ce que serait devenue Fnideq **sans** le choc. C'est le **contrefactuel**. On ne l'observe jamais : il n'existe pas de second Fnideq sans fin de la contrebande. Toute la méthode sert à l'**estimer**.

### Méthode 1 : la différence-de-différences (DiD)
C'est une régression :

$$Y_{it} = \alpha_i + \lambda_t + \delta \cdot (\text{Traitée}_i \times \text{Post}_t) + \varepsilon_{it}$$

- $Y_{it}$ : la lumière de la commune $i$ au mois $t$.
- $\alpha_i$ : un effet fixe commune, qui capte qu'une ville est plus grande qu'une autre.
- $\lambda_t$ : un effet fixe mois, qui capte tout ce qui touche tout le monde en même temps, comme le Covid ou la conjoncture nationale.
- $\delta$ : **l'effet du choc**, c'est-à-dire de combien Fnideq a changé *en plus* des autres.
- **L'hypothèse clé est celle des tendances parallèles.** Sans le choc, Fnideq aurait évolué comme les donneuses. On la vérifie sur la période d'avant 2019.

### Méthode 2 : le contrôle synthétique, la méthode principale
Développée par Abadie et ses coauteurs (2003, 2010), c'est la méthode de référence quand **une seule unité** est traitée.

- **L'idée :** aucune ville ne ressemble parfaitement à Fnideq, mais une **combinaison pondérée** de villes peut la reproduire. Par exemple : 40 % de Larache, 30 % d'Assilah, 20 % de Skhirate et 10 % d'El Jadida. Cette moyenne pondérée, c'est la **« Fnideq synthétique »**.
- **En langage d'économètre :** c'est une régression MCO contrainte. On explique la série de Fnideq avant 2019 par les séries des 15 donneuses :
  - sans constante ;
  - avec des coefficients positifs ou nuls ;
  - des coefficients dont la somme fait 1.

  Ces coefficients sont les **poids**.
- **Comment on lit le résultat :**
  - **avant 2019**, la Fnideq synthétique doit coller à la vraie, ce qui prouve que la combinaison est bonne ;
  - **après 2019**, la synthétique montre ce qu'aurait fait Fnideq sans le choc ;
  - **l'écart entre la vraie et la synthétique, c'est l'effet estimé.**
- **Avantage sur la DiD :** on n'a pas besoin que les donneuses ressemblent une par une à Fnideq. C'est la combinaison qui doit lui ressembler.
- **Outil :** la librairie Python `pysyncon`.

### Les tests placebo : montrer que ce n'est pas le hasard
On a peu d'unités, donc pas d'écart-type classique. On fait des tests de falsification.

1. **Placebo dans l'espace (*in-space*).**
   - On fait semblant que chaque donneuse a été traitée en 2019 et on lui construit sa propre synthétique.
   - Les donneuses n'ont rien subi : leurs écarts devraient être petits.
   - Si l'écart de Fnideq est **le plus grand des 16**, c'est convaincant.
   - **La p-valeur est le rang de Fnideq divisé par 16.** Si Fnideq est première, p = 1/16 ≈ 0,06.
   - **Limite importante :** avec 15 donneuses, p ne peut pas descendre sous 0,06. Pour atteindre 0,05, il faudrait au moins 19 donneuses.

2. **Placebo dans le temps (*in-time*).**
   - On fait semblant que le choc a eu lieu en 2017, par exemple.
   - On ne devrait trouver aucun effet. Si on en trouve un, la méthode capte autre chose que le choc.

3. **Le ratio RMSPE post/pré.**
   - Le RMSPE est l'erreur moyenne entre la vraie série et la synthétique.
   - On divise l'erreur après 2019 par l'erreur avant. Un ratio élevé veut dire : très bon ajustement avant, gros écart après.
   - C'est la statistique utilisée pour classer Fnideq parmi les placebos.

### Les trois phases
On mesure l'écart séparément sur trois périodes :
1. **Fin de la contrebande avec la frontière ouverte** : octobre 2019 à février 2020. C'est l'effet « pur » de la contrebande, mais sur 5 mois seulement.
2. **Frontière fermée** : mars 2020 à avril 2022.
3. **Réouverture et zone d'activités** : à partir de mai 2022. Cette phase dit s'il y a rattrapage (H3).

### Pourquoi le Covid ne casse pas tout
Le Covid a touché **aussi** les donneuses, et la comparaison le retire. Une nuance quand même : il a pu toucher plus fort les villes touristiques. Les donneuses sont donc elles-mêmes côtières et touristiques.

---

## 5. Le plan, étape par étape

| Étape | Ce qu'on fait | Garant (rôles du dossier) | État au 23/11 |
|---|---|---|---|
| 1. Limites communales | Récupérer le contour de chaque commune | Adam | Fait (GADM) |
| 2. Extraction VIIRS | Somme des lumières par commune et par mois, 2014-2026 | Adam | Fait (3 519 lignes) |
| 3. Figure descriptive | Traitées contre donneuses | Zakariae | Fait |
| 4. Nettoyage | Désaisonnalisation STL, contrôle des valeurs aberrantes | Adam / Zakariae | En partie : saisonnalité retirée mois par mois (D7) ; STL à faire |
| 5. Validation | Comparer les lumières aux variations RGPH 2014→2024 | Mouad (tables HCP) / Zakariae | Fait : tables HCP (D9), validation partielle (D10) |
| 6. Inférence causale | Contrôle synthétique, DiD, placebos | Zakariae | Contrôle synthétique et placebos faits (D8, D11) ; DiD à faire |
| 7. Robustesse | Retrait du halo de Sebta, test sans les donneuses douteuses, vérification LED | Toute l'équipe | En cours : sans Oued Laou, sans Essaouira (D11) ; halo et LED à faire |
| 8. Sources complémentaires | Bâti (GHSL, Sentinel-2) ; Ookla, OSM, scraping | Adam ; Mouad | À faire |
| 9. Livrables | Tableau de bord Streamlit (Mouad), rapport et pitch (Zakariae), slides | Toute l'équipe | À faire |

**La STL**, à l'étape 4 : c'est une méthode qui découpe une série en trois parts :
- la **tendance**, qui est ce qui nous intéresse ;
- la **saisonnalité**, par exemple plus de lumière en été avec les touristes ;
- le **bruit**.

**La validation**, à l'étape 5, répond à cette question : si les lumières mesurent vraiment l'activité, les communes dont la lumière a le plus augmenté entre 2014 et 2024 doivent aussi être celles dont la population et l'emploi ont le plus augmenté selon le RGPH. Si ce n'est pas le cas, l'indicateur est suspect. C'est le point de vigilance de la Banque mondiale.

---

## 6. Les sources de données

Le catalogue complet, avec les liens, les identifiants Earth Engine, le statut de vérification et les priorités, est dans [SOURCES_DONNEES.md](SOURCES_DONNEES.md) (Adam, 23/11/2026). Les tableaux ci-dessous n'en sont qu'un résumé.

### Données officielles (HCP)

| Source | Ce qu'elle donne | Fréquence | Rôle |
|---|---|---|---|
| RGPH 2004, 2014, 2024 | Population, âge, activité, chômage, logement par commune | Tous les 10 ans | Valider l'indicateur, mesurer H4 |
| Cartographie de la pauvreté multidimensionnelle | Taux de pauvreté par commune | 2014 et 2024 | Impact social (H4) |
| Établissements économiques 2023/2024 | Nombre et type d'entreprises | Ponctuelle | Photographie actuelle |
| Comptes régionaux, emploi, IPC de Tétouan | Données agrégées | Annuelle | Contexte, validation |

**Récupérés le 23/11** (D9, fichiers dans `data/raw/hcp/`) : la population légale par commune des RGPH 2014 et 2024, et la pauvreté multidimensionnelle 2014 et 2024. Les trois fichiers couvrent tout le Maroc, donc aussi les donneuses. Les autres données restent à faire.

### Données non conventionnelles

| Source | Ce qu'elle donne | Résolution | Rôle | État |
|---|---|---|---|---|
| **VIIRS mensuel** (VCMSLCFG) | Lumière la nuit | 460 m, mensuel, 2014 à 2026-09 | **Cœur de l'indicateur** | Extrait |
| VIIRS annuel masqué (V2.1 / V2.2) | Lumière annuelle sans bruit ni incendies | 460 m, annuel | Repérer les pixels « vraiment éclairés » | Utilisé |
| Sentinel-2 | Images en couleur | 10 m, tous les 5 jours depuis 2015 | Voir les constructions sur la zone d'activités | À faire |
| GHSL, Google Open Buildings | Surface bâtie | Par pas de 5 ans pour GHSL | Croiser : est-ce qu'on construit encore ? | À faire |
| Ookla Open Data | Tests de débit internet (nombre d'appareils) | Tuiles d'environ 600 m, trimestriel | Signal de présence humaine, insensible aux LED | À faire. La série commence en 2019 : il n'y a pas de période avant le choc, donc pas d'inférence causale possible |
| OpenStreetMap, scraping | Commerces, annonces, offres d'emploi | Situation actuelle | Décrire le présent, pas le passé | À faire |
| **GADM 4.1** | Contours des communes | Niveau 4 | Savoir quels pixels appartiennent à quelle commune | Fait |

### Pourquoi GADM pour les contours
- Les sources publiques propres (geoBoundaries, HDX) ne descendent qu'au niveau des provinces. GADM est la seule source simple qui descend aux communes.
- **Problème 1 :** les noms ont des accents abîmés. On joint donc sur un code stable, `GID_4`, et on écrit les vrais noms à la main dans `config/communes.csv`.
- **Problème 2 :** la licence interdit la redistribution. Les fichiers GADM ne sont pas sur GitHub ; le script les retélécharge.
- **Problème 3 :** Belyounech n'existe pas dans GADM.
- **Contrôle fait :** le polygone de Fnideq s'arrête bien à la frontière et n'inclut pas Sebta.

### Les communes retenues

| Statut | Communes | Pourquoi |
|---|---|---|
| **Traitées** | Fnideq, M'diq, Martil (+ Alliyene, rurale) | Ont subi le choc |
| **Donneuses (15)** | Assilah, Larache, Oued Laou, Al Hoceima, Mehdia, Moulay Bousselham, Skhirate, Harhoura, Bouznika, El Jadida, Azemmour, Oualidia, Essaouira, Sidi Ifni, Mirleft | Côtières, petites ou moyennes, non frontalières : elles ressemblent aux traitées sans avoir subi le choc |
| **Voisines (jamais donneuses)** | Tétouan (2 communes) | Elles vivaient aussi de la contrebande et fausseraient la comparaison |
| **Autre frontière (jamais donneuses)** | Nador, Beni Ansar | Même choc avec Melilla. Gardées pour une réplication possible |

La liste se modifie dans `config/communes.csv`.

---

## 7. Les outils techniques

| Outil | À quoi il sert | Analogie simple |
|---|---|---|
| **Python + venv** | Langage du projet. Le dossier `.venv` contient les librairies du projet, à des versions fixées (`requirements.txt`). | Une boîte à outils dédiée au projet, qui ne se mélange pas avec les autres |
| **Google Earth Engine** | Catalogue de satellites et serveurs de calcul de Google | Une cuisine géante : on envoie la recette, pas les ingrédients |
| **geopandas** | pandas pour les données géographiques (polygones) | Un tableau Excel où une colonne contient des formes |
| **pandas** | Tableaux, regroupements, calculs | |
| **matplotlib** | Figures | |
| **statsmodels** | STL, régressions DiD | |
| **pysyncon** | Contrôle synthétique et placebos | Version 1.7.0, dans `requirements.txt` |
| **openpyxl, xlrd** | Lecture des fichiers Excel du HCP | |
| **QGIS** | Logiciel de cartographie | Pour les cartes |
| **Streamlit** | Tableau de bord web en Python | Pour les décideurs |
| **Git / GitHub** | Historique du code, partage | |

### Comment marche Earth Engine
Les images VIIRS de 2014 à 2026 sur tout le globe pèsent énormément. On ne les télécharge pas. Le script Python **décrit** le calcul :

1. prendre les images mensuelles ;
2. masquer les pixels non éclairés ;
3. faire la somme par commune.

Les **serveurs de Google** exécutent ce calcul. Le PC ne reçoit que le résultat final, un tableau de 3 519 lignes. Il faut pour cela :
- **s'authentifier** (`earthengine authenticate`), pour prouver qui on est ;
- **un projet Google Cloud enregistré pour Earth Engine** (le nôtre : `fnideq-datathon`, tier Community, gratuit) : le calcul est compté sur son quota.

---

## 8. Ce qui est déjà fait, fichier par fichier

```
config/communes.csv              → la liste des 23 communes et leur statut
config/correspondance_hcp.csv    → le code HCP de chaque commune, dans chaque fichier du HCP
src/config.py                    → tous les chemins et les dates clés au même endroit
src/collect/boundaries.py        → télécharge GADM, garde nos 23 communes, écrit communes.geojson
src/collect/viirs_gee.py         → calcule la lumière par commune et par mois sur Earth Engine
src/collect/hcp.py               → extrait population et pauvreté de nos communes (fichiers HCP)
src/indicator/indice.py          → l'indice mensuel corrigé de la saisonnalité (seule définition)
src/indicator/validation.py      → compare lumières et recensement, 2014 → 2024
src/causal/controle_synthetique.py → contrôle synthétique, placebos, tests de robustesse
src/viz/plot_viirs_brut.py       → la figure 01 et le tableau par phase
data/processed/DICTIONNAIRE.md   → le dictionnaire des variables (livrable)
data/MANIFEST.md                 → chaque fichier de données, avec son empreinte
docs/DECISIONS.md                → journal de chaque choix, avec date et justification
```

### Ce que fait `viirs_gee.py`, en détail

1. **Le masque des pixels éclairés.** On regarde les composites annuels « masqués » de la NOAA, de 2014 à 2024 : la NOAA y a déjà retiré le bruit de fond et les incendies. Un pixel est « éclairé » s'il a de la lumière au moins une de ces années.
   - **Pourquoi ce masque ?** Sur la mer, la montagne ou les champs, le capteur renvoie quand même de petites valeurs, positives ou négatives : c'est du « grésillement ». Sommer ce bruit fausserait la série. Exemple réel : à Mirleft, 76 % de la lumière brute est du bruit.
   - **Pourquoi l'union de toutes les années ?** Si on prenait seulement 2014-2018, une zone éclairée pour la première fois en 2023, comme la zone d'activités, serait effacée.
2. **Pour chaque mois et chaque commune, on calcule :**
   - `sol_masque` : la **somme des lumières** (*sum of lights*) sur les pixels éclairés. **C'est la variable principale.** Une somme plutôt qu'une moyenne, parce qu'elle capte à la fois l'intensité et l'étendue de la zone éclairée ;
   - `sol_brut` : la même somme sans masque, gardée pour un test de robustesse ;
   - `cf_cvg_moy` : le nombre moyen de nuits sans nuage, pour juger de la qualité ;
   - `part_sans_obs` : la part des pixels éclairés sans aucune nuit valide dans le mois. Si elle dépasse 50 %, le mois est jugé non fiable. En pratique, ça n'arrive jamais (maximum : 0,20) ;
   - `n_pix_eclaires`, `n_pix_total` : la taille de la commune en pixels. Ces nombres sont décimaux parce qu'un pixel coupé par la frontière communale compte en partie.

### Ce que fait `plot_viirs_brut.py`

1. **Indice corrigé de la saisonnalité, base 100.**
   - On divise chaque mois par la moyenne **du même mois** sur 2014-2018 de la commune, puis on multiplie par 100. Un novembre est comparé aux novembres d'avant le choc, un août aux mois d'août.
   - Le tourisme d'été ne fausse donc plus la comparaison.
   - Une valeur de 65 veut dire 35 % de moins que le niveau habituel de ce mois-là avant le choc.
   - Cela permet aussi de comparer Fnideq (environ 160 pixels) à El Jadida (environ 180 pixels, mais beaucoup plus lumineuse).
2. **Moyenne mobile centrée sur 3 mois**, pour réduire le bruit sans déplacer les ruptures : un changement apparaît au plus un mois trop tôt. Une première version lissait sur 12 mois, et la chute semblait alors commencer six mois avant le choc (DECISIONS.md, D6 et D7).
3. **La médiane des donneuses et leur écart interquartile** (la zone grise). La médiane est la donneuse « typique ». L'écart interquartile montre la dispersion de la moitié centrale des donneuses. On prend la médiane plutôt que la moyenne parce qu'une donneuse qui explose, comme Mirleft à +97 %, ne la déforme pas.

---

## 9. Ce que montrent les premiers résultats

**Le tableau par phase** (indice moyen corrigé de la saisonnalité, sans lissage, calcul du 23/11/2026) :

| Phase | Fnideq | M'diq | Martil | Donneuses (médiane) |
|---|---|---|---|---|
| Avant (2014 à 09/2019) | 100,4 | 101,6 | 101,5 | 101,6 |
| Fin contrebande, frontière ouverte | 85,6 | 98,8 | 95,8 | 113,4 |
| Frontière fermée | 78,5 | 87,0 | 88,2 | 116,6 |
| Réouverture + zone d'activités | 65,9 | 74,3 | 76,8 | 132,2 |

**Comment le lire :**
1. **Avant le choc, tout le monde évolue pareil.** C'est la condition des tendances parallèles, et elle est bien remplie. C'est indispensable pour la DiD comme pour le contrôle synthétique.
2. **La rupture arrive en novembre 2019, avant le Covid.** On a retiré la saisonnalité en divisant chaque mois par la moyenne du même mois sur 2014-2018. Fnideq passe alors de 102 (octobre 2019) à 73 (novembre). Les donneuses, elles, restent à 105-108. Le Covid n'arrive qu'en mars 2020. C'est l'argument le plus fort pour attribuer la chute à la contrebande et non au Covid.
3. **Fnideq est la plus touchée, ce qui va dans le sens de H2.** Juste après la fin de la contrebande, Fnideq perd environ 15 points, alors que M'diq et Martil restent proches de leur niveau d'avant. Leur décrochage vient surtout avec la fermeture de la frontière.
4. **Pas de rattrapage visible après 2022, ce qui va dans le sens de H3.** L'écart continue même de se creuser : 66 contre 132.

Ce tableau est une **comparaison descriptive**. Les deux parties suivantes la complètent : la validation de l'indicateur, puis le contrôle synthétique.

### La validation : les lumières suivent-elles le recensement ? (D10)

Si les lumières mesurent l'activité, les communes qui gagnent des ménages entre 2014 et 2024 doivent aussi gagner de la lumière. Sur 22 communes, les deux variations sont liées :
- corrélation de Spearman de 0,49 (p = 0,02) avec les ménages ;
- 0,60 (p = 0,02) en ne gardant que les 15 donneuses, non touchées par le choc.

Les lumières suivent donc la **direction** des changements, moins leur **ampleur** (R² de 0,19). On parle de **validation partielle**, comme la Banque mondiale pour le Maroc (Roberts, 2021).

**Le fait marquant :** dans tout le secteur de Tétouan, la lumière baisse alors que les ménages augmentent :

| Commune | Lumière | Ménages |
|---|---|---|
| Tétouan | −32 % | +23 % |
| Fnideq | −27 % | +9 % |
| Oued Laou | −21 % | +29 % |
| M'diq | −19 % | +30 % |
| Martil | −16 % | +62 % |

Deux explications sont possibles :
- **le choc** a réduit l'activité par ménage dans toute la zone ;
- **un passage à l'éclairage LED** fait baisser la mesure à activité égale. Essaouira, loin de la frontière, a le même profil : −16 % de lumière pour +22 % de ménages.

Le bâti (Dynamic World) départagera ces deux explications.

### Le contrôle synthétique (D8, D11)

Pour chaque commune traitée, on construit une « jumelle » à partir des donneuses, qui la reproduit avant 2019. Après le choc, l'écart entre la commune et sa jumelle estime l'effet.

| Fnideq | Spécification de base (15 donneuses) | Sans Oued Laou (14) | Sans Oued Laou ni Essaouira (13) |
|---|---|---|---|
| Écart, fin de la contrebande | −15 % | −15 % | −20 % |
| Écart, réouverture + zone d'activités | **−38 %** | −36 % | −51 % |
| Rang parmi les placebos (bilatéral / unilatéral) | 1 / 1 sur 16 | 3 / 2 sur 15 | 1 / 1 sur 14 |

**Comment le lire :**
1. **L'effet est négatif et grand dans les trois cas**, de −36 % à −51 % depuis la réouverture.
2. **Il est le plus significatif possible dans deux cas sur trois** (p = 0,06 à 0,07, le minimum avec 13 à 15 donneuses). Sans Oued Laou, Fnideq passe 2ᵉ ou 3ᵉ, derrière Larache.
3. **Retirer les donneuses que la validation désigne comme douteuses renforce l'effet.** Oued Laou est probablement touchée par le choc ; Essaouira est peut-être faussée par les LED.
4. **M'diq et Martil sont au rang 1 partout.** Fnideq décroche la première, dès la fin de la contrebande ; M'diq et Martil surtout avec la fermeture de la frontière. C'est cohérent avec H2.
5. **Faux choc en 2017 :** pas d'effet. La méthode ne voit pas de rupture là où il n'y en a pas.

**Ce qui reste à faire :**
- la désaisonnalisation STL et la DiD en complément ;
- le test LED avec le bâti ;
- le retrait du halo de Sebta.

---

## 10. Les limites, et comment on y répond

| Limite | Pourquoi c'est un problème | Réponse prévue |
|---|---|---|
| **Lumière ≠ PIB** | Les lumières donnent la direction d'une variation, moins son ampleur (Banque mondiale) | Valider avec le RGPH ; parler en « % de la trajectoire attendue », jamais en dirhams |
| **La contrebande se faisait le jour** | Le satellite ne voit pas l'activité elle-même | On mesure ses conséquences, et on le dit |
| **Passage aux LED** | Le capteur voit mal la lumière bleue des LED (Kyba et al., 2017) : un nouvel éclairage public fait baisser la mesure à activité égale | Chercher les programmes LED de ces villes et leurs dates ; croiser avec le bâti et Ookla, que l'éclairage n'affecte pas |
| **Tout le secteur de Tétouan s'éclaire moins alors que ses ménages augmentent** (D10) | Soit le choc touche toute la zone, soit c'est un changement d'éclairage public (LED) | À trancher avec le bâti (Dynamic World) : c'est la question la plus sérieuse du moment |
| **Donneuses douteuses** (D10, D11) | Oued Laou est probablement touchée par le choc ; Essaouira est peut-être faussée par les LED | Test de robustesse sans elles : l'effet sur Fnideq passe de −38 % à −51 %. On présente les trois spécifications |
| **Halo de Sebta** | La lumière de Sebta « bave » sur 1 à 2 km dans les pixels de Fnideq | Test sans une bande de 2 km le long de la frontière. Ce biais va dans le sens prudent : il sous-estime la chute |
| **Événements trop rapprochés** | La fin de la contrebande et le Covid ne sont séparés que de 5 mois ; la zone d'activités (commerçants accueillis en février 2022, opérations démarrées en avril, D39) et la réouverture (mai 2022) sont presque simultanées | On ne peut pas séparer l'effet de la zone de celui de la réouverture avec la lumière de toute la commune. Il faut une analyse locale du site de la zone (Sentinel-2, pixels de la zone) |
| **Peu de donneuses** | La p-valeur des placebos ne descend pas sous 0,06, et le rang de Fnideq dépend de la composition des donneuses (rang 3 sans Oued Laou) | Présenter les deux tests et les trois spécifications ; ajouter des donneuses si le temps le permet |
| **Donneuses bruitées** | Sidi Ifni (24 mois anormaux, surtout l'été), Mehdia (22 pixels seulement) | Regarder leurs poids ; test de robustesse sans elles |
| **Petites communes** | Peu de pixels, donc une série bruitée | Même réponse |
| **Contours GADM** | Anciens, licence restrictive, Belyounech absente | Passer à OSM ou aux contours du HCP avant le tableau de bord public |
| **Données officielles rares** | Seulement 2014 et 2024 | C'est justement pour cela qu'on utilise le satellite, mais la validation repose sur 2 points |
| **Effets de déplacement** | Une activité qui part de Fnideq vers Tétouan ou Tanger | Les donneuses sont loin, donc peu touchées ; Tétouan est exclue |
| **Lissage centré** | Avec un lissage sur 12 mois, la chute semblait commencer mi-2019, avant le choc | **Corrigé le 23/11 (D7)** : saisonnalité retirée mois par mois et lissage sur 3 mois. La courbe est plus bruitée, mais la rupture est au bon endroit |

---

## 11. Le calendrier

| Date | Échéance |
|---|---|
| **23 nov.** | Mi-parcours : présenter la question, les données, la figure, les premiers constats et les limites |
| 24-30 nov. | Tables HCP, validation, STL, contrôle synthétique, placebos, vérification LED, tableau de bord |
| **1er déc.** | Gel des analyses : plus aucun nouveau calcul |
| **4 déc.** | Dépôt : dataset + dictionnaire, code sur Git, rapport de 5 à 10 pages, slides |
| **14 déc.** | Finale à la FST Tanger : pitch de 10 minutes |

---

## 12. Mini-glossaire

- **Radiance :** quantité de lumière mesurée par le satellite pour un pixel.
- **Composite mensuel :** moyenne des nuits sans nuage d'un mois.
- **Somme des lumières (SOL) :** total des radiances des pixels d'une commune.
- **Masque :** filtre qui ne garde que certains pixels.
- **Contrefactuel :** ce qui se serait passé sans le choc. On ne l'observe jamais, on l'estime.
- **Donneuse :** commune non touchée qui sert à construire le contrefactuel.
- **Contrôle synthétique :** moyenne pondérée de donneuses qui imite la commune traitée avant le choc.
- **Placebo :** faux traitement (autre commune, autre date) qui sert à vérifier que l'effet n'est pas dû au hasard.
- **RMSPE :** erreur moyenne entre la vraie série et la synthétique.
- **Tendances parallèles :** avant le choc, traitées et contrôles évoluent pareil.
- **STL :** découpe d'une série en tendance, saisonnalité et bruit.
- **Base 100 :** valeur divisée par une référence, puis multipliée par 100.
- **Écart interquartile :** l'intervalle où se trouve la moitié centrale des valeurs.
