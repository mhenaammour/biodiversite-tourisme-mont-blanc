"""Tests de l'extraction et du nettoyage, sur des pages et des tables écrites à la main."""

import pandas as pd
import pytest
from conftest import ATLAS, page_html, reponses_insee

from biodiv_mont_blanc.extract import extraire_json_insee, extraire_page_commune
from biodiv_mont_blanc.transform import (
    en_entier,
    garder,
    nettoyer_especes,
    nom_espece,
    preparer_insee,
    supprimer_doublons,
)


def test_page_commune_lit_especes_et_compteurs():
    especes, totaux = extraire_page_commune(page_html("74001", ATLAS["74001"]), "atlas", "74001")
    assert len(especes) == 5
    assert especes[0] == {
        "source": "atlas",
        "code_insee": "74001",
        "cd_ref": "1",
        "groupe": "Oiseaux",
        "nom_commun": "Lagopède alpin",
        "nom_scientifique_complet": "Lagopus muta Auteur, 1758",
        "nom_scientifique": "Lagopus muta",
        "nb_observations": "30",
        "annee_derniere_obs": "2025",
    }
    assert totaux["espèces_affiche"] == "5"
    assert totaux["observateurs_affiche"] == "12"


def test_page_vide_ne_plante_pas():
    especes, totaux = extraire_page_commune("<html><body></body></html>", "onm", "74001")
    assert especes == []
    assert totaux["titre_page"] is None


def test_json_insee_une_ligne_par_mesure():
    contenu = reponses_insee("74001")["DS_TOUR_CAP"]
    lignes = extraire_json_insee(contenu, "DS_TOUR_CAP", "74001")
    assert len(lignes) == 6
    assert lignes[1]["ACTIVITY"] == "I551" and lignes[1]["valeur"] == 30.0


def test_en_entier_retire_les_espaces():
    assert en_entier(pd.Series(["109 341", "1\u202f980", "7"])).tolist() == [109341, 1980, 7]


def test_supprimer_doublons_exacts_seulement():
    brut = pd.DataFrame({"a": ["x", "x", "y"], "b": ["1", "1", "1"]})
    assert len(supprimer_doublons(brut)) == 2


def test_nom_espece_genre_plus_espece():
    noms = pd.Series(["Lagopus muta helvetica", "Poa", None])
    resultat = nom_espece(noms)
    assert resultat[0] == "Lagopus muta"
    assert pd.isna(resultat[1]) and pd.isna(resultat[2])


def test_nettoyer_especes():
    brut = pd.DataFrame(
        [
            [
                "atlas",
                "74001",
                "5",
                "Mammiferes",
                "-",
                "Poa alpina",
                "Poa alpina L.",
                "1 980",
                "2022",
            ],
            [
                "atlas",
                "74001",
                "5",
                "Mammiferes",
                "-",
                "Poa alpina",
                "Poa alpina L.",
                "1 980",
                "2022",
            ],
        ],
        columns=[
            "source",
            "code_insee",
            "cd_ref",
            "groupe",
            "nom_commun",
            "nom_scientifique",
            "nom_scientifique_complet",
            "nb_observations",
            "annee_derniere_obs",
        ],
    )
    propre = nettoyer_especes(brut, {"74001": "Haut-Village"})
    assert len(propre) == 1
    ligne = propre.iloc[0]
    assert ligne["groupe"] == "Mammifères"
    assert pd.isna(ligne["nom_commun"]) and ligne["nom_affiche"] == "Poa alpina"
    assert ligne["nb_observations"] == 1980 and ligne["commune"] == "Haut-Village"


def insee_brut(codes=("74001", "74002")) -> pd.DataFrame:
    lignes = []
    for code in codes:
        for jeu, contenu in reponses_insee(code).items():
            lignes.extend(extraire_json_insee(contenu, jeu, code))
    return pd.DataFrame(lignes)


def test_preparer_insee_une_ligne_par_commune():
    insee = preparer_insee(insee_brut()).set_index("code_insee")
    assert insee.loc["74001", "population"] == 1000
    assert insee.loc["74001", "logements"] == 800  # dernier recensement, pas 2017
    assert insee.loc["74002", "chambres_hotels"] == 40


def test_garder_refuse_deux_valeurs_pour_une_commune():
    table = pd.DataFrame({"code_insee": ["74001", "74001"], "valeur": [1.0, 2.0]})
    with pytest.raises(ValueError, match="une par commune"):
        garder(table, "population", pd.Series([True, True]))
