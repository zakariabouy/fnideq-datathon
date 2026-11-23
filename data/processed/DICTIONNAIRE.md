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

## `data/processed/indice_mensuel.csv` : indice d'activité mensuel

Une ligne par commune et par mois (3 519 lignes). Produit par `python -m src.indicator.indice` à partir du fichier précédent (docs/DECISIONS.md, D7).

| Variable | Type | Unité | Définition |
|---|---|---|---|
| `gid_4`, `commune`, `statut` | texte | | Identifiants (voir `config/communes.csv`). |
| `mois` | texte | `AAAA-MM` | Mois. |
| `sol_masque` | réel | nW·cm⁻²·sr⁻¹ × pixels | Repris tel quel du fichier brut ; vide si `part_sans_obs` > 0,5. |
| `indice` | réel | base 100 | Indice corrigé de la saisonnalité : 100 × `sol_masque` du mois ÷ moyenne de `sol_masque` du même mois calendaire sur 2014-2018, pour la commune. 100 = le niveau habituel de ce mois-là avant le choc ; 65 = 35 % en dessous. Arrondi à 4 décimales. |
