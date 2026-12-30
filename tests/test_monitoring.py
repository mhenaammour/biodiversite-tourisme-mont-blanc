"""Contrôles du monitoring : fraîcheur, complétude, compteurs cumulés, dérive."""

from datetime import UTC, datetime

import numpy as np
import pandas as pd

from biodiv_mont_blanc import monitoring, pipeline

COLLECTE = {
    "date_collecte": "2026-11-11",
    "fichiers_recus": 40,
    "fichiers_demandes": 40,
    "lignes_par_source": {"74001": {"atlas": 5, "onm": 1}, "74002": {"atlas": 5, "onm": 1}},
    "part_taxons_extraits": {"74001": 1.0, "74002": 0.99},
}


def historique(obs_avant, obs_apres, montagne_apres=10.0):
    lignes = []
    for jour, obs, montagne in [
        ("2026-11-11", obs_avant, 10.0),
        ("2026-11-18", obs_apres, montagne_apres),
    ]:
        ligne = {"date_collecte": jour, "code_insee": "74001", "nb_observations": obs}
        ligne.update({kpi: 10.0 for kpi in monitoring.DEFINITIONS})
        ligne["faune_montagne_pour_100"] = montagne
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def test_fraicheur():
    now = datetime(2026, 11, 15, tzinfo=UTC)
    assert monitoring.fraicheur(COLLECTE, 8, now) == {
        "date_collecte": "2026-11-11",
        "age_jours": 4,
        "seuil_jours": 8,
        "ok": True,
    }
    assert not monitoring.fraicheur(COLLECTE, 8, datetime(2026, 12, 1, tzinfo=UTC))["ok"]


def test_completude():
    kpis = pd.DataFrame({kpi: [1.0, 2.0] for kpi in monitoring.DEFINITIONS})
    assert monitoring.completude(COLLECTE, kpis, 2)["ok"]
    vide = {**COLLECTE, "lignes_par_source": {"74001": {"atlas": 0, "onm": 1}}}
    resultat = monitoring.completude(vide, kpis, 2)
    assert not resultat["ok"] and resultat["sources_vides"] == ["atlas / 74001"]
    assert not monitoring.completude({**COLLECTE, "fichiers_recus": 39}, kpis, 2)["ok"]


def test_compteurs_cumules():
    assert monitoring.compteurs_cumules(historique(1000, 1010), 0.10)["ok"]
    baisse = monitoring.compteurs_cumules(historique(1000, 500), 0.10)
    assert not baisse["ok"] and baisse["baisses"] == {"74001": -0.5}
    seule = monitoring.compteurs_cumules(historique(1000, 1000).iloc[:1], 0.10)
    assert seule["ok"] and seule["comparaison"] == "une seule collecte"


def test_variation_kpis():
    resultat = monitoring.variation_kpis(historique(1000, 1000, montagne_apres=15.0), 0.20)
    assert resultat["variations"] == {"faune_montagne_pour_100 / 74001": 0.5}


def test_failed_checks():
    summary = {
        "fraicheur": {"ok": False, "age_jours": 20},
        "completude": {"ok": True},
        "compteurs_cumules": {"ok": True},
    }
    assert monitoring.failed_checks(summary) == [
        "données périmées : dernière collecte il y a 20 jours"
    ]


def test_drift_report_detecte_un_changement(tmp_path):
    rng = np.random.default_rng(0)
    reference = pd.DataFrame(
        {
            "nb_observations": rng.integers(1, 50, 300),
            "annee_derniere_obs": rng.integers(2000, 2026, 300),
        }
    )
    current = reference.assign(nb_observations=reference["nb_observations"] * 5)
    derive = monitoring.drift_report(reference, current, tmp_path / "rapport.html")
    assert derive["nb_observations"]["derive"]
    assert not derive["annee_derniere_obs"]["derive"]
    assert (tmp_path / "rapport.html").exists()


def test_run_ecrit_le_resume(cfg, tmp_path):
    pipeline.run("frozen", cfg)
    summary = monitoring.run(tmp_path, datetime(2026, 11, 12, tzinfo=UTC), cfg)
    assert summary["fraicheur"]["ok"] and summary["completude"]["ok"]
    assert monitoring.failed_checks(summary) == []
    assert (tmp_path / "monitoring.json").exists()
