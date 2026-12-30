"""Les contrôles refusent les données fausses ou incomplètes."""

from dataclasses import replace

import pandas as pd
import pandera.errors
import pytest
from conftest import ATLAS, ecrire_collecte

from biodiv_mont_blanc.extract import lire_collecte
from biodiv_mont_blanc.validate import (
    SCHEMA_ESPECES,
    lignes_par_source,
    problemes_completude,
    valider_brutes,
)


def especes_finales(**changements):
    ligne = {
        "source": "atlas",
        "code_insee": "74001",
        "commune": "Haut-Village",
        "cd_ref": 1,
        "groupe": "Oiseaux",
        "nb_observations": 3,
        "annee_derniere_obs": 2025,
    }
    ligne.update(changements)
    return pd.DataFrame([ligne])


def test_schema_accepte_une_ligne_correcte():
    SCHEMA_ESPECES.validate(especes_finales())


def test_schema_refuse_zero_observation():
    with pytest.raises(pandera.errors.SchemaError):
        SCHEMA_ESPECES.validate(especes_finales(nb_observations=0))


def test_schema_refuse_une_annee_future():
    with pytest.raises(pandera.errors.SchemaError):
        SCHEMA_ESPECES.validate(especes_finales(annee_derniere_obs=2999))


def test_schema_refuse_un_doublon_de_cle():
    with pytest.raises(pandera.errors.SchemaError):
        SCHEMA_ESPECES.validate(pd.concat([especes_finales()] * 2, ignore_index=True))


def test_collecte_complete_sans_probleme(cfg):
    brutes = lire_collecte(cfg.frozen_dir, cfg)
    assert problemes_completude(brutes, cfg) == []
    assert lignes_par_source(brutes, cfg).loc["74001", "atlas"] == 5
    valider_brutes(brutes, cfg)


def test_source_vide_detectee(cfg, tmp_path):
    atlas = {**ATLAS, "74002": []}  # la page répond mais ne liste aucune espèce
    dossier = tmp_path / "collecte"
    ecrire_collecte(dossier, atlas=atlas)
    brutes = lire_collecte(dossier, cfg)
    assert problemes_completude(brutes, cfg) == ["atlas : aucune ligne pour Bas-Bourg (74002)"]
    with pytest.raises(ValueError, match="collecte incomplète"):
        valider_brutes(brutes, cfg)


def test_page_tronquee_detectee(cfg):
    brutes = lire_collecte(cfg.frozen_dir, cfg)
    brutes["totaux"].loc[0, "espèces_affiche"] = "50"  # la page annonce 50 taxons, 5 lus
    problemes = problemes_completude(brutes, cfg)
    assert len(problemes) == 1 and "tronquée" in problemes[0]


def test_fichier_insee_absent_detecte(cfg):
    (cfg.frozen_dir / "insee" / "DS_TOUR_CAP_74001.json").unlink()
    brutes = lire_collecte(cfg.frozen_dir, replace(cfg))
    assert "DS_TOUR_CAP : aucune ligne pour Haut-Village (74001)" in problemes_completude(
        brutes, cfg
    )
