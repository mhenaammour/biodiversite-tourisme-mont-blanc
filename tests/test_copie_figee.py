"""La copie figée du 11 novembre 2026 redonne les chiffres du rapport."""

import shutil
from dataclasses import replace

import pandas as pd
import pytest

from biodiv_mont_blanc import pipeline
from biodiv_mont_blanc.config import load_config
from biodiv_mont_blanc.kpis import correlations

CFG = load_config()


@pytest.mark.skipif(not CFG.frozen_dir.exists(), reason="copie figée absente")
def test_resultats_reproduits(tmp_path, no_internet):
    copie = replace(CFG, data_dir=tmp_path / "data")
    shutil.copytree(CFG.frozen_dir, copie.frozen_dir)
    resume = pipeline.run("frozen", copie)
    assert resume["lignes"] == {
        "especes_brutes": 22160,
        "doublons_retires": 63,
        "especes": 22097,
        "mesures_insee": 1040,
        "communes": 8,
    }
    kpis = pd.read_parquet(copie.processed_dir / pipeline.FICHIER_COMMUNES)
    assert kpis["lits_touristiques"].sum() == 142773
    assert kpis["population"].sum() == 48881
    rho = correlations(kpis).set_index(["indicateur_1", "indicateur_2"])["rho"]
    assert rho["Habitants par km²", "Lits touristiques par habitant"] == -0.74
    assert rho["Habitants par km²", "Faune de haute montagne"] == -0.83
    assert rho["Lits touristiques par habitant", "Plantes de haute montagne"] == 0.79
