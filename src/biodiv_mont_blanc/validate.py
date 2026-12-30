"""Contrôles des données : schémas pandera et complétude de la collecte."""

from datetime import date

import pandas as pd
import pandera.pandas as pa

from biodiv_mont_blanc.config import Config

CODE_INSEE = r"^\d{5}$"
NOMBRE_TEXTE = r"^[\d\s\u00a0\u202f]+$"  # « 109 341 » avec espaces éventuellement insécables
PART_MIN_TAXONS = 0.98  # une page tronquée liste bien moins de taxons que son compteur

# Table brute des espèces : du texte tel qu'il est lu sur les pages
SCHEMA_ESPECES_BRUTES = pa.DataFrameSchema(
    {
        "source": pa.Column(str, pa.Check.isin(["atlas", "onm"])),
        "code_insee": pa.Column(str, pa.Check.str_matches(CODE_INSEE)),
        "cd_ref": pa.Column(str, pa.Check.str_matches(r"^-?\d+$")),  # code négatif : taxon local
        "groupe": pa.Column(str),
        "nom_commun": pa.Column(str, nullable=True),
        "nom_scientifique": pa.Column(str, nullable=True),
        "nb_observations": pa.Column(str, pa.Check.str_matches(NOMBRE_TEXTE)),
        "annee_derniere_obs": pa.Column(str, pa.Check.str_matches(r"^\d{4}$")),
    }
)

# Table brute de l'INSEE : une ligne par mesure
SCHEMA_INSEE_BRUT = pa.DataFrameSchema(
    {
        "jeu": pa.Column(str),
        "code_insee_demande": pa.Column(str, pa.Check.str_matches(CODE_INSEE)),
        "GEO": pa.Column(str),
        "TIME_PERIOD": pa.Column(str, pa.Check.str_matches(r"^\d{4}$")),
        "valeur": pa.Column(float, pa.Check.ge(0)),
    }
)

# Table finale des espèces : nombres dans des bornes plausibles, aucune ligne en double
SCHEMA_ESPECES = pa.DataFrameSchema(
    {
        "source": pa.Column(str, pa.Check.isin(["atlas", "onm"])),
        "code_insee": pa.Column(str, pa.Check.str_matches(CODE_INSEE)),
        "commune": pa.Column(str),
        "cd_ref": pa.Column("int64", pa.Check.ne(0)),
        "groupe": pa.Column(str),
        "nb_observations": pa.Column("int64", pa.Check.ge(1)),
        "annee_derniere_obs": pa.Column("int64", pa.Check.in_range(1700, date.today().year + 1)),
    },
    unique=["source", "code_insee", "cd_ref"],
)

# Table finale des communes et des indicateurs : une ligne par commune, aucune valeur manquante
SCHEMA_KPIS = pa.DataFrameSchema(
    {
        "date_collecte": pa.Column(str, pa.Check.str_matches(r"^\d{4}-\d{2}-\d{2}$")),
        "code_insee": pa.Column(str, pa.Check.str_matches(CODE_INSEE), unique=True),
        "commune": pa.Column(str),
        "population": pa.Column("int64", pa.Check.gt(0)),
        "superficie_km2": pa.Column(float, pa.Check.gt(0)),
        "logements": pa.Column("int64", pa.Check.gt(0)),
        "residences_secondaires": pa.Column("int64", pa.Check.ge(0)),
        "nb_taxons": pa.Column("int64", pa.Check.gt(0)),
        "nb_observateurs": pa.Column("int64", pa.Check.gt(0)),
        "lits_touristiques": pa.Column("int64", pa.Check.ge(0)),
        "densite_hab_km2": pa.Column(float, pa.Check.gt(0)),
        "lits_par_habitant": pa.Column(float, pa.Check.ge(0)),
        "part_residences_secondaires_pct": pa.Column(float, pa.Check.in_range(0, 100)),
        "faune_montagne_pour_100": pa.Column(float, pa.Check.in_range(0, 100)),
        "faune_villages_pour_100": pa.Column(float, pa.Check.in_range(0, 100)),
        "envahissantes_pour_1000": pa.Column(float, pa.Check.in_range(0, 1000)),
        "pietinees_pour_100": pa.Column(float, pa.Check.in_range(0, 100)),
        "plantes_montagne_pour_100": pa.Column(float, pa.Check.in_range(0, 100)),
        "accord_mammiferes_pct": pa.Column(float, pa.Check.in_range(0, 100)),
    },
    checks=pa.Check(
        lambda t: (t["residences_secondaires"] <= t["logements"]).all(),
        error="plus de résidences secondaires que de logements",
    ),
)


def lignes_par_source(brutes: dict[str, pd.DataFrame], cfg: Config) -> pd.DataFrame:
    """Nombre de lignes extraites par source et par commune (0 si rien n'a été lu)."""
    codes = list(cfg.communes)
    sources = {
        "atlas": brutes["especes"].query("source == 'atlas'")["code_insee"],
        "onm": brutes["especes"].query("source == 'onm'")["code_insee"],
    }
    for jeu in cfg.jeux_insee:
        insee = brutes["insee"]
        sources[jeu] = insee.loc[insee["jeu"] == jeu, "code_insee_demande"] if len(insee) else []
    table = pd.DataFrame(
        {
            nom: pd.Series(serie, dtype=str).value_counts().reindex(codes, fill_value=0)
            for nom, serie in sources.items()
        }
    )
    table.index.name = "code_insee"
    return table.astype("int64")


def part_taxons_extraits(brutes: dict[str, pd.DataFrame]) -> pd.Series:
    """Taxons distincts lus sur chaque page de l'atlas, rapportés au compteur affiché."""
    totaux = brutes["totaux"].query("source == 'atlas'").set_index("code_insee")
    affiches = totaux["espèces_affiche"].fillna("0").str.replace(r"[^0-9]", "", regex=True)
    affiches = affiches.replace("", "0").astype("int64")
    atlas = brutes["especes"].query("source == 'atlas'")
    lus = atlas.groupby("code_insee")["cd_ref"].nunique().reindex(affiches.index, fill_value=0)
    return (lus / affiches.where(affiches > 0)).fillna(0)


def problemes_completude(brutes: dict[str, pd.DataFrame], cfg: Config) -> list[str]:
    """Liste des trous de la collecte : source vide pour une commune, page tronquée."""
    problemes = []
    comptes = lignes_par_source(brutes, cfg)
    for source in comptes.columns:
        for code in comptes.index[comptes[source] == 0]:
            problemes.append(f"{source} : aucune ligne pour {cfg.communes[code]} ({code})")
    parts = part_taxons_extraits(brutes)
    for code, part in parts[parts < PART_MIN_TAXONS].items():
        if comptes.loc[code, "atlas"] > 0:
            problemes.append(
                f"atlas : page de {cfg.communes[code]} tronquée ({part:.0%} des taxons annoncés)"
            )
    return problemes


def valider_brutes(brutes: dict[str, pd.DataFrame], cfg: Config) -> None:
    """Schémas des tables brutes et complétude ; lève une erreur au premier problème."""
    problemes = problemes_completude(brutes, cfg)
    if problemes:
        raise ValueError("collecte incomplète : " + " ; ".join(problemes))
    SCHEMA_ESPECES_BRUTES.validate(brutes["especes"], lazy=True)
    insee = brutes["insee"].assign(TIME_PERIOD=brutes["insee"]["TIME_PERIOD"].astype(str))
    SCHEMA_INSEE_BRUT.validate(insee, lazy=True)


def valider_finales(especes: pd.DataFrame, kpis: pd.DataFrame, cfg: Config) -> None:
    """Schémas des tables finales et présence de toutes les communes."""
    SCHEMA_ESPECES.validate(especes, lazy=True)
    SCHEMA_KPIS.validate(kpis, lazy=True)
    manquantes = set(cfg.communes) - set(kpis["code_insee"])
    if manquantes:
        raise ValueError(f"communes absentes de la table finale : {sorted(manquantes)}")
