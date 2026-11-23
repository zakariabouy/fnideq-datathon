# Contrat de contribution

Ce fichier fixe la façon dont on travaille à trois (Zakariae, Adam, Mouad) sur ce repo. Il est court exprès. Si une règle gêne, on la change ici, ensemble, par une Pull Request `docs: …`.

**Validation :** chaque membre approuve la Pull Request qui ajoute ce fichier. À partir de là, les règles s'appliquent.

---

## 1. Qui est garant de quoi

Le garant répond de sa zone : il tranche en cas de désaccord technique et s'assure que les résultats de sa zone tiennent. Ce n'est pas le seul à y travailler. Les Pull Requests ne passent pas par une relecture humaine systématique (§2) : la vérification automatique s'en charge.

| Zone | Fichiers concernés | Garant |
|---|---|---|
| Satellite et géomatique | scripts Earth Engine (`src/collect/viirs_gee.py` et suivants), cartes, QGIS | Adam |
| Données, pipeline, Git, tableau de bord | `data/`, `config/`, collecte HCP, scraping, OSM (`src/collect/`), `app/` | Mouad |
| Méthode causale, rapport, pitch | `src/clean/`, `src/indicator/`, `src/causal/`, `reports/`, `docs/DECISIONS.md` | Zakariae |

---

## 2. Le cycle de travail, pour chaque tâche

1. **Mettre `main` à jour** avant de commencer :
   ```powershell
   git switch main
   git pull
   ```
2. **Créer une branche** pour la tâche (format au §3) :
   ```powershell
   git switch -c feat/stl-desaisonnalisation
   ```
3. **Travailler** en faisant des commits petits et fréquents (format au §4).
4. **Vérifier avant de pousser.** Demander à Claude Code d'appliquer la checklist de `CLAUDE.md` (§12), puis lancer :
   ```powershell
   python -m src.verifier
   ```
   Corriger toute `ERREUR` avant de pousser.
5. **Pousser la branche** sur GitHub. `-u` n'est utile que la première fois :
   ```powershell
   git push -u origin feat/stl-desaisonnalisation
   ```
6. **Ouvrir une Pull Request (PR)** sur GitHub, avec le bouton « Compare & pull request ».
   - Le titre suit le format des commits (§4). La vérification le contrôle.
   - La description dit **quoi**, **pourquoi**, **comment vérifier** (la commande à lancer, la figure à regarder) et **ce qui reste incertain**.
7. **Attendre la vérification automatique** (onglet « Checks » de la PR, une minute environ).
   - **Verte :** l'auteur fusionne.
   - **Rouge :** on corrige sur la branche et on repousse ; la vérification se relance seule.
8. **Fusionner** avec « **Squash and merge** », et seulement ce bouton. Tous les commits de la branche deviennent un seul commit propre sur `main`, qui porte le titre de la PR.
9. **Prévenir l'équipe** dans le groupe : le titre de la PR et une phrase sur ce qui change.
10. **Revenir sur `main`** et supprimer la branche locale. Après un « Squash and merge », il faut `-D` (majuscule) : Git ne reconnaît pas les commits de la branche comme fusionnés.
    ```powershell
    git switch main
    git pull
    git branch -D feat/stl-desaisonnalisation
    ```

**Pas de relecture humaine systématique.** On n'a pas le temps de relire toutes les PR, et chacun travaille avec Claude Code. La relecture est donc remplacée par deux filets :
- **la checklist de `CLAUDE.md` (§12)**, que Claude Code applique avant chaque push, chez chacun ;
- **la vérification automatique** (`python -m src.verifier`, relancée par GitHub sur chaque PR) : manifeste et empreintes, dictionnaire des variables, fins de ligne, figures produites par un script, code qui se compile, numérotation des décisions, secrets, fichiers trop gros et format du titre de la PR.

**Seule exception : une PR qui change un résultat déjà présenté** (titre avec `!`, §4). Avant de la fusionner, un autre membre lit la description et regarde la figure : cinq minutes, dans la journée. Si personne n'a répondu au bout de 12 h, l'auteur fusionne et le signale dans le groupe.

**Exception :** une petite correction de documentation (faute, lien cassé) peut aller directement sur `main`.

**Jamais** de `git push --force` sur `main`.

---

## 3. Noms de branches

Format : `<type>/<description-courte>`, en minuscules, avec des tirets et sans accents. Les types sont ceux du §4.

Exemples :
- `feat/controle-synthetique`
- `fix/halo-sebta`
- `data/rgph-2014-2024`
- `docs/rapport-methode`

Une branche correspond à une seule tâche et vit au plus un ou deux jours. Plus une branche vit longtemps, plus les conflits sont probables.

---

## 4. Messages de commit (convention « Conventional Commits »)

**Format :** `<type>(<zone>): <description>`

| Type | Quand l'utiliser | Exemple |
|---|---|---|
| `feat` | Nouvelle fonctionnalité : script, analyse, figure, page du tableau de bord | `feat(causal): ajoute le contrôle synthétique pour Fnideq` |
| `fix` | Correction d'un bug ou d'une erreur de calcul | `fix(viz): corrige le décalage des ruptures dû au lissage` |
| `data` | Ajout ou mise à jour de données produites par un script | `data(viirs): extraction mensuelle 2014-2026` |
| `docs` | Documentation : README, guide, DECISIONS, rapport | `docs: ajoute le contrat de contribution` |
| `refactor` | Réorganisation du code **sans changer les résultats** | `refactor(collect): factorise le chargement des communes` |
| `chore` | Maintenance : dépendances, `.gitignore`, configuration | `chore: ajoute pysyncon aux requirements` |
| `test` | Tests ou vérifications automatiques | `test(indicator): vérifie la base 100` |

« core » n'existe pas dans cette convention. Le type de maintenance s'écrit `chore` (« corvée » en anglais).

**La zone entre parenthèses** est facultative. Elle reprend le dossier concerné : `collect`, `clean`, `indicator`, `causal`, `viz`, `app`, `data`, `config`, `rapport`.

**Règles :**
- La description est en français, au présent, sans point final, et fait au plus 72 caractères.
- Un commit correspond à un changement cohérent. On ne mélange pas une correction et une nouvelle analyse.
- **Un `!` après le type signale un changement de résultats** : `feat(indicator)!: change la base de l'indice`. Une figure ou un chiffre déjà montré va changer. Il faut alors le dire dans la PR et l'expliquer dans `docs/DECISIONS.md`.

---

## 5. Ce qu'on ne commite jamais

- `.venv/`, les caches et les fichiers temporaires (déjà dans `.gitignore`).
- **Les secrets :**
  - les identifiants Earth Engine ;
  - les clés d'API ;
  - les mots de passe ;
  - les fichiers `.env`.
- **Les fichiers GADM.** Leur licence interdit la redistribution, et le script les régénère.
- **Les fichiers de plus de 50 Mo** (rasters, gros exports). GitHub refuse les fichiers de plus de 100 Mo. On documente plutôt comment les régénérer.
- **Un résultat retouché à la main**, par exemple un CSV corrigé dans Excel.

**Avant chaque commit**, on relit ce qu'on envoie :
```powershell
git status
git diff --staged
```

---

## 6. Règles sur les données

- **`data/raw/` est le brut : on ne le modifie jamais à la main.** Chaque fichier y est produit par un script de `src/collect/`, ou téléchargé à la main mais documenté (point suivant).
- **Fichier téléchargé à la main** (par exemple un tableau Excel du HCP) : il va dans `data/raw/<source>/`, accompagné d'un `SOURCE.md` qui donne l'URL, la date du téléchargement et qui l'a fait.
- **`data/processed/` est produit uniquement par des scripts.**
- **Chaque nouvelle variable** est décrite dans le dictionnaire des variables, [`data/processed/DICTIONNAIRE.md`](data/processed/DICTIONNAIRE.md). C'est un livrable du concours.
- **Les communes** sont toujours identifiées par `gid_4` et nommées via `config/communes.csv`. On ne retape jamais un nom à la main.

### Où ranger chaque type de données

**Principe :** on partage toujours la recette, c'est-à-dire le script. On partage aussi le résultat quand il est léger, pour que personne n'ait à relancer un calcul.

| Type de données | Exemples | Où |
|---|---|---|
| Tableaux agrégés par commune | VIIRS, Dynamic World, Black Marble, OSM | **Git** : CSV, ou Parquet au-delà d'environ 20 Mo |
| Fichiers officiels téléchargés à la main, de moins de 50 Mo | Excel HCP, PDF du port de Ceuta | **Git**, dans `data/raw/<source>/`, avec un `SOURCE.md` |
| Images et rasters satellite | Sentinel-2, cartes de bâti | **Pas de téléchargement en masse** : on calcule dans Earth Engine. Une couche à partager (par exemple le polygone de la zone d'activités) devient un *asset* du projet Earth Engine `fnideq-datathon`. |
| Gros fichiers bruts externes | Ookla mondial | Un script qui télécharge et filtre le Maroc ; seul le résultat filtré va sur Git |
| Données sous licence restrictive | GADM | **Jamais redistribuées** : le script les retélécharge |
| Gros fichiers à partager tels quels | rasters exportés | **Dossier Google Drive partagé** de l'équipe, avec une ligne dans le manifeste |
| Dataset final du dépôt | tables propres et dictionnaire | **Git**, plus une **GitHub Release** `v1.0-depot` |

**Pas d'archive zip dans Git :**
- Git compresse déjà tout ce qu'il stocke, donc un zip ne fait presque rien gagner.
- On perd la possibilité de voir ce qui a changé à l'intérieur.
- Chaque version du zip reste stockée en entier, pour toujours.

**Pas de Git LFS non plus :** son quota gratuit est limité, et ce serait un outil de plus à apprendre.

### Même version pour tous : le manifeste

[`data/MANIFEST.md`](data/MANIFEST.md) liste chaque fichier de données, avec sa source, le script qui le produit, sa date, sa taille et son **empreinte SHA-256**. L'empreinte est la signature du fichier : si deux membres obtiennent la même, ils ont exactement le même fichier.

- **Ajouter ou mettre à jour un fichier de données :** mettre à jour sa ligne du manifeste dans le même commit.
- **Vérifier son fichier** : comparer la sortie de cette commande avec le manifeste. PowerShell affiche l'empreinte en majuscules, le manifeste en minuscules : c'est la même valeur.
  ```powershell
  Get-FileHash data\raw\viirs\viirs_mensuel_communes.csv
  ```
- **Les fins de ligne** : `.gitattributes` empêche Git de les convertir dans `data/`. Les scripts écrivent leurs CSV en LF : `df.to_csv(..., lineterminator="\n")`. Sans ces deux précautions, le même CSV n'aurait pas la même empreinte sous Windows et sous Mac.

---

## 7. Règles sur le code

- On lance tout depuis la racine du repo : `python -m src.<dossier>.<script>`.
- Les chemins et les dates clés viennent de `src/config.py`. **Jamais de chemin absolu** comme `C:\Users\…`, qui ne marche que sur un seul PC.
- L'aléatoire utilise la graine fixée (`SEED` dans `src/config.py`).
- Les CSV s'écrivent en UTF-8 avec des fins de ligne LF : `df.to_csv(chemin, index=False, encoding="utf-8", lineterminator="\n")`.
- **Nouvelle librairie :** on l'ajoute à `requirements.txt` avec sa version exacte, dans le même commit (`chore`).
- Chaque script commence par une docstring qui donne son entrée, sa sortie et son usage. Les commentaires sont en français.
- **Notebooks :** pour l'exploration seulement, numérotés (`01_…`), avec les sorties effacées avant le commit. Un résultat qui part dans le rapport doit être produit par un script de `src/`.

---

## 8. Méthode et chiffres

- **Tout choix méthodologique** (seuil, commune ajoutée ou retirée, date, méthode) est inscrit dans `docs/DECISIONS.md`, daté et signé, dans la même PR. `docs/GUIDE_PROJET.md` est mis à jour ensuite.
- **Aucun chiffre** dans le rapport, les slides, le pitch ou le tableau de bord **sans source vérifiable** : un fichier et le script qui le produit, ou un lien.
- **Une analyse qui change une figure ou un chiffre déjà présenté** se signale par un `!` dans le commit (§4), dans la PR et dans `docs/DECISIONS.md`.

---

## 9. Assistants IA

Un code ou un texte produit avec une IA (Claude, ChatGPT…) est **lancé par son auteur**, qui en répond comme s'il l'avait écrit. On le mentionne dans la PR.

Avec Claude Code, la checklist de `CLAUDE.md` (§12) s'applique avant chaque push. Comme `CLAUDE.md` est dans le repo, le Claude Code de chaque membre suit les mêmes règles.

---

## 10. En cas de conflit Git

Si `git pull` ou une PR annonce un conflit, pas de panique :
1. Ouvrir le fichier concerné et chercher les marqueurs `<<<<<<<`, `=======` et `>>>>>>>`.
2. Garder la bonne version, ou combiner les deux, puis supprimer les marqueurs.
3. Valider la résolution :
   ```powershell
   git add <fichier>
   git commit
   ```

En cas de doute, demander à l'auteur de l'autre modification avant de trancher.

---

## 11. Calendrier et gel

| Date | Règle |
|---|---|
| Jusqu'au 30/11 | Nouvelles analyses (`feat`, `data`) |
| **1er déc. : gel des analyses** | Après cette date, seulement des `fix` et des `docs`. Aucun nouveau résultat. `python -m src.verifier --strict` doit passer : plus aucun avertissement. |
| **4 déc. : dépôt** | Mouad pose le tag `v1.0-depot` sur la version déposée (`git tag v1.0-depot`, puis `git push origin v1.0-depot`) |
| 14 déc. : finale | Le pitch ne montre que des résultats de la version taguée |

---

## 12. Communication

- **Chaque jour**, chacun dit dans le groupe de l'équipe sur quoi il travaille et sur quelle branche. Ça évite que deux personnes modifient le même fichier en même temps.
- **Un blocage se signale tout de suite**, sans attendre la réunion suivante.
