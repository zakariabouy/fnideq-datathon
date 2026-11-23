# Catalogue des sources de données

Recherche faite le 23/11/2026. Pour chaque source : ce qu'elle mesure, sa couverture, son format, comment la récupérer, et à quoi elle sert dans le projet.

**Légende :**
- ✅ vérifié en ligne le 23/11/2026 ;
- ⚠️ existence confirmée, mais niveau de détail ou accès à vérifier ;
- ❌ écarté, la raison est donnée.

**Critères de sélection :**
1. un historique **avant 2019**, pour avoir une période pré-traitement ;
2. une échelle **locale** (commune, ville, port) ;
3. un accès gratuit et faisable avant le gel du 1er décembre.

---

## 1. Données officielles HCP (obligatoires pour le concours)

| Source | Contenu | Couverture | Format / accès | Statut | Sert à |
|---|---|---|---|---|---|
| **BDS Tanger** ([bds-tanger.hcp.ma](http://bds-tanger.hcp.ma), [annonce HCP](https://www.hcp.ma/region-tanger/MISE-EN-LIGNE-DE-LA-BASE-DE-DONNEES-STATISTIQUE-DE-TANGER-BDS-TANGER_a509.html)) | RGPH 2004, 2014 et 2024 par commune : population, activité, chômage, habitat | Communes de la région TTA | Export **texte ou Excel** depuis l'interface web (pas d'API) | ⚠️ Site non testé : parcours de téléchargement par commune à confirmer | Valider l'indicateur et tester H4 |
| **Plateforme RGPH 2024** ([resultats2024.rgphapps.ma](https://resultats2024.rgphapps.ma)) | Résultats 2024 interactifs | National, par commune | Web interactif | ⚠️ | Communes donneuses hors région TTA |
| **Population par douar 2024** ([HCP](https://www.hcp.ma/region-tanger/Population-et-menages-par-douars-selon-les-resultats-du-RGPH-de-2024_a744.html)) | 33 189 douars, par commune et fraction | Région TTA | Fichier à télécharger | ✅ | Population infra-communale (zones de Fnideq) |
| **Cartographie de la pauvreté multidimensionnelle, mai 2025** ([HCP](https://www.hcp.ma/region-tanger/Cartographie-de-la-pauvrete-multidimensionnelle-paysage-territorial-et-dynamique-Mai-2025_a713.amp.html)) | Taux de pauvreté multidimensionnelle 2014 et 2024 par commune | Communes TTA | **.xls** d'environ 6,2 Mo | ✅ | H4, impact social |
| **IPC régional** ([rubrique IPC HCP TTA](https://www.hcp.ma/region-tanger/Indice-des-Prix-a-la-Consommation_r12.html)) | Indice des prix **mensuel par ville**, dont Tétouan, base 100 en 2017 | 2007 à aujourd'hui | PDF mensuels ; série complète via la BDS ou sur demande à hcp.dr.tanger@hcp.ma | ✅ | Contexte : la fin de la contrebande a-t-elle fait monter les prix à Tétouan ? |

**À faire en premier :** télécharger le RGPH 2014 et 2024 et la pauvreté 2014 et 2024 pour nos 23 communes de `config/communes.csv`. Sans ces données, impossible de valider les lumières.

---

## 2. Satellite (Google Earth Engine, même environnement que VIIRS)

| Source | Identifiant GEE | Contenu | Couverture | Statut | Sert à |
|---|---|---|---|---|---|
| **VIIRS mensuel** (déjà codé) | `NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG` | Lumières nocturnes, environ 460 m | 2014-01 → 2026-09 | ✅ (D1) | Indicateur principal |
| **Black Marble quotidien** | `NASA/VIIRS/002/VNP46A2` ([catalogue](https://developers.google.com/earth-engine/datasets/catalog/NASA_VIIRS_002_VNP46A2)) | Lumières **quotidiennes** corrigées de la lune et de l'atmosphère, 500 m | 2012-01 → 2025 au moins | ✅ | **Robustesse** de l'indicateur ; dater précisément la rupture (9 octobre 2019) |
| **Open Buildings Temporal** | `GOOGLE/Research/open-buildings-temporal/v1` ([catalogue](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1)) | Présence, nombre et **hauteur** des bâtiments, chaque année | 2016 → 2023, Afrique… **sauf le Maroc** | ❌ Testé le 23/11/2026 : tous les pixels masqués au Maroc (D12) | H3 (construction des zones d'activités) ; contrôle « les lumières montent-elles à cause des travaux publics ? » |
| **Dynamic World** | `GOOGLE/DYNAMICWORLD/V1` ([catalogue](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1)) | Probabilité « bâti » à 10 m, **à chaque passage Sentinel-2** | 2015-06 → aujourd'hui | ✅ | Série **mensuelle** de l'extension du bâti par commune : deuxième indicateur satellite |
| **GHSL Built-S** | `JRC/GHSL/P2023A/GHS_BUILT_S` ([catalogue](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_S)) | Surface bâtie, 100 m, par pas de 5 ans | 1975 → 2030 | ⚠️ Les années 2020 et 2025 sont **modélisées**, pas observées | Description seulement, **pas d'inférence après 2019** |
| **Sentinel-1 (radar)** | `COPERNICUS/S1_GRD` | Rétrodiffusion radar, 10 m, insensible aux nuages | 2014-10 → aujourd'hui | ✅ (collection standard) | Optionnel : chantiers, entrepôts |

**Zones à suivre précisément depuis l'espace :**
- la zone d'activités économiques de Fnideq (ZAEF) ;
- la **zone industrielle de Haidara**, deuxième tranche lancée en avril 2025 ([Le Desk](https://ledesk.ma/encontinu/fnideq-50-mdh-alloues-a-la-2e-tranche-de-la-zai-de-haidara/), [SNRT News](https://snrtnews.com/fr/article/fnideq-lancement-des-travaux-de-la-zone-industrielle-de-haidara)).

Il faut des polygones pour ces deux sites (OSM ou numérisation dans QGIS).

---

## 3. Le « choc » vu de l'autre côté de la frontière (données espagnoles, officielles et mensuelles)

Ces sources prouvent que le choc a eu lieu et en donnent la date, indépendamment des lumières. C'est la « première étape » (*first stage*).

| Source | Contenu | Couverture | Format / accès | Statut | Sert à |
|---|---|---|---|---|---|
| **Puertos del Estado, statistique mensuelle** ([exemple janv. 2022](https://www.puertos.es/es-es/estadisticas/EstadisticaMensual/01%20Enero%202022.pdf)) | Tonnage mensuel par autorité portuaire, **dont Ceuta** | Plusieurs années | **PDF mensuels**, à parser avec `pdfplumber` (ligne « Ceuta ») | ⚠️ Ligne Ceuta à extraire | Les marchandises de contrebande arrivaient par mer à Sebta : une chute du tonnage date le choc |
| **Memorias anuales AP Ceuta** ([2018](https://www.puertos.es/sites/default/files/2024-10/Memoria%20AP%20Ceuta%202018.pdf), [2020](https://www.puertos.es/sites/default/files/2024-03/Memoria%20AP%20Ceuta%202020.pdf), [2022](https://www.puertos.es/sites/default/files/2024-02/Memoria%20AP%20Ceuta%202022.pdf)) | Trafic détaillé par type de marchandise | Annuel | PDF | ✅ | Détail par marchandise |
| **Seguridad Social : affiliés étrangers à Ceuta** | Travailleurs étrangers affiliés, en partie des transfrontaliers de Fnideq | Mensuel, 2010 → aujourd'hui | Portail statistique du ministère espagnol (Inclusión, Seguridad Social y Migraciones) : tableaux Excel par province | ⚠️ Série « transfronterizos » à identifier ; la presse cite les chiffres mensuels ([El Faro de Ceuta](https://elfarodeceuta.es/ceuta-afiliados-seguridad-social-diciembre-2024)) | Emploi perdu par les habitants de Fnideq qui travaillaient à Sebta |
| **Ministerio del Interior : immigration irrégulière, rapports par quinzaine** | Entrées irrégulières à Ceuta par voie terrestre et à la nage | 2014 → 2026 | PDF par quinzaine | ⚠️ Mélange de nationalités (pas seulement des Marocains) | Signal de détresse sociale (H4), à utiliser avec prudence |

---

## 4. Économie locale marocaine (séries par secteur)

| Source | Contenu | Couverture | Format / accès | Statut | Sert à |
|---|---|---|---|---|---|
| **ONP, débarquements par port** | Tonnage et valeur de la pêche, **port de M'diq** (et Larache, Al Hoceima…) | Mensuel, cumul depuis janvier | Rapports ONP ; repris par la presse ([exemple](https://maroc-diplomatique.net/peche-a-mdiq-les-debarquements-reculent-de-36-a-fin-octobre/)) | ⚠️ Série officielle à demander à l'ONP | Économie de M'diq hors contrebande (H2) ; covariable |
| **Observatoire du Tourisme, nuitées par destination** | Nuitées dans les hôtels classés | Mensuel | observatoiredutourisme.ma ; seuls les **totaux régionaux** sont confirmés pour l'instant | ⚠️ Détail Tétouan / M'diq à confirmer | H2 (le tourisme amortit le choc) ; saisonnalité estivale |
| **Opération Marhaba, passages à Bab Sebta** | Marocains résidant à l'étranger passés par Bab Sebta, chaque été | Annuel (bilans de presse, par ex. [2014](https://www.ccme.org.ma/marhaba-2014-plus-de-483-000-marocains-residant-a-l-etranger-ont-transite-via-le-point-de-passage-de-bab-sebta)) | Communiqués de la Fondation Mohammed V ([bilan 2024](https://fm5.ma/en/featured/assessment-operation-marhaba-2024)), presse | ⚠️ Série discontinue | **Confusion** propre à Fnideq : l'annulation de Marhaba en 2020-21 touche Fnideq mais pas les donneuses |
| **IPAI (BAM et ANCFCC)** ([T2 2026](https://www.ancfcc.gov.ma/media/ipai/ipai-t2-2026-fr.pdf)) | Indice des prix immobiliers, trimestriel | National + grandes villes | PDF trimestriels | ❌ Tétouan non trouvé, Fnideq absent | Écarté sauf si Tétouan apparaît dans les tableaux |
| **ZAEF** ([brochure Tanger Med 2024](https://tangermed.ma/wp-content/uploads/2024/05/Brochure-ZAEF.pdf)) | 76 entrepôts construits, 60 entreprises installées, objectif de 1 000 emplois (chiffres 2024) | Ponctuel | PDF | ✅ | Mesurer H3 : comparer l'objectif et la réalité (le gestionnaire est **Tanger Med**) |

---

## 5. Sources « non conventionnelles » complémentaires

| Source | Contenu | Couverture | Format / accès | Statut | Sert à |
|---|---|---|---|---|---|
| **Historique OSM via l'API ohsome** ([docs](https://docs.ohsome.org/ohsome-api/v1/endpoints.html)) | Nombre de commerces, cafés, bâtiments… cartographiés **à chaque date** | 2007 → aujourd'hui, pas mensuel possible (`time=2014-01-01/2026-10-01/P1M`) | **API REST JSON** ; client Python `ohsome-py` ; `groupBy/boundary` = toutes les communes en une seule requête | ✅ | Série du tissu commercial par commune. Limite : mesure aussi l'activité des contributeurs OSM |
| **Ookla Open Data** ([AWS](https://registry.opendata.aws/speedtest-global-performance/)) | Débits et nombre de tests et d'appareils, tuiles d'environ 600 m | Trimestriel, **2019 →** | **Parquet** sur `s3://ookla-open-data` (`aws s3 ls --no-sign-request`) ; licence CC BY-NC-SA | ✅ | Présence humaine après 2022 ; **pas d'inférence causale** (pas de période avant le choc) |
| **ACLED** ([acleddata.com](https://acleddata.com)) | Manifestations et émeutes **géolocalisées**, avec date | Maroc, plusieurs années | Outil d'export **CSV** + **API** (compte gratuit) | ⚠️ Fnideq apparaît dans les rapports 2017 ; série à extraire | H4 : manifestations à Fnideq avant et après 2019 |
| **GDELT** ([données](https://www.gdeltproject.org/data.html)) | Événements et articles de presse géolocalisés | 2015 → aujourd'hui (GDELT 2.0) | **BigQuery** (`gdelt-bq.gdeltv2`) ou fichiers CSV toutes les 15 min | ⚠️ Géocodage au niveau ville à vérifier pour Fnideq | Volume et tonalité de la presse sur Fnideq, mois par mois |
| **Meta Relative Wealth Index** ([Meta](https://ai.meta.com/ai-for-good/datasets/relative-wealth-index/), HDX) | Richesse relative, mailles de 2,4 km | **Une seule date** (vers 2021) | CSV (lat, lon, rwi, error) | ⚠️ | Carte de la pauvreté à l'intérieur de Fnideq ; validation croisée avec le HCP |

---

## 6. Données de contexte (pour le rapport et le pitch, pas pour le modèle)

- **Nombre de porteuses :** 7 000 à 10 000 par jour selon Galán (2012), cité par Fuentes Lara ([article](https://dialnet.unirioja.es/descarga/articulo/6284953.pdf)). Rapport APDHA de 2016 ([PDF](https://dipucadiz.es/export/sites/default/cooperacion_internacional/.galeria_de_ficheros/destacados/informe-mujeres-portan-mercancias-apdha.pdf)).
- **Zones économiques :** ZAEF (53 premiers commerçants accueillis en février 2022, [SNRT News](https://snrtnews.com/fr/article/les-53-premiers-commer%C3%A7ants-accueillis-%C3%A0-la-zone-d%E2%80%99activit%C3%A9s-%C3%A9conomiques-de-fnideq)) ; Haidara, deuxième tranche : 27 unités prévues, plus de 400 emplois directs, 50 MDH (avril 2025).

---

## 7. Écartées

| Source | Raison |
|---|---|
| Sentinel-5P NO₂ | Commence mi-2018 ; pixels d'environ 5 km, trop grossiers pour Fnideq |
| Google Trends | Échelle régionale au mieux |
| WorldPop | Population modélisée, en partie à partir du recensement : validation circulaire |
| Meta Movement Range | Années Covid seulement |
| Annonces actuelles (Avito, offres d'emploi) | Photo du présent uniquement (reconstruction via la Wayback Machine possible mais lacunaire) |
| data.gov.ma | Catalogue pauvre ; rien de communal trouvé |

---

## 8. Priorités proposées (avant le gel du 1er décembre)

| # | Source | Qui | Effort | Pourquoi |
|---|---|---|---|---|
| 1 | RGPH 2014/2024 + pauvreté par commune (HCP) | Mouad | Faible | Obligatoire ; valide les lumières |
| 2 | Dynamic World + Open Buildings Temporal | Adam | Moyen (même code GEE que VIIRS) | Deuxième indicateur satellite, indépendant ; H3 |
| 3 | Black Marble VNP46A2 | Adam | Faible | Robustesse de l'indicateur |
| 4 | Port de Ceuta, tonnage mensuel (PDF) | Mouad / Zakariae | Moyen (parsing PDF) | Prouve et date le choc |
| 5 | Historique OSM (ohsome) | Mouad | Faible (une seule requête API) | Série du tissu commercial, non conventionnelle |
| 6 | ACLED | Zakariae | Faible | H4, angle social |
| 7 | Tourisme, ONP, Marhaba | Si le temps le permet | Moyen | H2 et variables de contrôle |
