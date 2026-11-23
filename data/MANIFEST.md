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
| `data/processed/zones_activites.geojson` | ZAEF : OpenStreetMap way 1136596375 (ODbL) ; Haidara : détection Dynamic World (D10) | `python -m src.collect.zones_activites --project fnideq-datathon` | 23/11/2026 | 1 616 octets (2 zones) | `ffcfebc9435315e250c1048592e7fa2a86da17d4057f417266316e2af966cb10` |

## Fichiers non versionnés (licence GADM), régénérés par script

L'empreinte sert à vérifier qu'on part bien du même fichier source. Si GADM publie une nouvelle version, l'empreinte change : il faut alors le noter dans `docs/DECISIONS.md`.

| Fichier | Source | Produit par | Date | Taille | SHA-256 |
|---|---|---|---|---|---|
| `data/raw/boundaries/gadm41_MAR_4.json.zip` | GADM 4.1, niveau 4 (geodata.ucdavis.edu) | `python -m src.collect.boundaries` (téléchargement) | 22/11/2026 | 263 932 octets | `0dea0e53706e236815538ee2ac1ac19633d9ac0025ac10b2f8685a6622407a29` |
| `data/processed/communes.geojson` | Dérivé du fichier ci-dessus : 23 communes de `config/communes.csv` | `python -m src.collect.boundaries` | 22/11/2026 | 24 527 octets | `253a386df30ff748d18ad40d09868b15435379fccc87ea75bfd1dac328403865` |
