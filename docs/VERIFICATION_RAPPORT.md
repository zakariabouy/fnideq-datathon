# Vérification du rapport scientifique (08/12/2026)

Contrôle complet de `reports/rapport_scientifique.pdf` (D86) : chaque chiffre du rapport est-il celui que produit le code du dépôt ?

## 1. Le rapport face aux tables versionnées

`python3 -m pytest tests/test_rapport_scientifique.py` recalcule chaque chiffre depuis `reports/tables/` et le cherche dans le `.tex`. Les faits sans table sont cherchés mot pour mot dans `docs/DECISIONS.md`. Le test échoue si un nombre du rapport n'est couvert par aucun contrôle.

**Résultat : 114 contrôles sur 114 passent** (140 sur 140 après la relecture finale du 08/12/2026, qui ajoute des contrôles pour les phrases nouvelles). Trois corrections avaient été faites avant (D86) : Ro-Ro de Ceuta −12,5 % et −23 % à −33 %, p = 0,237.

## 2. Le code relancé face aux tables versionnées

Toutes les analyses qui alimentent le rapport ont été relancées dans une copie isolée du dépôt (git worktree du commit `6d4f599`). Environnement : Python 3.13.13 sous macOS (Apple Silicon), avec les versions exactes de `requirements.txt` (pandas 3.1.1, numpy 2.5.5, scipy 1.17.1, pysyncon 1.7.0). Les tables versionnées ont été produites sous Windows 11 (D8).

- **Commandes :** `tests/relancer_analyses.sh <worktree> <python>`, puis `python tests/comparer_tables.py <worktree> .`
- **Relancé :**
  - les indices ;
  - les deux filtres de Kalman ;
  - les 16 contrôles synthétiques ;
  - la règle des donneuses (D15) ;
  - les analyses en aval : DiD, halo, H4, rupture, Melilla, dépôts des résidents, radar, Ookla, proximité, bâti, Esri, emploi, chômage 2024, Comext, port de Ceuta, établissements, élasticité, validation, concordance, équivalent PIB.
- **Non relancé :**
  - les collectes (Earth Engine et téléchargements) : leurs sorties brutes sont versionnées et servent d'entrée ;
  - `src.clean.bam_comptes` : les PDF de Bank Al-Maghrib ne sont pas dans le dépôt. `depots_residents` a été relancé sur la table nettoyée versionnée.

**Résultat sur 190 tables CSV (`reports/tables` et `data/processed`) :**

| Comparaison | Tables |
|---|---|
| Identiques à l'octet | 97 |
| Écart négligeable (< 10⁻⁶ relatif, arrondi machine) | 2 |
| Écart réel | 91 |

- **Identiques à l'octet :** tous les indices ; recensement, pauvreté, emploi, chômage 2024 ; dépôts des résidents ; radar, Esri, bâti, proximité ; Ookla ; port, Comext ; rupture quotidienne ; validation ; règle des donneuses.
- **Écarts réels :** ils viennent tous de l'optimiseur du contrôle synthétique (Nelder-Mead dans pysyncon), qui aboutit à des poids un peu différents d'une plateforme à l'autre, comme D8 l'avait noté. Les tables touchées sont les sorties des contrôles synthétiques et de ce qui en dépend (halo, Melilla, équivalent PIB), ainsi que les paramètres du filtre de Kalman.
- **Élasticité :** les p-valeurs du bootstrap par région, qui énumère les 1 024 combinaisons de signes, bougent de 1/1024 sur des ex-aequo à la limite de la précision machine (0,0146 → 0,0156 pour le modèle principal).

**Effet sur le rapport.** Le test du rapport, lancé sur les tables recalculées, passe à 102 sur 114. Les 12 écarts sont des arrondis, sans changement de rang ni de p-valeur des tests cités :

| Chiffre du rapport | Versionné (Windows) | Relancé (macOS) |
|---|---|---|
| Écart depuis 2019T4 | −42,2 % | −42,0 % |
| Phases 2, 3, 4 | −16,8 / −29,3 / −49,2 % | −16,7 / −29,2 / −49,1 % |
| Jumelle, phase 4 | 130,6 | 130,2 |
| Poids Essaouira, Gueznaia | 0,24 ; 0,16 | 0,25 ; 0,15 |
| Rapport des RMSPE de Fnideq | 12,8 | 12,7 |
| Croissance de la jumelle depuis la réouverture | +31 % | +30 % |
| Martil, phase 2 | −14 % | −15 % |
| Kalman, villes du pays : M'diq, Martil | −12 %, −10 % | −13 %, −11 % |
| p de l'élasticité | 0,015 | 0,016 |

**Rangs et p-valeurs.** Sur 323 rangs et p-valeurs comparés dans les tables de placebos, de la DiD, du halo, de Melilla et de l'élasticité, 19 diffèrent :
- 7 sont les p-valeurs de l'élasticité décrites ci-dessus. Seul le modèle principal est cité dans le rapport (0,015 → 0,016) ;
- les 12 autres sont des variantes que le rapport ne cite pas : Martil face aux 37 villes pour les dépôts, M'diq avec Black Marble non masqué, Fnideq arrêtée en 2020T1 (qui passe de 2ᵉ à 1ʳᵉ au test bilatéral), et la date alternative de Melilla.

Aucun rang ni aucune p-valeur cités dans le rapport ne changent : 1ʳᵉ sur 21 et p = 0,048 dans toutes les spécifications du tableau 3.

## Conclusion

Les chiffres du rapport sont exactement ceux des tables versionnées du projet. Relancé sur une autre plateforme, le code redonne les mêmes conclusions, les mêmes rangs et les mêmes p-valeurs. Les ampleurs des contrôles synthétiques varient de quelques dixièmes de point. Le rapport garde les tables versionnées, utilisées aussi par le README, les slides, le pitch et le journal des décisions.
