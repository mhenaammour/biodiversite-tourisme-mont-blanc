"""Collecte des pages des trois sources et lecture de la copie figée."""

import csv
import gzip
import logging
import time
from datetime import datetime
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlsplit

import requests

from biodiv_mont_blanc.config import Config

logger = logging.getLogger("biodiv_mont_blanc")

SOURCES_HTML = ["atlas", "onm"]
COLONNES_JOURNAL = [
    "source",
    "code_insee",
    "commune",
    "url",
    "date_collecte",
    "status_code",
    "taille_octets",
    "fichier",
    "erreur",
]


def nom_fichier(source: str, code: str, jeu: str | None = None) -> str:
    """Chemin relatif d'un fichier brut dans un dossier de collecte."""
    if source == "insee":
        return f"insee/{jeu}_{code}.json"
    return f"{source}/commune_{code}.html.gz"


def autorise_par_robots(
    session: requests.Session, url: str, user_agent: str, timeout: float
) -> bool:
    """Vérifie dans robots.txt que l'adresse peut être téléchargée."""
    morceaux = urlsplit(url)
    adresse = f"{morceaux.scheme}://{morceaux.netloc}/robots.txt"
    try:
        reponse = session.get(adresse, timeout=timeout)
    except requests.RequestException as erreur:
        logger.warning("robots.txt inaccessible sur %s (%s) : collecte autorisée", adresse, erreur)
        return True
    if reponse.status_code != 200:
        return True
    regles = robotparser.RobotFileParser()
    regles.parse(reponse.text.splitlines())
    return regles.can_fetch(user_agent, url)


def telecharger(session: requests.Session, url: str, timeout: float) -> bytes:
    """Télécharge une adresse ; lève une erreur si le code HTTP n'est pas 2xx."""
    reponse = session.get(url, timeout=timeout)
    reponse.raise_for_status()
    return reponse.content


def taches_collecte(cfg: Config) -> list[dict]:
    """Liste des 40 fichiers à télécharger : 16 pages HTML et 24 réponses JSON."""
    taches = []
    for source, modele in [("atlas", cfg.url_atlas), ("onm", cfg.url_onm)]:
        for code in cfg.communes:
            taches.append(
                {
                    "source": source,
                    "code": code,
                    "url": modele.format(code=code),
                    "fichier": nom_fichier(source, code),
                }
            )
    for jeu in cfg.jeux_insee:
        for code in cfg.communes:
            taches.append(
                {
                    "source": "insee",
                    "code": code,
                    "url": cfg.url_insee.format(jeu=jeu, code=code),
                    "fichier": nom_fichier("insee", code, jeu),
                }
            )
    return taches


def collecter(cfg: Config, dossier: Path, session: requests.Session | None = None) -> list[dict]:
    """Télécharge les 40 fichiers dans `dossier`, avec une pause entre deux requêtes."""
    session = session or requests.Session()
    session.headers.update({"User-Agent": cfg.user_agent, "Accept-Language": "fr"})
    journal = []
    sites_refuses = set()
    for source, modele in [("atlas", cfg.url_atlas), ("onm", cfg.url_onm)]:
        exemple = modele.format(code=next(iter(cfg.communes)))
        if not autorise_par_robots(session, exemple, cfg.user_agent, cfg.timeout_secondes):
            logger.error("robots.txt interdit la collecte de %s", source)
            sites_refuses.add(source)

    for tache in taches_collecte(cfg):
        ligne = {
            "source": tache["source"],
            "code_insee": tache["code"],
            "commune": cfg.communes[tache["code"]],
            "url": tache["url"],
            "date_collecte": datetime.now().isoformat(timespec="seconds"),
            "status_code": "",
            "taille_octets": 0,
            "fichier": "",
            "erreur": "",
        }
        if tache["source"] in sites_refuses:
            ligne["erreur"] = "refusé par robots.txt"
            journal.append(ligne)
            continue
        try:
            contenu = telecharger(session, tache["url"], cfg.timeout_secondes)
            chemin = dossier / tache["fichier"]
            chemin.parent.mkdir(parents=True, exist_ok=True)
            if chemin.suffix == ".gz":
                chemin.write_bytes(gzip.compress(contenu))
            else:
                chemin.write_bytes(contenu)
            ligne.update(status_code=200, taille_octets=len(contenu), fichier=tache["fichier"])
        except requests.RequestException as erreur:
            statut = getattr(erreur.response, "status_code", "")
            ligne.update(status_code=statut, erreur=f"{type(erreur).__name__} : {erreur}")
        logger.info(
            "%s %s : %s octets %s",
            tache["source"],
            tache["code"],
            ligne["taille_octets"],
            ligne["erreur"],
        )
        journal.append(ligne)
        time.sleep(cfg.pause_secondes)

    ecrire_journal(journal, dossier / "journal_collecte.csv")
    return journal


def ecrire_journal(journal: list[dict], chemin: Path) -> None:
    """Écrit le journal de collecte au format CSV."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=COLONNES_JOURNAL)
        ecrivain.writeheader()
        ecrivain.writerows(journal)


def load_frozen(cfg: Config) -> Path:
    """Dossier de la copie figée ; ne demande aucun accès à internet."""
    dossier = cfg.frozen_dir
    if not (dossier / "journal_collecte.csv").exists():
        raise FileNotFoundError(f"copie figée introuvable : {dossier}")
    return dossier


def lire_texte(chemin: Path) -> str:
    """Lit un fichier brut, compressé ou non."""
    if chemin.suffix == ".gz":
        return gzip.decompress(chemin.read_bytes()).decode("utf-8")
    return chemin.read_text(encoding="utf-8")
