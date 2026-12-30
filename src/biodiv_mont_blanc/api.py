"""API web des indicateurs : un autre outil les lit en JSON sans ouvrir les fichiers Parquet.

uv run uvicorn biodiv_mont_blanc.api:app --reload    puis http://127.0.0.1:8000/docs
"""

import json
import math

import pandas as pd
from fastapi import FastAPI, HTTPException

from biodiv_mont_blanc.config import PROJECT_ROOT, load_config
from biodiv_mont_blanc.kpis import DEFINITIONS, correlations
from biodiv_mont_blanc.pipeline import FICHIER_COMMUNES, FICHIER_HISTORIQUE

app = FastAPI(
    title="Biodiversité et tourisme autour du Mont-Blanc",
    description="Indicateurs de pression humaine et de biodiversité observée pour 8 communes.",
    version="1.0.0",
)


def lignes(table: pd.DataFrame) -> list[dict]:
    """Table en liste de dictionnaires, valeurs manquantes remplacées par null."""
    sortie = json.loads(table.to_json(orient="records", force_ascii=False))
    return [
        {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in ligne.items()}
        for ligne in sortie
    ]


def lire_kpis() -> pd.DataFrame:
    """Table des indicateurs produite par le pipeline."""
    return pd.read_parquet(load_config().processed_dir / FICHIER_COMMUNES)


@app.get("/")
def accueil() -> dict:
    """Ce que propose l'API."""
    return {
        "routes": [
            "/kpis",
            "/kpis/{code_insee}",
            "/definitions",
            "/correlations",
            "/historique",
            "/qualite",
        ]
    }


@app.get("/kpis")
def kpis() -> list[dict]:
    """Indicateurs des 8 communes, de la moins à la plus densément peuplée."""
    return lignes(lire_kpis())


@app.get("/kpis/{code_insee}")
def kpis_commune(code_insee: str) -> dict:
    """Indicateurs d'une commune, par son code INSEE (ex. 74056 pour Chamonix)."""
    table = lire_kpis()
    ligne = table[table["code_insee"] == code_insee]
    if ligne.empty:
        raise HTTPException(status_code=404, detail=f"commune {code_insee} inconnue")
    return lignes(ligne)[0]


@app.get("/definitions")
def definitions() -> dict:
    """Définition, unité, période et exclusions de chaque indicateur."""
    return DEFINITIONS


@app.get("/correlations")
def correlations_kpis() -> list[dict]:
    """Corrélations de Spearman entre indicateurs (8 communes)."""
    return lignes(correlations(lire_kpis()))


@app.get("/historique")
def historique() -> list[dict]:
    """Indicateurs de chaque collecte, pour suivre leur évolution."""
    return lignes(pd.read_parquet(load_config().processed_dir / FICHIER_HISTORIQUE))


@app.get("/qualite")
def qualite() -> dict:
    """Dernier résumé du monitoring : fraîcheur, complétude, dérive."""
    chemin = PROJECT_ROOT / "reports" / "monitoring.json"
    if not chemin.exists():
        raise HTTPException(status_code=404, detail="monitoring pas encore lancé")
    return json.loads(chemin.read_text(encoding="utf-8"))
