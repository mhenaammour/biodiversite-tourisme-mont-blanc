# Habitants, touristes et animaux autour du Mont-Blanc

**Projet de fouille de données — M2 SID, Aix-Marseille Université (2026-2027)**
Type 1 : scraping multisource, analyse exploratoire et visualisation
Auteur : M'hena Ammour

## Sujet

Analyse exploratoire de la pression humaine et touristique et de la biodiversité observée dans 8 communes autour du Mont-Blanc :
Chamonix-Mont-Blanc, Les Houches, Servoz, Vallorcine, Passy, Saint-Gervais-les-Bains, Les Contamines-Montjoie et Sallanches.

## Sources (collectées le 11/11/2026)

| # | Source | Format | Adresse |
|---|--------|--------|---------|
| 1 | Biodiv'AURA Atlas | pages HTML (scraping) | `https://atlas.biodiversite-auvergne-rhone-alpes.fr/commune/<code INSEE>` |
| 2 | Observatoire national des mammifères (SFEPM) | pages HTML (scraping) | `https://observatoire-mammiferes.fr/commune/<code INSEE>` |
| 3 | INSEE, API Melodi : populations de référence, série historique du recensement, capacités d'hébergement touristique | JSON | `https://api.insee.fr/melodi/data/<jeu>?GEO=COM-<code INSEE>` |

## Structure des fichiers

| Fichier | Rôle |
|---------|------|
| `config.py` | Paramètres communs : les 8 communes (le code INSEE sert de clé de jointure), les URL des sources, les dossiers. |
| `etape1_collecte.py` | **Étape 1 – Scraping** avec httpx : télécharge les 40 pages (16 HTML + 24 JSON), les enregistre telles quelles dans `donnees/brut/` et écrit le journal de collecte (URL, date, code HTTP, taille). Vérifie robots.txt et fait une pause entre deux requêtes. *Nécessite Internet.* |
| `etape2_extraction.py` | **Étape 2 – Extraction** avec BeautifulSoup : lit les fichiers bruts et produit 3 tableaux non nettoyés dans `donnees/extrait/`. |
| `etape3_nettoyage.py` | **Étape 3 – Nettoyage et jointures** : doublons, conversion des nombres, valeurs manquantes, accents des groupes, nom d'espèce harmonisé (genre + espèce), passage des données INSEE à une ligne par commune, jointure contrôlée des 3 sources sur le code INSEE. Produit les 2 jeux finaux dans `donnees/final/`. |
| `projet_eda.ipynb` | **Notebook** : rejoue les étapes 2 et 3 à partir des données brutes, puis répond à des questions concrètes avec des calculs simples (parts sur 100 observations, comparaison de classements entre communes). Voir la liste des questions ci-dessous. |
| `lancer_collecte.bat` | Raccourci Windows (double-clic) pour l'étape 1. |
| `telecharger_photos.py` | Facultatif : télécharge depuis Wikimedia Commons les photos (licences libres) des espèces citées dans le rapport et les diapositives, avec auteur et licence. *Nécessite Internet.* N'intervient pas dans l'analyse. |
| `lancer_photos.bat` | Raccourci Windows (double-clic) pour `telecharger_photos.py`. |
| `requirements.txt` | Bibliothèques Python nécessaires. |

**Questions traitées dans le notebook :**

1. Où vivent les habitants, où dorment les touristes ?
2. Plus d'habitants ou de touristes, est-ce plus d'espèces ?
3. Faune : les animaux de haute montagne se font-ils plus rares près des habitants ? Près des touristes ?
4. Flore : voit-on la marque des habitants (plantes exotiques envahissantes, plantes des lieux piétinés, plantes de haute montagne) ?
5. Où voir les espèces emblématiques (cartes de chaleur de la grande faune et de la flore) ?
6. Une seule source suffit-elle ?

Le notebook se termine par une figure de synthèse.

### Dossiers de données et de résultats

| Dossier | Contenu |
|---------|---------|
| `donnees/brut/` | Données brutes : `atlas/` et `onm/` (HTML), `insee/` (JSON), `journal_collecte.csv` (une ligne par requête). |
| `donnees/extrait/` | `especes_brutes.csv`, `totaux_pages_bruts.csv`, `insee_brut.csv` (texte tel qu'écrit dans les pages). |
| `donnees/final/` | `communes.csv` : 1 ligne = 1 commune (8 lignes).<br>`especes_par_commune.csv` : 1 ligne = 1 taxon observé dans 1 commune selon 1 source (22 097 lignes, 12 colonnes).<br>`bilan_nettoyage.csv` : lignes avant et après chaque étape de nettoyage. |
| `figures/` | Les 9 figures (PNG) produites par le notebook. |
| `figures/photos/` | Photos des espèces (Wikimedia Commons) et `credits_photos.csv` (fichier, auteur, licence, page). |
| `tableaux/` | Les tableaux de résultats (CSV) et `resultats_cles.json` (chiffres cités dans le rapport et les diapositives). |

## Installation

Python 3.10 ou plus récent :

```bash
pip install -r requirements.txt
```

## Exécution

### A) Reproduire l'analyse sans Internet, à partir des données déjà collectées

C'est le mode utilisé pour la démonstration.

```bash
jupyter notebook projet_eda.ipynb
```

puis menu **Kernel > Restart & Run All**.

Ou, sans ouvrir le navigateur :

```bash
jupyter nbconvert --to notebook --execute --inplace projet_eda.ipynb
```

Durée : environ 1 minute. Le notebook relance lui-même l'extraction (étape 2) et le nettoyage (étape 3) avant l'analyse.

### B) Tout refaire depuis le début, collecte comprise (Internet nécessaire)

```bash
python etape1_collecte.py       # environ 3 minutes, 40 requêtes
python etape2_extraction.py     # environ 30 secondes
python etape3_nettoyage.py      # quelques secondes
jupyter nbconvert --to notebook --execute --inplace projet_eda.ipynb
```

> **Attention :** une nouvelle collecte remplace les fichiers de `donnees/brut/`. Les sites évoluent (nouvelles observations) : les chiffres peuvent alors différer légèrement de ceux du rapport, qui correspondent à la collecte du 11/11/2026. Le texte d'interprétation du notebook cite ces chiffres-là.

## Clés et unité d'observation

- `communes.csv` : clé = `code_insee`.
- `especes_par_commune.csv` : clé = (`source`, `code_insee`, `cd_ref`) ; `cd_ref` est l'identifiant du taxon dans le référentiel national TAXREF.
- Les 3 sources sont rapprochées par le code INSEE de la commune. Les mammifères des 2 sites sont rapprochés par (commune, espèce), où l'espèce correspond aux deux premiers mots du nom scientifique (genre + espèce).

## Principales variables (`communes.csv`)

| Variable | Description |
|----------|-------------|
| `population` | Habitants (2023) |
| `superficie_km2`, `densite_hab_km2` | Superficie et habitants par km² |
| `logements`, `residences_secondaires`, `part_residences_secondaires_pct` | Logements, résidences secondaires et leur part (%) |
| `nb_hotels`, `chambres_hotels` | Hôtels et chambres (capacités au 01/01/2026) |
| `nb_campings`, `emplacements_campings` | Campings et emplacements |
| `nb_autres_hebergements`, `lits_autres_hebergements` | Autres hébergements collectifs et leurs lits |
| `lits_touristiques` | 2 × chambres + 3 × emplacements + lits des autres hébergements + 5 × résidences secondaires (convention INSEE) |
| `taux_fonction_touristique` | Lits touristiques pour 100 habitants |
| `nb_taxons`, `nb_especes`, `nb_especes_oiseaux`, `nb_especes_mammiferes` | Taxons et espèces observés (atlas) |
| `nb_observations`, `nb_observateurs` | Observations et observateurs (atlas) |
| `obs_mammiferes_onm`, `taxons_mammiferes_onm` | Observations et taxons de mammifères (observatoire des mammifères) |
