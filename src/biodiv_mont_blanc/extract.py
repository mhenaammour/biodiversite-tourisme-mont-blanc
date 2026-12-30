"""Extraction des champs utiles des pages HTML et des réponses JSON, sans les modifier."""

import csv
import json
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from biodiv_mont_blanc.config import Config
from biodiv_mont_blanc.ingest import SOURCES_HTML, lire_texte, nom_fichier

MOTS_COMPTEURS = ["observations", "espèces", "observateurs"]
COLONNES_ESPECES = [
    "source",
    "code_insee",
    "cd_ref",
    "groupe",
    "nom_commun",
    "nom_scientifique_complet",
    "nom_scientifique",
    "nb_observations",
    "annee_derniere_obs",
]


def extraire_page_commune(html: str, source: str, code: str) -> tuple[list[dict], dict]:
    """Lit une page commune : la liste des espèces et les compteurs affichés en haut."""
    soup = BeautifulSoup(html, "lxml")
    titre = soup.find("h4")
    totaux = {
        "source": source,
        "code_insee": code,
        "titre_page": titre.get_text(strip=True) if titre else None,
    }
    for bloc in soup.find_all("div", class_="col-sm"):
        nombre = bloc.find("strong")
        if nombre is None:
            continue
        texte = bloc.get_text(" ", strip=True)
        for mot in MOTS_COMPTEURS:
            if mot in texte:
                totaux[f"{mot}_affiche"] = nombre.get_text(strip=True)

    especes = []
    for item in soup.find_all("li", id="taxonListItem"):
        gras = item.find_all("strong")
        nom_sci = item.find("span", id="name")
        groupe = item.find("span", class_="d-none")
        especes.append(
            {
                "source": source,
                "code_insee": code,
                "cd_ref": item.get("cdref"),
                "groupe": groupe.get_text(strip=True) if groupe else None,
                "nom_commun": gras[0].get_text(strip=True) if len(gras) > 0 else None,
                "nom_scientifique_complet": nom_sci.get_text(" ", strip=True) if nom_sci else None,
                "nom_scientifique": nom_sci.find("i").get_text(strip=True)
                if nom_sci and nom_sci.find("i")
                else None,
                "nb_observations": gras[1].get_text(strip=True) if len(gras) > 1 else None,
                "annee_derniere_obs": gras[2].get_text(strip=True) if len(gras) > 2 else None,
            }
        )
    return especes, totaux


def extraire_json_insee(contenu: dict, jeu: str, code: str) -> list[dict]:
    """Transforme une réponse de l'API Melodi en une ligne par mesure."""
    lignes = []
    for obs in contenu.get("observations", []):
        ligne = {"jeu": jeu, "code_insee_demande": code}
        ligne.update(obs["dimensions"])
        ligne["valeur"] = obs["measures"]["OBS_VALUE_NIVEAU"]["value"]
        lignes.append(ligne)
    return lignes


def lire_journal(dossier: Path) -> pd.DataFrame:
    """Journal de collecte : une ligne par fichier demandé."""
    with open(dossier / "journal_collecte.csv", encoding="utf-8") as fichier:
        return pd.DataFrame(list(csv.DictReader(fichier)))


def lire_collecte(dossier: Path, cfg: Config) -> dict[str, pd.DataFrame]:
    """Extrait tous les fichiers d'un dossier de collecte en quatre tables brutes."""
    especes, totaux, insee = [], [], []
    for code in cfg.communes:
        for source in SOURCES_HTML:
            chemin = dossier / nom_fichier(source, code)
            if not chemin.exists():
                chemin = chemin.with_suffix("")  # page enregistrée sans compression
            if chemin.exists():
                lignes, compteurs = extraire_page_commune(lire_texte(chemin), source, code)
                especes.extend(lignes)
                totaux.append(compteurs)
        for jeu in cfg.jeux_insee:
            chemin = dossier / nom_fichier("insee", code, jeu)
            if chemin.exists():
                contenu = json.loads(chemin.read_text(encoding="utf-8"))
                insee.extend(extraire_json_insee(contenu, jeu, code))

    colonnes_totaux = ["source", "code_insee", "titre_page"] + [
        f"{m}_affiche" for m in MOTS_COMPTEURS
    ]
    return {
        "especes": pd.DataFrame(especes, columns=COLONNES_ESPECES, dtype=object),
        "totaux": pd.DataFrame(totaux, columns=colonnes_totaux, dtype=object),
        "insee": pd.DataFrame(insee),
        "journal": lire_journal(dossier),
    }
