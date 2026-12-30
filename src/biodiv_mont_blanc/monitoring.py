"""Surveillance des données : fraîches ? complètes ? ont-elles changé de forme ?

python -m biodiv_mont_blanc.monitoring            écrit reports/monitoring.html et .json
python -m biodiv_mont_blanc.monitoring --check    idem, et sort avec le code 1 si un contrôle échoue
"""

import argparse
import json
import logging
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd

from biodiv_mont_blanc.config import PROJECT_ROOT, Config, load_config
from biodiv_mont_blanc.kpis import DEFINITIONS
from biodiv_mont_blanc.pipeline import (
    FICHIER_COLLECTE,
    FICHIER_COMMUNES,
    FICHIER_ESPECES,
    FICHIER_HISTORIQUE,
    FICHIER_REFERENCE,
)
from biodiv_mont_blanc.validate import PART_MIN_TAXONS

logger = logging.getLogger("biodiv_mont_blanc")
REPORTS_DIR = PROJECT_ROOT / "reports"

COLONNES_DERIVE = ["nb_observations", "annee_derniere_obs"]
METHODE_DERIVE = (
    "wasserstein"  # distance entre deux distributions : plus elle est grande, plus ça bouge
)
SEUIL_VARIATION_KPI = 0.20  # variation relative d'un indicateur entre deux collectes jugée notable


def fraicheur(collecte: dict, age_max_jours: float, now: datetime | None = None) -> dict:
    """Âge de la dernière collecte, en jours."""
    now = now or datetime.now(UTC)
    derniere = date.fromisoformat(collecte["date_collecte"])
    age = (now.date() - derniere).days
    return {
        "date_collecte": collecte["date_collecte"],
        "age_jours": age,
        "seuil_jours": age_max_jours,
        "ok": age <= age_max_jours,
    }


def completude(collecte: dict, kpis: pd.DataFrame, nb_communes: int) -> dict:
    """Fichiers reçus, sources vides, pages tronquées, indicateurs manquants."""
    vides = [
        f"{source} / {code}"
        for code, comptes in collecte["lignes_par_source"].items()
        for source, n in comptes.items()
        if n == 0
    ]
    tronquees = [
        code for code, part in collecte["part_taxons_extraits"].items() if part < PART_MIN_TAXONS
    ]
    indicateurs_vides = int(kpis[list(DEFINITIONS)].isna().sum().sum())
    ok = (
        collecte["fichiers_recus"] == collecte["fichiers_demandes"]
        and not vides
        and not tronquees
        and len(kpis) == nb_communes
        and indicateurs_vides == 0
    )
    return {
        "fichiers_recus": collecte["fichiers_recus"],
        "fichiers_demandes": collecte["fichiers_demandes"],
        "sources_vides": vides,
        "pages_tronquees": tronquees,
        "communes": len(kpis),
        "indicateurs_manquants": indicateurs_vides,
        "ok": ok,
    }


def valeurs_manquantes(especes: pd.DataFrame) -> dict:
    """Part des valeurs manquantes de chaque colonne de la table des espèces."""
    return especes.isna().mean().round(4).to_dict()


def deux_dernieres(historique: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    """Les deux dernières collectes de l'historique, indexées par commune."""
    dates = sorted(historique["date_collecte"].unique())
    if len(dates) < 2:
        return None
    avant = historique[historique["date_collecte"] == dates[-2]].set_index("code_insee")
    apres = historique[historique["date_collecte"] == dates[-1]].set_index("code_insee")
    return avant, apres


def compteurs_cumules(historique: pd.DataFrame, baisse_max: float) -> dict:
    """Les observations de l'atlas s'additionnent : une forte baisse signale une page mal lue."""
    paire = deux_dernieres(historique)
    if paire is None:
        return {"comparaison": "une seule collecte", "baisses": {}, "ok": True}
    avant, apres = paire
    variation = (apres["nb_observations"] / avant["nb_observations"] - 1).dropna()
    baisses = variation[variation < -baisse_max].round(3).to_dict()
    return {
        "comparaison": f"{avant['date_collecte'].iloc[0]} -> {apres['date_collecte'].iloc[0]}",
        "seuil_baisse": baisse_max,
        "baisses": baisses,
        "ok": not baisses,
    }


def variation_kpis(historique: pd.DataFrame, seuil: float = SEUIL_VARIATION_KPI) -> dict:
    """Indicateurs qui ont bougé de plus de `seuil` (en relatif) depuis la collecte précédente."""
    paire = deux_dernieres(historique)
    if paire is None:
        return {"comparaison": "une seule collecte", "variations": {}}
    avant, apres = paire
    notables = {}
    for kpi in DEFINITIONS:
        relative = (apres[kpi] - avant[kpi]) / avant[kpi].where(avant[kpi] != 0)
        for code, valeur in relative.dropna().items():
            if abs(valeur) > seuil:
                notables[f"{kpi} / {code}"] = round(float(valeur), 3)
    return {
        "comparaison": f"{avant['date_collecte'].iloc[0]} -> {apres['date_collecte'].iloc[0]}",
        "seuil": seuil,
        "variations": notables,
    }


def drift_report(reference: pd.DataFrame, current: pd.DataFrame, html_path: Path) -> dict:
    """Evidently sur les colonnes suivies : page HTML enregistrée, dérive par colonne renvoyée."""
    # Import ici : Evidently est lourd, l'application n'en a pas besoin pour démarrer
    from evidently import DataDefinition, Dataset, Report
    from evidently.presets import DataDriftPreset, DataSummaryPreset

    # La méthode est fixée : laissée libre, Evidently change de test selon le nombre de lignes
    report = Report(
        [DataDriftPreset(columns=COLONNES_DERIVE, method=METHODE_DERIVE), DataSummaryPreset()]
    )
    # Colonnes déclarées numériques : avec peu de valeurs distinctes, Evidently les croirait
    # catégorielles
    definition = DataDefinition(numerical_columns=COLONNES_DERIVE)
    snapshot = report.run(
        Dataset.from_pandas(current[COLONNES_DERIVE], data_definition=definition),
        Dataset.from_pandas(reference[COLONNES_DERIVE], data_definition=definition),
    )
    html_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot.save_html(str(html_path))

    derive = {}
    for metric in snapshot.dict()["metrics"]:
        config = metric.get("config", {})
        if str(config.get("type", "")).endswith("ValueDrift"):
            valeur, seuil = float(metric["value"]), float(config["threshold"])
            derive[config["column"]] = {
                "score": round(valeur, 4),
                "seuil": seuil,
                "derive": valeur > seuil,
            }
    return derive


def run(
    reports_dir: Path = REPORTS_DIR, now: datetime | None = None, cfg: Config | None = None
) -> dict:
    """Calcule tous les contrôles, écrit reports/monitoring.html et reports/monitoring.json."""
    cfg = cfg or load_config()
    dossier = cfg.processed_dir
    collecte = json.loads((dossier / FICHIER_COLLECTE).read_text(encoding="utf-8"))
    kpis = pd.read_parquet(dossier / FICHIER_COMMUNES)
    especes = pd.read_parquet(dossier / FICHIER_ESPECES)
    historique = pd.read_parquet(dossier / FICHIER_HISTORIQUE)
    reference_path = dossier / FICHIER_REFERENCE
    reference = pd.read_parquet(reference_path) if reference_path.exists() else especes

    summary = {
        "generated_at": (now or datetime.now(UTC)).isoformat(timespec="seconds"),
        "source": collecte["source"],
        "lignes": collecte["lignes"],
        "fraicheur": fraicheur(collecte, cfg.age_max_jours, now),
        "completude": completude(collecte, kpis, len(cfg.communes)),
        "compteurs_cumules": compteurs_cumules(historique, cfg.baisse_max_observations),
        "valeurs_manquantes": valeurs_manquantes(especes),
        "variation_kpis": variation_kpis(historique),
        "collectes_dans_historique": sorted(historique["date_collecte"].unique().tolist()),
        "derive": drift_report(reference, especes, reports_dir / "monitoring.html"),
    }
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "monitoring.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def failed_checks(summary: dict) -> list[str]:
    """Contrôles qui doivent arrêter le workflow. La dérive est signalée, pas bloquante."""
    problemes = []
    f, c, cc = summary["fraicheur"], summary["completude"], summary["compteurs_cumules"]
    if not f["ok"]:
        problemes.append(f"données périmées : dernière collecte il y a {f['age_jours']} jours")
    if not c["ok"]:
        problemes.append(
            f"collecte incomplète : {c['fichiers_recus']}/{c['fichiers_demandes']} "
            f"fichiers, sources vides {c['sources_vides']}, "
            f"pages tronquées {c['pages_tronquees']}"
        )
    if not cc["ok"]:
        problemes.append(f"observations cumulées en baisse : {cc['baisses']}")
    return problemes


def main() -> None:
    parser = argparse.ArgumentParser(description="Surveille les tables des indicateurs.")
    parser.add_argument(
        "--check", action="store_true", help="sort avec le code 1 si un contrôle échoue"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    summary = run()
    logger.info("fraîcheur : %s", summary["fraicheur"])
    logger.info("complétude : %s", summary["completude"])
    logger.info("compteurs cumulés : %s", summary["compteurs_cumules"])
    for colonne, resultat in summary["derive"].items():
        logger.info("dérive %s : %s", colonne, resultat)

    problemes = failed_checks(summary)
    for probleme in problemes:
        logger.error("CONTRÔLE ÉCHOUÉ : %s", probleme)
    if args.check and problemes:
        sys.exit(1)


if __name__ == "__main__":
    main()
