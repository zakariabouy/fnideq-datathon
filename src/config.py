"""Chemins et constantes partagés par tout le projet.

Tous les chemins sont relatifs à la racine du repo : les scripts marchent
quel que soit le dossier d'où on les lance (python -m src.xxx depuis la racine).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# --- Dossiers -------------------------------------------------------------
CONFIG_DIR = ROOT / "config"
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
FIGURES_DIR = ROOT / "reports" / "figures"
TABLES_DIR = ROOT / "reports" / "tables"

# --- Fichiers -------------------------------------------------------------
COMMUNES_CSV = CONFIG_DIR / "communes.csv"            # sélection traitées / donneuses
GADM_ZIP = DATA_RAW / "boundaries" / "gadm41_MAR_4.json.zip"
GADM_URL = "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_MAR_4.json.zip"
COMMUNES_GEOJSON = DATA_PROCESSED / "communes.geojson"
VIIRS_CSV = DATA_RAW / "viirs" / "viirs_mensuel_communes.csv"
INDICE_CSV = DATA_PROCESSED / "indice_mensuel.csv"     # src.indicator.indice
HCP_DIR = DATA_RAW / "hcp"                             # fichiers Excel du HCP (SOURCE.md)
CORRESPONDANCE_HCP_CSV = CONFIG_DIR / "correspondance_hcp.csv"
HCP_CSV = DATA_PROCESSED / "hcp_communes.csv"          # src.collect.hcp
HCP_REPONSE_DIR = DATA_RAW / "hcp" / "reponse_2026-12-01"  # fichiers envoyés par le HCP le 01/12/2026 (D62, D63)
RGPH2024_ROYAUME_XLSX = DATA_RAW / "hcp" / "rgph2024_indicateurs_royaume.xlsx"  # src.collect.rgph2024_national (D64)

# Donneuses élargies (docs/DECISIONS.md, D15) : jeu séparé, les fichiers de base ne changent pas.
CORRESPONDANCE_LITTORAL_CSV = CONFIG_DIR / "correspondance_hcp_littoral.csv"
SELECTION_CSV = DATA_PROCESSED / "selection_donneuses.csv"            # src.collect.donneuses_elargies
COMMUNES_ELARGI_GEOJSON = DATA_PROCESSED / "communes_elargi.geojson"  # gitignoré (licence GADM)
VIIRS_ELARGI_CSV = DATA_RAW / "viirs" / "viirs_mensuel_elargi.csv"
INDICE_ELARGI_CSV = DATA_PROCESSED / "indice_mensuel_elargi.csv"

# Bank Al-Maghrib : guichets, dépôts et crédits par localité (docs/DECISIONS.md, D16).
BAM_PAGE = ("https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale/"
            "Ventilation-par-localites-des-guichets-des-depots-et-des-credits-par-decaissement-des-banques")
BAM_DIR = DATA_RAW / "bam"
BAM_PDF_DIR = BAM_DIR / "pdf"                            # gitignoré : adresse et empreinte dans bam_fichiers.csv
BAM_CSV = BAM_DIR / "bam_localites_mensuel.csv"          # src.collect.bam
BAM_FICHIERS_CSV = BAM_DIR / "bam_fichiers.csv"          # src.collect.bam
CORRESPONDANCE_BAM_CSV = CONFIG_DIR / "correspondance_bam.csv"
INDICE_BAM_CSV = DATA_PROCESSED / "indice_bam.csv"       # src.indicator.indice_bam
# Donneuses bancaires de tout le pays (D27).
SELECTION_BAM_CSV = DATA_PROCESSED / "selection_donneuses_bam.csv"  # src.collect.donneuses_bam
INDICE_BAM_ELARGI_CSV = DATA_PROCESSED / "indice_bam_elargi.csv"   # src.indicator.indice_bam --jeu elargi
# Lumières de ces donneuses, pour le filtre de Kalman avec les donneuses de tout le pays (D34).
COMMUNES_BAM_GEOJSON = DATA_PROCESSED / "communes_bam_elargi.geojson"  # gitignoré (licence GADM)
VIIRS_BAM_CSV = DATA_RAW / "viirs" / "viirs_mensuel_bam.csv"          # src.collect.viirs_gee --jeu bam
INDICE_LUMIERE_BAM_CSV = DATA_PROCESSED / "indice_mensuel_bam.csv"    # src.indicator.indice --jeu bam

# Black Marble (D14) : indice de D7 sur sol_bm, pour le contrôle synthétique de D18.
BLACKMARBLE_CSV = DATA_RAW / "blackmarble" / "blackmarble_mensuel_communes.csv"
INDICE_BM_CSV = DATA_PROCESSED / "indice_blackmarble.csv"  # src.indicator.indice --jeu blackmarble

# Filtre de Kalman (D19) : indice d'activité latent qui fusionne lumières et dépôts.
INDICE_KALMAN_CSV = DATA_PROCESSED / "indice_kalman.csv"   # src.indicator.kalman
INDICE_KALMAN_ELARGI_CSV = DATA_PROCESSED / "indice_kalman_elargi.csv"  # src.indicator.kalman --jeu elargi (D34)

# Zones d'activités et H3 (D21) : bâti Dynamic World et lumière pixel par pixel.
ZONES_GEOJSON = DATA_PROCESSED / "zones_activites.geojson"     # src.collect.zones_activites
HAIDARA_PROPOSE_GEOJSON = DATA_PROCESSED / "haidara_contour_propose.geojson"  # src.collect.haidara_validation (D50)
ANNEAUX_GEOJSON = DATA_PROCESSED / "anneaux_zones.geojson"     # gitignoré (découpé dans GADM)
DW_CSV = DATA_RAW / "dynamicworld" / "dynamicworld_mensuel_communes.csv"
DW_ELARGI_CSV = DATA_RAW / "dynamicworld" / "dynamicworld_mensuel_elargi.csv"
DW_ZONES_CSV = DATA_RAW / "dynamicworld" / "dynamicworld_mensuel_zones.csv"
VIIRS_PIXELS_CSV = DATA_RAW / "viirs" / "viirs_pixels_traitees.csv"  # src.collect.viirs_pixels_gee

# Black Marble quotidien (D24) : dater la rupture de 2019 nuit par nuit.
BM_QUOTIDIEN = "NASA/VIIRS/002/VNP46A2"  # vérifié dans le catalogue Earth Engine le 28/11/2026
BM_QUOTIDIEN_CSV = DATA_RAW / "blackmarble" / "blackmarble_quotidien.csv"

# Black Marble mensuel refait dans Earth Engine à partir du quotidien, sans et avec le masque de D2 (D33).
BM_GEE_CSV = DATA_RAW / "blackmarble" / "blackmarble_gee_mensuel_communes.csv"        # src.collect.blackmarble_mensuel_gee
BM_GEE_ELARGI_CSV = DATA_RAW / "blackmarble" / "blackmarble_gee_mensuel_elargi.csv"   # src.collect.blackmarble_mensuel_gee
INDICE_BM_GEE_CSV = DATA_PROCESSED / "indice_bm_gee.csv"                # src.indicator.indice --jeu bm_gee
INDICE_BM_GEE_BRUT_CSV = DATA_PROCESSED / "indice_bm_gee_brut.csv"      # src.indicator.indice --jeu bm_gee_brut
INDICE_BM_GEE_ELARGI_CSV = DATA_PROCESSED / "indice_bm_gee_elargi.csv"  # src.indicator.indice --jeu bm_gee_elargi

# Le choc vu de Sebta (D31) : lumière de Ceuta et de Melilla.
ENCLAVES_GEOJSON = DATA_PROCESSED / "enclaves.geojson"      # src.collect.enclaves (geoBoundaries, CC BY 4.0)
VIIRS_ENCLAVES_CSV = DATA_RAW / "viirs" / "viirs_mensuel_enclaves.csv"
INDICE_ENCLAVES_CSV = DATA_PROCESSED / "indice_mensuel_enclaves.csv"
PUERTOS_DIR = DATA_RAW / "puertos"
PUERTOS_XLSX_DIR = PUERTOS_DIR / "xlsx"                      # gitignoré : adresse et empreinte dans puertos_fichiers.csv
PUERTOS_FICHIERS_CSV = PUERTOS_DIR / "puertos_fichiers.csv"  # src.collect.puertos
PUERTOS_CSV = PUERTOS_DIR / "puertos_mensuel.csv"            # src.collect.puertos

# Radar Sentinel-1 (D35) : rétrodiffusion mensuelle, par commune et autour des zones.
S1_GRD = "COPERNICUS/S1_GRD"  # vérifié dans le catalogue Earth Engine le 29/11/2026
SENTINEL1_DIR = DATA_RAW / "sentinel1"
SENTINEL1_CSV = SENTINEL1_DIR / "sentinel1_mensuel_communes.csv"
SENTINEL1_ELARGI_CSV = SENTINEL1_DIR / "sentinel1_mensuel_elargi.csv"
SENTINEL1_ZONES_CSV = SENTINEL1_DIR / "sentinel1_mensuel_zones.csv"

# Présence mesurée par Ookla (D37) : appareils et tests Speedtest mobiles, par commune et par trimestre.
OOKLA_DIR = DATA_RAW / "ookla"
OOKLA_FICHIERS_CSV = OOKLA_DIR / "ookla_fichiers.csv"              # src.collect.ookla
OOKLA_CSV = OOKLA_DIR / "ookla_trimestriel_communes.csv"           # src.collect.ookla

# H4 (D23) : population et pauvreté des 20 donneuses de D15.
HCP_ELARGI_CSV = DATA_PROCESSED / "hcp_communes_elargi.csv"  # src.collect.hcp --jeu elargi

# --- Earth Engine ---------------------------------------------------------
# Vérifié dans le catalogue GEE le 22/11/2026 : 2014-01 -> 2026-09, bandes avg_rad, cf_cvg.
VIIRS_MONTHLY = "NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG"
# Annuels « masqués » (fond et feux retirés) pour construire le masque des pixels éclairés.
VIIRS_ANNUAL = ["NOAA/VIIRS/DNB/ANNUAL_V21", "NOAA/VIIRS/DNB/ANNUAL_V22"]
VIIRS_SCALE_M = 463.83  # résolution native (15 secondes d'arc)
DATE_DEBUT = "2014-01-01"
DATE_FIN = "2026-12-01"  # borne exclusive ; le dernier mois disponible est pris automatiquement

# --- Élasticité régionale du PIB à la lumière (D40) ------------------------
GEOBOUNDARIES_ADM1 = "WM/geoLab/geoBoundaries/600/ADM1"
# Contour sans la ville de Laâyoune (7 771 km²), alors que le PIB du HCP couvre toute la région (D40).
REGIONS_EXCLUES = ["Laâyoune-Sakia El Hamra"]
VIIRS_REGIONS_MENSUEL_CSV = DATA_RAW / "viirs" / "viirs_mensuel_regions.csv"  # src.collect.viirs_regions_gee
VIIRS_REGIONS_ANNUEL_CSV = DATA_RAW / "viirs" / "viirs_annuel_regions.csv"    # src.collect.viirs_regions_gee
COMPTES_REGIONAUX_DIR = DATA_RAW / "hcp" / "comptes_regionaux"  # src.collect.comptes_regionaux (fichiers du HCP)
PIB_REGIONS_CSV = DATA_PROCESSED / "pib_regions.csv"           # src.clean.comptes_regionaux

# --- NO2 troposphérique, Sentinel-5P TROPOMI (D42) ---------------------------
# Vérifié dans le catalogue GEE le 30/11/2026 : 2018-06-28 -> 2026-11-19.
S5P_NO2 = "COPERNICUS/S5P/OFFL/L3_NO2"
NO2_CSV = DATA_RAW / "no2" / "no2_mensuel_communes.csv"  # src.collect.no2_gee
VIIRS_MASQUES_CSV = DATA_RAW / "viirs" / "viirs_masques_communes.csv"  # src.collect.viirs_masques_gee (D43)
INDICE_POP_CSV = DATA_PROCESSED / "indice_pop.csv"                # src.indicator.indice --jeu pop (D43)
INDICE_POP_ELARGI_CSV = DATA_PROCESSED / "indice_pop_elargi.csv"  # src.indicator.indice --jeu pop_elargi (D43)

# --- Bâti annuel Esri 10 m (D44) ---------------------------------------------
# Catalogue communautaire d'Earth Engine, vérifié le 30/11/2026 : 2017 -> 2025.
ESRI_LULC = "projects/sat-io/open-datasets/landcover/ESRI_Global-LULC_10m_TS"
ESRI_BATI_CSV = DATA_RAW / "esri" / "esri_bati_annuel.csv"  # src.collect.esri_lulc_gee

# --- Indices Sentinel-2 sur les zones d'activités (D45) ------------------------
S2_SR = "COPERNICUS/S2_SR_HARMONIZED"
S2_INDICES_CSV = DATA_RAW / "sentinel2" / "s2_indices_zones.csv"  # src.collect.s2_indices_gee
WIKIPEDIA_CSV = DATA_RAW / "wikipedia" / "wikipedia_vues_mensuelles.csv"  # src.collect.wikipedia (D46)

# --- Bank Al-Maghrib : comptes de dépôt par localité, fin d'année (tâche 7) ---------
BAM_COMPTES_PAGE = ("https://www.bkam.ma/Statistiques/Statistiques-sur-le-secteur-bancaire/Repartition-regionale/"
                    "Ventilation-par-localites-des-comptes-de-depot-de-l-ensemble-des-banques")
BAM_COMPTES_DIR = DATA_RAW / "bam" / "comptes"                     # PDF, gitignorés (empreintes ci-dessous)
BAM_COMPTES_FICHIERS_CSV = DATA_RAW / "bam" / "bam_comptes_fichiers.csv"  # src.collect.bam_comptes
BAM_COMPTES_CSV = DATA_PROCESSED / "bam_comptes_localites.csv"            # src.clean.bam_comptes (D47)
INE_HOTELS_CSV = DATA_RAW / "ine" / "ine_hotels_mensuel.csv"  # src.collect.ine_hotels (D48)

# --- Office National des Pêches : rapports statistiques annuels (tâche 22) -----------
ONP_DIR = DATA_RAW / "onp"                                     # PDF gitignorés
ONP_FICHIERS_CSV = DATA_RAW / "onp" / "onp_fichiers.csv"      # src.collect.onp
ONP_PORTS_CSV = DATA_PROCESSED / "onp_ports_annuel.csv"       # src.clean.onp (D49)

# --- Camions sur Sentinel-2 (Fisser et al. 2022 ; tâche 14) -------------------------
CAMIONS_DIR = DATA_RAW / "camions"                             # exemples d'entraînement des auteurs
ROUTES_GEOJSON = DATA_PROCESSED / "routes_communes.geojson"   # src.collect.routes_osm (D51)
CAMIONS_CSV = DATA_RAW / "camions" / "camions_par_image.csv"  # src.collect.camions_gee (D51)
OSM_HISTORIQUE_CSV = DATA_RAW / "osm" / "osm_historique_communes.csv"  # src.collect.osm_historique (D52)
ESPAGNE_DIR = DATA_RAW / "espagne"
ESPAGNE_EMPLOI_CSV = DATA_RAW / "espagne" / "emploi_provinces_mensuel.csv"  # src.collect.espagne_emploi (D53)
COMEXT_CSV = DATA_RAW / "comext" / "comext_espagne_partenaires.csv"  # src.collect.comext (D54)
META_RWI_CSV = DATA_RAW / "meta" / "morocco_relative_wealth_index.csv"  # src.collect.meta_rwi (D55)

# --- Chronologie du choc (mois, format AAAA-MM) ---------------------------
# Fin de la contrebande : octobre 2019 (FNH ; Yabiladi cité par BIG Review). Voir docs/DECISIONS.md.
DATE_FIN_CONTREBANDE = "2019-10"
# Fermeture totale de la frontière (Covid) : 13 ou 14 mars 2020 selon les sources (e-RIPS, D24) ;
# « fermés lors de la première vague, en mars 2020 » (Médias24, 17/05/2022). Voir D39.
DATE_FERMETURE_FRONTIERE = "2020-03"
# Zone d'activités économiques de Fnideq (ZAEF) : accueil des 53 premiers commerçants le 12 février 2022
# (MAP via Médias24, 13/02/2022 ; Tanger Med, 05/04/2022). La douane (ADII, citée par Le360, 27/08/2024)
# date le démarrage des opérations d'avril 2022, la date du dossier projet. Voir D39.
# Ne sert qu'au trait vertical des figures 01 et 02 ; aucune estimation ne l'utilise.
DATE_ZAE = "2022-02"
# Réouverture aux personnes, pas aux marchandises : nuit du 16 au 17 mai 2022 (Médias24, 17/05/2022). D39.
DATE_REOUVERTURE = "2022-05"

SEED = 42
