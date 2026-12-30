# Biodiversité et tourisme autour du Mont-Blanc

[![tests](https://github.com/mhenaammour/biodiversite-tourisme-mont-blanc/actions/workflows/tests.yml/badge.svg)](https://github.com/mhenaammour/biodiversite-tourisme-mont-blanc/actions/workflows/tests.yml)
[![rafraichissement des donnees](https://github.com/mhenaammour/biodiversite-tourisme-mont-blanc/actions/workflows/refresh.yml/badge.svg)](https://github.com/mhenaammour/biodiversite-tourisme-mont-blanc/actions/workflows/refresh.yml)

Chaque semaine, ce projet relit trois sources publiques et recalcule, pour 8 communes de la
haute vallée de l'Arve, des indicateurs de pression humaine (habitants, lits touristiques) et de
biodiversité observée (faune de haute montagne, plantes envahissantes...). Il les présente
dans un tableau de bord qui montre aussi la qualité des données.

**Application en ligne : https://biodiversite-tourisme-mont-blanc.streamlit.app**

Projet de groupe de l'UE Processus Data (M2 SID, Aix-Marseille Université, 2026-2027), type
« KPI / produit de données ». Il prolonge l'analyse exploratoire du projet de fouille de données
(notebook archivé dans `notebooks/projet_eda.ipynb`). Réalisé seul : Mhena Ammour.

## Sources

| Source | Ce qui est lu | Format | Accès |
|---|---|---|---|
| [Atlas de la biodiversité Biodiv'AURA](https://atlas.biodiversite-auvergne-rhone-alpes.fr/) | liste des espèces observées dans la commune, nombre d'observations, année de la dernière observation, nombre d'observateurs | page HTML, une par commune | scraping (robots.txt vérifié, pause de 2,5 s) |
| [Observatoire national des mammifères](https://observatoire-mammiferes.fr/) | mammifères observés dans la commune | page HTML, une par commune | scraping (robots.txt vérifié, pause de 2,5 s) |
| [INSEE, API Melodi](https://portail-api.insee.fr/) | population, superficie, logements, résidences secondaires, capacité des hôtels, campings et hébergements collectifs | JSON | API ouverte, sans clé |

Les 8 communes, repérées par leur code INSEE : Chamonix-Mont-Blanc (74056), Les Houches
(74143), Servoz (74266), Vallorcine (74290), Passy (74208), Saint-Gervais-les-Bains (74236),
Les Contamines-Montjoie (74085) et Sallanches (74256).

La collecte du 11 novembre 2026 est gardée telle quelle dans `data/frozen/2026-11-11/`
(40 fichiers : 16 pages HTML compressées, 24 réponses JSON, et le journal de collecte). Elle
permet de tout reconstruire sans internet.

## Installation

Il faut [uv](https://docs.astral.sh/uv/) et Git. Le dossier du projet ne doit pas être dans
OneDrive ou Dropbox (la synchronisation casse l'environnement virtuel).

```bash
git clone https://github.com/mhenaammour/biodiversite-tourisme-mont-blanc.git
cd biodiversite-tourisme-mont-blanc
uv sync
```

`uv sync` installe Python 3.12 et les versions exactes des bibliothèques notées dans `uv.lock`.

Avec conda à la place de uv :

```bash
conda create -n biodiv python=3.12
conda activate biodiv
pip install -e . --group dev
```

Avec conda, retirer `uv run` devant chaque commande ci-dessous.

## Lancer le projet

```bash
uv run python -m biodiv_mont_blanc.pipeline --source frozen   # reconstruit tout depuis la copie figée (sans internet, 20 s)
uv run python -m biodiv_mont_blanc.pipeline --source web      # nouvelle collecte des trois sources (environ 3 min)
uv run python -m biodiv_mont_blanc.monitoring --check         # contrôles de qualité ; code de sortie 1 si l'un échoue
uv run streamlit run app/streamlit_app.py                     # tableau de bord sur http://localhost:8501
uv run uvicorn biodiv_mont_blanc.api:app                      # API JSON sur http://127.0.0.1:8000/docs
```

Les tables lues par l'application sont déjà dans le dépôt (`data/processed/`) : l'application
démarre juste après `uv sync`, sans lancer le pipeline.

Le pipeline enchaîne : collecte (ou copie figée) → extraction → contrôle des tables brutes →
nettoyage et jointure par code INSEE → indicateurs → contrôle des tables finales →
enregistrement en Parquet. Il écrit le nombre de lignes à chaque étape et s'arrête avec le
code de sortie 1 si un contrôle échoue (rien n'est alors écrit).

## Tests

```bash
uv run ruff check
uv run ruff format --check
uv run pytest
```

52 tests, sans internet : extraction sur des pages écrites à la main, nettoyage, chaque
indicateur sur une table dont le résultat se calcule à la main, schémas pandera, collecte
simulée (robots.txt, site en panne, délai maximal), pipeline (hors ligne, relancé deux fois,
dossier avec espaces et accents, arrêt sur données invalides), monitoring, API et démarrage de
l'application. Un test reconstruit la copie figée et vérifie les chiffres du rapport.

## Indicateurs

Une ligne par commune dans `data/processed/communes.parquet`. Chaque indicateur est une
fonction de `src/biodiv_mont_blanc/kpis.py`, testée dans `tests/test_kpis.py`.

| Indicateur | Unité | Définition | Exclusions |
|---|---|---|---|
| `densite_hab_km2` | habitants par km² | population municipale / superficie | aucune |
| `lits_par_habitant` | lits par habitant | lits touristiques / population ; lits = 2 par chambre d'hôtel + 3 par emplacement de camping + lits des hébergements collectifs (résidences de tourisme, villages vacances...) + 5 par résidence secondaire (convention INSEE) | meublés de tourisme et chambres d'hôtes, absents de cette capacité INSEE |
| `part_residences_secondaires_pct` | % des logements | résidences secondaires sur 100 logements | aucune |
| `faune_montagne_pour_100` | sur 100 obs. d'oiseaux et de mammifères | observations des 12 espèces de haute montagne (bouquetin, chamois, lagopède...) | taxons sans nom d'espèce |
| `faune_villages_pour_100` | sur 100 obs. d'oiseaux et de mammifères | observations des 12 espèces des villages (moineau, pigeon, hirondelles...) | taxons sans nom d'espèce |
| `envahissantes_pour_1000` | sur 1 000 obs. de plantes | observations des 17 plantes exotiques envahissantes (renouées, balsamine, buddleia...) | mousses, lichens, champignons |
| `pietinees_pour_100` | sur 100 obs. de plantes | observations des 15 plantes des chemins et bords de route | mousses, lichens, champignons |
| `plantes_montagne_pour_100` | sur 100 obs. de plantes | observations des 17 plantes de haute montagne (renoncule des glaciers, silène acaule...) | mousses, lichens, champignons |
| `accord_mammiferes_pct` | % des espèces de mammifères | espèces signalées par les deux sources sur 100 espèces signalées par au moins une | taxons sans nom d'espèce |

Période : population et logements du dernier recensement, capacité d'accueil de l'année
publiée par l'INSEE, observations cumulées par l'atlas jusqu'à la date de collecte. Les listes
d'espèces sont dans `src/biodiv_mont_blanc/listes.py`.

Les liens entre indicateurs sont mesurés par la corrélation de Spearman sur les 8 communes :
on range les communes selon deux indicateurs et on regarde si les deux classements se
ressemblent (+1 même ordre, −1 ordre inversé, 0 aucun lien).

## Colonnes des tables produites

`data/processed/communes.parquet` (8 lignes) : `date_collecte` (jour de la collecte),
`code_insee`, `commune`, `taxons_affiches_atlas` (compteur affiché par l'atlas),
`nb_observateurs` (personnes ayant saisi au moins une observation), `obs_mammiferes_onm` et
`taxons_mammiferes_onm` (compteurs de l'Observatoire), `nb_taxons`, `nb_especes`,
`nb_observations`, `nb_especes_mammiferes`, `nb_especes_oiseaux` (recomptés sur les lignes
extraites de l'atlas), `population`, `superficie_km2`, `logements`, `residences_secondaires`,
`nb_hotels`, `chambres_hotels`, `nb_campings`, `emplacements_campings`,
`nb_autres_hebergements`, `lits_autres_hebergements` (INSEE), `lits_touristiques`, puis les
9 indicateurs du tableau ci-dessus.

`data/processed/especes.parquet` (une ligne par taxon et par page, 22 097 lignes le
11/11/2026) : `source` (`atlas` ou `onm`), `code_insee`, `commune`, `cd_ref` (code du taxon
dans le référentiel TAXREF ; négatif pour un taxon local), `groupe` (oiseaux, mammifères,
angiospermes...), `nom_commun` (vide quand le site n'en donne pas), `nom_scientifique`,
`nom_scientifique_complet` (avec l'auteur), `espece` (genre et espèce, vide pour un taxon
réduit au genre), `nom_affiche` (nom commun, ou latin à défaut), `nb_observations`,
`annee_derniere_obs`.

`data/processed/historique_kpis.parquet` : les indicateurs de chaque collecte (une ligne par
date et par commune), pour suivre leur évolution. `data/processed/collecte.json` : résumé de
la dernière collecte (fichiers reçus, lignes par source et par commune). `especes_reference`
: table des espèces de la copie figée, référence du calcul de dérive.

## Automatisation

Deux workflows GitHub Actions :

- `tests.yml`, à chaque push et à chaque pull request : `uv sync --locked`, `ruff check`,
  `ruff format --check`, `pytest`. Le badge en haut de cette page montre son dernier état.
- `refresh.yml`, chaque lundi à 05:17 UTC et à la demande (bouton « Run workflow ») : nouvelle
  collecte (`--source web`), monitoring (`--check`), puis commit des tables par
  `github-actions[bot]`, seulement si elles ont changé.

Une collecte par semaine, et non par jour : les deux sites sont scrapés, et l'atlas ne bouge
que de quelques dizaines d'observations par semaine. Le pipeline lit robots.txt, s'identifie
par son User-Agent, attend 2,5 s entre deux requêtes et coupe une requête après 180 s.
Seules les tables finales sont commitées ; les pages brutes d'une nouvelle collecte
(`data/raw/`) ne le sont pas, la copie figée sert de référence.

Aucun secret n'est nécessaire : l'API Melodi de l'INSEE est ouverte. Si une clé devenait
obligatoire, elle irait dans un fichier `.env` (ignoré par Git) et dans les secrets du dépôt
(Settings → Secrets and variables → Actions), jamais dans le code.

Pour que le workflow puisse commiter : Settings → Actions → General → Workflow permissions →
« Read and write permissions ».

## Monitoring

`python -m biodiv_mont_blanc.monitoring` écrit `reports/monitoring.json` (commité, lu par
l'application et l'API) et `reports/monitoring.html` (page Evidently complète, non commitée,
jointe à chaque exécution du workflow comme artefact `monitoring-report`, gardée 14 jours).

| Contrôle | Seuil | Bloquant |
|---|---|---|
| Fraîcheur : âge de la dernière collecte | 8 jours | oui |
| Complétude : 40 fichiers reçus, aucune source vide pour une commune, 8 communes, aucun indicateur manquant | 0 case vide | oui |
| Page entière : taxons lus / compteur affiché sur chaque page de l'atlas | 98 % | oui |
| Observations cumulées : l'atlas ne fait qu'ajouter des observations | baisse de plus de 10 % | oui |
| Valeurs manquantes par colonne de la table des espèces | affiché | non |
| Dérive de `nb_observations` et `annee_derniere_obs` (distance de Wasserstein, Evidently) par rapport à la copie figée | 0,1 | non |
| Variation d'un indicateur depuis la collecte précédente | 20 % | non |

Un scraper qui renvoie 0 ligne sans erreur est la panne la plus probable : c'est le rôle des
contrôles de complétude et de page entière. La dérive est signalée mais ne bloque pas : un
changement de distribution peut être réel (nouvelles observations).

Un run rouge veut dire qu'un contrôle bloquant a échoué : site indisponible, page modifiée ou
tronquée, ou collecte qui n'a pas tourné depuis plus de 8 jours. La ligne `CONTRÔLE ÉCHOUÉ`
du journal du workflow donne la cause. GitHub envoie alors un courriel au propriétaire du dépôt.
Les tables gardent leur dernière version valide (le pipeline n'écrit rien quand un contrôle
échoue) et le bandeau de l'application passe au rouge.

## Application

```bash
uv run streamlit run app/streamlit_app.py
```

En ligne : https://biodiversite-tourisme-mont-blanc.streamlit.app (Streamlit Community Cloud,
fichier `app/streamlit_app.py`, branche `main`). L'application lit seulement les tables du
dépôt : elle ne collecte jamais pendant qu'un utilisateur attend. Un bandeau vert ou rouge
donne la date de la dernière collecte.

Six onglets : indicateurs avec leur définition ; habitants et touristes ; pression humaine et
biodiversité (nuage de points, ρ de Spearman) ; espèces (filtres par source, groupe et période
de dernière observation, export CSV) ; évolution des indicateurs d'une collecte à l'autre ;
qualité des données.

## API (outil complémentaire)

```bash
uv run uvicorn biodiv_mont_blanc.api:app
```

Routes : `/kpis`, `/kpis/{code_insee}`, `/definitions`, `/correlations`, `/historique`,
`/qualite`. Documentation interactive sur `/docs`.

Pourquoi : le tableau de bord sert à une personne qui regarde. L'API sert à un autre
programme (site d'une commune, autre tableau de bord, carte) qui veut les mêmes indicateurs en
JSON, à jour chaque semaine, sans lire de fichier Parquet ni recalculer quoi que ce soit.

## Structure du dépôt

```
config.toml                    réglages : communes, adresses, pause, seuils
pyproject.toml, uv.lock        dépendances et versions exactes
src/biodiv_mont_blanc/
  config.py                    lecture de config.toml
  ingest.py                    collecte (robots.txt, délai, pause) et copie figée
  extract.py                   lecture des pages HTML et des réponses JSON
  validate.py                  schémas pandera et complétude
  transform.py                 nettoyage, jointure par code INSEE
  listes.py                    listes d'espèces repères
  kpis.py                      indicateurs et définitions
  pipeline.py                  enchaînement des étapes
  monitoring.py                fraîcheur, complétude, dérive
  api.py                       API FastAPI
app/streamlit_app.py           tableau de bord
tests/                         tests automatiques
data/frozen/2026-11-11/        copie figée de la collecte
data/processed/                tables lues par l'application et l'API
reports/monitoring.json        dernier résumé du monitoring
notebooks/projet_eda.ipynb     analyse exploratoire d'origine (archive)
rapport/                       rapport et support de soutenance (LaTeX)
.github/workflows/             tests.yml et refresh.yml
```

## Résultats (collecte du 11/11/2026)

- 142 773 lits touristiques pour 48 881 habitants ; les résidences secondaires font 87 % des
  lits. Les communes les plus peuplées sont les moins touristiques (ρ = −0,74).
- La faune de haute montagne pèse 20 observations sur 100 aux Contamines-Montjoie et 5,5 à
  Sallanches : plus une commune est peuplée, moins elle en compte (ρ = −0,83).
- Les plantes envahissantes suivent les habitants (ρ = +0,74) : 5,5 observations sur 1 000 aux
  Houches, 0,2 à Vallorcine.
- Le nombre d'espèces suit d'abord le nombre de naturalistes (ρ = +0,83) : on observe ce qu'on
  cherche.
- Les deux sources s'accordent sur 62,5 % des mammifères (238 couples commune–espèce sur 381).

Limites : 8 communes seulement, des données d'observation (pas d'inventaire complet), un lit
n'est pas un touriste, et un lien n'est pas une cause.
