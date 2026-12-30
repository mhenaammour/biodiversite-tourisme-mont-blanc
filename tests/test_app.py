"""L'application démarre sur les tables du dépôt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from biodiv_mont_blanc.config import load_config
from biodiv_mont_blanc.pipeline import FICHIER_COMMUNES

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
TABLE = load_config().processed_dir / FICHIER_COMMUNES
manque_table = pytest.mark.skipif(not TABLE.exists(), reason="le pipeline n'a pas été lancé")


@manque_table
def test_application_demarre_sans_erreur():
    application = AppTest.from_file(str(APP), default_timeout=90).run()
    assert not application.exception
    assert application.title[0].value.startswith("Biodiversité et tourisme")
    assert len(application.tabs) == 6


@manque_table
def test_application_change_de_commune():
    application = AppTest.from_file(str(APP), default_timeout=90).run()
    application.selectbox[0].set_value("Chamonix-Mont-Blanc").run()
    assert not application.exception
