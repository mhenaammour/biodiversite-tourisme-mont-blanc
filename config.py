# Paramètres communs : communes étudiées, adresses des sources et dossiers du projet.
from pathlib import Path

# Les 8 communes, repérées par leur code INSEE (clé de jointure entre les sources)
COMMUNES = {
    "74056": "Chamonix-Mont-Blanc",
    "74143": "Les Houches",
    "74266": "Servoz",
    "74290": "Vallorcine",
    "74208": "Passy",
    "74236": "Saint-Gervais-les-Bains",
    "74085": "Les Contamines-Montjoie",
    "74256": "Sallanches",
}

# Adresses des trois sources
URL_ATLAS = "https://atlas.biodiversite-auvergne-rhone-alpes.fr/commune/{code}"
URL_ONM = "https://observatoire-mammiferes.fr/commune/{code}"
URL_INSEE = "https://api.insee.fr/melodi/data/{jeu}?GEO=COM-{code}"

# Jeux de données INSEE utilisés
JEUX_INSEE = [
    "DS_POPULATIONS_REFERENCE",
    "DS_RP_SERIE_HISTORIQUE",
    "DS_TOUR_CAP",
]

# En-têtes envoyés aux sites et pause entre deux requêtes
EN_TETES = {
    "User-Agent": "ProjetEtudiant-M2SID-AMU/1.0 (projet universitaire, usage pedagogique)",
    "Accept-Language": "fr",
}
PAUSE_SECONDES = 2.5

# Dossiers de travail
RACINE = Path(__file__).resolve().parent
DOSSIER_BRUT = RACINE / "donnees" / "brut"
DOSSIER_EXTRAIT = RACINE / "donnees" / "extrait"
DOSSIER_FINAL = RACINE / "donnees" / "final"
DOSSIER_FIGURES = RACINE / "figures"
DOSSIER_TABLEAUX = RACINE / "tableaux"

JOURNAL_COLLECTE = DOSSIER_BRUT / "journal_collecte.csv"
