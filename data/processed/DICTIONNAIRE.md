# Dictionnaire des variables

Livrable du concours : chaque fichier de données du projet, avec ses variables, leur type, leur unité et leur définition. Toute nouvelle variable est ajoutée ici dans le même commit que le script qui la produit ([CONTRIBUTING.md](../../CONTRIBUTING.md), §6). Les empreintes et les dates des fichiers sont dans [data/MANIFEST.md](../MANIFEST.md).

**Conventions communes à tous les fichiers :**
- Encodage UTF-8, séparateur `,`, décimale `.`, fins de ligne LF.
- Une commune est identifiée par `gid_4`, le code GADM 4.1 de niveau 4. Son nom et son statut viennent de `config/communes.csv`.
- Les mois s'écrivent `AAAA-MM`.

---

## `config/communes.csv` : sélection des communes

Une ligne par commune étudiée (23 lignes).

| Variable | Type | Définition |
|---|---|---|
| `gid_4` | texte | Identifiant GADM 4.1 de la commune (niveau 4). Clé de jointure. |
| `commune` | texte | Nom usuel, avec accents, utilisé partout dans le projet. |
| `nom_gadm` | texte | Nom tel qu'écrit dans GADM, sans accents. Sert au contrôle de la jointure. |
| `type_commune` | texte | `urbaine` ou `rurale`. |
| `province_2015` | texte | Province ou préfecture, découpage de 2015. |
| `region_2015` | texte | Région, découpage de 2015. |
| `statut` | texte | Rôle dans l'analyse : `traitee` (a subi le choc), `donneuse` (sert au contrefactuel), `voisine` (Tétouan, exclue des donneuses), `autre_frontaliere` (Nador, Beni Ansar). |
| `note` | texte | Remarque libre (peut être vide). |

---

## `data/raw/viirs/viirs_mensuel_communes.csv` : lumières nocturnes brutes

Une ligne par commune et par mois, de 2014-01 à 2026-09 (3 519 lignes). Produit par `python -m src.collect.viirs_gee`. Source : NOAA VIIRS DNB, composites mensuels `VCMSLCFG`, via Google Earth Engine (docs/DECISIONS.md, D1 et D2).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv`). |
| `mois` | texte | `AAAA-MM` | Mois du composite. |
| `sol_brut` | réel | nW·cm⁻²·sr⁻¹ × pixels | Somme des radiances moyennes du mois sur tous les pixels de la commune, sans filtre. Peut contenir du bruit, y compris négatif. |
| `sol_masque` | réel | nW·cm⁻²·sr⁻¹ × pixels | Somme des radiances, valeurs négatives ramenées à 0, sur les seuls pixels « éclairés » : ceux qui ont une radiance positive dans au moins un composite annuel masqué 2014-2024. **Variable de base de l'indicateur.** |
| `cf_cvg_moy` | réel | nombre de nuits | Nombre moyen d'observations sans nuage dans le mois, sur les pixels de la commune. Mesure la qualité du composite. |
| `part_sans_obs` | réel | part (0 à 1) | Part des pixels éclairés sans aucune observation valide dans le mois. Au-delà de 0,5, le mois est jugé non fiable. |
| `n_pix_eclaires` | réel | pixels | Nombre de pixels éclairés dans la commune. Un pixel coupé par la limite communale compte pour sa fraction. Constant dans le temps. |
| `n_pix_total` | réel | pixels | Nombre total de pixels (d'environ 460 m de côté) dans la commune, même règle. Constant dans le temps. |

---

## `data/raw/blackmarble/blackmarble_mensuel_communes.csv` : lumières nocturnes NASA Black Marble

Une ligne par commune et par mois, de 2014-01 à 2026-07 (3 473 lignes). Produit par `vbm/bin/python -m src.collect.blackmarble --fin 2026-07`, dans l'environnement de `requirements-blackmarble.txt`. Source : NASA Black Marble VNP46A3, collection 2 (LAADS DAAC), variable `NearNadir_Composite_Snow_Free`, 15 secondes d'arc (docs/DECISIONS.md, D14). Test de robustesse de `viirs_mensuel_communes.csv`, pas l'indicateur principal.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_bm` | réel | nW/cm²/sr (somme) | Somme des radiances Black Marble sur la commune, sans masque des pixels éclairés. Chaque pixel est pondéré par la part de sa surface dans la commune. |
| `n_pix_total` | réel | pixels | Nombre de pixels de la commune, pondéré par leur part dans la commune. Constant dans le temps. |
| `n_pix_valides` | réel | pixels | Pixels avec une radiance valide (qualité différente de 255), même pondération. |
| `part_qualite_faible` | réel | part (0 à 1) | Part des pixels valides de qualité 1 : composite calculé avec 3 nuits ou moins. |
| `part_comblee` | réel | part (0 à 1) | Part des pixels valides de qualité 2 : valeur comblée par la NASA à partir de l'historique. Un mois très comblé recopie le passé et peut masquer une rupture. |
| `nuits_moy` | réel | nuits | Nombre moyen de nuits utilisées dans le composite, sur les pixels valides. |

**Précautions de lecture (D14) :** 1 306 commune-mois sur 3 473 ont `part_qualite_faible` > 0,5, et 24 ont `part_comblee` > 0,5 : à filtrer ou à signaler dans les tests de robustesse. Les niveaux de `sol_bm` sont en général 10 à 20 % au-dessus de ceux de NOAA (`sol_masque`), en raison d'un traitement différent : comparer des indices (base 100), pas des niveaux.

---

## `data/processed/indice_mensuel.csv` : indice d'activité mensuel

Une ligne par commune et par mois (3 519 lignes). Produit par `python -m src.indicator.indice` à partir du fichier précédent (docs/DECISIONS.md, D7).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_masque` | réel | nW·cm⁻²·sr⁻¹ × pixels | Repris tel quel du fichier brut ; vide si `part_sans_obs` > 0,5. |
| `indice` | réel | base 100 | Indice corrigé de la saisonnalité : 100 × `sol_masque` du mois ÷ moyenne de `sol_masque` du même mois calendaire sur 2014-2018, pour la commune. 100 = le niveau habituel de ce mois-là avant le choc ; 65 = 35 % en dessous. Arrondi à 4 décimales. |

---

## `data/raw/dynamicworld/dynamicworld_mensuel_communes.csv` : bâti mensuel (Dynamic World)

Une ligne par commune et par mois, de 2015-07 à 2026-10 (3 128 lignes). Produit par `python -m src.collect.dynamicworld_gee --project <ID> --fin 2026-10`. Source : Dynamic World V1 (`GOOGLE/DYNAMICWORLD/V1`, Sentinel-2, 10 m), via Google Earth Engine (docs/DECISIONS.md, D12).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `part_bati` | réel | part (0 à 1) | Part de la surface observée dans le mois dont la probabilité moyenne de « bâti » est d'au moins 0,5. Vide si aucun pixel n'a été vu sans nuage. Surface bâtie en km² = `part_bati` × surface de la commune. |
| `proba_bati_moy` | réel | 0 à 1 | Probabilité moyenne de « bâti » sur la surface observée, sans seuil. Sert à tester la sensibilité au seuil de 0,5. Vide si aucun pixel observé. |
| `part_observee` | réel | part (0 à 1) | Part de la surface de la commune vue au moins une fois sans nuage dans le mois. En dessous de 0,5, le mois est peu fiable. |
| `n_images` | entier | images | Nombre d'images Dynamic World du mois qui touchent la commune. |

**Précautions de lecture (D12) :** mois peu observés surtout en 2015-2016, saisonnalité marquée (moins de bâti détecté en été), creux commun à toutes les communes en 2022. Ne pas lire les niveaux bruts d'un mois ou d'une année à l'autre.

---

## `data/raw/dynamicworld/dynamicworld_mensuel_elargi.csv` et `data/raw/dynamicworld/dynamicworld_mensuel_zones.csv` : bâti des donneuses élargies et des zones d'activités

Mêmes variables et même calcul que `dynamicworld_mensuel_communes.csv`, de 2017-01 à 2026-09 (docs/DECISIONS.md, D21). Produits par `python -m src.collect.dynamicworld_gee --jeu elargi` et `--jeu zones`.

- **`_elargi`** : les 20 donneuses de D15. `statut` vaut `donneuse_elargie`.
- **`_zones`** : 7 polygones de `data/processed/anneaux_zones.geojson`.
  - `gid_4` : `ZAEF`, `ZAEF_0-1km`, `ZAEF_1-2km`, `Haidara`, `Haidara_0-1km`, `Haidara_1-2km`, `Fnideq_reste`.
  - `commune` : nom lisible du polygone.
  - `statut` : `zone`, `anneau_1km` (0 à 1 km de la zone), `anneau_2km` (1 à 2 km) ou `reste` (Fnideq à plus de 2 km des deux zones).
  - Les anneaux et le reste sont découpés dans la commune de Fnideq : la mer et Sebta sont exclues.

---

## `data/raw/viirs/viirs_pixels_traitees.csv` : lumières nocturnes pixel par pixel

Une ligne par pixel et par mois, de 2014-01 à 2026-09 : 1 079 pixels éclairés (masque de D2) de Fnideq (159), M'diq (295), Martil (179) et Alliyene (446). Produit par `python -m src.collect.viirs_pixels_gee --fin 2026-09` (docs/DECISIONS.md, D21). Même collection que `viirs_mensuel_communes.csv`, dans sa grille native.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `commune` | texte | | Commune qui contient le centre du pixel. Si deux contours GADM se chevauchent, la commune qui couvre la plus grande part du pixel. |
| `lon`, `lat` | réel | degrés (WGS 84) | Centre du pixel (pixel de 15 secondes d'arc, environ 375 × 463 m). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `avg_rad` | réel | nW/cm²/sr | Radiance moyenne du mois, brute (valeurs négatives comprises ; mises à 0 dans l'analyse). |
| `cf_cvg` | réel | observations | Nombre d'observations sans nuage du pixel dans le mois. 0 = pas d'observation. |

---

## `data/processed/zones_activites.geojson` : contours des zones d'activités

Une entité par zone (2 zones), en longitude et latitude (WGS84). Produit par `python -m src.collect.zones_activites --project <ID>` (docs/DECISIONS.md, D13).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `zone` | texte | | Code court : `ZAEF` (zone d'activités économiques de Fnideq) ou `Haidara` (zone industrielle). |
| `nom` | texte | | Nom complet de la zone. |
| `source` | texte | | Origine du contour : polygone OpenStreetMap (ODbL, citer « © contributeurs OpenStreetMap ») ou détection Dynamic World. |
| `validee` | booléen | | Vrai si le contour est confirmé. **Faux pour Haidara** tant qu'elle n'a pas été vérifiée à l'œil : ne pas l'utiliser dans une analyse. |
| `surface_ha` | réel | ha | Surface calculée en UTM 30N (EPSG:32630), arrondie à 0,1 ha. |
| `commune` | texte | | Commune(s) que la zone touche, séparées par des virgules. |
| `geometry` | polygone | | Contour de la zone. |

---

## `config/correspondance_hcp.csv` : codes HCP de chaque commune

Une ligne par commune (23 lignes). Sert à la jointure avec les fichiers du HCP (docs/DECISIONS.md, D9).

| Variable | Type | Définition |
|---|---|---|
| `gid_4`, `commune` | texte | Identifiants du projet (voir `config/communes.csv`). |
| `nom_hcp` | texte | Nom de la commune dans les fichiers du HCP (par exemple Mehdya, Loualidia, Bni Ansar). Le script vérifie qu'il apparaît dans la ligne trouvée. |
| `code_pop_2014` | entier | Code géographique HCP dans le fichier de population 2014, sans les points (`01.573.01.01.` devient `15730101`). |
| `code_pop_2024` | entier | Code géographique HCP dans le fichier de population 2024. |
| `code_pauvrete` | entier | Code géographique HCP dans la base de pauvreté multidimensionnelle. |
| `note` | texte | Particularité de la jointure (peut être vide). |

---

## `data/processed/hcp_communes.csv` : population et pauvreté officielles

Une ligne par commune (23 lignes). Produit par `python -m src.collect.hcp` à partir des fichiers de `data/raw/hcp/`. Sources : HCP, RGPH 2014 et 2024 (population légale), cartographie de la pauvreté multidimensionnelle 2014 et 2024 (mai 2025).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants du projet. |
| `nom_hcp`, `code_hcp_2024` | texte, entier | | Nom et code géographique HCP de la commune (code de 2024). |
| `unite_hcp_partagee` | booléen | | Vrai si plusieurs unités GADM correspondent à la même commune HCP (Tétouan Al Azhar et Tétouan Sidi Al Mandri). Leurs chiffres sont alors ceux de toute la commune de Tétouan : ne pas les additionner. |
| `menages_2014`, `menages_2024` | entier | ménages | Nombre de ménages, population légale. |
| `population_2014`, `population_2024` | entier | habitants | Population légale (RGPH 2014 et 2024). |
| `var_population_pct`, `var_menages_pct` | réel | % | Variation entre 2014 et 2024. |
| `mpi_2014`, `mpi_2024` | réel | 0 à 1 | Indice de pauvreté multidimensionnelle (MPI = taux × intensité). |
| `taux_pauvrete_2014`, `taux_pauvrete_2024` | réel | % de la population | Part de la population en situation de pauvreté multidimensionnelle. |
| `taux_vulnerabilite_2014`, `taux_vulnerabilite_2024` | réel | % de la population | Part de la population vulnérable à la pauvreté multidimensionnelle. |

---

## `reports/tables/sc_*.csv` : résultats du contrôle synthétique

Produits par `python -m src.causal.controle_synthetique` (docs/DECISIONS.md, D8). Les trimestres s'écrivent `AAAAQn` (par exemple `2019Q4`). Avec l'option `--exclure`, les fichiers prennent le suffixe `_sans_<nom>`.

**`sc_poids.csv`** : poids de chaque donneuse dans chaque commune synthétique.

| Variable | Type | Définition |
|---|---|---|
| `traitee` | texte | Commune traitée (Fnideq, M'diq, Martil). |
| `donneuse` | texte | Commune donneuse. |
| `poids` | réel (0 à 1) | Poids de la donneuse dans la synthétique. Les poids d'une commune traitée somment à 1. |

**`sc_trajectoires.csv`** : une ligne par commune traitée et par trimestre.

| Variable | Type | Définition |
|---|---|---|
| `commune`, `trimestre` | texte | Commune traitée, trimestre. |
| `phase` | texte | Phase du trimestre, d'après son mois du milieu. |
| `observe` | réel | Indice trimestriel observé (moyenne des 3 mois). |
| `synthetique` | réel | Indice de la commune synthétique : moyenne des donneuses pondérée par `poids`. |
| `ecart` | réel | `observe` − `synthetique`, en points d'indice. Après le choc, c'est l'effet estimé. |

**`sc_phases.csv`** : moyennes par commune traitée et par phase de `observe`, `synthetique` et `ecart`, plus `ecart_pct` = 100 × `ecart` ÷ `synthetique`.

**`sc_placebos.csv`** : une ligne par unité testée.

| Variable | Type | Définition |
|---|---|---|
| `commune` | texte | Unité testée. |
| `type` | texte | `placebo` (donneuse traitée à tort), `traitee`, ou `placebo_temps_2017Q4` (faux traitement dans le temps). |
| `rmspe_avant`, `rmspe_apres` | réel | Racine de l'écart quadratique moyen avant et après le début du traitement, en points d'indice. |
| `ratio` | réel | `rmspe_apres` ÷ `rmspe_avant`. Plus il est grand, plus l'écart après le choc tranche avec l'ajustement d'avant. |
| `rang` | entier | Rang du ratio de la commune traitée parmi elle-même et les placebos (1 = le plus grand). |
| `p_valeur` | réel | `rang` ÷ nombre d'unités (16 avec toutes les donneuses). Minimum : 1/16 = 0,0625. |
| `ecart_moyen_apres` | réel | Écart moyen observé − synthétique depuis le début du traitement, en points d'indice. |
| `ecart_standardise` | réel | `ecart_moyen_apres` ÷ `rmspe_avant`. Très négatif = baisse nette après un bon ajustement. Statistique du test unilatéral (D11). |
| `rang_unilateral`, `p_unilateral` | entier, réel | Rang de la commune traitée quand on classe les unités de la plus basse `ecart_standardise` à la plus haute, et p-valeur correspondante. |

**`sc_placebos_ecarts.csv`** : une ligne par trimestre, une colonne par donneuse traitée à tort. Chaque valeur est l'écart observé − synthétique du placebo, en points d'indice. Ce sont les courbes grises de la figure 02.

---

## `reports/tables/validation_rgph*.csv` : validation de l'indicateur

Produits par `python -m src.indicator.validation` (docs/DECISIONS.md, D10).

**`validation_rgph.csv`** : une ligne par commune du HCP (22 lignes ; Tétouan regroupe ses deux unités GADM).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `code_hcp_2024`, `commune`, `statut` | entier, texte | | Code HCP, nom, statut. |
| `lumieres_2014`, `lumieres_2024` | réel | nW·cm⁻²·sr⁻¹ × pixels | Moyenne annuelle de `sol_masque`, sommée sur les unités GADM de la commune. |
| `population_*`, `menages_*` | entier | | Recensements 2014 et 2024 (voir `hcp_communes.csv`). |
| `dlog_lumieres`, `dlog_population`, `dlog_menages` | réel | log | ln(valeur 2024 ÷ valeur 2014). |
| `var_lumieres_pct`, `var_population_pct`, `var_menages_pct` | réel | % | Même variation, en pourcentage. |

**`validation_rgph_stats.csv`** : une ligne par comparaison. Colonnes `n`, `pearson`, `p_pearson`, `spearman` et `p_spearman` ; pour la régression, `coef_b` (élasticité), `se_b` (écart-type HC1), `p_b` et `r2`.

---

## `config/correspondance_hcp_littoral.csv` : codes HCP des communes littorales

Une ligne par commune littorale hors provinces exclues (critères 1 et 2 de D15 : 114 lignes). Saisie à la main et vérifiée ; sert au critère de taille de `src.collect.donneuses_elargies`.

| Variable | Type | Définition |
|---|---|---|
| `gid_4` | texte | Identifiant GADM 4.1 de la commune. |
| `nom_gadm` | texte | Nom dans GADM, sans accents ni espaces. |
| `commune` | texte | Nom usuel. Pour les 15 donneuses de D4, c'est celui de `config/communes.csv`. |
| `nom_hcp` | texte | Nom dans le fichier de population 2014 du HCP. Le script vérifie qu'il apparaît dans la ligne trouvée. |
| `code_pop_2014` | entier | Code géographique HCP 2014, sans les points. Pour un arrondissement ou une ancienne commune fusionnée, c'est le code de la ville entière : municipalité, ou préfecture pour Casablanca, Rabat, Salé et Tanger. |
| `verification` | texte | Comment la correspondance a été établie : `nom identique`, `nom proche`, `partie de la commune de …`, ou une explication pour les cas vérifiés à la main. |

---

## `data/processed/selection_donneuses.csv` : application de la règle des donneuses élargies

Une ligne par commune à moins de 1 km de la côte (145 lignes). Produit par `python -m src.collect.donneuses_elargies` (docs/DECISIONS.md, D15). Pas de géométrie : les contours des communes retenues sont dans `data/processed/communes_elargi.geojson`, non versionné (licence GADM).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `nom_gadm` | texte | | Identifiants (voir le fichier précédent). |
| `province_gadm`, `region_gadm` | texte | | Province et région dans GADM, découpage de 2009. |
| `dist_cote_km` | réel | km | Distance entre la commune et le trait de côte. 0 = la commune touche la mer. |
| `nom_hcp`, `code_hcp_2014` | texte, entier | | Ligne du HCP utilisée ; vides pour les provinces exclues. |
| `population_2014` | entier | habitants | Population légale au RGPH 2014 (de la ville entière pour un arrondissement). |
| `donneuse_d4` | booléen | | La commune fait partie des 15 donneuses de D4. |
| `c2_hors_zone` | booléen | | Critère 2 : hors des provinces exclues. |
| `c3_urbaine` | booléen | | Critère 3 : municipalité au RGPH 2014. Vide pour les provinces exclues. |
| `c4_taille` | booléen | | Critère 4 : population 2014 dans la fourchette des donneuses de D4. Vide pour les provinces exclues. |
| `retenue` | booléen | | Critères 1 à 4 remplis. Le critère 5 (série complète) est appliqué ensuite par `src.causal.controle_synthetique`. |
| `motif_exclusion` | texte | | Premier critère non rempli ; vide si la commune est retenue. |

---

## `data/processed/communes_centroides.csv` : un point par commune, pour la carte de la jumelle

Une ligne par commune de `communes.geojson` et de `communes_elargi.geojson` (32 lignes). Produit par `python -m src.viz.centroides_communes` (docs/DECISIONS.md, D71). Sert seulement à placer les villes sur la carte « Qui est la jumelle ? » du tableau de bord. Les contours restent non versionnés (licence GADM).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune` | texte | | Identifiants (voir `config/communes.csv`). |
| `statut` | texte | | Rôle de la commune dans son fichier de contours : `traitee`, `donneuse` (D4), `donneuse_elargie` (ajoutée par D15), `voisine`, `autre_frontaliere`. Les 20 donneuses de D15 sont celles de `reports/tables/sc_poids_elargi.csv`. |
| `lon`, `lat` | réel | degrés (WGS 84) | Centre de gravité du contour, arrondi à 0,01 degré (environ 1 km). Un repère, pas une géométrie. |

---

## `data/raw/viirs/viirs_mensuel_elargi.csv` et `data/processed/indice_mensuel_elargi.csv` : lumières des donneuses élargies

Mêmes variables, mêmes calculs et même période que `viirs_mensuel_communes.csv` et `indice_mensuel.csv`, pour les communes retenues par D15. Produits par :
- `python -m src.collect.viirs_gee --jeu elargi --fin 2026-09` ;
- puis `python -m src.indicator.indice --jeu elargi`.

`statut` vaut `donneuse_elargie` pour toutes les lignes.

---

## `config/correspondance_bam.csv` : codes Bank Al-Maghrib de nos communes

Une ligne par commune utile à D16 (24 lignes) : les 3 traitées, Tétouan et les 20 donneuses élargies de D15. Saisie à la main d'après les PDF de BAM.

| Variable | Type | Définition |
|---|---|---|
| `gid_4`, `commune` | texte | Identifiants du projet. `gid_4` est vide pour Tétouan, qui couvre deux unités GADM. |
| `statut_d15` | texte | `traitee`, `voisine` (Tétouan) ou `donneuse_elargie` (pool de D15). |
| `code_bam` | texte | Code de la localité dans les tableaux de BAM, sur 3 chiffres (par exemple `050`). Vide si la commune n'a pas de ligne propre. |
| `nom_bam` | texte | Nom de la localité chez BAM (par exemple `IFNI` pour Sidi Ifni). |
| `note` | texte | Particularité (peut être vide). |

---

## `data/raw/bam/bam_localites_mensuel.csv` : guichets, dépôts et crédits par localité (Bank Al-Maghrib)

Une ligne par localité et par mois (32 099 lignes, 246 localités, 2014-01 à 2026-06, sans 2015 ni novembre 2020). Produit par `python -m src.collect.bam` (docs/DECISIONS.md, D16). Seules les localités où sont installées au moins 3 banques ont une ligne ; les autres sont regroupées par BAM dans « autres localités », non reprises ici.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `mois` | texte | `AAAA-MM` | Mois, lu dans l'en-tête du PDF (situation en fin de mois). |
| `code_localite` | texte | | Code de la localité chez BAM, sur 3 chiffres, stable dans le temps. |
| `localite` | texte | | Nom de la localité chez BAM ; l'orthographe peut changer (FNIDEK en 2014, FNIDEQ ensuite). |
| `guichets` | entier | guichets | Nombre de guichets bancaires. |
| `depots_kdh` | entier | milliers de DH | Dépôts de la clientèle auprès des banques de la localité. |
| `credits_kdh` | entier | milliers de DH | Crédits, comptés au lieu de décaissement. |

---

## `data/raw/bam/bam_fichiers.csv` : les PDF de Bank Al-Maghrib et leur contrôle

Une ligne par PDF listé sur la page de BAM (138 lignes). Produit par `python -m src.collect.bam`. Les PDF eux-mêmes restent dans `data/raw/bam/pdf/`, non versionné.

| Variable | Type | Définition |
|---|---|---|
| `fichier` | texte | Nom du PDF dans `data/raw/bam/pdf/` (identifiants de téléchargement de BAM). |
| `url` | texte | Adresse du PDF sur bkam.ma. |
| `sha256_pdf` | texte | Empreinte SHA-256 du PDF téléchargé. |
| `mois` | texte | Mois lu dans l'en-tête (`AAAA-MM`). |
| `n_localites` | entier | Nombre de localités lues dans le fichier. |
| `controle` | texte | `ok` si la somme des localités égale la ligne SOUS-TOTAL du fichier pour les guichets, les dépôts et les crédits ; sinon, la raison du rejet. |
| `sous_total_guichets`, `sous_total_depots_kdh`, `sous_total_credits_kdh` | entier | Valeurs de la ligne SOUS-TOTAL du fichier. |

---

## `data/processed/indice_bam.csv` : indices bancaires de nos communes

Une ligne par commune et par mois (2 730 lignes, 20 communes). Produit par `python -m src.indicator.indice_bam` (docs/DECISIONS.md, D16).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune` | texte | | Identifiants (voir `config/correspondance_bam.csv`). |
| `statut` | texte | | `traitee`, `voisine`, `donneuse` (retenue par la règle de D16) ou `donneuse_exclue` (pas de ligne propre chaque mois). |
| `code_bam` | texte | | Code de la localité chez BAM. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `guichets`, `depots_kdh`, `credits_kdh` | entier | | Repris du fichier brut. |
| `indice_depots`, `indice_credits` | réel | base 100 | 100 × montant du mois ÷ moyenne du même mois calendaire sur 2014, 2016, 2017 et 2018, pour la commune. Dirhams courants. Arrondi à 4 décimales. |

---

## `reports/tables/did_*.csv` : différence-de-différences et étude d'événement

Produits par `python -m src.causal.did` (docs/DECISIONS.md, D17). `indicateur` vaut `viirs` (lumières, 20 donneuses de D15) ou `bam_depots` (dépôts, 15 donneuses de D16). Les trimestres s'écrivent `AAAAQn`.

**`did_effets.csv`** : une ligne par indicateur, commune traitée et spécification.

| Variable | Type | Définition |
|---|---|---|
| `indicateur`, `commune` | texte | Indicateur et commune traitée. |
| `specification` | texte | `apres` (un seul effet à partir de 2019T4) ou le nom d'une phase de D8 (un effet par phase). |
| `beta_log` | réel | Coefficient de la DiD sur ln(indice), avec effets fixes commune et trimestre. |
| `effet_pct` | réel | 100 × (e^`beta_log` − 1) : écart en % face à la moyenne des donneuses, par rapport à l'avant-choc. |
| `ic95_bas_pct_indicatif`, `ic95_haut_pct_indicatif` | réel | Intervalle à 95 % tiré des écarts-types groupés par commune. **Indicatif** : avec une seule commune traitée, il sous-estime l'incertitude. |
| `rang_permutation`, `n_unites`, `p_permutation` | entier, entier, réel | Test retenu : rang du `beta_log` de la commune traitée parmi elle-même et les placebos (1 = le plus négatif), nombre d'unités, et p-valeur unilatérale. Seulement pour `apres`. |
| `pente_avant_pct_an`, `rang_pente_avant` | réel, entier | Pente de l'écart traitée − donneuses avant 2019T4 (% par an), et son rang en valeur absolue parmi les placebos (1 = la plus forte). Seulement pour `apres`. |

**`did_placebos.csv`** : une ligne par donneuse traitée à tort : `indicateur`, `commune`, `beta_log`, `effet_pct`, `pente_avant_pct_an` (mêmes définitions).

**`did_evenements.csv`** : étude d'événement, une ligne par indicateur, commune et trimestre.

| Variable | Type | Définition |
|---|---|---|
| `indicateur`, `commune`, `trimestre` | texte | Indicateur, commune, trimestre. |
| `type` | texte | `traitee` ou `placebo`. |
| `coef_log` | réel | ln(commune) − moyenne des ln(témoins) au trimestre, moins sa valeur en 2019T3. |
| `coef_pct` | réel | 100 × (e^`coef_log` − 1). |

---

## `data/processed/indice_blackmarble.csv` : indice d'activité mensuel, Black Marble

Une ligne par commune et par mois (3 473 lignes, 23 communes, 2014-01 à 2026-07). Produit par `python -m src.indicator.indice --jeu blackmarble` à partir de `data/raw/blackmarble/blackmarble_mensuel_communes.csv` (docs/DECISIONS.md, D18). Même calcul que `indice_mensuel.csv`, sans filtre de qualité.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_bm` | réel | nW/cm²/sr (somme) | Repris tel quel du fichier brut Black Marble. |
| `indice` | réel | base 100 | 100 × `sol_bm` du mois ÷ moyenne de `sol_bm` du même mois calendaire sur 2014-2018, pour la commune. Arrondi à 4 décimales. |

---

## `data/processed/indice_kalman.csv` : activité estimée par le filtre de Kalman

Une ligne par commune et par mois (19 communes : Fnideq, M'diq, Martil, Tétouan et les 15 donneuses de D16 ; 2014-01 à 2026-09). Produit par `python -m src.indicator.kalman` (docs/DECISIONS.md, D19). Toutes les grandeurs en « points de log » sont 100 × ln(indice ÷ 100) : environ l'écart en % au niveau habituel de 2014-2018.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `commune`, `statut` | texte | | Commune ; `traitee`, `voisine` (Tétouan) ou `donneuse` (D16). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `y_lumiere` | réel | points de log | Mesure de la lumière : indice VIIRS de D7. Pour Tétouan, somme des deux unités GADM. |
| `y_depots` | réel | points de log | Mesure des dépôts : indice de D16. Vide les mois sans dépôts. |
| `activite_filtree` | réel | points de log | Activité estimée avec les seuls mois passés (filtre de Kalman). |
| `activite_lissee` | réel | points de log | Activité estimée avec tous les mois (lisseur de Kalman). |
| `composante_lumiere` | réel | points de log | Composante propre à la lumière, lissée : ce que la lumière fait en plus de l'activité. |
| `ecart_type_composante` | réel | points de log | Écart-type de `composante_lumiere`. |
| `indice_activite` | réel | base 100 | 100 × exp(`activite_filtree` ÷ 100). Indicateur du contrôle synthétique (`--indicateur kalman`) et du tableau de bord. |

---

## `reports/tables/kalman_*.csv` : paramètres du filtre et test de la piste LED

Produits par `python -m src.indicator.kalman` (docs/DECISIONS.md, D19).

**`kalman_parametres.csv`** : une ligne par estimation des paramètres communs : `toutes les donneuses` (utilisée pour les traitées et Tétouan), puis `sans <donneuse>` (utilisée pour cette donneuse).

| Variable | Type | Définition |
|---|---|---|
| `estimation` | texte | Communes utilisées pour l'estimation. |
| `var_activite`, `var_lumiere`, `var_depots_etat` | réel | Variances des chocs mensuels de l'activité, de la composante lumière et des dépôts (points de log au carré). |
| `var_mesure_lumiere`, `var_mesure_depots` | réel | Variances du bruit de mesure de la lumière et des dépôts. |
| `rho` | réel (0 à 1) | Inertie des dépôts : les dépôts rejoignent le niveau d'activité à la vitesse 1 − `rho` par mois. |
| `lambda` | réel | Niveau de long terme des dépôts pour un point d'activité. |
| `log_vraisemblance`, `converge` | réel, booléen | Somme des log-vraisemblances ; convergence de l'optimiseur. |

**`kalman_led.csv`** : une ligne par commune.

| Variable | Type | Définition |
|---|---|---|
| `commune`, `statut` | texte | Commune et statut. |
| `delta_composante_lumiere` | réel | Moyenne de `composante_lumiere` sur 2022-05 → 2026-06, moins sa moyenne sur 2014-01 → 2019-09 (points de log). Très négatif : la lumière a baissé plus que l'activité. |
| `delta_activite` | réel | Même calcul sur `activite_lissee`. |
| `rang_composante`, `rang_activite` | entier | Pour les traitées : rang parmi elles-même et les 15 donneuses, du plus négatif (1) au plus positif. |
| `n_unites` | entier | Nombre d'unités du classement (16). |

---

## `reports/tables/bati_did_*.csv` : bâti par commune, différence-de-différences

Produits par `python -m src.causal.bati` (docs/DECISIONS.md, D21, partie A). Mêmes colonnes et mêmes définitions que `reports/tables/did_*.csv` (D17), sur l'indice de bâti Dynamic World (formule de D7, base 2017-2018). `indicateur` vaut `bati_elargi` (19 donneuses de D15, référence) ou `bati_base` (14 donneuses de D4, variante).

---

## `reports/tables/proximite_*.csv` : bâti des zones d'activités et lumière selon la distance aux zones

Produits par `python -m src.causal.proximite` (docs/DECISIONS.md, D21, parties B et C).

**`proximite_bati_zones.csv`** : une ligne par polygone et par trimestre, de 2017T1 à 2026T3.

| Variable | Type | Définition |
|---|---|---|
| `gid_4`, `commune`, `statut` | texte | Polygone (voir `dynamicworld_mensuel_zones.csv`). |
| `trimestre` | texte | Trimestre, `AAAAQn`. |
| `part_bati` | réel | Moyenne des `part_bati` mensuelles du trimestre (part de 0 à 1), mois avec `part_observee` < 0,5 écartés. |
| `n_mois` | entier | Nombre de mois valides dans le trimestre. |

**`proximite_effets.csv`** : une ligne par vraie zone et par fenêtre.

| Variable | Type | Définition |
|---|---|---|
| `zone` | texte | `ZAEF` ou `Haidara`. |
| `fenetre` | texte | `base`, `avant_2014_2019` ou `apres_avant_led` (variantes fixées par D21). |
| `avant`, `apres` | texte | Mois de début et de fin de chaque fenêtre. |
| `G_log` | réel | G = [moyenne de ln(indice proche) − ln(indice loin)] après − [même moyenne] avant. |
| `effet_pct` | réel | 100 × (e^`G_log` − 1). |
| `n_proche`, `n_loin` | entier | Nombre de pixels de la bande proche (1 km ou moins de la zone) et de la bande loin (plus de 2 km). |
| `rang`, `n_placebos`, `p_unilateral` | entier, entier, réel | Rang de G parmi la vraie zone et les fausses zones (1 = le plus grand), nombre de fausses zones, p unilatéral = `rang` ÷ (`n_placebos` + 1). |

**`proximite_placebos.csv`** : une ligne par fausse zone : `commune`, `lon`, `lat` (centre du pixel choisi comme centre), `n_proche`, `n_loin`, et `G_base`, `G_avant_2014_2019`, `G_apres_avant_led` (G pour chaque fenêtre, en log).

**`proximite_ecarts_annuels.csv`** : une ligne par année, de 2014 à 2026.

| Variable | Type | Définition |
|---|---|---|
| `annee` | entier | Année. |
| `ZAEF`, `Haidara` | réel | Moyenne annuelle de ln(indice proche) − ln(indice loin), moins sa moyenne d'octobre 2019 à mars 2022 (log). |
| `placebos_p05`, `placebos_p50`, `placebos_p95` | réel | Quantiles 5 %, 50 % et 95 % de la même quantité parmi les fausses zones. |

---

## `reports/tables/halo_*.csv` : test du halo de Sebta

Produits par `python -m src.causal.halo` (docs/DECISIONS.md, D22). Contrôle synthétique de D15 (20 donneuses, début en 2019T4) refait sur des sous-ensembles des pixels éclairés de Fnideq, selon leur distance à la frontière de Sebta (segment GADM). Les trimestres s'écrivent `AAAAQn`.

**`halo_effets.csv`** : une ligne par variante.

| Variable | Type | Définition |
|---|---|---|
| `variante` | texte | `Fnideq (D15, contour pondéré)` (référence de D15), `Toute la commune (pixels)`, `Sans la bande de 1 km`, `Sans la bande de 2 km` (test principal), `Sans la bande de 3 km`, `Bande de 2 km seule`. |
| `n_pixels` | entier | Nombre de pixels gardés (vide pour la référence de D15). |
| `rmspe_avant`, `ratio` | réel | RMSPE avant 2019T4 (points d'indice) et ratio RMSPE après / avant. |
| `rang`, `p_valeur` | entier, réel | Test bilatéral : rang du ratio parmi la variante et les 20 placebos de D15 (1 = le plus grand), et p = `rang` ÷ `n_unites`. |
| `ecart_standardise`, `rang_unilateral`, `p_unilateral` | réel, entier, réel | Test unilatéral : écart moyen après 2019T4 ÷ RMSPE avant, son rang (1 = le plus négatif) et p. |
| `n_unites` | entier | Nombre d'unités du classement (21). |
| `ecart_apres_pct` | réel | Écart moyen (observé − synthétique) depuis 2019T4, en % de la synthétique moyenne. |
| `ecart_phase2_pct`, `ecart_phase3_pct`, `ecart_phase4_pct` | réel | Même calcul par phase de D8 : fin de la contrebande, frontière fermée, réouverture. |

**`halo_trajectoires.csv`** : une ligne par variante et par trimestre : `variante`, `trimestre`, `observe` (indice de la variante), `synthetique` (sa Fnideq synthétique), `ecart` (`observe` − `synthetique`, en points d'indice).

---

## `data/processed/hcp_communes_elargi.csv` : population et pauvreté officielles des donneuses élargies

Mêmes variables, mêmes sources et même calcul que `hcp_communes.csv`, pour les 20 donneuses retenues par D15 (docs/DECISIONS.md, D23). Produit par `python -m src.collect.hcp --jeu elargi`. `statut` vaut `donneuse_elargie` et `unite_hcp_partagee` vaut toujours `False`. Le code HCP (`code_hcp_2024`) est le code de 2014, identique dans les trois fichiers pour ces communes urbaines.

---

## `reports/tables/h4_pauvrete_population.csv` : H4, variations 2014 → 2024 face aux donneuses

Produit par `python -m src.causal.h4` (docs/DECISIONS.md, D23). Une ligne par groupe de donneuses, variable et commune.

| Variable | Type | Définition |
|---|---|---|
| `groupe` | texte | `elargi` (20 donneuses de D15, référence) ou `base` (15 donneuses de D4, variante). |
| `variable` | texte | `var_pauvrete_pct` (variation relative du taux de pauvreté multidimensionnelle, %, principale), `var_pauvrete_pts` (en points), `var_vulnerabilite_pct`, `var_mpi_pct`, `var_population_pct`, `var_menages_pct` (%). |
| `commune`, `type` | texte | Commune ; `traitee`, `donneuse` ou `voisine` (Tétouan, sans rang). |
| `valeur` | réel | Variation de 2014 à 2024. |
| `mediane_donneuses`, `ecart_mediane` | réel | Pour les traitées : médiane des donneuses du groupe, et écart de la traitée à cette médiane. |
| `rang`, `n_unites`, `p_unilateral` | entier, entier, réel | Pour les traitées : rang parmi elle-même et les donneuses, dans le sens prédit par H4 (1 = la pauvreté qui baisse le moins, ou la population qui croît le moins), nombre d'unités, et p = `rang` ÷ `n_unites`. |

---

## `data/raw/blackmarble/blackmarble_quotidien.csv` : lumières nocturnes nuit par nuit (Black Marble)

Une ligne par commune et par nuit, dans trois fenêtres : du 20 juillet au 20 mars de 2017-2018, 2018-2019 et 2019-2020. Fnideq, M'diq, Martil et les 20 donneuses de D15. Produit par `python -m src.collect.blackmarble_quotidien_gee` (docs/DECISIONS.md, D24). Source : NASA Black Marble VNP46A2 (`NASA/VIIRS/002/VNP46A2`, 500 m), via Google Earth Engine ; Román et al. (2018), *Remote Sensing of Environment* 210, 113-143.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `commune`, `statut` | texte | | Commune et statut (`traitee` ou `donneuse_elargie`). |
| `date` | texte | `AAAA-MM-JJ` | Nuit. |
| `rad_moy` | réel | nW/cm²/sr | Radiance moyenne `DNB_BRDF_Corrected_NTL` (corrigée de la lune, non comblée) des pixels valides : `Mandatory_Quality_Flag` à 0 ou 1, bits 6-7 de `QF_Cloud_Mask` à 0 ou 1. Vide si aucun pixel valide. |
| `part_valide` | réel | part (0 à 1) | Part des pixels de la commune valides cette nuit-là. Une nuit compte dans l'analyse si elle vaut au moins 0,5. |

---

## `reports/tables/rupture_quotidienne_*.csv` : date de la rupture de 2019, nuit par nuit

Produits par `python -m src.causal.rupture_quotidienne` (docs/DECISIONS.md, D24).

**`rupture_quotidienne_serie.csv`** : une ligne par nuit du 1er août 2019 au 12 mars 2020 où Fnideq est valide.

| Variable | Type | Définition |
|---|---|---|
| `date` | texte | Nuit, `AAAA-MM-JJ`. |
| `ecart_fnideq` | réel | ln(radiance de Fnideq) − ln(moyenne de ses nuits valides à ±7 jours de la même date en 2017 et 2018). |
| `mediane_donneuses`, `n_donneuses` | réel, entier | Médiane du même écart parmi les donneuses de D15 valides cette nuit-là, et leur nombre. |
| `principale` | réel | `ecart_fnideq` − `mediane_donneuses`, si au moins 10 donneuses sont valides ; vide sinon. |

**`rupture_quotidienne_resultats.csv`** : une ligne par spécification (`principale`, `ecart_fnideq`).

| Variable | Type | Définition |
|---|---|---|
| `n_nuits` | entier | Nuits valides utilisées. |
| `date_rupture` | texte | Date de rupture de la moyenne qui minimise la somme des carrés des résidus (candidates : 15 août – 31 décembre 2019). |
| `ic90_debut`, `ic90_fin` | texte | Intervalle à 90 % de la date (bootstrap par blocs mobiles de 7 nuits, 999 tirages, graine 42). |
| `moyenne_avant`, `moyenne_apres` | réel | Moyenne de la série avant et après la rupture (log). |
| `saut_pct` | réel | 100 × (e^(`moyenne_apres` − `moyenne_avant`) − 1). |
| `ssr_min` | réel | Somme des carrés des résidus à la date estimée. |
| `ssr_2019-08-31_rel`, `ssr_2019-10-09_rel`, `ssr_2019-10-16_rel` | réel | Somme des carrés des résidus si la rupture est placée aux dates des sources, divisée par `ssr_min` (1 = aussi bien que la meilleure date). |

---

## `reports/tables/carte_ecarts_communes.csv` : écarts par commune, pour les cartes et le tableau de bord

Produit par `python -m src.viz.cartes_ecarts` (docs/DECISIONS.md, D25). Une ligne par mesure et par commune.

| Variable | Type | Définition |
|---|---|---|
| `mesure` | texte | `elargi` (lumières, contrôle synthétique de D15), `bam_depots` (dépôts, D16), `kalman` (activité fusionnée, D19) ou `pixels_lumiere` (carte pixel par pixel). |
| `commune` | texte | Commune traitée (et Alliyene pour `pixels_lumiere`). |
| `ecart_phase4_pct` | réel | Écart à la synthétique pendant la phase 4 (depuis mai 2022), en % de la synthétique (tables `sc_phases_*.csv`). |
| `rang_unilateral`, `n_unites`, `p_unilateral` | entier, entier, réel | Rang au test unilatéral, nombre d'unités et p, tels que publiés (`sc_placebos_*.csv`). |
| `ecart_pixels_median_pct` | réel | Pour `pixels_lumiere` : écart médian des pixels éclairés de la commune à l'évolution médiane des 20 donneuses de D15 (indice de D7, mai 2022-septembre 2026 face à 2014-2019), en %. |
| `n_pixels` | entier | Pour `pixels_lumiere` : nombre de pixels éclairés de la commune. |

---

## `reports/tables/melilla_*.csv` : réplication à la frontière de Melilla (Nador, Beni Ansar)

Produits par `python -m src.causal.melilla` (docs/DECISIONS.md, D26). Contrôle synthétique de D15 (lumières, 20 donneuses) et de D16 (dépôts, 15 donneuses), début du traitement en 2018T3 (`principale`) ou en 2020T2 (`variante_2020T2`). Les trimestres s'écrivent `AAAAQn`.

**`melilla_effets.csv`** : une ligne par indicateur, date et commune.

| Variable | Type | Définition |
|---|---|---|
| `indicateur` | texte | `lumieres` ou `depots`. |
| `date`, `debut` | texte | `principale` (2018Q3) ou `variante_2020T2` (2020Q2), et le trimestre de début. |
| `commune` | texte | `Nador` ou `Beni Ansar`. |
| `rmspe_avant`, `ratio` | réel | RMSPE avant le début (points d'indice) et ratio RMSPE après / avant. |
| `rang`, `p_valeur` | entier, réel | Test bilatéral : rang du ratio parmi la commune et les placebos (1 = le plus grand), p = `rang` ÷ `n_unites`. |
| `ecart_standardise`, `rang_unilateral`, `p_unilateral` | réel, entier, réel | Test unilatéral : écart moyen après ÷ RMSPE avant, son rang (1 = le plus négatif) et p. |
| `n_unites` | entier | 21 (lumières) ou 16 (dépôts). |
| `ecart_apres_pct` | réel | Écart moyen (observé − synthétique) depuis le début, en % de la synthétique. |
| `ecart_phase2_pct`, `ecart_phase3_pct`, `ecart_phase4_pct` | réel | Même calcul par phase de Melilla : douane fermée et portage actif (2018T3-2020T1), frontière fermée et fin du portage (2020T2-2022T1), réouverture (depuis 2022T2). Pour la variante, la phase 2 est avant le début. |

**`melilla_trajectoires.csv`** : une ligne par indicateur, date, commune et trimestre : `observe`, `synthetique`, `ecart` (points d'indice).

**`melilla_placebos.csv`** : une ligne par indicateur, date et donneuse traitée à tort : `ratio` et `ecart_standardise` (mêmes définitions).

---

## `data/processed/selection_donneuses_bam.csv` : application de la règle des donneuses bancaires de tout le pays

Une ligne par localité de Bank Al-Maghrib, sauf les trois traitées (243 lignes). Produit par `python -m src.collect.donneuses_bam` (docs/DECISIONS.md, D27). Ne contient que des dépôts d'avant 2019.

| Variable | Type | Définition |
|---|---|---|
| `code_localite`, `localite` | texte | Code et nom de la localité dans les PDF de Bank Al-Maghrib. |
| `rattachement` | texte | `manuel (D16)` (correspondance de `config/correspondance_bam.csv`), `nom identique` (nom sans accents ni signes égal à celui d'une seule commune GADM) ou vide. |
| `gid_4`, `nom_gadm`, `province_gadm`, `region_gadm`, `type_gadm` | texte | Commune GADM 4.1 rattachée, sa province, sa région et son type (`CommuneUrbaine` ou `CommuneRural`). |
| `depots_moy_2014_2018_kdh` | réel | Dépôts mensuels moyens de 2014 à 2018, en milliers de DH. |
| `mois_manquants` | entier | Mois où les trois traitées ont dépôts et crédits, mais pas cette localité. |
| `c1_rattachee` … `c5_complete` | booléen | Critères 1 à 5 de D27 : rattachement, commune urbaine, hors zone frontalière, taille entre min(traitées) ÷ 1,5 et max(traitées) × 1,5, série complète. |
| `retenue` | booléen | Vrai si les cinq critères sont remplis. |
| `motif_exclusion` | texte | Premier critère manqué. |

---

## `data/processed/indice_bam_elargi.csv` : indices bancaires avec les donneuses de tout le pays

Mêmes variables, même formule et même période que `indice_bam.csv` (D16), pour Fnideq, M'diq, Martil et les 37 donneuses retenues par D27 (`selection_donneuses_bam.csv`). Produit par `python -m src.indicator.indice_bam --jeu elargi`. `commune` est le nom de la localité BAM, en minuscules avec une majuscule à chaque mot (« Ain Harrouda »), `gid_4` la commune GADM rattachée. Pas de Tétouan dans ce fichier.

---

## `reports/tables/equivalent_pib.csv` : équivalent PIB de l'écart de lumière

Produit par `python -m src.causal.equivalent_pib` (docs/DECISIONS.md, D29). Une ligne par source, commune et période.

| Variable | Type | Définition |
|---|---|---|
| `source` | texte | Contrôle synthétique d'origine : `D15 (référence)`, `D28 sans juin`, `D28 sans l'été`, `D28 fin en juin 2026`, `D22 sans la bande de 2 km`. |
| `commune`, `periode` | texte | Commune traitée ; `depuis 2019Q4` ou `phase 4 (depuis mai 2022)`. |
| `ecart_lumiere_pct` | réel | Écart de lumière à la synthétique, en % de la synthétique. |
| `equivalent_pib_eps_0262_pct`, `equivalent_pib_eps_0295_pct`, `equivalent_pib_eps_036_pct` | réel | 100 × [(1 + écart/100)^ε − 1], avec les élasticités de Roberts (2021, p. 5) : 0,262 et 0,295 (2012T3-2020T1), 0,36 (2014T1-2020T1). Ordre de grandeur, pas une mesure du PIB. |

---

## `reports/tables/concordance_*.csv` : concordance des retournements lumière / dépôts

Produits par `python -m src.causal.concordance` (docs/DECISIONS.md, D30). Écart à la tendance de ln(indice trimestriel) : résidu sur une tendance linéaire (`lineaire`) ou sur des effets d'année (`annee`).

**`concordance_communes.csv`** : une ligne par tendance et par commune (15 donneuses de D16 et 3 traitées).

| Variable | Type | Définition |
|---|---|---|
| `tendance`, `commune`, `type` | texte | Type de tendance retirée ; commune ; `donneuse` ou `traitee`. |
| `n_trimestres` | entier | Trimestres où la lumière et les dépôts ont tous deux une valeur. |
| `accords`, `C` | entier, réel | Trimestres où les deux séries sont du même côté de leur tendance, et leur part. |
| `n_bascules_depots` | entier | Passages des dépôts d'un côté à l'autre de leur tendance, entre deux trimestres consécutifs disponibles. |
| `s0`, `S0` | entier, réel | Passages des dépôts accompagnés d'un passage de la lumière le même trimestre, et leur part (mesure de Roberts, 2021). |
| `s1`, `S1` | entier, réel | Même chose à un trimestre près. |

**`concordance_test.csv`** : une ligne par tendance et par mesure (`C`, `S0`, `S1`), calculée sur les 15 donneuses regroupées.

| Variable | Type | Définition |
|---|---|---|
| `observe` | réel | Valeur avec la lumière et les dépôts de la même commune. |
| `moyenne_hasard`, `p95_hasard` | réel | Moyenne et 95ᵉ centile quand on associe la lumière d'une donneuse aux dépôts d'une autre (permutation sans point fixe). |
| `p` | réel | Part des 999 tirages au hasard au moins aussi élevés que l'observé. |
| `tirages` | entier | Nombre de tirages (999, graine 42). |

---

## `data/processed/enclaves.geojson` : contours de Ceuta et de Melilla

Deux polygones, depuis geoBoundaries v6.0.0, niveau ADM1 (licence CC BY 4.0), via Google Earth Engine (`WM/geoLab/geoBoundaries/600/ADM1`). Produit par `python -m src.collect.enclaves` (docs/DECISIONS.md, D31). Champs : `gid_4` (identifiant geoBoundaries `shapeID`), `commune` (`Ceuta` ou `Melilla`), `statut` (`enclave`), `nom_geoboundaries`, `source`.

---

## `data/raw/viirs/viirs_mensuel_enclaves.csv` et `data/processed/indice_mensuel_enclaves.csv` : lumières de Ceuta et de Melilla

Mêmes variables, mêmes calculs et même période que `viirs_mensuel_communes.csv` et `indice_mensuel.csv` (D1, D2, D7), pour Ceuta et Melilla (D31). Produits par `python -m src.collect.viirs_gee --jeu enclaves --fin 2026-09`, puis `python -m src.indicator.indice --jeu enclaves`. `statut` vaut `enclave`.

---

## `data/raw/puertos/puertos_fichiers.csv` : les bulletins mensuels de Puertos del Estado

Une ligne par classeur Excel téléchargé (108, de 2014-01 à 2022-12). Produit par `python -m src.collect.puertos` (docs/DECISIONS.md, D31). Les classeurs eux-mêmes sont dans `data/raw/puertos/xlsx/`, hors Git.

| Variable | Type | Définition |
|---|---|---|
| `annee`, `mois` | entier | Mois du bulletin. |
| `titre` | texte | Titre du mois sur la page de Puertos del Estado (« Octubre 2019 »). |
| `url` | texte | Adresse de téléchargement du classeur. |
| `nom_origine` | texte | Nom du fichier donné par le serveur (« 10 Octubre 2019.xlsx »). |
| `fichier` | texte | Nom du fichier dans le cache local (`AAAA_MM.xlsx`). |
| `taille_octets`, `sha256` | entier, texte | Taille et empreinte du classeur téléchargé. |

---

## `data/raw/puertos/puertos_mensuel.csv` : trafic mensuel des ports de Ceuta et de Melilla

Une ligne par port, indicateur et mois, de 2014-01 à 2022-12. Produit par `python -m src.collect.puertos` (D31). Source : Puertos del Estado, estadística mensual. Valeur du mois de l'année en cours, lue dans le tableau principal de chaque feuille.

| Variable | Type | Définition |
|---|---|---|
| `mois` | texte | `AAAA-MM`. |
| `port` | texte | `Ceuta`, `Melilla` ou `Total des ports` (toutes les Autorités portuaires de l'État). |
| `indicateur` | texte | `trafic_total_t` (trafic portuaire, tonnes), `marchandise_generale_t` (tonnes), `roro_t` (trafic Ro-Ro, tonnes), `roro_remorques_u` (remorques, semi-remorques et plateformes Ro-Ro, unités, 2017-2022 seulement), `passagers_n` (passagers en régime de transport et de croisière), `vehicules_passage_u` (automobiles en régime de passage), `vehicules_marchandise_u` (voitures, autocars et camions en régime de marchandise, unités, 2017-2022 seulement). |
| `valeur` | réel | Valeur du mois. |

---

## `reports/tables/sebta_port_glissements.csv` : trafic Ro-Ro autour du choc

Produit par `python -m src.viz.sebta` (D31). Une ligne par mois, d'octobre 2019 à février 2020 : variation du trafic Ro-Ro (tonnes) par rapport au même mois de l'année précédente, en %, pour `Ceuta`, `Melilla` et `Total des ports`.

---

## `data/raw/blackmarble/blackmarble_gee_mensuel_communes.csv` et `data/raw/blackmarble/blackmarble_gee_mensuel_elargi.csv` : Black Marble mensuel refait dans Earth Engine, sans et avec masque

Une ligne par commune et par mois, de 2014-01 à 2026-09 : les 23 communes de `communes.geojson`, et les 20 donneuses de D15 (`communes_elargi.geojson`). Produits par `python -m src.collect.blackmarble_mensuel_gee --fin 2026-09` (docs/DECISIONS.md, D33). Source : NASA Black Marble VNP46A2 (`NASA/VIIRS/002/VNP46A2`), via Google Earth Engine ; Román et al. (2018), *Remote Sensing of Environment* 210, 113-143. La valeur du mois d'un pixel est la moyenne de ses nuits valides (`DNB_BRDF_Corrected_NTL`, `Mandatory_Quality_Flag` à 0 ou 1, bits 6-7 de `QF_Cloud_Mask` à 0 ou 1). Les sommes pondèrent chaque pixel par sa part de surface dans la commune.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv` ; `donneuse_elargie` dans le fichier `_elargi`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_brut` | réel | nW/cm²/sr (somme) | Somme des radiances sur toute la commune, sans masque (comme `sol_bm` de D18). |
| `sol_masque` | réel | nW/cm²/sr (somme) | Somme des radiances positives, chaque pixel pondéré par la part de sa surface couverte par des pixels éclairés de D2 (0, ¼, ½, ¾ ou 1 : les grilles NOAA et Black Marble sont décalées d'un demi-pixel). |
| `part_sans_obs` | réel | part (0 à 1) | Part de la surface éclairée sans aucune nuit valide dans le mois. Le mois est mis à vide dans l'indice au-delà de 0,5 (D2) ; maximum observé : 0,02. |
| `nuits_moy` | réel | nuits | Nombre moyen de nuits valides par pixel éclairé dans le mois. |
| `n_pix_eclaires`, `n_pix_total` | réel | pixels | Surface éclairée et surface totale de la commune, en pixels (pondérés par leur part dans la commune). |

---

## `data/processed/indice_bm_gee.csv`, `data/processed/indice_bm_gee_brut.csv` et `data/processed/indice_bm_gee_elargi.csv` : indice d'activité mensuel, Black Marble Earth Engine

Une ligne par commune et par mois, de 2014-01 à 2026-09. Produits par `python -m src.indicator.indice --jeu bm_gee`, `bm_gee_brut` et `bm_gee_elargi` (docs/DECISIONS.md, D33). Même calcul que `indice_mensuel.csv` (D7, avec le filtre de qualité de D2) : sur `sol_masque` pour `indice_bm_gee.csv` et `indice_bm_gee_elargi.csv` (donneuses de D15), sur `sol_brut` pour `indice_bm_gee_brut.csv`.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_masque` ou `sol_brut` | réel | nW/cm²/sr (somme) | Repris du fichier brut ci-dessus. |
| `indice` | réel | base 100 | 100 × la somme du mois ÷ moyenne du même mois calendaire sur 2014-2018. |

---

## `data/raw/viirs/viirs_mensuel_bam.csv` et `data/processed/indice_mensuel_bam.csv` : lumières des donneuses bancaires de tout le pays

Mêmes variables, mêmes calculs et même période que `viirs_mensuel_communes.csv` et `indice_mensuel.csv` (D1, D2, D7), pour les 37 donneuses bancaires de D27 (D34). Contours : `python -m src.collect.contours_donneuses_bam`, qui écrit `data/processed/communes_bam_elargi.geojson` (gitignoré, licence GADM) à partir des `gid_4` de `selection_donneuses_bam.csv` ; les noms de communes sont ceux de `indice_bam_elargi.csv`. Produits par `python -m src.collect.viirs_gee --jeu bam --fin 2026-09`, puis `python -m src.indicator.indice --jeu bam`. `statut` vaut `donneuse_bam`. Tan Tan n'a aucun pixel éclairé dans son contour GADM : son indice est vide.

---

## `data/processed/indice_kalman_elargi.csv` : activité estimée par le filtre de Kalman, donneuses de tout le pays

Mêmes variables et même modèle que `indice_kalman.csv` (D19), avec les donneuses bancaires de D27 au lieu de celles de D16, et sans Tétouan (docs/DECISIONS.md, D34). Une ligne par commune et par mois : Fnideq, M'diq, Martil et 36 donneuses (Tan Tan retirée, lumière vide), de 2014-01 à 2026-09. Produit par `python -m src.indicator.kalman --jeu elargi`. `y_lumiere` vient de `indice_mensuel.csv` (traitées) et de `indice_mensuel_bam.csv` (donneuses), `y_depots` de `indice_bam_elargi.csv`. Les tables `reports/tables/kalman_parametres_elargi.csv` et `kalman_led_elargi.csv` ont les mêmes colonnes que leurs équivalents de D19.

---

## `data/raw/sentinel1/sentinel1_mensuel_communes.csv`, `data/raw/sentinel1/sentinel1_mensuel_elargi.csv` et `data/raw/sentinel1/sentinel1_mensuel_zones.csv` : rétrodiffusion radar Sentinel-1

Une ligne par polygone et par mois, de 2015-01 à 2026-09 : les 23 communes de `communes.geojson`, les 20 donneuses de D15 (`communes_elargi.geojson`) et les 7 polygones des zones de D21 (`anneaux_zones.geojson`). Produits par `python -m src.collect.sentinel1_gee --fin 2026-09` (docs/DECISIONS.md, D35). Source : Copernicus Sentinel-1 GRD (`COPERNICUS/S1_GRD`, signal calibré, débruité et corrigé du relief), mode IW, 10 m, via Google Earth Engine. Pour les communes, la moyenne porte sur la zone éclairée de D2 ; pour les zones, sur tout le polygone. Calcul à 20 m.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (pour les zones : `zone`, `anneau_1km`, `anneau_2km`, `reste`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `orbite`, `passage` | entier, texte | | Orbite relative fixe du polygone (celle qui a le plus d'images sur son centre ; celle de Fnideq pour les zones) et son sens (`ASCENDING` ou `DESCENDING`). |
| `n_images` | entier | images | Nombre d'images de cette orbite dans le mois. |
| `vv`, `vh` | réel | σ⁰ linéaire (sans unité) | Rétrodiffusion moyenne en polarisation VV et VH : moyenne des images du mois en unités linéaires (10^(dB ÷ 10)), puis moyenne des pixels. Vide si aucune image. |
| `part_valide` | réel | part (0 à 1) | Part de la surface mesurée qui a une valeur ce mois-là. Un mois compte dans l'analyse si elle vaut au moins 0,5. |

---

## `reports/tables/radar_*.csv` : test du bâti au radar et zones d'activités

Produits par `python -m src.causal.radar` (D35). `radar_did_effets.csv`, `radar_did_placebos.csv` et `radar_did_evenements.csv` ont les colonnes de `bati_did_*.csv` (D21) ; `indicateur` vaut `radar_elargi` (19 donneuses de D15) ou `radar_base` (15 donneuses de D4). `radar_zones_trimestriel.csv` : une ligne par polygone des zones et par trimestre, avec `vv` moyen et `indice` (base 100 = moyenne 2015-2018, sans correction de la saison).

---

## `data/raw/ookla/ookla_fichiers.csv` : les fichiers Ookla téléchargés

Une ligne par trimestre (31, de 2019T1 à 2026T3). Produit par `python -m src.collect.ookla --fin 2026Q3` (docs/DECISIONS.md, D37). Les fichiers Parquet ont été effacés après extraction ; ce fichier permet de vérifier qu'une relance télécharge les mêmes.

| Variable | Type | Définition |
|---|---|---|
| `trimestre` | texte | `AAAAQn`. |
| `url` | texte | Adresse du fichier Parquet (tuiles mobiles). |
| `taille_octets`, `sha256` | entier, texte | Taille et empreinte du fichier téléchargé. |

---

## `data/raw/ookla/ookla_trimestriel_communes.csv` : appareils et tests Speedtest par commune

Une ligne par commune et par trimestre, de 2019T1 à 2026T3 : les 23 communes de `communes.geojson` et les donneuses de D15 qui n'y sont pas. Produit par `python -m src.collect.ookla --fin 2026Q3` (D37). Source : Speedtest by Ookla Global Fixed and Mobile Network Performance Maps, tuiles mobiles de zoom 16 (environ 600 m), licence CC BY-NC-SA 4.0. Une tuile va à la commune GADM qui contient son centre. **2022T1 est presque vide pour la zone** (195 appareils contre environ 3 900 les trimestres voisins) : trou de données d'Ookla.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants ; `statut` de `communes.geojson`, ou `donneuse_elargie`. |
| `donneuse_d15` | booléen | | Vrai si la commune est une donneuse de D15. |
| `trimestre` | texte | `AAAAQn` | Trimestre. |
| `n_tuiles` | entier | tuiles | Tuiles de la commune avec au moins un test ce trimestre. |
| `tests` | entier | tests | Somme des tests de débit mobile. |
| `devices` | entier | appareils | Somme, sur les tuiles, des appareils distincts qui ont fait un test (un appareil vu dans deux tuiles compte deux fois). |
| `avg_d_kbps` | réel | kbit/s | Débit descendant moyen, pondéré par les tests. Vide sans test. |

---

## `reports/tables/presence_ookla_*.csv` : test de présence (Ookla)

Produits par `python -m src.causal.presence` (D37). `presence_ookla_ecarts.csv` : une ligne par mesure (`devices` ou `tests`), groupe de donneuses (`D15` ou `D4`), phase et commune, avec `ecart_log` (moyenne de y sur la phase, moins celle des donneuses), `ecart_pct`, et pour les traitées `rang`, `n_unites`, `p_unilateral`. `presence_ookla_series.csv` : y = ln(appareils) − ln(appareils du même trimestre de 2019), par commune et par trimestre (T1 à T3), donneuses de D15.

---

## `reports/tables/el_jadida_*.csv` : le placebo d'El Jadida (dépôts)

Produits par `python -m src.causal.placebo_el_jadida` (docs/DECISIONS.md, D38). `el_jadida_placebo.csv` : la jumelle d'El Jadida trimestre par trimestre (`observe`, `synthetique`, `ecart`, `ecart_pct`). `el_jadida_croissance.csv` : croissance annuelle moyenne des dépôts de chaque donneuse de D16, en %, de 2014 à 2018 et de 2018 à 2025, et leur différence (`ralentissement`). `el_jadida_guichets.csv` : guichets en juin de chaque année, pour El Jadida, ses localités voisines et le Maroc (`MAROC`). `el_jadida_dar_bouazza.csv` : poids de Dar Bouazza dans la synthétique des dépôts de chaque traitée (D16) et sa part dans le niveau de la synthétique en phase 4, en %.

---

## `data/raw/viirs/viirs_mensuel_regions.csv` et `data/raw/viirs/viirs_annuel_regions.csv` : lumières des régions du Maroc

Produits par `python -m src.collect.viirs_regions_gee --project fnideq-datathon` (docs/DECISIONS.md, D40). Régions : geoBoundaries ADM1 (`WM/geoLab/geoBoundaries/600/ADM1`), sans Laâyoune-Sakia El Hamra (contour incomplet) ; Dakhla-Oued Ed-Dahab est absente de geoBoundaries. Mêmes définitions que `viirs_mensuel_communes.csv` (D2).

`viirs_mensuel_regions.csv`, une ligne par région et par mois, de 2014-01 à 2024-12 :

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `region`, `id_region` | texte | | Nom et identifiant geoBoundaries de la région. |
| `aire_km2` | réel | km² | Surface du contour. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_brut` | réel | nW/cm²/sr × pixels | Somme des radiances, sans filtre. |
| `sol_masque` | réel | nW/cm²/sr × pixels | Somme des radiances positives sur les pixels éclairés (D2). |
| `cf_cvg_moy` | réel | observations | Nombre moyen d'observations sans nuage par pixel. |
| `part_sans_obs` | réel | part (0-1) | Part des pixels éclairés sans observation dans le mois. |
| `n_pix_eclaires`, `n_pix_total` | réel | pixels | Pixels éclairés et pixels de la région (pondérés par leur part dans le contour). |

`viirs_annuel_regions.csv`, une ligne par région et par année, de 2014 à 2024 :

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `region` | texte | | Nom geoBoundaries de la région. |
| `annee` | entier | | Année. |
| `sol_masque`, `sol_brut` | réel | nW/cm²/sr × pixels | Moyenne des mois retenus (`part_sans_obs` ≤ 0,5). |
| `n_mois` | entier | mois | Mois retenus (12 pour toutes les régions et toutes les années). |
| `sol_vnl` | réel | nW/cm²/sr × pixels | Somme de `average_masked` (positif) du composite annuel NOAA VNL V2.1 ou V2.2 de l'année. |

---

## `data/raw/hcp/comptes_regionaux/sources.csv` : les fichiers des comptes régionaux du HCP

Une ligne par fichier téléchargé (8). Produit par `python -m src.collect.comptes_regionaux` (D40). Voir aussi `data/raw/hcp/SOURCE.md`.

| Variable | Type | Définition |
|---|---|---|
| `fichier` | texte | Nom du fichier dans `data/raw/hcp/comptes_regionaux/`. |
| `adresse` | texte | Adresse du fichier sur le site du HCP. |
| `page` | texte | Page de la publication qui donne ce lien. |
| `octets`, `sha256` | entier, texte | Taille et empreinte du fichier. |
| `type_reel` | texte | Format d'après les premiers octets : `.pdf`, `.zip` (xlsx, docx) ou `.ole` (Word 97-2003). |
| `telecharge_le` | date | Date du téléchargement. |

---

## `data/processed/pib_regions.csv` : croissance du PIB des régions, 2015-2024

Une ligne par région (les 12 du HCP) et par année. Produit par `python -m src.clean.comptes_regionaux` (D40).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `num_region` | entier | | Numéro de la région dans les publications du HCP (1 à 12). |
| `region` | texte | | Nom HCP de la région. |
| `region_geoboundaries` | texte | | Nom de la région dans geoBoundaries ; vide pour Laâyoune-Saguia al Hamra et Dakhla-Oued ed Dahab (pas de contour utilisable). |
| `annee` | entier | | Année. |
| `croissance_pct` | réel | % | Croissance du PIB en volume. 2015-2018 : tableau de la base 2007 ; 2019-2024 : publication de l'année (première estimation). |
| `base_comptes` | entier | | Base des comptes nationaux (2007 ou 2014). |
| `source` | texte | | Fichier d'où vient `croissance_pct`. |
| `croissance_revisee_pct` | réel | % | Croissance de la même année révisée dans la publication suivante (2018 à 2023) ; vide sinon. Contrôle non prévu par D40. |
| `source_revisee` | texte | | Fichier d'où vient la valeur révisée. |

---

## `reports/tables/elasticite_regionale*.csv` : élasticité du PIB à la lumière sur les régions

Produits par `python -m src.causal.elasticite_regionale` (D40).

`elasticite_regionale.csv`, une ligne par variante :

| Variable | Type | Définition |
|---|---|---|
| `variante` | texte | Modèle principal, variantes (a) à (g) de D40, contrôle non prévu. |
| `n_obs`, `n_regions`, `annees` | entier, entier, texte | Taille de l'échantillon. |
| `beta` | réel | Élasticité du PIB à la lumière (coefficient de Δln(lumière) sur Δln(PIB)). |
| `se_cr1` | réel | Écart-type groupé par région (CR1), indicatif. |
| `t` | réel | `beta` / `se_cr1`. |
| `p_wcr` | réel | p-valeur bilatérale du wild cluster bootstrap avec l'hypothèse nulle imposée. |
| `ic95_bas`, `ic95_haut` | réel | Intervalle à 95 % par bootstrap-t non contraint. |
| `n_combinaisons` | entier | Combinaisons de signes énumérées (2 puissance le nombre de régions). |

`elasticite_regionale_equivalent_pib.csv` : une ligne par période et par élasticité (Roberts 2021 et D40), avec `ecart_lumiere_pct` (écart de lumière de Fnideq, D15), `valeur_elasticite` et `equivalent_pib_pct` = 100 × [(1 + écart/100)^ε − 1].

`elasticite_regionale_panel.csv` : le panel utilisé, une ligne par région et par année (2015-2024), avec les colonnes de `pib_regions.csv` et de `viirs_annuel_regions.csv`, plus `dln_pib`, `dln_pib_revise`, `dln_sol_masque` et `dln_sol_vnl` (différences de logarithmes d'une année à l'autre).

---

## `data/raw/no2/no2_mensuel_communes.csv` : NO₂ troposphérique par commune (Sentinel-5P)

Une ligne par commune, géométrie et mois, de 2018-07 à 2026-10. Produit par `python -m src.collect.no2_gee --project fnideq-datathon --fin 2026-10` (docs/DECISIONS.md, D42). Source : Copernicus Sentinel-5P TROPOMI, produit hors ligne de niveau 3 dans Earth Engine (`COPERNICUS/S5P/OFFL/L3_NO2`), grille de 0,01° ; pixels de mauvaise qualité déjà retirés.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants GADM et statut (`traitee`, `donneuse`, `donneuse_elargie`). |
| `donneuse_d4`, `donneuse_d15` | booléen | | Vrai si la commune est une donneuse de D4 ou de D15. |
| `geometrie` | texte | | `commune` (contour GADM) ou `zone_5km` (contour élargi de 5 km, sans Ceuta ni Melilla). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `no2_mol_m2` | réel | mol/m² | Colonne troposphérique de NO₂ : moyenne des passages du mois, puis moyenne sur la géométrie. |
| `jours_moy` | réel | passages | Nombre moyen de passages valides par pixel dans le mois. |

---

## `reports/tables/no2_*.csv` : test du NO₂ (Sentinel-5P)

Produits par `python -m src.causal.no2` (D42). `no2_ecarts.csv` : une ligne par géométrie (`commune`, `zone_5km`), groupe de donneuses (`D15`, `D4`), phase et commune, avec `ecart_log` (moyenne de y sur la phase, moins celle des donneuses), `ecart_pct`, et pour les traitées `rang_unilateral`, `rang_bilateral`, `n_unites`, `p_unilateral`, `p_bilateral`. `no2_series.csv` : y = ln(NO₂ du mois) − ln(NO₂ du même mois d'octobre 2018 - septembre 2019), par commune et par mois, contour de la commune, traitées et donneuses de D15.

---

## `data/raw/esri/esri_bati_annuel.csv` : part de bâti annuelle (carte Esri 10 m)

Une ligne par polygone et par année, de 2017 à 2025. Produit par `python -m src.collect.esri_lulc_gee --project fnideq-datathon` (docs/DECISIONS.md, D44). Source : Esri, Impact Observatory et Microsoft, « 10m Annual Land Use Land Cover » (9 classes), catalogue communautaire d'Earth Engine.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `id` | texte | | `gid_4` GADM pour une commune ; identifiant de `anneaux_zones.geojson` pour une zone. |
| `nom`, `statut` | texte | | Nom et statut (`traitee`, `donneuse`, `donneuse_elargie`, `zone`, `anneau_1km`, `anneau_2km`, `reste`). |
| `type` | texte | | `commune` ou `zone`. |
| `annee` | entier | | Année de la carte. |
| `part_bati` | réel | part (0-1) | Part des pixels de 10 m classés « bâti » (classe 7). |
| `part_nuages` | réel | part (0-1) | Part des pixels classés « nuages » (classe 10). |
| `n_pixels` | réel | pixels | Nombre de pixels de 10 m du polygone. |

---

## `reports/tables/esri_*.csv` : test du bâti Esri

Produits par `python -m src.causal.bati_esri` (D44). `esri_ecarts.csv` : une ligne par groupe de donneuses (`D15`, `D4`), période « après » (`2020-2025` ou `2022-2025 (variante b)`) et commune, avec `ecart_log` (différence-de-différences de ln(part bâtie) face à la moyenne des donneuses), `ecart_pct`, et pour les traitées `rang_unilateral`, `n_unites`, `p_unilateral`. `esri_zones.csv` : part bâtie en %, par année, de la ZAEF, de Haidara, de leurs anneaux et du reste de Fnideq.

---

## `data/raw/sentinel2/s2_indices_zones.csv` : indices Sentinel-2 des zones d'activités

Une ligne par polygone et par trimestre, de 2017T2 à 2026T3. Produit par `python -m src.collect.s2_indices_gee --project fnideq-datathon` (docs/DECISIONS.md, D45). Source : Sentinel-2 niveau 2A harmonisé ; pixels gardés d'après la classification de scène (classes 4, 5, 6, 7, 11) ; 20 m.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `id`, `nom`, `statut` | texte | | Polygone de `anneaux_zones.geojson` (zone, anneau, reste de Fnideq). |
| `validee` | booléen | | Faux pour Haidara et ses anneaux (contour non validé). |
| `trimestre` | texte | `AAAAQn` | Trimestre. |
| `n_images` | entier | images | Images Sentinel-2 du trimestre sur l'ensemble des polygones. |
| `ndbi` | réel | indice (−1 à 1) | (B11 − B8) / (B11 + B8) : médiane du trimestre par pixel, moyenne sur le polygone. |
| `bsi` | réel | indice (−1 à 1) | [(B11 + B4) − (B8 + B2)] / [(B11 + B4) + (B8 + B2)] : même calcul. |
| `part_valide` | réel | part (0-1) | Part du polygone avec au moins un pixel valide dans le trimestre. |

---

## `reports/tables/s2_*.csv` : chantiers des zones (Sentinel-2)

Produits par `python -m src.causal.chantiers_zones` (D45). `s2_chantiers.csv` : la lecture prévue, par polygone et par indice (`BSI`, `NDBI`) : `ref_moyenne`, `ref_ecart_type` et `n_trimestres_ref` (2017-2018), `seuil` (moyenne + 2 écarts-types), `premier_depassement` (vide : aucun), `n_depassements`, `n_trimestres_apres`, `valeur_2026T3`. `s2_amplitude_saisonniere.csv` (constat non prévu par D45) : par polygone et par année, `bsi_amplitude` et `ndbi_amplitude` (trimestre le plus haut moins le plus bas), `n_trimestres` (au moins 3).

---

## `data/raw/wikipedia/wikipedia_vues_mensuelles.csv` : consultations des articles de Wikipédia

Une ligne par ville, langue et mois, de 2015-07 à 2026-10. Produit par `python -m src.collect.wikipedia --fin 2026-10` (docs/DECISIONS.md, D46). Source : API publique de Wikimedia (pageviews), vues des utilisateurs (sans les robots), tous accès. Les redirections ne sont pas comptées.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `ville` | texte | | Fnideq, M'diq, Martil, Tétouan, Larache, Assilah, Al Hoceima, Essaouira ou El Jadida. |
| `langue` | texte | | `fr`, `ar`, `en` ou `es`. |
| `article` | texte | | Titre exact de l'article dans cette langue. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `vues` | entier | vues | Consultations du mois. |

---

## `reports/tables/wikipedia_indice.csv` : attention portée aux villes

Produit par `python -m src.viz.attention_wikipedia` (D46). Une ligne par mois ; une colonne par ville : vues des quatre langues additionnées, base 100 = moyenne de 2016 à 2018 ; plus `Moyenne des 5 villes de comparaison` (Larache, Assilah, Al Hoceima, Essaouira, El Jadida).

---

## `data/raw/bam/bam_comptes_fichiers.csv` : les PDF des comptes de dépôt de Bank Al-Maghrib

Une ligne par fin d'année (11, de 2014 à 2024). Produit par `python -m src.collect.bam_comptes` (docs/DECISIONS.md, D47). Les PDF sont dans `data/raw/bam/comptes/`, non versionnés ; ce fichier permet de vérifier qu'une relance télécharge les mêmes.

| Variable | Type | Définition |
|---|---|---|
| `annee` | entier | Fin d'année du fichier (31 décembre). |
| `url` | texte | Adresse du PDF sur bkam.ma. |
| `fichier` | texte | Nom local (`comptes_depot_AAAA.pdf`). |
| `taille_octets`, `sha256` | entier, texte | Taille et empreinte du PDF. |

---

## `data/processed/bam_comptes_localites.csv` : comptes de dépôt par localité et par catégorie de déposant

Une ligne par localité et par fin d'année, de 2014 à 2024. Produit par `python -m src.clean.bam_comptes` (D47), section « Total des comptes » des PDF. Chaque ligne passe le contrôle : le total égale la somme des six catégories, à 2 près.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `annee` | entier | | Fin d'année. |
| `code_localite`, `localite` | texte | | Code et nom Bank Al-Maghrib (Fnideq 726, Martil 727, M'diq 728). |
| `n_res_dh`, `mt_res_dh` | entier | comptes ; milliers de DH | Comptes en dirhams des résidents : nombre et montant. |
| `n_mre_dh`, `mt_mre_dh` | entier | comptes ; milliers de DH | Comptes en dirhams des Marocains résidant à l'étranger. |
| `n_autres_dh`, `mt_autres_dh` | entier | comptes ; milliers de DH | Comptes en dirhams des autres non-résidents. |
| `n_res_devises`, `mt_res_devises`, `n_mre_devises`, `mt_mre_devises`, `n_autres_devises`, `mt_autres_devises` | entier | comptes ; milliers de DH | Les mêmes, pour les comptes en devises. |
| `n_total`, `mt_total` | entier | comptes ; milliers de DH | Total de la localité. |

---

## `reports/tables/depots_residents_*.csv` : dépôts des résidents et part des MRE

Produits par `python -m src.causal.depots_residents` (D47). `depots_residents_ecarts.csv` : une ligne par mesure (`residents`, `total (variante c)`, `MRE (variante d)`), groupe de donneuses (`D16`, `D27`), période « après » et traitée, avec `ecart_log`, `ecart_pct`, `rang_unilateral`, `n_unites`, `p_unilateral`. `depots_residents_part_mre.csv` : part des MRE dans les dépôts (%), par année, pour les trois traitées et la médiane des donneuses de D16 et de D27.

---

## `data/raw/ine/ine_hotels_mensuel.csv` : hôtellerie mensuelle en Espagne, Ceuta et Melilla (INE)

Une ligne par unité, mesure, résidence et mois, de 2014-01 à 2026-10. Produit par `python -m src.collect.ine_hotels` (docs/DECISIONS.md, D48). Source : INE, Encuesta de Ocupación Hotelera, table 2074, par l'API JSON de l'INE.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `code_serie` | texte | | Code INE de la série. |
| `niveau` | texte | | `province` (50), `communaute` (17 communautés, Ceuta et Melilla) ou `national`. |
| `unite` | texte | | Nom de la province, de la communauté ou de la ville autonome. |
| `mesure` | texte | | `viajeros` (voyageurs) ou `pernoctaciones` (nuitées). |
| `residence` | texte | | `Total`, `Residentes en España` ou `Residentes en el Extranjero`. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `type_donnee` | texte | | `Definitivo` ou `Provisional`, selon l'INE. |
| `valeur` | réel | voyageurs ou nuitées | Valeur du mois. |

---

## `reports/tables/sebta_hotels_ecarts.csv` : hôtellerie de Ceuta face aux provinces

Produit par `python -m src.causal.sebta_hotels` (D48). Une ligne par mesure, phase (2 : test ; 4 : description) et unité (Ceuta, Melilla), avec `valeur_log` (glissement annuel moyen en phase 2, écart au même mois de 2018-2019 en phase 4), `moyenne_provinces_log`, `ecart_log`, `ecart_pct`, et pour Ceuta `rang_unilateral`, `n_unites` (51) et `p_unilateral`.

---

## `data/raw/onp/onp_fichiers.csv` : les rapports statistiques de l'ONP

Une ligne par rapport (13 : 2014 à 2025, et octobre 2026). Produit par `python -m src.collect.onp` (docs/DECISIONS.md, D49). Les PDF sont dans `data/raw/onp/`, non versionnés.

| Variable | Type | Définition |
|---|---|---|
| `periode` | texte | Année du rapport (`AAAA`), ou `2026-10` pour le rapport partiel d'octobre 2026. |
| `url` | texte | Adresse du PDF sur onp.ma. |
| `fichier` | texte | Nom local (`onp_rapport_….pdf`). |
| `taille_octets`, `sha256` | entier, texte | Taille et empreinte du PDF. |

---

## `data/processed/onp_ports_annuel.csv` : pêche côtière et artisanale débarquée par port

Une ligne par port et par année, de 2014 à 2025. Produit par `python -m src.clean.onp` (D49), tableau « Produits commercialisés de la pêche côtière et artisanale par port » du rapport de l'année.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `annee` | entier | | Année du rapport (valeurs de l'année N). |
| `port` | texte | | Nom harmonisé (majuscules, sans espaces ni apostrophes ; par exemple `MDIQ`, `FNIDEQ`, `MARTIL`). |
| `nom_rapport` | texte | | Nom tel qu'écrit dans le rapport. |
| `poids_t_annee_prec`, `poids_t` | entier | tonnes | Poids commercialisé l'année N−1 et l'année N. |
| `valeur_kdh_annee_prec`, `valeur_kdh` | entier | milliers de DH | Valeur commercialisée l'année N−1 et l'année N. |

---

## `reports/tables/peche_ecarts.csv` : placebo sectoriel de la pêche

Produit par `python -m src.causal.peche` (D49). Une ligne par mesure (valeur, poids), période « après » et unité traitée, avec `ecart_log`, `ecart_pct`, `rang_unilateral`, `rang_bilateral`, `n_unites` (50), `p_unilateral`, `p_bilateral`.

---

## `data/processed/haidara_contour_propose.geojson` : contour proposé de la zone industrielle de Haidara

Un polygone. Produit par `python -m src.collect.haidara_validation --project fnideq-datathon` (docs/DECISIONS.md, D50). Non validé et **non utilisé dans les résultats** : il est proposé parce que le contour de D13 n'a pas passé le critère 3 de D50.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `zone`, `nom`, `commune` | texte | | Identifiants (`Haidara`, Fnideq). |
| `source` | texte | | Méthode : pixels Esri 10 m non bâtis en 2019 et bâtis en 2025, tache qui touche le contour de D13. |
| `validee` | booléen | | Faux. |
| `surface_ha` | réel | ha | Surface du polygone (15,34). |
| `surface_commune_avec_contour_d13_ha` | réel | ha | Surface commune avec le contour de D13 (10,67). |

---

## `data/processed/haidara_plan.geojson` : plan de la zone industrielle de Haidara pour la maquette 3D

Six objets en WGS84 : trois bâtiments (polygones), deux voies (lignes), une plateforme (polygone). Produit par `python -m src.collect.haidara_plan --project fnideq-datathon` (docs/DECISIONS.md, D82), à partir de Sentinel-2 (Copernicus) et d'OpenStreetMap au 6 décembre 2026. Il sert à l'affichage de la maquette du pitch. Il n'est **pas utilisé dans les résultats** : le contour de D13 et la vérification de D50 restent.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `element` | texte | | `batiment`, `voie` ou `plateforme`. |
| `nom` | texte | | `batiment_nord_est`, `batiment_centre`, `batiment_sud_ouest`, `ceinture`, `diagonale` ou `plateforme`. |
| `longueur_m`, `largeur_m` | réel | m | Bâtiments : côtés du rectangle ajusté au toit. Voies : `longueur_m` seule, longueur de l'axe. |
| `orientation_deg` | réel | degré | Bâtiments : angle du grand côté, compté depuis l'est dans le sens direct (UTM 30N), entre 0 et 180. |
| `aire_m2` | entier | m² | Bâtiments : surface du rectangle. |
| `contraste` | entier | réflectance × 10 000 | Bâtiments : écart du score -(B8 - B2) entre le toit et son voisinage, estimé par l'ajustement. |
| `precision_m` | entier | m | Ordre de grandeur de l'erreur de position : 3 m pour les toits (contrôle ci-dessous), 5 m pour l'axe des voies. |
| `aire_ha` | réel | ha | Plateforme : surface fermée par les voies, élargie de 5 m (6,92). |
| `validee` | booléen | | Plateforme : faux. Contour d'affichage, non validé. |
| `source` | texte | | Image, méthode et date de chaque objet. |
| `controle` (en tête du fichier) | objet | | Même ajustement appliqué au terrain de football d'OpenStreetMap (`terrain_osm`, way 1149227802) : `ecart_centre_m` (2,5), `ecart_longueur_m` (2,8), `ecart_largeur_m` (0,2), `ecart_angle_deg` (1,3), `methode`. Voies écartées des toits : `recul_toits_m` (7), `deplacement_max_ceinture_m` (2,9), `deplacement_max_diagonale_m` (0), `distance_min_ceinture_toits_m` (7,3). |

---

## `reports/tables/haidara_validation.csv` : critères de validation du contour de Haidara

Produit par `python -m src.collect.haidara_validation` (D50). Deux colonnes, `mesure` et `valeur` : surface du contour (ha), distance au village de Haïdra (m), nouveau bâti dans un rayon de 1 km, dans le contour et dans le contour élargi de 50 m (ha), part dans le contour élargi, verdict de chacun des trois critères (vrai ou faux), coordonnées du village (OpenStreetMap).

---

## `data/raw/espagne/emploi_provinces_mensuel.csv` : chômage inscrit et affiliés par province espagnole

Une ligne par province (52, dont Ceuta 51 et Melilla 52) et par mois. Produit par `python -m src.collect.espagne_emploi` (docs/DECISIONS.md, D53).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `code_province` | entier | | Code INE de la province (51 Ceuta, 52 Melilla). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `province_sepe` | texte | | Nom de la province dans les fichiers du SEPE. |
| `paro_registrado` | entier | personnes | Chômeurs inscrits (somme des communes de la province, SEPE), à partir de 2014-01. |
| `province_ss` | texte | | Nom de la province dans le fichier de la Seguridad Social. |
| `afiliados` | réel | personnes | Affiliés moyens du mois, tous régimes, hommes et femmes (Seguridad Social), à partir de 2012-01. |

---

## `data/raw/espagne/espagne_fichiers.csv` : les fichiers espagnols téléchargés

Une ligne par fichier (13 du SEPE, 1 de la Seguridad Social). Produit par `python -m src.collect.espagne_emploi` (D53).

| Variable | Type | Définition |
|---|---|---|
| `source` | texte | `SEPE` ou `Seguridad Social`. |
| `periode` | texte | Année du fichier du SEPE, ou `2012-` pour la Seguridad Social. |
| `url` | texte | Adresse du fichier. |
| `taille_octets`, `sha256` | entier, texte | Taille et empreinte du fichier téléchargé. |
| `garde` | booléen | Vrai si le fichier brut est gardé dans `data/raw/espagne/` (Seguridad Social), faux s'il a été effacé (SEPE). |

---

## `data/raw/espagne/ss_afiliados_brut.csv` : affiliés à la Sécurité sociale espagnole, fichier brut

Non versionné (publié avec des fins de ligne Windows) ; adresse et empreinte dans `espagne_fichiers.csv`. Fichier tel que publié (séparateur point-virgule, encodage Windows-1252). Produit par `python -m src.collect.espagne_emploi` (D53). Colonnes `Periodo` (AAAAMM), `Provincia` (« code. nom »), puis, pour chaque régime (tous régimes, régime général, agricole, employés de maison, indépendants, mer, mines), le total et les effectifs des femmes et des hommes. Seule la colonne « TODOS LOS REGÍMENES Total Sexo » est utilisée.

---

## `reports/tables/sebta_emploi_ecarts.csv` : emploi de Ceuta face aux provinces

Produit par `python -m src.causal.sebta_emploi` (D53). Une ligne par mesure (chômage inscrit, affiliés), phase (2 : test ; 4 : description) et unité (Ceuta, Melilla), avec `valeur_log`, `moyenne_provinces_log`, `ecart_log`, `ecart_pct`, et pour Ceuta `rang_sens_du_choc` (1 = la plus forte hausse du chômage ou la plus forte baisse des affiliés), `n_unites` (51), `p_unilateral`.

---

## `data/raw/comext/comext_espagne_partenaires.csv` : exportations mensuelles de l'Espagne par partenaire

Une ligne par partenaire et par mois, de 2014-01 à 2026-09. Produit par `python -m src.collect.comext` (docs/DECISIONS.md, D54). Source : Eurostat, Comext, jeu DS-045409, déclarant Espagne, exportations, total des produits.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `partenaire` | texte | | Code Eurostat du partenaire (XC Ceuta, XL Melilla, MA Maroc ; les codes à plus de deux lettres sont des agrégats). |
| `libelle` | texte | | Nom du partenaire selon Eurostat. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `valeur_eur` | réel | euros | Valeur des exportations espagnoles vers ce partenaire. |

---

## `reports/tables/sebta_commerce_ecarts.csv` : exportations vers Ceuta face aux autres partenaires

Produit par `python -m src.causal.sebta_commerce` (D54). Une ligne par phase (2 : test ; 4 : description) et par partenaire montré (Ceuta, Melilla, Maroc), avec `valeur_log`, `moyenne_pays_log`, `ecart_log`, `ecart_pct`, et pour Ceuta `rang_unilateral`, `n_unites` (70) et `p_unilateral`.

---

## `data/raw/meta/morocco_relative_wealth_index.csv` : richesse relative de Meta, Maroc

Une ligne par maille d'environ 2,4 km, vers 2021. Produit par `python -m src.collect.meta_rwi` (docs/DECISIONS.md, D55). Source : Meta Data for Good, Relative Wealth Index (HDX, CC BY 4.0).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `quadkey` | texte | | Identifiant de la maille (tuile Bing de niveau 14). |
| `latitude`, `longitude` | réel | degrés | Centre de la maille. |
| `rwi` | réel | écarts-types | Richesse relative estimée, centrée sur le pays. |
| `error` | réel | écarts-types | Erreur de l'estimation. |

---

## `reports/tables/rwi_communes.csv` : richesse relative par commune

Produit par `python -m src.viz.richesse_rwi` (D55). Une ligne par commune (Fnideq, M'diq, Martil et les 20 donneuses de D15), avec `rwi_moyen`, `erreur_moyenne`, `n_mailles`, `statut`, `rang_du_plus_riche` et `taux_pauvrete_2024` (HCP, D23).

---

## `data/processed/dataset_final_mensuel.csv` : dataset final, une ligne par commune et par mois

Le livrable « dataset propre » du concours. Produit par `python -m src.clean.dataset_final` (docs/DECISIONS.md, D57), à partir des fichiers décrits plus haut, sans rien recalculer. De 2014-01 à 2026-10 ; 9 808 lignes ; 64 communes. Une case vide veut dire que la mesure n'existe pas pour cette commune ce mois-là. Le rôle de chaque commune et ses groupes de donneuses sont dans `dataset_final_communes.csv`.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4` | texte | | Identifiant GADM de la commune ; vide pour Tétouan, localité bancaire qui couvre deux communes. |
| `commune` | texte | | Nom de la commune. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `lumiere_noaa` | réel | nW·cm⁻²·sr⁻¹ × pixels | Somme de la radiance NOAA VIIRS sur les pixels éclairés de D2 ; vide si plus de la moitié de la commune est sans observation (`sol_masque` de `indice_mensuel.csv`). |
| `indice_lumiere_noaa` | réel | base 100 | Lumière corrigée de la saison : 100 = le niveau habituel de ce mois calendaire en 2014-2018 (D7). |
| `indice_lumiere_blackmarble` | réel | base 100 | Même indice avec Black Marble (NASA), composite mensuel refait dans Earth Engine et masqué (D33). |
| `guichets` | entier | | Nombre de guichets bancaires de la localité (Bank Al-Maghrib). |
| `depots_kdh`, `credits_kdh` | entier | milliers de dirhams | Dépôts de la clientèle et crédits des banques de la localité (Bank Al-Maghrib). |
| `indice_depots`, `indice_credits` | réel | base 100 | 100 × montant du mois ÷ moyenne du même mois calendaire sur 2014, 2016, 2017 et 2018, pour la commune ; dirhams courants (D16). |
| `indice_activite_kalman` | réel | base 100 | Activité estimée par le filtre de Kalman, qui fusionne lumière et dépôts, face aux 36 villes du pays de D34. |
| `radar_vv` | réel | rétrodiffusion linéaire | Moyenne de la polarisation VV de Sentinel-1 sur la zone éclairée de D2, orbite fixe (D35). |
| `part_bati_dw` | réel | part de 0 à 1 | Part des pixels classés bâtis par Dynamic World (D12). |
| `no2_mol_m2` | réel | mol/m² | NO₂ troposphérique moyen de Sentinel-5P sur le contour de la commune (D42). |

---

## `data/processed/dataset_final_communes.csv` : dataset final, une ligne par commune

Produit par `python -m src.clean.dataset_final` (D57). 64 communes.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune` | texte | | Identifiants, comme dans `dataset_final_mensuel.csv`. |
| `role` | texte | | `traitee` (Fnideq, M'diq, Martil, Alliyene), `voisine` (Tétouan), `autre_frontaliere` (Nador, Beni Ansar, D26) ou `comparaison`. |
| `donneuse_d4`, `donneuse_d15`, `donneuse_d16`, `donneuse_d27`, `donneuse_d34` | booléen | | Vrai si la commune est une donneuse du groupe fixé par cette décision : lumière côtière de base (D4, 15 villes), lumière côtière élargie (D15, 20), dépôts côtiers (D16, 15), dépôts du pays (D27, 37), Kalman du pays (D34, 36). |
| `menages_2014`, `population_2014`, `menages_2024`, `population_2024` | entier | | RGPH 2014 et 2024 (HCP), quand nous les avons. |
| `var_population_pct`, `var_menages_pct` | réel | % | Variation de 2014 à 2024. |
| `mpi_2014`, `mpi_2024` | réel | indice | Indice de pauvreté multidimensionnelle (HCP). |
| `taux_pauvrete_2014`, `taux_pauvrete_2024`, `taux_vulnerabilite_2014`, `taux_vulnerabilite_2024` | réel | % | Taux de pauvreté et de vulnérabilité multidimensionnelles (HCP, D9, D23). |
| `chomage_2024`, `taux_emploi_2024` | réel | % | Taux de chômage et taux d'emploi des 15 ans et plus, RGPH 2024 (D64) ; Fnideq, M'diq, Martil et les 20 donneuses de D15. |
| `chomage_2014` | réel | % | Taux de chômage du RGPH 2014, municipalités de la région TTA seulement (D62). |

---

## `data/raw/viirs/viirs_masques_communes.csv` : lumière mensuelle sous trois masques

Une ligne par commune et par mois, de 2014-01 à 2026-09 : les communes de `communes.geojson`, les donneuses de D15 et les donneuses bancaires de D27 (62 communes). Produit par `python -m src.collect.viirs_masques_gee --project <ID> --etape extraction --fin 2026-09`, après l'étape `--etape masques` qui enregistre les masques dans le projet Earth Engine (docs/DECISIONS.md, D43). Source : NOAA VIIRS DNB mensuel (VCMSLCFG) ; Esri, Impact Observatory et Microsoft, 10m Annual LULC (classe 7, bâti, 2017-2024) ; JRC, GHS-POP P2023A (2015 et 2020).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants. |
| `jeux` | texte | | Fichiers de contours d'où vient la commune : `base`, `d15`, `d27`, joints par `+`. |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_d2` | réel | nW·cm⁻²·sr⁻¹ (somme) | Radiance positive sommée sur les pixels éclairés de D2 ; identique à `sol_masque` des fichiers VIIRS. |
| `sol_bati` | réel | nW·cm⁻²·sr⁻¹ (somme) | Même somme sur les pixels VIIRS bâtis à 10 % au moins une année de 2017 à 2024 (Esri). |
| `sol_pop` | réel | nW·cm⁻²·sr⁻¹ (somme) | Même somme sur les pixels VIIRS d'au moins 50 habitants en 2015 ou en 2020 (GHS-POP). |
| `n_pix_d2`, `n_pix_bati`, `n_pix_pop` | réel | pixels | Nombre de pixels gardés par chaque masque, pondéré par la part du pixel dans la commune. |

---

## `data/processed/indice_pop.csv` et `data/processed/indice_pop_elargi.csv` : indice sous le masque de population

Mêmes variables et même calcul que `indice_mensuel.csv` (D7, avec le filtre de qualité de D2), à partir de `sol_pop` (repris dans `sol_masque`). `indice_pop.csv` : les 23 communes de `communes.geojson` ; `indice_pop_elargi.csv` : les 20 donneuses de D15 (statut `donneuse_elargie`). Produits par `python -m src.indicator.indice --jeu pop` et `--jeu pop_elargi` (D43).

---

## `reports/tables/masque_criteres.csv` et `reports/tables/masque_unites.csv` : choix du masque (D43)

Produits par `python -m src.indicator.choix_masque`. `masque_criteres.csv` : une ligne par masque et par critère, avec `n`, `spearman`, `p`, `note_masque` et `retenu`. `masque_unites.csv` : une ligne par donneuse et par critère, avec Δln des ménages (C1) ou des dépôts (C2) et Δln de la lumière sous chaque masque (`dln_lum_d2`, `dln_lum_bati`, `dln_lum_pop`).

---

## `data/raw/camions/camions_fichiers.csv` : fichiers d'entraînement de Fisser et al. (2022)

Produit par `python -m src.collect.camions_entrainement` (D51). Une ligne par fichier téléchargé depuis le Google Drive des auteurs : `fichier`, `id_drive`, `url`, `dossier`, `taille_octets`, `sha256`. Les quatre fichiers eux-mêmes (`hyper_parameter_tuning.csv`, `spectra_ml_training_tiles.csv`, `spectra_ml_validation_tiles.csv`, `Supplemental_random_forest.docx`) ne sont pas versionnés : leur licence n'est pas précisée. Le script les retélécharge.

---

## `data/processed/routes_communes.geojson` : routes principales de chaque commune

Produit par `python -m src.collect.routes_osm` (D51). Une entité par commune et par type de route, dans le contour GADM de la commune ; 21 communes (Azemmour et Mehdia n'ont aucune de ces routes). Source : OpenStreetMap via Overpass, © contributeurs d'OpenStreetMap, ODbL.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants de la commune. |
| `type` | texte | | `motorway`, `trunk` ou `primary`. |
| `longueur_km` | réel | km | Longueur des routes de ce type dans la commune. |
| `geometry` | polygone | WGS 84 | Routes élargies de 20 m (`motorway`), 15 m (`trunk`) ou 10 m (`primary`) : le masque routier. |

---

## `data/raw/camions/camions_par_image.csv` : camions en mouvement par image Sentinel-2

Produit par `python -m src.collect.camions_gee --project <ID>` (D51). Une ligne par commune et par date retenue : la plus claire des images du jour, avec au moins 80 % de route sans nuage ni ombre, d'avril 2017 à octobre 2026 (11 038 lignes, 21 communes).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `commune` | texte | | Nom de la commune. |
| `date` | texte | `AAAA-MM-JJ` | Date de l'image. |
| `tuile` | texte | | Tuile Sentinel-2 (MGRS). |
| `part_claire` | réel | part de 0 à 1 | Part du masque routier sans nuage ni ombre (classification de scène). |
| `camions` | entier | | Nombre d'objets « camion » détectés (D51 : 3 à 25 pixels, les trois couleurs, score S ≥ 1,2). |
| `longueur_km` | réel | km | Longueur totale des routes de la commune. |

---

## `reports/tables/camions_communes.csv` et `reports/tables/camions_ecarts.csv` : camions avant et après le choc (D51)

Produits par `python -m src.causal.camions`. `camions_communes.csv` : une ligne par commune et par période (`avant`, référence, variante), avec `images`, `camions_total`, `camions_10km` (camions par image et par 10 km de route), `longueur_km` et `statut`. `camions_ecarts.csv` : une ligne par commune et par période « après », avec `log_apres_avant`, `ecart_log`, `ecart_pct`, et, pour les traitées, les rangs et les p-valeurs unilatérale et bilatérale.

## `data/raw/viirs/viirs_pixels_maquette.csv` : lumières nocturnes pixel par pixel, emprise de la maquette de nuit

Une ligne par pixel et par mois, de 2014-01 à 2026-09 : les 3 547 pixels éclairés (masque de D2) du rectangle 5,47° O – 5,26° O, 35,595° N – 35,925° N (préfecture de M'diq-Fnideq et Ceuta). Produit par `python -m src.viz.pitch.lumiere_mesuree --project fnideq-datathon` (docs/DECISIONS.md, D59). Même collection, même grille et même masque que `viirs_pixels_traitees.csv` : sur les 629 pixels communs avec ce fichier, les valeurs sont identiques. Sert seulement à éclairer la maquette 3D du pitch ; aucune estimation ne l'utilise.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `zone` | texte | | Zone qui contient le centre du pixel : `Ceuta` (contour Overture ES-CE), sinon la commune de `data/processed/communes.geojson`, sinon `autre` (Belyounech, intérieur, mer côtière). |
| `lon`, `lat` | réel | degrés (WGS 84) | Centre du pixel (pixel de 15 secondes d'arc, environ 375 × 463 m). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `avg_rad` | réel | nW/cm²/sr | Radiance moyenne du mois, brute (valeurs négatives comprises ; mises à 0 dans la maquette). |
| `cf_cvg` | réel | observations | Nombre d'observations sans nuage du pixel dans le mois. 0 = pas d'observation. |

---

## `data/raw/hcp/reponse_2026-12-01/` : fichiers envoyés par le HCP le 01/12/2026

Quatre classeurs Excel du HCP, reçus par courriel (forumdata@hcp.ma) et renommés sans accents : `rgph2014_resultats_tta.xlsx` et `rgph2024_indicateurs_tta.xlsx` (résultats du RGPH par collectivité de la région Tanger-Tétouan-Al Hoceima), `cee2023_emploi_commune.xlsx` (cartographie des établissements économiques 2023/2024, toutes les communes du pays), `ipc_2014_2019.xlsx` (IPC de Tétouan par produit, janvier 2017 à décembre 2019). Leur mise en page est celle du HCP ; les colonnes lues sont indiquées dans `src/causal/emploi_rgph.py` et `src/viz/cee_communes.py`. `fichiers.csv` donne, pour chacun, `fichier`, `nom_envoye_par_le_hcp`, `recu_le`, `taille_octets` et `sha256` (`python -m src.collect.hcp_reponse`).

---

## `data/raw/hcp/reponse_2026-12-01/fichiers.csv` : table d'origine des fichiers du HCP

Produit par `python -m src.collect.hcp_reponse` (D62). Une ligne par fichier reçu.

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `fichier` | texte | | Nom du fichier dans le dépôt. |
| `nom_envoye_par_le_hcp` | texte | | Nom de la pièce jointe envoyée par le HCP. |
| `recu_le` | texte | `AAAA-MM-JJ` | Date du courriel du HCP. |
| `taille_octets` | entier | octets | Taille du fichier. |
| `sha256` | texte | | Empreinte SHA-256 du fichier. |

---

## `reports/tables/emploi_rgph_communes.csv` et `reports/tables/emploi_rgph_ecarts.csv` : chômage et emploi, RGPH 2014 et 2024 (D62)

Produits par `python -m src.causal.emploi_rgph`. `emploi_rgph_communes.csv` : une ligne par municipalité (3 traitées, 11 de comparaison), avec `chomage_2014`, `chomage_2024` (%), `occupes_2014` (actifs × (1 − chômage)), `occupes_2024` (actifs occupés de 15 ans et plus), `var_chomage_points` et `log_emploi` (ln de 2024 ÷ 2014). `emploi_rgph_ecarts.csv` : par mesure (`chômage (points)`, `emploi (log)`) et par commune, `valeur`, `ecart` à la moyenne de comparaison, `ecart_pct` (emploi), et pour les traitées `rang_sens_du_choc`, `n_unites`, `p_unilateral`.

---

## `reports/tables/cee_communes.csv` : établissements économiques de 2023 par commune (D63)

Produit par `python -m src.viz.cee_communes`. Une ligne par commune (Fnideq, M'diq, Martil, 20 donneuses de D15) : `nom_cee`, `population_2024`, `etablissements` (à but lucratif, hors agriculture), `emplois` (permanents), `commerce`, `crees_2020_et_plus`, `etab_dates_renseignees`, puis `m1_etab_pour_1000_hab`, `m2_emplois_pour_1000_hab`, `m3_part_creees_2020_pct`, `m4_part_commerce_pct` et leurs rangs `rang_m1` à `rang_m4` (1 = la plus forte valeur).

---

## `data/raw/hcp/rgph2024_indicateurs_royaume.xlsx` : RGPH 2024, toutes les collectivités du pays

Classeur Excel du HCP, téléchargé tel quel par `python -m src.collect.rgph2024_national` (D64). Même mise en page que le fichier régional de `data/raw/hcp/reponse_2026-12-01/` : une ligne par collectivité (région, province, commune, arrondissement), avec en colonnes la population, l'âge, l'éducation, l'activité et le logement, par sexe et par milieu. Les colonnes lues sont indiquées dans `src/causal/chomage_2024.py`.

---

## `reports/tables/chomage_2024_communes.csv` : chômage et emploi de 2024, Fnideq, M'diq, Martil et les 20 donneuses de D15 (D64)

Produit par `python -m src.causal.chomage_2024`. Une ligne par commune : `commune`, `code` (géographique 2024), `nom` (libellé du HCP), `pop_legale`, `pop_15` (15 ans et plus), `taux_activite`, `chomage` (%), `occupes` (actifs occupés de 15 ans et plus), `taux_emploi` (occupés ÷ 15 ans et plus, %), `statut`, puis `rang_chomage`, `p_chomage`, `rang_taux_emploi`, `p_taux_emploi` (rang face aux 20 donneuses dans le sens du choc ; p = rang ÷ 21).

---

## `data/raw/osm/osm_historique_communes.csv` : historique d'OpenStreetMap par commune (D52)

Produit par `python -m src.collect.osm_historique` (requêtes Overpass datées, cache local non versionné dans `data/raw/osm/_cache/`). Une ligne par commune, mesure et date : `commune` (Fnideq, M'diq, Martil et les 20 donneuses de D15), `mesure` (`batiments` : objets `building=*` ; `commerces_services` : objets `shop=*` ou `amenity=*`), `date` (1er janvier de 2014 à 2026, et 1er juillet 2026), `nombre` (objets dont le centre est dans le contour GADM de la commune à cette date). © contributeurs d'OpenStreetMap, ODbL.

---

## `reports/tables/osm_historique.csv` : croissance de la carte, janvier 2019 → juillet 2026 (D52)

Produit par `python -m src.viz.osm_historique`. Une ligne par mesure et commune : `mesure`, `commune`, `objets_2019` (au 1er janvier 2019), `objets_2026` (au 1er juillet 2026), `croissance_pct` (vide si moins de 10 objets en 2019), `statut` (`traitee` ou `donneuse_d15`), `rang_croissance` (1 = plus forte croissance), `n_classees` (communes classées pour cette mesure). Descriptif, sans test.

---

## `reports/tables/remarques_prof/*.csv` : vérifications après une relecture externe (D87, exploratoire)

Produit par `scripts/remarques_prof.py` (retiré du dépôt le 08/12/2026, lisible dans l'historique Git au commit 6543535). Lumière NOAA, Fnideq face aux 20 donneuses de D15. Le sous-dossier `variante_blas_1_fil/` contient les mêmes fichiers, calculés avec un seul fil de calcul (`--fils-blas=1`).

- **`combinaisons_jumelle.csv`** : une ligne par composition de jumelle (30). `specification`, `famille`, `donneuses_retirees` ; `poids_sup_1pct` (donneuses de plus de 1 % et leur poids) ; `rmspe_avant` (points d'indice, 2014T1-2019T3) ; `ratio_rmspe` ; `ecart_pts_depuis_2019T4` ; `ecart_pct_depuis_2019T4`, `ecart_pct_2019T4_2020T1`, `ecart_pct_2020T2_2022T1`, `ecart_pct_depuis_2022T2`, `ecart_pct_2019T4_2022T3` (écart moyen ÷ jumelle moyenne de la fenêtre, en %) ; `ecart_standardise` (écart moyen ÷ RMSPE avant) ; `n_unites`, `rang_bilateral`, `p_bilateral`, `rang_unilateral`, `p_unilateral` (comme `sc_placebos.csv`) ; `rang_bilateral_2022T3`, `rang_unilateral_2022T3` (mêmes rangs, fenêtre arrêtée en 2022T3) ; `note`.
- **`combinaisons_poids.csv`** : `specification`, `donneuse`, `poids` (poids non nuls).
- **`combinaisons_trajectoires.csv`** : `specification`, `trimestre`, `observe`, `synthetique`, `ecart` (points d'indice).
- **`validation_hors_echantillon.csv`** : une ligne par coupure. `ajustement`, `test_hors_echantillon` (fenêtres) ; `n_trimestres_ajustement`, `n_trimestres_test` ; `poids_sup_1pct` ; `rmspe_ajustement`, `rmspe_hors_echantillon`, `ratio` ; `ecart_moyen_pts_hors_echantillon`, `ecart_moyen_pct_hors_echantillon`, `ecart_max_abs_pts_hors_echantillon` ; `rmspe_meme_fenetre_poids_reference` (poids de D15 sur la même fenêtre, en échantillon) ; `rmspe_hors_echantillon_mediane_placebos`, `rang_rmspe_hors_echantillon_sur_21` (1 = plus grande erreur) ; `*_faux_choc` (rangs du faux choc, comme `sc_placebos.csv`) ; `ecart_pct_*_memes_poids` (mêmes poids prolongés après 2019T4).
- **`validation_hors_echantillon_poids.csv`** : `coupure`, `donneuse`, `poids`.
- **`validation_hors_echantillon_series.csv`** : `coupure`, `trimestre`, `periode` (ajustement, test hors échantillon, après le choc), `observe`, `synthetique`, `ecart`, `ecart_pct`.
- **`donneuses_provinces_poids.csv`** : `commune`, `province_gadm`, `region_gadm` (découpage de 2009), `province_actuelle_code_hcp` (lue dans le code HCP de 2014, renseignée pour la périphérie de Casablanca), `peripherie_casablanca`, `population_2014`, `donneuse_d4`, `poids_reference`.
- **`trajectoires_annuelles.csv`** : `annee`, puis l'indice annuel moyen de Fnideq, de chaque donneuse, de la jumelle de référence et la médiane des 20 donneuses (2026 : T1 à T3).
- **`croissance_avant_apres.csv`** : une ligne par commune. `poids_reference` ; `niveau_moyen_2014T1_2019T3`, `niveau_moyen_2019T4_2026T3`, `variation_niveau_pct` ; `croissance_annuelle_avant_pct`, `croissance_annuelle_apres_pct` (pente de ln(indice), en % par an) ; `niveau_2018T4_2019T3`, `niveau_2025T4_2026T3` ; `acceleration_pts` ; `rang_acceleration_sur_20`, `rang_variation_niveau_sur_20` (1 = la plus forte, parmi les 20 donneuses).
- **`ecart_trimestriel_2022_2026.csv`** : `trimestre`, `observe`, `synthetique`, `ecart`, `ecart_pct`, `fnideq_pct_niveau_2014T1_2019T3`, `jumelle_pct_niveau_2014T1_2019T3`, `led_fnideq_documentees` (avant ou après novembre 2022, D20).
- **`borne_led.csv`** : une ligne par cas. `cas`, `part_convertie` (s), `facteur_applique_depuis_2022T4`, `baisse_apparente_corrigee_pct`, `fnideq_2022`, `fnideq_2023` (indice annuel), puis écarts et rangs comme `combinaisons_jumelle.csv`. Borne par transposition de Barentine et al. (2018), pas une mesure.
