"""Petites collectes fabriquées à la main, pour tester sans internet ni vraies pages."""

import gzip
import json
from dataclasses import replace
from pathlib import Path

import pytest
import requests

from biodiv_mont_blanc.config import load_config
from biodiv_mont_blanc.ingest import ecrire_journal, nom_fichier

COMMUNES = {"74001": "Haut-Village", "74002": "Bas-Bourg"}

# Espèces de chaque page : (cd_ref, groupe, nom commun, nom latin, observations, année)
ATLAS = {
    "74001": [
        ("1", "Oiseaux", "Lagopède alpin", "Lagopus muta", "30", "2025"),
        ("2", "Oiseaux", "Moineau domestique", "Passer domesticus", "10", "2024"),
        ("3", "Mammiferes", "Chamois", "Rupicapra rupicapra", "60", "2026"),
        ("4", "Angiospermes", "Renoncule des glaciers", "Ranunculus glacialis", "20", "2023"),
        ("5", "Angiospermes", "-", "Poa alpina", "1 980", "2022"),
    ],
    "74002": [
        ("1", "Oiseaux", "Moineau domestique", "Passer domesticus", "40", "2025"),
        ("2", "Oiseaux", "Mésange charbonnière", "Parus major", "50", "2025"),
        ("6", "Mammiferes", "Renard roux", "Vulpes vulpes", "10", "2024"),
        ("7", "Angiospermes", "Renouée du Japon", "Reynoutria japonica", "8", "2026"),
        ("8", "Angiospermes", "Plantain majeur", "Plantago major", "992", "2025"),
    ],
}
ONM = {
    "74001": [("3", "Mammiferes", "Chamois", "Rupicapra rupicapra", "12", "2025")],
    "74002": [("9", "Mammiferes", "Chevreuil", "Capreolus capreolus", "5", "2024")],
}
# Données INSEE : population, superficie, logements, résidences secondaires,
# hôtels (nombre, chambres), campings (nombre, emplacements), autres (nombre, lits)
INSEE = {
    "74001": (1000, 50.0, 800, 400, 2, 30, 1, 20, 1, 100),
    "74002": (9000, 30.0, 4000, 200, 3, 40, 0, 0, 0, 0),
}


def page_html(code: str, especes: list[tuple], observateurs: int = 12) -> str:
    """Page commune minimale, avec la même structure que les vrais sites."""
    items = "".join(
        f'<li id="taxonListItem" cdRef="{cd}"><span class="d-none">{groupe}</span>'
        f'<strong>{nom}</strong><span id="name"><i>{latin}</i> Auteur, 1758</span>'
        f"<strong>{obs}</strong><strong>{annee}</strong></li>"
        for cd, groupe, nom, latin, obs, annee in especes
    )
    total = sum(int(e[4].replace(" ", "")) for e in especes)
    return (
        f"<html><body><h4>Commune {code}</h4>"
        f'<div class="col-sm"><strong>{total}</strong> observations</div>'
        f'<div class="col-sm"><strong>{len(especes)}</strong> espèces</div>'
        f'<div class="col-sm"><strong>{observateurs}</strong> observateurs</div>'
        f"<ul>{items}</ul></body></html>"
    )


def reponses_insee(code: str) -> dict[str, dict]:
    """Les trois réponses JSON de l'API Melodi pour une commune."""
    pop, sup, log, rs, nh, ch, nc, emp, na, lits = INSEE[code]
    geo = f"2026-COM-{code}"

    def obs(valeur, **dimensions):
        return {
            "dimensions": {"GEO": geo, "FREQ": "A", **dimensions},
            "measures": {"OBS_VALUE_NIVEAU": {"value": float(valeur)}},
        }

    tour = {"UNIT_LOC_RANKING": "_T", "L_STAY": "_T", "TIME_PERIOD": "2026"}
    return {
        "DS_POPULATIONS_REFERENCE": {
            "observations": [
                obs(pop, TIME_PERIOD="2023", POPREF_MEASURE="PMUN"),
                obs(pop + 20, TIME_PERIOD="2023", POPREF_MEASURE="PTOT"),
            ]
        },
        "DS_RP_SERIE_HISTORIQUE": {
            "observations": [
                obs(sup, TIME_PERIOD="2023", RP_MEASURE="SUP", OCS="_Z"),
                obs(log, TIME_PERIOD="2023", RP_MEASURE="DWELLINGS", OCS="_T"),
                obs(rs, TIME_PERIOD="2023", RP_MEASURE="DWELLINGS", OCS="DW_SEC_DW_OCC"),
                obs(log - 50, TIME_PERIOD="2017", RP_MEASURE="DWELLINGS", OCS="_T"),
            ]
        },
        "DS_TOUR_CAP": {
            "observations": [
                obs(nh, ACTIVITY="I551", TOUR_MEASURE="UNIT_LOC", **tour),
                obs(ch, ACTIVITY="I551", TOUR_MEASURE="PLACE", **tour),
                obs(nc, ACTIVITY="I553", TOUR_MEASURE="UNIT_LOC", **tour),
                obs(emp, ACTIVITY="I553", TOUR_MEASURE="PLACE", **tour),
                obs(na, ACTIVITY="I552", TOUR_MEASURE="UNIT_LOC", **tour),
                obs(lits, ACTIVITY="I552", TOUR_MEASURE="BEDPLACE", **tour),
            ]
        },
    }


def ecrire_collecte(dossier: Path, date_collecte: str = "2026-11-11", atlas=None) -> None:
    """Écrit une collecte complète (pages, JSON, journal) dans `dossier`."""
    atlas = atlas or ATLAS
    journal = []
    for code, commune in COMMUNES.items():
        for source, especes in [("atlas", atlas[code]), ("onm", ONM[code])]:
            chemin = dossier / nom_fichier(source, code)
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_bytes(gzip.compress(page_html(code, especes).encode("utf-8")))
            journal.append(
                {
                    "source": source,
                    "code_insee": code,
                    "commune": commune,
                    "date_collecte": f"{date_collecte}T10:00:00",
                    "status_code": 200,
                    "taille_octets": 1000,
                    "fichier": nom_fichier(source, code),
                }
            )
        for jeu, contenu in reponses_insee(code).items():
            chemin = dossier / nom_fichier("insee", code, jeu)
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(json.dumps(contenu), encoding="utf-8")
            journal.append(
                {
                    "source": "insee",
                    "code_insee": code,
                    "commune": commune,
                    "date_collecte": f"{date_collecte}T10:00:00",
                    "status_code": 200,
                    "taille_octets": 500,
                    "fichier": nom_fichier("insee", code, jeu),
                }
            )
    ecrire_journal(
        [{"url": "", "erreur": "", **ligne} for ligne in journal], dossier / "journal_collecte.csv"
    )


@pytest.fixture
def cfg(tmp_path):
    """Configuration de test : 2 communes, dossier de données avec espaces et accents."""
    base = load_config()
    dossier = tmp_path / "données de test é"
    cfg = replace(base, data_dir=dossier, communes=dict(COMMUNES), pause_secondes=0.0)
    ecrire_collecte(cfg.frozen_dir)
    return cfg


@pytest.fixture
def no_internet(monkeypatch):
    """Toute requête HTTP fait échouer le test."""

    def refuse(*args, **kwargs):
        raise AssertionError("le test a essayé d'accéder à internet")

    monkeypatch.setattr(requests.Session, "get", refuse)
    monkeypatch.setattr(requests, "get", refuse)
