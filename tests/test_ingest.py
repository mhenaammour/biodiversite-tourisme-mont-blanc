"""Collecte en ligne simulée : les sites sont remplacés par de fausses réponses."""

import gzip

import pandas as pd
import requests
from conftest import ATLAS, ONM, page_html, reponses_insee

from biodiv_mont_blanc import pipeline
from biodiv_mont_blanc.ingest import autorise_par_robots, collecter, taches_collecte


class Reponse:
    """Réponse HTTP minimale."""

    def __init__(self, contenu: bytes, status_code: int = 200):
        self.content, self.status_code = contenu, status_code
        self.text = contenu.decode("utf-8")

    def raise_for_status(self):
        if self.status_code >= 400:
            erreur = requests.HTTPError(f"{self.status_code} Error")
            erreur.response = self
            raise erreur


class FauxSites(requests.Session):
    """Répond comme les trois sources, et note chaque requête avec son délai maximal."""

    def __init__(self, robots: str = "User-agent: *\nAllow: /", en_panne: str | None = None):
        super().__init__()
        self.robots, self.en_panne, self.appels = robots, en_panne, []

    def get(self, url, timeout=None, **kwargs):
        self.appels.append((url, timeout))
        if url.endswith("robots.txt"):
            return Reponse(self.robots.encode())
        if self.en_panne and self.en_panne in url:
            return Reponse(b"erreur", 503)
        code = url.split("COM-")[-1] if "insee" in url else url.rstrip("/").split("/")[-1]
        if "insee" in url:
            jeu = url.split("/data/")[1].split("?")[0]
            import json

            return Reponse(json.dumps(reponses_insee(code)[jeu]).encode())
        especes = ATLAS[code] if "atlas" in url else ONM[code]
        return Reponse(page_html(code, especes).encode())


def test_taches_collecte(cfg):
    taches = taches_collecte(cfg)
    assert len(taches) == 2 * 2 + 3 * 2  # 2 sites HTML et 3 jeux INSEE pour 2 communes


def test_collecte_ecrit_pages_compressees_et_journal(cfg, tmp_path):
    session = FauxSites()
    journal = collecter(cfg, tmp_path / "collecte", session)
    assert len(journal) == 10 and all(ligne["erreur"] == "" for ligne in journal)
    page = tmp_path / "collecte" / "atlas" / "commune_74001.html.gz"
    assert "Lagopus muta" in gzip.decompress(page.read_bytes()).decode("utf-8")
    assert all(timeout == cfg.timeout_secondes for _, timeout in session.appels)
    assert session.headers["User-Agent"] == cfg.user_agent


def test_pipeline_web_complet(cfg, monkeypatch):
    monkeypatch.setattr(requests, "Session", FauxSites)
    resume = pipeline.run("web", cfg)
    assert resume["source"] == "web" and resume["fichiers_recus"] == 10
    kpis = pd.read_parquet(cfg.processed_dir / pipeline.FICHIER_COMMUNES)
    assert kpis["faune_montagne_pour_100"].tolist() == [90.0, 0.0]


def test_site_en_panne_note_dans_le_journal(cfg, tmp_path):
    journal = collecter(cfg, tmp_path / "collecte", FauxSites(en_panne="observatoire"))
    erreurs = [ligne for ligne in journal if ligne["erreur"]]
    assert len(erreurs) == 2 and erreurs[0]["status_code"] == 503


def test_robots_txt_respecte(cfg, tmp_path):
    session = FauxSites(robots="User-agent: *\nDisallow: /commune/")
    assert not autorise_par_robots(session, cfg.url_atlas.format(code="74001"), "robot", 5)
    journal = collecter(cfg, tmp_path / "collecte", session)
    refusees = [ligne for ligne in journal if ligne["erreur"] == "refusé par robots.txt"]
    assert len(refusees) == 4  # les 4 pages HTML ; l'API INSEE reste collectée
