# Fnideq après la contrebande

**Datathon Data-Territoires 2026 (HCP, direction régionale Tanger-Tétouan-Al Hoceima), thématique 05 : économie territoriale en temps quasi réel.**

Six ans après la fin de la contrebande avec Sebta (octobre 2019), l'économie des communes littorales de la préfecture de M'diq-Fnideq (Fnideq, M'diq, Martil) s'est-elle reconvertie, ou a-t-elle durablement décroché par rapport à des communes côtières comparables ?

**Méthode :**
- un indicateur d'activité mensuel par commune, construit à partir des lumières nocturnes VIIRS (2014-2026) ;
- sa validation avec le RGPH 2014/2024 du HCP ;
- un contrôle synthétique, avec tests placebo, pour séparer l'effet de la fin de la contrebande de celui du Covid ;
- des contrôles par d'autres sources : dépôts de Bank Al-Maghrib, radar et bâti, présence (Ookla), camions sur les routes, port, commerce et emploi de Ceuta.

Équipe : Zakariae Bouyaknifen (INSEA), Adam Daoudi, Mouad Aoussar.

## Le résultat en une phrase

Depuis fin 2019, la lumière nocturne de Fnideq est 42 % sous la trajectoire qu'elle aurait suivie sans le choc, et aucune des 20 villes côtières comparables ne fait pire (1ʳᵉ sur 21, p = 0,048). La rupture date du 26 octobre 2019 ; en activité, l'écart vaut de 16 % à 35 % depuis la réouverture de 2022. Les habitants sont restés, mais leur chômage est passé de 18 % à 35 % entre 2014 et 2024 ; la zone d'activités n'a pas refermé l'écart.

## Livrables

| Livrable | Où |
|---|---|
| Rapport (9 pages) | [reports/rapport_fnideq.pdf](reports/rapport_fnideq.pdf) |
| Slides (15 diapositives) | [reports/slides_fnideq.pdf](reports/slides_fnideq.pdf), générées par `python -m src.viz.slides --pdf` (étape 44) ; récit 3D du pitch dans `presentation/` (D61) |
| Dataset final et dictionnaire | `data/processed/dataset_final_mensuel.csv` (une ligne par commune et par mois), `data/processed/dataset_final_communes.csv` (une ligne par commune), décrits dans [data/processed/DICTIONNAIRE.md](data/processed/DICTIONNAIRE.md) |
| Tableau de bord | En ligne : [fnideq-datathon.streamlit.app](https://fnideq-datathon.streamlit.app) ; en local : `streamlit run app/tableau_de_bord.py` (voir « Tableau de bord » plus bas) |
| Code et étapes | `src/`, et les étapes 1 à 44 ci-dessous, chacune avec ses commandes et ses sorties |
| Choix méthodologiques | [docs/DECISIONS.md](docs/DECISIONS.md) : D1 à D67, chaque règle de test publiée avant le calcul |
| Figures | `reports/figures/`, produites par les scripts de `src/` |

**Nouveau sur le projet ?** Commence par [docs/GUIDE_PROJET.md](docs/GUIDE_PROJET.md) : le problème, la méthode, les données, les outils et les limites, expliqués simplement.

**Pour contribuer :** branches, messages de commit (`feat`, `fix`, `docs`…), relectures et règles sur les données sont dans [CONTRIBUTING.md](CONTRIBUTING.md).

## Structure

```
config/communes.csv   communes traitées / donneuses / exclues (jointure par GID_4)
data/raw/             données brutes, jamais modifiées (GADM gitignoré : licence)
data/processed/       données propres + dictionnaire des variables
notebooks/            exploration, numérotés 01_, 02_…
src/collect/          collecte : limites communales, VIIRS (Earth Engine)
src/clean/            nettoyage : seuils, désaisonnalisation STL
src/indicator/        indice d'activité par commune
src/causal/           contrôle synthétique, DiD, placebos
src/viz/              figures
app/                  tableau de bord Streamlit
reports/figures/      figures du rapport et des slides
docs/                 dossier projet, poster, DECISIONS.md (journal des choix)
```

## Installation (Windows, PowerShell, Python 3.13)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell bloque `Activate.ps1`, remplace `python` par `.\.venv\Scripts\python.exe` dans les commandes ci-dessous.

Si `pip` affiche « Defaulting to user installation », il installe hors de la venv. C'est le cas d'une venv créée avec `uv`, qui ne contient pas `pip`. Installe alors avec uv :

```powershell
uv pip install -r requirements.txt
```

## Reproduire les résultats

Toutes les commandes se lancent depuis la racine du repo.

**1. Limites communales.** Le script télécharge GADM 4.1 (264 Ko) puis écrit `data/processed/communes.geojson` :

```powershell
python -m src.collect.boundaries
```

**2. Lumières nocturnes VIIRS** (Google Earth Engine). Il faut un projet Google Cloud enregistré pour Earth Engine ; l'usage académique est gratuit : <https://code.earthengine.google.com/register>.

```powershell
earthengine authenticate
python -m src.collect.viirs_gee --project TON-ID-PROJET
```

Sortie : `data/raw/viirs/viirs_mensuel_communes.csv`, une ligne par commune et par mois. Les variables sont décrites en tête de `src/collect/viirs_gee.py`.

**3. Première figure** (traitées vs donneuses) :

```powershell
python -m src.viz.plot_viirs_brut
```

Sortie : `reports/figures/01_viirs_brut_traitees_vs_donneuses.png` et, dans la console, l'indice moyen par phase.

Au tout premier lancement, matplotlib construit son cache de polices, ce qui peut prendre plusieurs minutes. Les lancements suivants sont rapides.

**Bâti mensuel : Dynamic World** (Google Earth Engine, environ 40 minutes, reprend si interrompu) :

```powershell
python -m src.collect.dynamicworld_gee --project TON-ID-PROJET --fin 2026-10
```

Sortie : `data/raw/dynamicworld/dynamicworld_mensuel_communes.csv`. Voir `docs/DECISIONS.md`, D12. `--fin 2026-10` fige le dernier mois : sans lui, le script s'arrête au dernier mois complet, donc un fichier relancé plus tard aurait des mois en plus et une autre empreinte que le manifeste.

**Contours des zones d'activités** (ZAEF depuis OpenStreetMap, Haidara détectée avec Dynamic World) :

```powershell
python -m src.collect.zones_activites --project TON-ID-PROJET
```

Sortie : `data/processed/zones_activites.geojson`. Voir `docs/DECISIONS.md`, D13.

**4. Test de robustesse : NASA Black Marble** (VNP46A3 mensuel, environ 30 Go téléchargés puis effacés mois par mois ; compter plusieurs heures). Il faut un environnement séparé, parce que `blackmarblepy` exige pandas < 3, et un jeton NASA Earthdata (compte gratuit sur <https://urs.earthdata.nasa.gov>, champ « Affiliation » rempli, puis « Generate Token ») :

```powershell
py -3.13 -m venv vbm
.\vbm\Scripts\pip install -r requirements-blackmarble.txt
$env:BLACKMARBLE_TOKEN = "TON-JETON"          # Mac/Linux : export BLACKMARBLE_TOKEN="TON-JETON"
.\vbm\Scripts\python -m src.collect.blackmarble --debut 2019-10 --fin 2019-10   # test sur un mois
.\vbm\Scripts\python -m src.collect.blackmarble                                  # tout (reprend si interrompu)
```

Sortie : `data/raw/blackmarble/blackmarble_mensuel_communes.csv`. Les rasters mensuels découpés (`data/raw/blackmarble/rasters/`) ne sont pas versionnés. Voir `docs/DECISIONS.md`, D14.

Contrôle synthétique sur Black Marble (D18), dans la venv du projet :

```powershell
python -m src.indicator.indice --jeu blackmarble
python -m src.causal.controle_synthetique --indicateur blackmarble
```

**5. Donneuses élargies** (règle fixée à l'avance, voir `docs/DECISIONS.md`, D15). Avec 15 donneuses, la p-valeur des placebos ne descend pas sous 0,0625 ; la règle en retient 20. Les fichiers de base ne changent pas.

```powershell
python -m src.collect.donneuses_elargies                                         # applique la règle (sans lumière)
python -m src.collect.viirs_gee --project TON-ID-PROJET --jeu elargi --fin 2026-09
python -m src.indicator.indice --jeu elargi
python -m src.causal.controle_synthetique --donneuses elargies
```

Sorties : `data/processed/selection_donneuses.csv` (la règle, critère par critère), `data/raw/viirs/viirs_mensuel_elargi.csv`, `data/processed/indice_mensuel_elargi.csv`, puis `reports/tables/sc_*_elargi.csv` et `reports/figures/02_controle_synthetique_fnideq_elargi.png`.

**6. Deuxième indicateur : dépôts et crédits bancaires** (Bank Al-Maghrib, voir `docs/DECISIONS.md`, D16). Une mesure en dirhams, sans lien avec l'éclairage. Le premier script télécharge 138 PDF mensuels (environ 4 Mo, dans `data/raw/bam/pdf/`, non versionné) et vérifie chacun contre sa ligne SOUS-TOTAL :

```powershell
python -m src.collect.bam
python -m src.indicator.indice_bam
python -m src.causal.controle_synthetique --indicateur bam_depots
python -m src.causal.controle_synthetique --indicateur bam_credits
```

Sorties : `data/raw/bam/bam_localites_mensuel.csv`, `data/raw/bam/bam_fichiers.csv`, `data/processed/indice_bam.csv`, puis `reports/tables/sc_*_bam_depots.csv`, `sc_*_bam_credits.csv` et les figures `02_controle_synthetique_fnideq_bam_*.png`.

**7. Différence-de-différences et étude d'événement** (lumières et dépôts, voir `docs/DECISIONS.md`, D17). Demande les étapes 2, 5 et 6 :

```powershell
python -m src.causal.did
```

Sorties : `reports/tables/did_effets.csv`, `did_placebos.csv`, `did_evenements.csv` et `reports/figures/05_did_etude_evenement_fnideq.png`.

**8. Filtre de Kalman : activité commune aux lumières et aux dépôts** (voir `docs/DECISIONS.md`, D19). Demande les étapes 2, 5 et 6. Environ 3 minutes :

```powershell
python -m src.indicator.kalman
python -m src.causal.controle_synthetique --indicateur kalman
```

Sorties : `data/processed/indice_kalman.csv`, `reports/tables/kalman_parametres.csv`, `kalman_led.csv`, `reports/figures/06_kalman_fnideq_mdiq.png`, puis `reports/tables/sc_*_kalman.csv`.

**9. Zone d'activités (H3) : bâti et lumière selon la distance aux zones** (voir `docs/DECISIONS.md`, D21). Demande Earth Engine, `communes.geojson` (étape 1) et `communes_elargi.geojson` (étape 5). Les extractions prennent de quelques minutes à une heure ; une relance reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.anneaux_zones
python -m src.collect.dynamicworld_gee --project fnideq-datathon --jeu elargi --debut 2017-01 --fin 2026-09
python -m src.collect.dynamicworld_gee --project fnideq-datathon --jeu zones --debut 2017-01 --fin 2026-09
python -m src.collect.viirs_pixels_gee --project fnideq-datathon --fin 2026-09
python -m src.causal.bati
python -m src.causal.proximite
```

Sorties : `data/raw/dynamicworld/dynamicworld_mensuel_elargi.csv` et `dynamicworld_mensuel_zones.csv`, `data/raw/viirs/viirs_pixels_traitees.csv`, `reports/tables/bati_did_*.csv` et `proximite_*.csv`, figures `07_bati_etude_evenement_fnideq.png`, `08_bati_zones_fnideq.png` et `09_lumiere_distance_zones.png`.

**10. Test du halo de Sebta** (voir `docs/DECISIONS.md`, D22). Demande les étapes 5 (contrôle synthétique élargi) et 9 (pixels VIIRS). Quelques minutes :

```powershell
python -m src.causal.halo
```

Sorties : `reports/tables/halo_effets.csv`, `halo_trajectoires.csv` et `reports/figures/10_halo_sebta.png`.

**11. H4 : pauvreté et population 2014 → 2024 face aux donneuses** (voir `docs/DECISIONS.md`, D23). Demande les fichiers Excel du HCP (`data/raw/hcp/`, voir `SOURCE.md`) et `selection_donneuses.csv` (étape 5) :

```powershell
python -m src.collect.hcp --jeu elargi
python -m src.causal.h4
```

Sorties : `data/processed/hcp_communes_elargi.csv`, `reports/tables/h4_pauvrete_population.csv` et `reports/figures/11_h4_pauvrete_population.png`.

**12. Dater la rupture nuit par nuit avec Black Marble quotidien** (voir `docs/DECISIONS.md`, D24). Demande Earth Engine, `communes.geojson` (étape 1) et `communes_elargi.geojson` (étape 5). L'extraction prend quelques minutes ; une relance reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.blackmarble_quotidien_gee --project fnideq-datathon
python -m src.causal.rupture_quotidienne
```

Sorties : `data/raw/blackmarble/blackmarble_quotidien.csv`, `reports/tables/rupture_quotidienne_serie.csv`, `rupture_quotidienne_resultats.csv` et `reports/figures/12_rupture_quotidienne_fnideq.png`.

**13. Cartes des écarts** (voir `docs/DECISIONS.md`, D25). Demande les étapes 5, 6 et 8 (contrôles synthétiques élargi, dépôts et Kalman) et l'étape 9 (pixels VIIRS) :

```powershell
python -m src.viz.cartes_ecarts
```

Sorties : `reports/figures/13_carte_ecarts_communes.png`, `14_carte_ecarts_pixels.png` et `reports/tables/carte_ecarts_communes.csv`.

**14. Réplication à la frontière de Melilla : Nador et Beni Ansar** (voir `docs/DECISIONS.md`, D26). Demande les étapes 5 et 6. Les placebos sont recalculés pour deux dates : compter de dix à vingt minutes :

```powershell
python -m src.causal.melilla
```

Sorties : `reports/tables/melilla_effets.csv`, `melilla_trajectoires.csv`, `melilla_placebos.csv` et `reports/figures/15_melilla_nador_beni_ansar.png`.

**15. Dépôts bancaires avec des donneuses de tout le pays** (voir `docs/DECISIONS.md`, D27). Demande l'étape 6 et GADM (étape 1). Le contrôle synthétique avec 37 donneuses prend environ une heure :

```powershell
python -m src.collect.donneuses_bam
python -m src.indicator.indice_bam --jeu elargi
python -m src.causal.controle_synthetique --indicateur bam_depots_elargi
```

Sorties : `data/processed/selection_donneuses_bam.csv`, `indice_bam_elargi.csv`, `reports/tables/sc_*_bam_depots_elargi.csv` et `reports/figures/02_controle_synthetique_fnideq_bam_depots_elargi.png`.

**16. Robustesse du résultat principal : sans juin, sans l'été, fin en juin 2026** (voir `docs/DECISIONS.md`, D28). Demande l'étape 5. Quelques minutes par variante :

```powershell
python -m src.causal.controle_synthetique --donneuses elargies --sans-mois 6
python -m src.causal.controle_synthetique --donneuses elargies --sans-mois 6 7 8 9
python -m src.causal.controle_synthetique --donneuses elargies --fin 2026Q2
```

Sorties : `reports/tables/sc_*_elargi_sans-mois-6.csv`, `sc_*_elargi_sans-mois-6-7-8-9.csv`, `sc_*_elargi_fin-2026T2.csv` et les figures `02_controle_synthetique_fnideq_…` correspondantes.

**17. Équivalent PIB de l'écart de lumière** (voir `docs/DECISIONS.md`, D29). Demande les étapes 5, 10 et 16. Quelques secondes :

```powershell
python -m src.causal.equivalent_pib
```

Sortie : `reports/tables/equivalent_pib.csv`.

**18. Concordance des retournements lumière / dépôts** (voir `docs/DECISIONS.md`, D30). Demande les étapes 5 et 6. Environ deux minutes :

```powershell
python -m src.causal.concordance
```

Sorties : `reports/tables/concordance_communes.csv`, `concordance_test.csv` et `reports/figures/16_concordance_lumiere_depots.png`.

**19. Le choc vu de Sebta : lumière des enclaves et port de Ceuta** (voir `docs/DECISIONS.md`, D31). Demande Earth Engine. Le script du port télécharge 108 classeurs Excel de Puertos del Estado (environ 220 Mo, dans `data/raw/puertos/xlsx/`, non versionné) ; une relance reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.enclaves --project fnideq-datathon
python -m src.collect.viirs_gee --project fnideq-datathon --jeu enclaves --fin 2026-09
python -m src.indicator.indice --jeu enclaves
python -m src.collect.puertos --debut 2014 --fin 2022
python -m src.viz.sebta
```

Sorties : `data/processed/enclaves.geojson`, `indice_mensuel_enclaves.csv`, `data/raw/puertos/puertos_mensuel.csv`, `reports/tables/sebta_port_glissements.csv` et `reports/figures/17_sebta_melilla_fnideq.png`.

**20. Le décrochage avant les LED : contrôle synthétique arrêté en 2022T3 et en 2020T1** (voir `docs/DECISIONS.md`, D32). Demande l'étape 5. Quelques minutes par variante :

```powershell
python -m src.causal.controle_synthetique --donneuses elargies --fin 2022Q3
python -m src.causal.controle_synthetique --donneuses elargies --fin 2020Q1
```

Sorties : `reports/tables/sc_*_elargi_fin-2022T3.csv`, `sc_*_elargi_fin-2020T1.csv` et les figures `02_controle_synthetique_fnideq_…` correspondantes.

**21. Black Marble avec le masque des pixels éclairés** (voir `docs/DECISIONS.md`, D33). Demande Earth Engine et l'étape 5 (masque de D2, donneuses de D15). L'extraction fabrique le composite mensuel à partir du produit quotidien, sans téléchargement (une dizaine de minutes) ; une relance reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.blackmarble_mensuel_gee --project fnideq-datathon --fin 2026-09
python -m src.indicator.indice --jeu bm_gee
python -m src.indicator.indice --jeu bm_gee_brut
python -m src.indicator.indice --jeu bm_gee_elargi
python -m src.causal.controle_synthetique --indicateur bm_gee_brut
python -m src.causal.controle_synthetique --indicateur bm_gee
python -m src.causal.controle_synthetique --indicateur bm_gee_elargi
```

Sorties : `data/raw/blackmarble/blackmarble_gee_mensuel_communes.csv`, `blackmarble_gee_mensuel_elargi.csv`, `data/processed/indice_bm_gee.csv`, `indice_bm_gee_brut.csv`, `indice_bm_gee_elargi.csv`, `reports/tables/sc_*_bm_gee*.csv` et les figures `02_controle_synthetique_fnideq_bm_gee*.png`.

**22. Filtre de Kalman avec les donneuses bancaires de tout le pays** (voir `docs/DECISIONS.md`, D34). Demande Earth Engine, GADM (étape 1) et l'étape 15 (donneuses de D27). Le filtre prend une dizaine de minutes, le contrôle synthétique avec 37 donneuses environ une heure :

```powershell
python -m src.collect.contours_donneuses_bam
python -m src.collect.viirs_gee --project fnideq-datathon --jeu bam --fin 2026-09
python -m src.indicator.indice --jeu bam
python -m src.indicator.kalman --jeu elargi
python -m src.causal.controle_synthetique --indicateur kalman_elargi
```

Sorties : `data/raw/viirs/viirs_mensuel_bam.csv`, `data/processed/indice_mensuel_bam.csv`, `indice_kalman_elargi.csv`, `reports/tables/kalman_parametres_elargi.csv`, `kalman_led_elargi.csv`, `sc_*_kalman_elargi.csv`, et les figures `06_kalman_fnideq_mdiq_elargi.png` et `02_controle_synthetique_fnideq_kalman_elargi.png`.

**23. Radar Sentinel-1 : le bâti, sans rapport avec l'éclairage** (voir `docs/DECISIONS.md`, D35). Demande Earth Engine, l'étape 5 (masque de D2, donneuses de D15) et les contours des zones de l'étape 9. L'extraction prend une quinzaine de minutes ; une relance reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.sentinel1_gee --project fnideq-datathon --fin 2026-09
python -m src.causal.radar
```

Sorties : `data/raw/sentinel1/sentinel1_mensuel_communes.csv`, `sentinel1_mensuel_elargi.csv`, `sentinel1_mensuel_zones.csv`, `reports/tables/radar_did_*.csv`, `radar_zones_trimestriel.csv` et `reports/figures/18_radar_etude_evenement_fnideq.png`.

**24. Présence mesurée par Ookla** (voir `docs/DECISIONS.md`, D37). Demande GADM (étapes 1 et 5) et `pyarrow`. Le script télécharge 31 fichiers Parquet d'Ookla (environ 6 Go en tout, dans un dossier temporaire hors du projet, effacés au fur et à mesure) ; compter environ une heure. Une relance reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.ookla --fin 2026Q3
python -m src.causal.presence
```

Sorties : `data/raw/ookla/ookla_fichiers.csv`, `ookla_trimestriel_communes.csv`, `reports/tables/presence_ookla_ecarts.csv`, `presence_ookla_series.csv` et `reports/figures/19_presence_ookla.png`.

**25. Pourquoi El Jadida est le placebo le plus fort des dépôts** (voir `docs/DECISIONS.md`, D38). Demande les étapes 6 et 7 (dépôts, D16) et 5 (lumières, D15). Quelques secondes :

```powershell
python -m src.causal.placebo_el_jadida
```

Sorties : `reports/tables/el_jadida_placebo.csv`, `el_jadida_croissance.csv`, `el_jadida_guichets.csv` et `el_jadida_dar_bouazza.csv`.

**26. Notre élasticité du PIB à la lumière, sur les régions** (voir `docs/DECISIONS.md`, D40). Demande Earth Engine et l'étape 17 (équivalent PIB de D29). Le deuxième script télécharge 8 fichiers du HCP (21 Mo, dans `data/raw/hcp/comptes_regionaux/`) ; l'extraction Earth Engine prend une dizaine de minutes :

```powershell
python -m src.collect.viirs_regions_gee --project fnideq-datathon
python -m src.collect.comptes_regionaux
python -m src.clean.comptes_regionaux
python -m src.causal.elasticite_regionale
```

Sorties : `data/raw/viirs/viirs_mensuel_regions.csv`, `viirs_annuel_regions.csv`, `data/raw/hcp/comptes_regionaux/sources.csv`, `data/processed/pib_regions.csv`, `reports/tables/elasticite_regionale.csv`, `elasticite_regionale_equivalent_pib.csv`, `elasticite_regionale_panel.csv` et `reports/figures/20_elasticite_regionale.png`.

**27. Dioxyde d'azote vu par Sentinel-5P** (voir `docs/DECISIONS.md`, D42). Demande Earth Engine, GADM (étape 1) et les donneuses de D15 (étape 5). L'extraction prend une dizaine de minutes :

```powershell
python -m src.collect.no2_gee --project fnideq-datathon --fin 2026-10
python -m src.causal.no2
```

Sorties : `data/raw/no2/no2_mensuel_communes.csv`, `reports/tables/no2_ecarts.csv`, `no2_series.csv` et `reports/figures/21_no2_tropomi.png`.

**28. Bâti annuel d'Esri, contrôle de Dynamic World** (voir `docs/DECISIONS.md`, D44). Demande Earth Engine, GADM (étapes 1 et 5) et les anneaux des zones (étape 9). Quelques minutes :

```powershell
python -m src.collect.esri_lulc_gee --project fnideq-datathon
python -m src.causal.bati_esri
```

Sorties : `data/raw/esri/esri_bati_annuel.csv`, `reports/tables/esri_ecarts.csv` et `esri_zones.csv`.

**29. Chantiers des zones vus par Sentinel-2** (voir `docs/DECISIONS.md`, D45). Demande Earth Engine et les anneaux des zones (étape 9). Une dizaine de minutes :

```powershell
python -m src.collect.s2_indices_gee --project fnideq-datathon
python -m src.causal.chantiers_zones
```

Sorties : `data/raw/sentinel2/s2_indices_zones.csv`, `reports/tables/s2_chantiers.csv`, `s2_amplitude_saisonniere.csv` et `reports/figures/22_chantiers_zones_s2.png`.

**30. Attention portée aux villes (Wikipédia)** (voir `docs/DECISIONS.md`, D46). Aucune autre étape ; quelques minutes (l'API limite le rythme) :

```powershell
python -m src.collect.wikipedia --fin 2026-10
python -m src.viz.attention_wikipedia
```

Sorties : `data/raw/wikipedia/wikipedia_vues_mensuelles.csv`, `reports/tables/wikipedia_indice.csv` et `reports/figures/23_attention_wikipedia.png`.

**31. Dépôts des résidents, sans les MRE** (voir `docs/DECISIONS.md`, D47). Demande les étapes 6 et 15 (donneuses bancaires de D16 et de D27). Le premier script télécharge 11 PDF de Bank Al-Maghrib (3,5 Mo, dans `data/raw/bam/comptes/`, non versionné) :

```powershell
python -m src.collect.bam_comptes
python -m src.clean.bam_comptes
python -m src.causal.depots_residents
```

Sorties : `data/raw/bam/bam_comptes_fichiers.csv`, `data/processed/bam_comptes_localites.csv`, `reports/tables/depots_residents_ecarts.csv` et `depots_residents_part_mre.csv`.

**32. L'hôtellerie de Ceuta après la fin des porteurs** (voir `docs/DECISIONS.md`, D48). Aucune autre étape ; une minute (API de l'INE) :

```powershell
python -m src.collect.ine_hotels
python -m src.causal.sebta_hotels
```

Sorties : `data/raw/ine/ine_hotels_mensuel.csv`, `reports/tables/sebta_hotels_ecarts.csv` et `reports/figures/24_sebta_hotels.png`.

**33. La pêche, placebo sectoriel** (voir `docs/DECISIONS.md`, D49). Aucune autre étape. Le premier script télécharge 13 rapports de l'ONP (14,6 Mo, dans `data/raw/onp/`, non versionné) :

```powershell
python -m src.collect.onp
python -m src.clean.onp
python -m src.causal.peche
```

Sorties : `data/raw/onp/onp_fichiers.csv`, `data/processed/onp_ports_annuel.csv` et `reports/tables/peche_ecarts.csv`.

**34. Valider le contour de Haidara** (voir `docs/DECISIONS.md`, D50). Demande Earth Engine et `zones_activites.geojson` (étape 9). Une minute :

```powershell
python -m src.collect.haidara_validation --project fnideq-datathon
```

Sorties : `reports/tables/haidara_validation.csv` et `data/processed/haidara_contour_propose.geojson`.

**35. L'emploi de Ceuta après la fin des porteurs** (voir `docs/DECISIONS.md`, D53). Aucune autre étape. Le premier script télécharge 13 fichiers du SEPE (127 Mo, lus dans un dossier temporaire puis effacés) et un fichier de la Seguridad Social (2,2 Mo) :

```powershell
python -m src.collect.espagne_emploi
python -m src.causal.sebta_emploi
```

Sorties : `data/raw/espagne/emploi_provinces_mensuel.csv`, `espagne_fichiers.csv` (le brut `ss_afiliados_brut.csv` n'est pas versionné) et `reports/tables/sebta_emploi_ecarts.csv`.

**36. Les exportations de l'Espagne vers Ceuta** (voir `docs/DECISIONS.md`, D54). Aucune autre étape ; une minute (API d'Eurostat) :

```powershell
python -m src.collect.comext
python -m src.causal.sebta_commerce
```

Sorties : `data/raw/comext/comext_espagne_partenaires.csv` et `reports/tables/sebta_commerce_ecarts.csv`.

**37. Richesse relative de Meta** (voir `docs/DECISIONS.md`, D55). Demande GADM (étapes 1 et 5) et les tables du HCP (étape 11). Le premier script télécharge 2,1 Mo depuis HDX :

```powershell
python -m src.collect.meta_rwi
python -m src.viz.richesse_rwi
```

Sorties : `data/raw/meta/morocco_relative_wealth_index.csv` et `reports/tables/rwi_communes.csv`.

**38. Dataset final** (voir `docs/DECISIONS.md`, D57). Réunit, sans les recalculer, les séries des étapes précédentes en un panel commune × mois et une table par commune :

```powershell
python -m src.clean.dataset_final
```

Sorties : `data/processed/dataset_final_mensuel.csv` et `data/processed/dataset_final_communes.csv`, décrits dans `data/processed/DICTIONNAIRE.md`.

**39. Choisir le masque des lumières par les données** (voir `docs/DECISIONS.md`, D43). Demande Earth Engine et l'étape 5. La première commande enregistre les masques dans le projet Earth Engine (deux exports, une heure environ) ; les suivantes extraient les lumières, calculent les critères et refont le contrôle synthétique de D15 avec le masque retenu :

```powershell
python -m src.collect.viirs_masques_gee --project <ID> --etape masques
python -m src.collect.viirs_masques_gee --project <ID> --etape extraction --fin 2026-09
python -m src.indicator.choix_masque
python -m src.indicator.indice --jeu pop
python -m src.indicator.indice --jeu pop_elargi
python -m src.causal.controle_synthetique --indicateur pop_elargi
```

Sorties : `data/raw/viirs/viirs_masques_communes.csv`, `reports/tables/masque_*.csv`, `data/processed/indice_pop*.csv`, `reports/tables/sc_*_pop_elargi.csv` et `reports/figures/02_controle_synthetique_fnideq_pop_elargi.png`.

**40. Camions en mouvement sur Sentinel-2** (voir `docs/DECISIONS.md`, D51). Demande Earth Engine et GADM. Le premier script télécharge les données d'entraînement des auteurs (4 fichiers, environ 4 Mo) ; le comptage prend une à deux heures et reprend là où il s'est arrêté :

```powershell
python -m src.collect.camions_entrainement
python -m src.collect.routes_osm
python -m src.collect.camions_gee --project <ID>
python -m src.causal.camions
```

Sorties : `data/raw/camions/camions_par_image.csv`, `data/processed/routes_communes.geojson` et `reports/tables/camions_*.csv`.

**41. Chômage, emploi et établissements : la réponse du HCP** (voir `docs/DECISIONS.md`, D62 et D63). Les quatre fichiers envoyés par le HCP le 01/12/2026 sont dans `data/raw/hcp/reponse_2026-12-01/` :

```powershell
python -m src.collect.hcp_reponse
python -m src.causal.emploi_rgph
python -m src.viz.cee_communes
```

Sorties : `reports/tables/emploi_rgph_*.csv` et `reports/tables/cee_communes.csv`.

**42. Le chômage de 2024 face aux villes côtières** (voir `docs/DECISIONS.md`, D64). Le premier script télécharge le RGPH 2024 de tout le pays depuis le site du HCP (7,6 Mo) :

```powershell
python -m src.collect.rgph2024_national
python -m src.causal.chomage_2024
```

Sortie : `reports/tables/chomage_2024_communes.csv`.

**43. L'historique d'OpenStreetMap** (voir `docs/DECISIONS.md`, D52). L'extraction interroge Overpass (644 requêtes datées, plusieurs heures si les serveurs sont chargés) et reprend là où elle s'est arrêtée :

```powershell
python -m src.collect.osm_historique
python -m src.viz.osm_historique
```

Sorties : `reports/tables/osm_historique.csv` et la figure 25.

**44. Les slides** (voir `docs/DECISIONS.md`, D67). Elles relisent les tables des étapes précédentes et `presentation/donnees/recit/recit.json` ; aucun chiffre n'est écrit à la main. Le PDF demande Playwright (`pip install playwright`, puis `playwright install chromium`), ou l'option `--navigateur` vers Edge ou Chrome :

```powershell
python -m src.viz.slides --pdf
python -m src.viz.slides --pdf --navigateur "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
```

Sorties : `reports/slides/slides_fnideq.html` et `reports/slides_fnideq.pdf`. Sans Playwright, `python -m src.viz.slides` écrit le HTML seul : l'ouvrir dans Edge ou Chrome, Imprimer, « Enregistrer au format PDF », marges « Aucune », graphismes d'arrière-plan cochés.

**Vérifier le repo avant chaque push** (manifeste, dictionnaire, fins de ligne, figures, code ; voir `CONTRIBUTING.md`, §2). GitHub relance la même vérification sur chaque Pull Request :

```powershell
python -m src.verifier
```

## Tableau de bord

Le tableau de bord ne recalcule rien : il lit les fichiers produits par les étapes ci-dessus (`data/processed/`, `reports/tables/`, `reports/figures/`), déjà présents dans le dépôt. Chaque chiffre affiché renvoie à sa décision dans `docs/DECISIONS.md`. Depuis la racine du dépôt :

```powershell
streamlit run app/tableau_de_bord.py
```

Il s'ouvre sur http://localhost:8501. Sept pages :

- **Vue d'ensemble** : la réponse et les chiffres clés ;
- **Lumière mois par mois** : l'indice de D7, commune par commune ;
- **Fnideq face à sa jumelle** : le contrôle synthétique et ses placebos, pour chaque variante (lumières, NASA, avant les LED, activité fusionnée, dépôts) ;
- **Suivi en temps quasi réel** : l'indice d'activité du filtre de Kalman, mois par mois ;
- **Les autres sources** : dépôts (dont les résidents sans les MRE), Ceuta (port, hôtels, emploi, exportations), zones au radar et chantiers, présence Ookla, NO₂, pêche, attention, camions, RGPH ;
- **Cartes** : les écarts par commune et pixel par pixel ;
- **Méthode et limites** : toutes les variantes, les limites et le téléchargement du dataset final.

Pour le mettre à jour, relancer les étapes concernées : le tableau de bord lit les nouveaux fichiers au prochain chargement.

**En ligne :** [fnideq-datathon.streamlit.app](https://fnideq-datathon.streamlit.app), déployé le 01/12/2026 depuis la branche `main` ; chaque fusion le met à jour.

**Mettre en ligne (Streamlit Community Cloud, gratuit).** Le tableau de bord n'a besoin que de `app/requirements.txt` (Streamlit, Altair, pandas, NumPy) : ni Earth Engine, ni geopandas, ni secret. Testé le 01/12/2026 dans un clone neuf du dépôt, avec ces seules dépendances : les sept pages s'affichent sans erreur.

1. Aller sur [share.streamlit.io](https://share.streamlit.io) et se connecter avec le compte GitHub qui possède le dépôt.
2. *Create app* → *Deploy a public app from GitHub*.
3. Dépôt `zakariabouy/fnideq-datathon`, branche `main`, fichier principal `app/tableau_de_bord.py`. Choisir l'adresse, par exemple `fnideq-datathon.streamlit.app`.
4. *Advanced settings* : Python 3.13. Aucun secret à ajouter.
5. *Deploy*. Chaque fusion dans `main` met l'application à jour.

Les sources des sections Lumières, Ookla et Bank Al-Maghrib restent soumises à leur licence (voir « Sources ») ; l'application n'affiche que des agrégats par commune.

## Sources

**Données :**
- NOAA VIIRS DNB, composites mensuels `VCMSLCFG` et annuels VNL V2.1/V2.2, via Google Earth Engine ;
- GADM 4.1 pour les limites communales ;
- HCP : RGPH 2014 et 2024, cartographie de la pauvreté multidimensionnelle.

**Références :**
- Roberts, M. (2021), *Tracking Economic Activity in Response to the COVID-19 Crisis Using Nighttime Lights – The Case of Morocco*, Banque mondiale, WPS 9538.

Tous les choix méthodologiques sont justifiés dans [docs/DECISIONS.md](docs/DECISIONS.md).
