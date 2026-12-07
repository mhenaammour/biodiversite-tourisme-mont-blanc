===============================================================================
 PROJET DE FOUILLE DE DONNEES - M2 SID - Aix-Marseille Universite (2026-2027)
 Type 1 : scraping multisource, analyse exploratoire et visualisation
 Auteur : M'hena AMMOUR
===============================================================================

SUJET
-----
Habitants, touristes et animaux autour du Mont-Blanc : analyse exploratoire
de la pression humaine et touristique et de la biodiversite observee dans
8 communes :
Chamonix-Mont-Blanc, Les Houches, Servoz, Vallorcine, Passy,
Saint-Gervais-les-Bains, Les Contamines-Montjoie et Sallanches.

SOURCES (collectees le 11/11/2026)
----------------------------------
1. Biodiv'AURA Atlas (pages HTML, scraping)
   https://atlas.biodiversite-auvergne-rhone-alpes.fr/commune/<code INSEE>
2. Observatoire National des Mammiferes - SFEPM (pages HTML, scraping)
   https://observatoire-mammiferes.fr/commune/<code INSEE>
3. INSEE, API Melodi (JSON) : populations de reference, serie historique du
   recensement, capacites d'hebergement touristique
   https://api.insee.fr/melodi/data/<jeu>?GEO=COM-<code INSEE>

STRUCTURE DES FICHIERS
----------------------
config.py              Parametres communs : les 8 communes (code INSEE = cle
                       de jointure), les URL des sources, les dossiers.
etape1_collecte.py     ETAPE 1 - Scraping avec httpx : telecharge les 40 pages
                       (16 HTML + 24 JSON), les enregistre telles quelles dans
                       donnees/brut/ et ecrit le journal de collecte (URL,
                       date, code HTTP, taille). Verifie robots.txt et fait une
                       pause entre deux requetes. A BESOIN D'INTERNET.
etape2_extraction.py   ETAPE 2 - Extraction avec BeautifulSoup : lit les
                       fichiers bruts et produit 3 tableaux non nettoyes dans
                       donnees/extrait/.
etape3_nettoyage.py    ETAPE 3 - Nettoyage et jointures : doublons, conversion
                       des nombres, valeurs manquantes, accents des groupes,
                       nom d'espece harmonise (genre + espece), passage des
                       donnees INSEE a une ligne par commune, jointure des 3
                       sources sur le code INSEE (controlee).
                       Produit les 2 jeux finaux dans donnees/final/.
projet_eda.ipynb       NOTEBOOK - rejoue les etapes 2 et 3 a partir des
                       donnees brutes, puis repond a des questions concretes
                       avec des calculs simples (parts sur 100 observations,
                       comparaison de classements entre communes) :
                       1. ou vivent les habitants, ou dorment les touristes ?
                       2. plus d'habitants ou de touristes = plus d'especes ?
                       3. faune : les animaux de haute montagne se font-ils
                          plus rares pres des habitants ? des touristes ?
                       4. flore : voit-on la marque des habitants ? (plantes
                          exotiques envahissantes, plantes des lieux pietines,
                          plantes de haute montagne)
                       5. ou voir les especes emblematiques ? (cartes de
                          chaleur : grande faune et flore)
                       6. une seule source suffit-elle ?
                       + une figure de synthese.
lancer_collecte.bat    Raccourci Windows (double-clic) pour l'etape 1.
telecharger_photos.py  Facultatif : telecharge depuis Wikimedia Commons les
                       photos (licences libres) des especes citees dans le
                       rapport et les diapositives, avec auteur et licence.
                       A BESOIN D'INTERNET. N'intervient pas dans l'analyse.
lancer_photos.bat      Raccourci Windows (double-clic) pour telecharger_photos.py.
requirements.txt       Bibliotheques Python necessaires.

donnees/brut/          Donnees brutes : atlas/ et onm/ (HTML), insee/ (JSON),
                       journal_collecte.csv (une ligne par requete).
donnees/extrait/       especes_brutes.csv, totaux_pages_bruts.csv,
                       insee_brut.csv (texte tel qu'ecrit dans les pages).
donnees/final/         communes.csv            : 1 ligne = 1 commune (8 lignes)
                       especes_par_commune.csv : 1 ligne = 1 taxon observe
                                                 dans 1 commune selon 1 source
                                                 (22 097 lignes, 12 colonnes)
                       bilan_nettoyage.csv     : lignes avant / apres chaque
                                                 etape de nettoyage
figures/               Les 9 figures (PNG) produites par le notebook.
figures/photos/        Photos des especes (Wikimedia Commons) et
                       credits_photos.csv (fichier, auteur, licence, page).
tableaux/              Les tableaux de resultats (CSV) et resultats_cles.json
                       (chiffres cites dans le rapport et les diapositives).

INSTALLATION (Python 3.10 ou plus recent)
-----------------------------------------
    pip install -r requirements.txt

EXECUTION
---------
A) Reproduire l'analyse SANS Internet, a partir des donnees deja collectees
   (c'est le mode utilise pour la demonstration) :

    jupyter notebook projet_eda.ipynb
        puis menu "Kernel" > "Restart & Run All"

   ou, sans ouvrir le navigateur :

    jupyter nbconvert --to notebook --execute --inplace projet_eda.ipynb

   Duree : environ 1 minute. Le notebook relance lui-meme l'extraction
   (etape 2) et le nettoyage (etape 3) avant l'analyse.

B) Tout refaire depuis le debut, collecte comprise (Internet necessaire) :

    python etape1_collecte.py       (environ 3 minutes, 40 requetes)
    python etape2_extraction.py     (environ 30 secondes)
    python etape3_nettoyage.py      (quelques secondes)
    jupyter nbconvert --to notebook --execute --inplace projet_eda.ipynb

   ATTENTION : une nouvelle collecte remplace les fichiers de donnees/brut/.
   Les sites evoluent (nouvelles observations) : les chiffres peuvent alors
   differer legerement de ceux du rapport, qui correspondent a la collecte du
   11/11/2026. Le texte d'interpretation du notebook cite ces chiffres-la.

CLES ET UNITE D'OBSERVATION
---------------------------
- communes.csv : cle = code_insee.
- especes_par_commune.csv : cle = (source, code_insee, cd_ref) ; cd_ref est
  l'identifiant du taxon dans le referentiel national TAXREF.
- Les 3 sources sont rapprochees par le code INSEE de la commune. Les
  mammiferes des 2 sites sont rapproches par (commune, espece), ou espece =
  les deux premiers mots du nom scientifique (genre + espece).

PRINCIPALES VARIABLES (communes.csv)
------------------------------------
population (habitants, 2023), superficie_km2, densite_hab_km2,
logements, residences_secondaires, part_residences_secondaires_pct (%),
nb_hotels, chambres_hotels, nb_campings, emplacements_campings,
nb_autres_hebergements, lits_autres_hebergements (capacites au 01/01/2026),
lits_touristiques = 2 x chambres + 3 x emplacements + lits des autres
  hebergements + 5 x residences secondaires (convention INSEE),
taux_fonction_touristique (lits touristiques pour 100 habitants),
nb_taxons, nb_especes, nb_especes_oiseaux, nb_especes_mammiferes,
nb_observations, nb_observateurs (atlas),
obs_mammiferes_onm, taxons_mammiferes_onm (observatoire des mammiferes).
