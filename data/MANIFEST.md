# Manifeste des données

Chaque fichier de données du projet, qu'il soit versionné ou non, avec sa source, le script qui le produit et son empreinte SHA-256. Règles : voir [CONTRIBUTING.md](../CONTRIBUTING.md), §6.

**Vérifier un fichier :** l'empreinte affichée doit être égale à celle du tableau. La casse ne compte pas.
```powershell
Get-FileHash data\raw\viirs\viirs_mensuel_communes.csv
```

## Fichiers versionnés dans Git

| Fichier | Source | Produit par | Date | Taille | SHA-256 |
|---|---|---|---|---|---|
| `data/raw/viirs/viirs_mensuel_communes.csv` | NOAA VIIRS DNB mensuel `VCMSLCFG` + masque annuel V2.1/V2.2, via Google Earth Engine | `python -m src.collect.viirs_gee` | 22/11/2026 | 488 161 octets (3 519 lignes, 23 communes, 2014-01 → 2026-09) | `5d8f65329920f528c936aa981de589623783bf24816f501142568edf91fddd7c` |
| `data/raw/hcp/population_legale_rgph2014.xlsx` | HCP, population légale RGPH 2014 par commune (voir `data/raw/hcp/SOURCE.md`) | téléchargement manuel | 23/11/2026 | 161 714 octets | `e0a7e308c0c1e185e5bec0c080d10635b19e83216d0bf91656554c707bbf0709` |
| `data/raw/hcp/population_legale_rgph2024.xlsx` | HCP, population légale RGPH 2024 par commune | téléchargement manuel | 23/11/2026 | 164 888 octets | `814b335bfe5cba525471f5ff92ee4a69056f49fad94679d7229c3a3de4004b2b` |
| `data/raw/hcp/pauvrete_multidimensionnelle_2014_2024.xls` | HCP, base de la cartographie de la pauvreté multidimensionnelle 2014 et 2024 (mai 2025), toutes les communes du Maroc | téléchargement manuel | 23/11/2026 | 6 529 536 octets | `25f99b881e4ba3a74f7b54e853916c27c023f6ce5229e36e5b60c004fb960311` |
| `data/processed/hcp_communes.csv` | Extrait des trois fichiers HCP ci-dessus pour nos 23 communes (D9) | `python -m src.collect.hcp` | 23/11/2026 | 3 472 octets (23 lignes) | `5aeb35ac8217273d8a2e79604502a2860a6991f0bd906ce18b73cdbdb8caa1b6` |
| `data/processed/hcp_communes_elargi.csv` | Extrait des trois fichiers HCP ci-dessus pour les 20 donneuses de D15 (D23) | `python -m src.collect.hcp --jeu elargi` | 28/11/2026 | 3 231 octets (20 lignes) | `5b3d79a11219dac48dd6ab287f52757be43927c0422946db607d619a91038a03` |
| `data/processed/indice_mensuel.csv` | Dérivé du fichier VIIRS ci-dessus (indice corrigé de la saisonnalité, D7) | `python -m src.indicator.indice` | 23/11/2026 | 243 516 octets (3 519 lignes) | `5428648d6668f96b2219d5c909aa15f307da00ca700809e232c4d0c040d40c51` |
| `data/raw/dynamicworld/dynamicworld_mensuel_communes.csv` | Dynamic World V1 (`GOOGLE/DYNAMICWORLD/V1`, Sentinel-2, 10 m), probabilité « built », via Google Earth Engine | `python -m src.collect.dynamicworld_gee --project fnideq-datathon --fin 2026-10` | 23/11/2026 | 277 863 octets (3 128 lignes, 23 communes, 2015-07 → 2026-10) | `0ae4b9c1233e3350811be4fddec652799e0d7b2dcbd83f54ab9f9bd8f2648dc7` |
| `data/processed/zones_activites.geojson` | ZAEF : OpenStreetMap way 1136596375 (ODbL) ; Haidara : détection Dynamic World (D13) | `python -m src.collect.zones_activites --project fnideq-datathon` | 23/11/2026 | 1 616 octets (2 zones) | `ffcfebc9435315e250c1048592e7fa2a86da17d4057f417266316e2af966cb10` |
| `data/processed/selection_donneuses.csv` | Règle des donneuses élargies (D15) appliquée à GADM 4.1 et au RGPH 2014, avec `config/correspondance_hcp_littoral.csv` | `python -m src.collect.donneuses_elargies` | 27/11/2026 | 21 911 octets (145 lignes, 20 retenues) | `d1732cdd95d74f65c50782cac090c074b1c48f0adb17eeda3e0268e686dcda5d` |
| `data/raw/viirs/viirs_mensuel_elargi.csv` | NOAA VIIRS DNB mensuel `VCMSLCFG` + masque annuel V2.1/V2.2, via Google Earth Engine, pour les 20 donneuses élargies (D15) | `python -m src.collect.viirs_gee --project fnideq-datathon --jeu elargi --fin 2026-09` | 27/11/2026 | 447 905 octets (3 060 lignes, 20 communes, 2014-01 → 2026-09) | `ddc97e20e6e19d55f6f93a2204a6098cc61d21ebcb836e683bf5fa85d0863c14` |
| `data/processed/indice_mensuel_elargi.csv` | Dérivé du fichier ci-dessus (indice corrigé de la saisonnalité, D7) | `python -m src.indicator.indice --jeu elargi` | 27/11/2026 | 235 336 octets (3 060 lignes) | `99d015a1beaf1c62f3a104776f7049f5f141891ba929fba139d79e92f828fb2f` |
| `data/raw/bam/bam_localites_mensuel.csv` | Bank Al-Maghrib, « Répartition par localités, des guichets, des dépôts et des crédits des banques », 137 PDF mensuels (D16) | `python -m src.collect.bam` | 28/11/2026 | 1 234 283 octets (32 099 lignes, 246 localités, 2014-01 → 2026-06, sans 2015 ni 2020-11) | `c801fbc8ba186b70818009a708e1d93ea72ac1cc4e2a13caca6352d386fc978c` |
| `data/raw/bam/bam_fichiers.csv` | Liste des 138 PDF de la page BAM : adresse, empreinte, mois lu, contrôle du sous-total | `python -m src.collect.bam` | 28/11/2026 | 36 915 octets (138 lignes) | `59adf8b82178cdc9db5c16a8c9a9f6bb3ac029231481862808d0d015a3644c5f` |
| `data/processed/indice_bam.csv` | Dérivé du fichier BAM ci-dessus : indices des dépôts et des crédits de nos communes (D16) | `python -m src.indicator.indice_bam` | 28/11/2026 | 217 629 octets (2 730 lignes, 20 communes) | `213bbce7a9e29765975d864b1b736ee0c43acf13b9b34dceb89d3953b59147c2` |
| `data/processed/indice_blackmarble.csv` | Dérivé du fichier Black Marble ci-dessous (indice de D7 sur `sol_bm`, D18) | `python -m src.indicator.indice --jeu blackmarble` | 28/11/2026 | 240 155 octets (3 473 lignes) | `f45309a81bc38b3423bee30db7de87035788c4df1b784da0ff1c70c861167d8b` |
| `data/processed/indice_kalman.csv` | Filtre de Kalman sur `indice_mensuel.csv`, `indice_mensuel_elargi.csv` et `indice_bam.csv` (D19) | `python -m src.indicator.kalman` | 28/11/2026 | 236 489 octets (2 907 lignes, 19 communes) | `92e0c98f0dc831a5c1733d83f5a25afe9510644b1eb825df28746c94658a709c` |
| `data/raw/blackmarble/blackmarble_mensuel_communes.csv` | NASA Black Marble VNP46A3, collection 2 (LAADS DAAC), variable `NearNadir_Composite_Snow_Free` | `vbm/bin/python -m src.collect.blackmarble` (environnement `requirements-blackmarble.txt`) | 23/11/2026 | 496 174 octets (3 473 lignes, 23 communes, 2014-01 → 2026-07) | `23e384e0a790fc99031e6527e425c1aaaed0a2646889e702da4e8f13d93770c7` |
| `data/raw/blackmarble/blackmarble_quotidien.csv` | NASA Black Marble VNP46A2 (`NASA/VIIRS/002/VNP46A2`), bande `DNB_BRDF_Corrected_NTL`, pixels de haute qualité et sans nuage, via Google Earth Engine (D24) | `python -m src.collect.blackmarble_quotidien_gee` | 28/11/2026 | 835 048 octets (16 859 lignes, 23 communes, 733 nuits) | `b28c1453840ea8368c9b4e1a9f2bc1339c966de98ee9ccc688e8a6f37e57c7c4` |
| `data/raw/dynamicworld/dynamicworld_mensuel_elargi.csv` | Dynamic World V1 (`GOOGLE/DYNAMICWORLD/V1`), probabilité « built », via Google Earth Engine, pour les 20 donneuses élargies de D15 (D21) | `python -m src.collect.dynamicworld_gee --jeu elargi --debut 2017-01 --fin 2026-09` | 28/11/2026 | 225 227 octets (2 340 lignes, 20 communes, 2017-01 → 2026-09) | `4ad422fd69c9fcb68b8ab58225be8cb7cf447b4fc56c42160ce5c748c2539365` |
| `data/raw/dynamicworld/dynamicworld_mensuel_zones.csv` | Dynamic World V1, même calcul, pour la ZAEF, Haidara, leurs anneaux de 0-1 et 1-2 km et le reste de Fnideq (D21) | `python -m src.collect.dynamicworld_gee --jeu zones --debut 2017-01 --fin 2026-09` | 28/11/2026 | 76 827 octets (819 lignes, 7 polygones, 2017-01 → 2026-09) | `10ad656b9e0a4370a5a6457e771bd0b1c7ec77fd839c7a7e89ef18ce6f066411` |
| `data/raw/viirs/viirs_pixels_traitees.csv` | NOAA VIIRS DNB mensuel `VCMSLCFG`, pixel par pixel, pixels éclairés (masque de D2) de Fnideq, M'diq, Martil et Alliyene, via Google Earth Engine (D21) | `python -m src.collect.viirs_pixels_gee --fin 2026-09` | 28/11/2026 | 7 458 457 octets (165 087 lignes, 1 079 pixels, 2014-01 → 2026-09) | `e3f6a152ae0ad56e5141a155b0c97037d638e3a7c9e4b91e76ef3bd3e1c8fe5b` |

## Fichiers non versionnés (licence GADM), régénérés par script

L'empreinte sert à vérifier qu'on part bien du même fichier source. Si GADM publie une nouvelle version, l'empreinte change : il faut alors le noter dans `docs/DECISIONS.md`.

| Fichier | Source | Produit par | Date | Taille | SHA-256 |
|---|---|---|---|---|---|
| `data/raw/boundaries/gadm41_MAR_4.json.zip` | GADM 4.1, niveau 4 (geodata.ucdavis.edu) | `python -m src.collect.boundaries` (téléchargement) | 22/11/2026 | 263 932 octets | `0dea0e53706e236815538ee2ac1ac19633d9ac0025ac10b2f8685a6622407a29` |
| `data/processed/communes.geojson` | Dérivé du fichier ci-dessus : 23 communes de `config/communes.csv` | `python -m src.collect.boundaries` | 22/11/2026 | 24 527 octets | `253a386df30ff748d18ad40d09868b15435379fccc87ea75bfd1dac328403865` |
| `data/processed/communes_elargi.geojson` | Dérivé de GADM : les 20 donneuses élargies retenues par D15 | `python -m src.collect.donneuses_elargies` | 27/11/2026 | 20 185 octets | `fdb0c384439912746ab18e99fea81e0420078db3219a02ccee2e006bd4c7dfa8` |
| `data/processed/anneaux_zones.geojson` | Dérivé de GADM (Fnideq) et de `zones_activites.geojson` : zones, anneaux de 0-1 et 1-2 km, reste de Fnideq (D21) | `python -m src.collect.anneaux_zones` | 28/11/2026 | 19 333 octets (7 polygones) | `82bcb675e8fa681b97ee12257f9b1e66a53a5424ab3594184ed3b27c0f184784` |
