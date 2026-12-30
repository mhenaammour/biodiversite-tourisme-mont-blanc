"""Le pipeline tourne sans internet, se relance à l'identique et s'arrête sur une erreur."""

import json
import sys

import pandas as pd
import pytest
from conftest import ATLAS, ecrire_collecte

from biodiv_mont_blanc import pipeline


def test_pipeline_hors_ligne(cfg, no_internet):
    resume = pipeline.run("frozen", cfg)
    assert resume["lignes"]["especes"] == 12
    sortie = cfg.processed_dir
    kpis = pd.read_parquet(sortie / pipeline.FICHIER_COMMUNES)
    assert len(kpis) == 2
    assert (sortie / pipeline.FICHIER_REFERENCE).exists()
    collecte = json.loads((sortie / pipeline.FICHIER_COLLECTE).read_text(encoding="utf-8"))
    assert collecte["date_collecte"] == "2026-11-11"


def test_dossier_avec_espaces_et_accents(cfg, no_internet):
    assert " " in str(cfg.data_dir) and "é" in str(cfg.data_dir)
    pipeline.run("frozen", cfg)
    assert (cfg.processed_dir / pipeline.FICHIER_ESPECES).exists()


def test_relancer_ne_cree_pas_de_doublon(cfg, no_internet):
    pipeline.run("frozen", cfg)
    premier = pd.read_parquet(cfg.processed_dir / pipeline.FICHIER_HISTORIQUE)
    pipeline.run("frozen", cfg)
    second = pd.read_parquet(cfg.processed_dir / pipeline.FICHIER_HISTORIQUE)
    pd.testing.assert_frame_equal(premier, second)
    assert len(second) == 2


def test_historique_garde_la_nouvelle_collecte():
    ancien = pd.DataFrame(
        {
            "date_collecte": ["2026-11-11", "2026-11-18"],
            "code_insee": ["74001", "74001"],
            "valeur": [1.0, 2.0],
        }
    )
    nouveau = pd.DataFrame(
        {"date_collecte": ["2026-11-18"], "code_insee": ["74001"], "valeur": [3.0]}
    )
    fusion = pipeline.fusionner_historique(ancien, nouveau)
    assert fusion["valeur"].tolist() == [1.0, 3.0]


def test_main_sort_avec_code_1_si_donnees_invalides(cfg, monkeypatch):
    ecrire_collecte(cfg.frozen_dir, atlas={**ATLAS, "74001": []})
    monkeypatch.setattr(pipeline, "load_config", lambda: cfg)
    monkeypatch.setattr(sys, "argv", ["pipeline", "--source", "frozen"])
    with pytest.raises(SystemExit) as sortie:
        pipeline.main()
    assert sortie.value.code == 1
    assert not (cfg.processed_dir / pipeline.FICHIER_COMMUNES).exists()


def test_copie_figee_manquante(cfg, tmp_path):
    from dataclasses import replace

    vide = replace(cfg, data_dir=tmp_path / "rien")
    with pytest.raises(FileNotFoundError):
        pipeline.run("frozen", vide)
