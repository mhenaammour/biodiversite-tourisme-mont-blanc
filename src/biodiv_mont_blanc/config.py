"""Lecture des réglages du projet (config.toml)."""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config.toml"


@dataclass(frozen=True)
class Config:
    """Réglages lus dans config.toml."""

    data_dir: Path
    collecte_figee: str
    communes: dict[str, str]
    url_atlas: str
    url_onm: str
    url_insee: str
    jeux_insee: list[str]
    user_agent: str
    pause_secondes: float
    timeout_secondes: float
    age_max_jours: float
    baisse_max_observations: float

    @property
    def frozen_dir(self) -> Path:
        """Dossier de la copie figée versionnée."""
        return self.data_dir / "frozen" / self.collecte_figee

    @property
    def raw_dir(self) -> Path:
        """Dossier des nouvelles collectes (non versionné)."""
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        """Dossier des tables produites par le pipeline."""
        return self.data_dir / "processed"


def load_config(path: Path = CONFIG_PATH) -> Config:
    """Charge config.toml ; la variable DATA_DIR remplace le dossier des données."""
    with open(path, "rb") as fichier:
        brut = tomllib.load(fichier)
    data_dir = Path(os.environ.get("DATA_DIR", PROJECT_ROOT / brut["paths"]["data_dir"]))
    return Config(
        data_dir=data_dir,
        collecte_figee=brut["paths"]["collecte_figee"],
        communes=dict(brut["communes"]),
        url_atlas=brut["sources"]["atlas"],
        url_onm=brut["sources"]["onm"],
        url_insee=brut["sources"]["insee"],
        jeux_insee=list(brut["sources"]["jeux_insee"]),
        user_agent=brut["collecte"]["user_agent"],
        pause_secondes=float(brut["collecte"]["pause_secondes"]),
        timeout_secondes=float(brut["collecte"]["timeout_secondes"]),
        age_max_jours=float(brut["monitoring"]["age_max_jours"]),
        baisse_max_observations=float(brut["monitoring"]["baisse_max_observations"]),
    )
