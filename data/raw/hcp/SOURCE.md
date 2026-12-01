# Données officielles du HCP : sources

Fichiers téléchargés tels quels depuis le site du Haut-Commissariat au Plan (hcp.ma), **jamais modifiés à la main**. Les scripts de `src/collect/` les lisent pour en extraire nos 23 communes.

Téléchargés le 23/11/2026 par Zakariae, avec les commandes `Invoke-WebRequest` données dans la PR qui ajoute ce dossier.

| Fichier local | Contenu | Page HCP | Lien direct | Taille annoncée |
|---|---|---|---|---|
| `population_legale_rgph2014.xlsx` | Population légale des régions, provinces, préfectures, municipalités, arrondissements et communes, RGPH 2014 (découpage en 12 régions) | [Direction régionale de Marrakech-Safi](https://www.hcp.ma/region-marrakech/POPULATION-LEGALE-DES-REGIONS-PROVINCES-PREFECTURES-MUNICIPALITES-ARRONDISSEMENTS-ET-COMMUNES-DU-ROYAUME-D-APRES-LES_a25.html) | https://www.hcp.ma/region-marrakech/attachment/641829/ | 157,92 Ko |
| `population_legale_rgph2024.xlsx` | Population légale du Royaume selon les résultats du RGPH 2024, par région, province ou préfecture et commune | [Direction régionale de Casablanca-Settat](https://www.hcp.ma/reg-casablanca/%D9%86%D8%AA%D8%A7%D8%A6%D8%AC-%D8%A7%D9%84%D8%A5%D8%AD%D8%B5%D8%A7%D8%A1-%D8%A7%D9%84%D8%B9%D8%A7%D9%85-%D9%84%D9%84%D8%B3%D9%83%D8%A7%D9%86-%D9%88%D8%A7%D9%84%D8%B3%D9%83%D9%86%D9%89-2024_a126.html) | https://www.hcp.ma/reg-casablanca/attachment/2664423/ | 161,02 Ko |
| `pauvrete_multidimensionnelle_2014_2024.xls` | Base de données de la cartographie de la pauvreté multidimensionnelle, paysage territorial et dynamique (mai 2025) | [Direction régionale de Tanger-Tétouan-Al Hoceima](https://www.hcp.ma/region-tanger/Cartographie-de-la-pauvrete-multidimensionnelle-paysage-territorial-et-dynamique-Mai-2025_a713.html) | https://www.hcp.ma/region-tanger/attachment/2748121/ | 6,23 Mo |

**Constaté à l'ouverture (23/11/2026) :**
- **Les trois fichiers couvrent tout le Maroc**, y compris la base de pauvreté (4 043 lignes, feuilles « Ensemble », « Urbain » et « Rural »), même si elle est publiée par la direction TTA.
- **Les codes géographiques** suivent le format région + province + cercle + commune. En 2014, ils s'écrivent `01.573.01.01.` ; en 2024 et dans la base de pauvreté, `15730101`.
- **Certaines communes rurales changent de code** d'un fichier à l'autre (Allyene, Loualidia, Mirleft). La correspondance est fixée dans `config/correspondance_hcp.csv`.

Les empreintes SHA-256 sont dans [data/MANIFEST.md](../../MANIFEST.md).

## Comptes régionaux (D40)

Dossier `comptes_regionaux/`, téléchargé le 30/11/2026 par `python -m src.collect.comptes_regionaux`, avec l'accord de Zakariae. Adresses, pages, tailles et empreintes : `comptes_regionaux/sources.csv`.

| Fichier local | Contenu | Page HCP |
|---|---|---|
| `b2007_croissance_pib_regions.xlsx` | Croissance du PIB par région, 2015-2019 (Direction de la comptabilité nationale, rubrique base 2007) | [DCN, PIB régional](https://applications-web.hcp.ma/DCN/CRegPIB.html) |
| `b2007_pib_regions_prix_courants.xlsx` | PIB par région aux prix courants, 2012-2019 (même page) | [DCN, PIB régional](https://applications-web.hcp.ma/DCN/CRegPIB.html) |
| `comptes_regionaux_2019.pdf` à `comptes_regionaux_2024.pdf` (2020 et 2021 en .doc, 2022 en .docx) | « Les comptes régionaux. Produit intérieur brut et dépenses de consommation finale des ménages », une publication par année, base 2014, version française | voir `sources.csv` |

**Constaté à l'ouverture (30/11/2026) :**
- chaque publication donne la croissance en volume de son année et celle de l'année précédente, révisée ;
- le tableau de la base 2007 et la publication 2019 donnent la même croissance 2019, à 0,05 point près ;
- les fichiers 2020 et 2021 sont au format Word 97-2003 ; leur texte est lu sans Word (`src/clean/texte_doc.py`).
