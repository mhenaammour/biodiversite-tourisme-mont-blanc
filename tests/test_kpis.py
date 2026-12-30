"""Chaque indicateur testé sur une petite table dont le résultat se calcule à la main."""

import pandas as pd
import pytest

from biodiv_mont_blanc import kpis

COMMUNES = pd.DataFrame(
    {
        "code_insee": ["74001", "74002"],
        "population": [1000, 9000],
        "superficie_km2": [50.0, 30.0],
        "logements": [800, 4000],
        "residences_secondaires": [400, 200],
        "chambres_hotels": [30, 40],
        "emplacements_campings": [20, 0],
        "lits_autres_hebergements": [100, 0],
    }
)


def especes(lignes):
    colonnes = ["source", "code_insee", "groupe", "espece", "nb_observations"]
    return pd.DataFrame(lignes, columns=colonnes)


FAUNE = especes(
    [
        ("atlas", "74001", "Oiseaux", "Lagopus muta", 30),
        ("atlas", "74001", "Oiseaux", "Passer domesticus", 10),
        ("atlas", "74001", "Mammifères", "Rupicapra rupicapra", 60),
        ("atlas", "74001", "Insectes", "Apis mellifera", 500),  # hors oiseaux et mammifères
        ("atlas", "74001", "Oiseaux", None, 99),  # genre seul : exclu
        ("onm", "74001", "Mammifères", "Rupicapra rupicapra", 12),
        ("atlas", "74002", "Oiseaux", "Passer domesticus", 40),
        ("atlas", "74002", "Oiseaux", "Parus major", 60),
        ("atlas", "74002", "Mammifères", "Vulpes vulpes", 0),
        ("onm", "74002", "Mammifères", "Capreolus capreolus", 5),
    ]
)

PLANTES = especes(
    [
        ("atlas", "74001", "Angiospermes", "Ranunculus glacialis", 20),
        ("atlas", "74001", "Ptéridophytes", "Asplenium viride", 1980),
        ("atlas", "74002", "Angiospermes", "Reynoutria japonica", 8),
        ("atlas", "74002", "Angiospermes", "Plantago major", 992),
        ("atlas", "74002", "Mousses", "Bryum argenteum", 5000),  # hors plantes vasculaires
    ]
)


def test_lits_touristiques_convention_insee():
    # 2 x 30 chambres + 3 x 20 emplacements + 100 lits + 5 x 400 résidences secondaires
    assert kpis.lits_touristiques(COMMUNES).tolist() == [2220, 1080]


def test_densite_population():
    assert kpis.densite_population(COMMUNES).tolist() == [20.0, 300.0]


def test_lits_par_habitant():
    assert kpis.lits_par_habitant(COMMUNES).tolist() == pytest.approx([2.22, 0.12])


def test_part_residences_secondaires():
    assert kpis.part_residences_secondaires(COMMUNES).tolist() == [50.0, 5.0]


def test_faune_montagne_et_villages_pour_100():
    assert kpis.faune_montagne_pour_100(FAUNE).to_dict() == {"74001": 90.0, "74002": 0.0}
    assert kpis.faune_villages_pour_100(FAUNE).to_dict() == {"74001": 10.0, "74002": 40.0}


def test_plantes_pour_100_et_pour_1000():
    assert kpis.envahissantes_pour_1000(PLANTES).to_dict() == {"74001": 0.0, "74002": 8.0}
    assert kpis.pietinees_pour_100(PLANTES).to_dict() == {"74001": 0.0, "74002": 99.2}
    assert kpis.plantes_montagne_pour_100(PLANTES).to_dict() == {"74001": 1.0, "74002": 0.0}


def test_accord_mammiferes():
    # 74001 : chamois dans les deux sources ; 74002 : renard d'un côté, chevreuil de l'autre
    assert kpis.accord_mammiferes(FAUNE).to_dict() == {"74001": 100.0, "74002": 0.0}


def test_table_kpis_rangee_par_densite():
    communes = COMMUNES.assign(commune=["Haut", "Bas"])
    table = kpis.table_kpis(communes, pd.concat([FAUNE, PLANTES]), "2026-11-11")
    assert table["commune"].tolist() == ["Haut", "Bas"]
    assert table["date_collecte"].unique().tolist() == ["2026-11-11"]
    assert table.loc[0, "faune_montagne_pour_100"] == 90.0


def test_chaque_indicateur_a_une_definition_complete():
    for definition in kpis.DEFINITIONS.values():
        assert set(definition) == {"nom", "unite", "definition", "periode", "exclusions"}


def test_classement_spearman():
    rho, p = kpis.classement(pd.Series([1, 2, 3, 4]), pd.Series([10, 20, 30, 40]))
    assert rho == pytest.approx(1.0)
    rho, _ = kpis.classement(pd.Series([1, 2, 3, 4]), pd.Series([4, 3, 2, 1]))
    assert rho == pytest.approx(-1.0)


def test_lecture():
    assert kpis.lecture(-0.83) == "lien fort (ordre inversé)"
    assert kpis.lecture(0.5) == "lien moyen (même ordre)"
    assert kpis.lecture(0.1) == "pas de lien net"
