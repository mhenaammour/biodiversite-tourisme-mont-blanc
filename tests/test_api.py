"""L'API renvoie les indicateurs en JSON."""

import pytest
from fastapi.testclient import TestClient

from biodiv_mont_blanc.api import app
from biodiv_mont_blanc.config import load_config
from biodiv_mont_blanc.pipeline import FICHIER_COMMUNES

TABLE = load_config().processed_dir / FICHIER_COMMUNES
client = TestClient(app)


@pytest.mark.skipif(not TABLE.exists(), reason="le pipeline n'a pas été lancé")
def test_api_kpis():
    reponse = client.get("/kpis")
    assert reponse.status_code == 200 and len(reponse.json()) == 8
    chamonix = client.get("/kpis/74056").json()
    assert chamonix["commune"] == "Chamonix-Mont-Blanc"
    assert client.get("/kpis/99999").status_code == 404


def test_api_definitions():
    reponse = client.get("/definitions")
    assert reponse.status_code == 200
    assert "lits_par_habitant" in reponse.json()


def test_api_accueil_liste_les_routes():
    assert "/kpis" in client.get("/").json()["routes"]
