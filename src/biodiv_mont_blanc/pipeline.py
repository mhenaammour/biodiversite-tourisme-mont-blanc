"""Pipeline complet : collecte, contrôle, nettoyage, indicateurs, enregistrement.

python -m biodiv_mont_blanc.pipeline --source frozen   reconstruit tout depuis la copie figée
python -m biodiv_mont_blanc.pipeline --source web      collecte à nouveau les trois sources
"""

import argparse
import json
import logging
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import pandera.errors
import requests

from biodiv_mont_blanc.config import Config, load_config
from biodiv_mont_blanc.extract import lire_collecte
from biodiv_mont_blanc.ingest import collecter, load_frozen
from biodiv_mont_blanc.kpis import DEFINITIONS, table_kpis
from biodiv_mont_blanc.transform import construire_communes, nettoyer_especes, preparer_insee
from biodiv_mont_blanc.validate import (
    lignes_par_source,
    part_taxons_extraits,
    valider_brutes,
    valider_finales,
)

logger = logging.getLogger("biodiv_mont_blanc")

FICHIER_ESPECES = "especes.parquet"
FICHIER_COMMUNES = "communes.parquet"
FICHIER_HISTORIQUE = "historique_kpis.parquet"
FICHIER_REFERENCE = "especes_reference.parquet"
FICHIER_COLLECTE = "collecte.json"
COLONNES_HISTORIQUE = [
    "date_collecte",
    "code_insee",
    "commune",
    "nb_observations",
    "nb_especes",
    "nb_observateurs",
    "nb_taxons",
    *DEFINITIONS,
]


def dossier_collecte(cfg: Config, source: str, session: requests.Session | None = None) -> Path:
    """Dossier des fichiers bruts : la copie figée, ou une nouvelle collecte datée du jour."""
    if source == "frozen":
        return load_frozen(cfg)
    dossier = cfg.raw_dir / date.today().isoformat()
    collecter(cfg, dossier, session)
    return dossier


def date_de_collecte(journal: pd.DataFrame) -> str:
    """Jour de la collecte, lu dans le journal."""
    return str(journal["date_collecte"].min())[:10]


def fusionner_historique(ancien: pd.DataFrame | None, nouveau: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la collecte à l'historique ; relancer la même collecte ne crée pas de doublon."""
    morceaux = [nouveau] if ancien is None else [ancien, nouveau]
    historique = pd.concat(morceaux, ignore_index=True)
    historique = historique.drop_duplicates(["date_collecte", "code_insee"], keep="last")
    return historique.sort_values(["date_collecte", "code_insee"]).reset_index(drop=True)


def enregistrer(
    cfg: Config, especes: pd.DataFrame, kpis: pd.DataFrame, resume: dict, source: str
) -> None:
    """Écrit les tables finales en Parquet et le résumé de la collecte en JSON."""
    sortie = cfg.processed_dir
    sortie.mkdir(parents=True, exist_ok=True)
    especes.to_parquet(sortie / FICHIER_ESPECES, index=False)
    kpis.to_parquet(sortie / FICHIER_COMMUNES, index=False)
    if source == "frozen":
        especes.to_parquet(sortie / FICHIER_REFERENCE, index=False)
    chemin = sortie / FICHIER_HISTORIQUE
    ancien = pd.read_parquet(chemin) if chemin.exists() else None
    fusionner_historique(ancien, kpis[COLONNES_HISTORIQUE]).to_parquet(chemin, index=False)
    (sortie / FICHIER_COLLECTE).write_text(
        json.dumps(resume, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def run(
    source: str = "frozen", cfg: Config | None = None, session: requests.Session | None = None
) -> dict:
    """Enchaîne les étapes et renvoie le résumé de la collecte."""
    cfg = cfg or load_config()
    dossier = dossier_collecte(cfg, source, session)
    brutes = lire_collecte(dossier, cfg)
    journal = brutes["journal"]
    recus = int((journal["fichier"].fillna("") != "").sum())
    logger.info("collecte %s : %d fichiers reçus sur %d", dossier.name, recus, len(journal))
    logger.info(
        "extraction : %d lignes d'espèces, %d mesures INSEE",
        len(brutes["especes"]),
        len(brutes["insee"]),
    )

    valider_brutes(brutes, cfg)
    logger.info("tables brutes valides, aucune source vide")

    especes = nettoyer_especes(brutes["especes"], cfg.communes)
    logger.info(
        "nettoyage : %d -> %d lignes (%d doublons retirés)",
        len(brutes["especes"]),
        len(especes),
        len(brutes["especes"]) - len(especes),
    )
    insee = preparer_insee(brutes["insee"])
    communes = construire_communes(especes, brutes["totaux"], insee, cfg.communes)
    date_collecte = date_de_collecte(journal)
    kpis = table_kpis(communes, especes, date_collecte)
    valider_finales(especes, kpis, cfg)
    logger.info("indicateurs : %d communes, %d colonnes", len(kpis), kpis.shape[1])

    tailles = pd.to_numeric(journal["taille_octets"], errors="coerce").fillna(0)
    resume = {
        "date_collecte": date_collecte,
        "source": source,
        "execute_le": datetime.now(UTC).isoformat(timespec="seconds"),
        "fichiers_demandes": len(journal),
        "fichiers_recus": recus,
        "taille_mo": round(float(tailles.sum()) / 1e6, 1),
        "lignes": {
            "especes_brutes": len(brutes["especes"]),
            "doublons_retires": len(brutes["especes"]) - len(especes),
            "especes": len(especes),
            "mesures_insee": len(brutes["insee"]),
            "communes": len(kpis),
        },
        "lignes_par_source": lignes_par_source(brutes, cfg).to_dict(orient="index"),
        "part_taxons_extraits": part_taxons_extraits(brutes).round(4).to_dict(),
    }
    enregistrer(cfg, especes, kpis, resume, source)
    logger.info("tables enregistrées dans %s", cfg.processed_dir)
    return resume


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit les tables des indicateurs.")
    parser.add_argument(
        "--source",
        choices=["frozen", "web"],
        default="frozen",
        help="frozen : copie figée (sans internet) ; web : nouvelle collecte",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        run(args.source)
    except (
        ValueError,
        FileNotFoundError,
        pandera.errors.SchemaError,
        pandera.errors.SchemaErrors,
    ) as erreur:
        logger.error("PIPELINE ARRÊTÉ : %s", erreur)
        sys.exit(1)


if __name__ == "__main__":
    main()
