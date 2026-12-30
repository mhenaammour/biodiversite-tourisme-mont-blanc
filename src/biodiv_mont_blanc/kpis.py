"""Indicateurs par commune : une fonction et une définition écrite pour chacun."""

import pandas as pd
from scipy import stats

from biodiv_mont_blanc.listes import (
    ENVAHISSANTES,
    HAUTE_MONTAGNE,
    PIETINEES,
    PLANTES_MONTAGNE,
    VILLAGES,
)

FAUNE = ["Oiseaux", "Mammifères"]
PLANTES = ["Angiospermes", "Gymnospermes", "Ptéridophytes"]

# Définition de chaque indicateur : unité, période, exclusions (affichées dans l'application)
DEFINITIONS = {
    "densite_hab_km2": {
        "nom": "Habitants par km²",
        "unite": "habitants par km²",
        "definition": "Population municipale divisée par la superficie de la commune.",
        "periode": "population de référence et superficie du dernier recensement (INSEE)",
        "exclusions": "aucune",
    },
    "lits_par_habitant": {
        "nom": "Lits touristiques par habitant",
        "unite": "lits par habitant",
        "definition": "Lits touristiques divisés par la population. Convention INSEE : 2 lits par "
        "chambre d'hôtel, 3 par emplacement de camping, 5 par résidence secondaire, plus les "
        "lits des hébergements collectifs (résidences de tourisme, villages vacances...).",
        "periode": "capacité d'accueil au 1er janvier de l'année publiée par l'INSEE",
        "exclusions": "meublés de tourisme et chambres d'hôtes, absents de cette capacité INSEE",
    },
    "part_residences_secondaires_pct": {
        "nom": "Résidences secondaires",
        "unite": "% des logements",
        "definition": "Résidences secondaires et logements occasionnels sur 100 logements.",
        "periode": "dernier recensement (INSEE)",
        "exclusions": "aucune",
    },
    "faune_montagne_pour_100": {
        "nom": "Faune de haute montagne",
        "unite": "observations sur 100 observations d'oiseaux et de mammifères",
        "definition": "Observations des 12 espèces de haute montagne (bouquetin, chamois, "
        "lagopède...) sur 100 observations d'oiseaux et de mammifères de l'atlas.",
        "periode": "toutes les observations cumulées par l'atlas jusqu'à la date de collecte",
        "exclusions": "taxons sans nom d'espèce (genre seul)",
    },
    "faune_villages_pour_100": {
        "nom": "Faune des villages",
        "unite": "observations sur 100 observations d'oiseaux et de mammifères",
        "definition": "Observations des 12 espèces des villages (moineau, pigeon, hirondelles...) "
        "sur 100 observations d'oiseaux et de mammifères de l'atlas.",
        "periode": "toutes les observations cumulées par l'atlas jusqu'à la date de collecte",
        "exclusions": "taxons sans nom d'espèce (genre seul)",
    },
    "envahissantes_pour_1000": {
        "nom": "Plantes envahissantes",
        "unite": "observations sur 1 000 observations de plantes",
        "definition": "Observations des 17 plantes exotiques envahissantes (renouées, balsamine, "
        "buddleia...) sur 1 000 observations de plantes à fleurs, conifères et fougères.",
        "periode": "toutes les observations cumulées par l'atlas jusqu'à la date de collecte",
        "exclusions": "mousses, lichens et champignons ; taxons sans nom d'espèce",
    },
    "pietinees_pour_100": {
        "nom": "Plantes des lieux piétinés",
        "unite": "observations sur 100 observations de plantes",
        "definition": "Observations des 15 plantes des chemins et bords de route sur 100 "
        "observations de plantes.",
        "periode": "toutes les observations cumulées par l'atlas jusqu'à la date de collecte",
        "exclusions": "mousses, lichens et champignons ; taxons sans nom d'espèce",
    },
    "plantes_montagne_pour_100": {
        "nom": "Plantes de haute montagne",
        "unite": "observations sur 100 observations de plantes",
        "definition": "Observations des 17 plantes de haute montagne (renoncule des glaciers, "
        "silène acaule...) sur 100 observations de plantes.",
        "periode": "toutes les observations cumulées par l'atlas jusqu'à la date de collecte",
        "exclusions": "mousses, lichens et champignons ; taxons sans nom d'espèce",
    },
    "accord_mammiferes_pct": {
        "nom": "Accord des deux sources sur les mammifères",
        "unite": "% des espèces de mammifères de la commune",
        "definition": "Espèces de mammifères signalées à la fois par l'atlas et par "
        "l'Observatoire national des mammifères, sur 100 espèces signalées par au moins une "
        "des deux sources.",
        "periode": "listes d'espèces des deux sites à la date de collecte",
        "exclusions": "taxons sans nom d'espèce",
    },
}

# Couples d'indicateurs comparés par la corrélation de Spearman
COMPARAISONS = [
    ("densite_hab_km2", "lits_par_habitant"),
    ("nb_observateurs", "nb_especes"),
    ("densite_hab_km2", "nb_especes"),
    ("lits_par_habitant", "nb_especes"),
    ("nb_observateurs", "nb_observations"),
    ("densite_hab_km2", "nb_observations"),
    ("lits_par_habitant", "nb_observations"),
    ("densite_hab_km2", "faune_montagne_pour_100"),
    ("lits_par_habitant", "faune_montagne_pour_100"),
    ("densite_hab_km2", "faune_villages_pour_100"),
    ("lits_par_habitant", "faune_villages_pour_100"),
    ("densite_hab_km2", "envahissantes_pour_1000"),
    ("lits_par_habitant", "envahissantes_pour_1000"),
    ("densite_hab_km2", "pietinees_pour_100"),
    ("lits_par_habitant", "pietinees_pour_100"),
    ("densite_hab_km2", "plantes_montagne_pour_100"),
    ("lits_par_habitant", "plantes_montagne_pour_100"),
]

NOMS_COURTS = {
    "nb_observateurs": "Naturalistes",
    "nb_especes": "Espèces observées",
    "nb_observations": "Observations",
    **{cle: d["nom"] for cle, d in DEFINITIONS.items()},
}


def lits_touristiques(communes: pd.DataFrame) -> pd.Series:
    """Lits touristiques selon la convention de l'INSEE."""
    return (
        2 * communes["chambres_hotels"]
        + 3 * communes["emplacements_campings"]
        + communes["lits_autres_hebergements"]
        + 5 * communes["residences_secondaires"]
    )


def densite_population(communes: pd.DataFrame) -> pd.Series:
    """Habitants par km²."""
    return communes["population"] / communes["superficie_km2"]


def lits_par_habitant(communes: pd.DataFrame) -> pd.Series:
    """Lits touristiques par habitant."""
    return lits_touristiques(communes) / communes["population"]


def part_residences_secondaires(communes: pd.DataFrame) -> pd.Series:
    """Résidences secondaires sur 100 logements."""
    return 100 * communes["residences_secondaires"] / communes["logements"]


def especes_atlas(especes: pd.DataFrame, groupes: list[str]) -> pd.DataFrame:
    """Espèces de l'atlas des groupes choisis, sans les taxons réduits au genre."""
    garde = (especes["source"] == "atlas") & especes["espece"].notna()
    return especes[garde & especes["groupe"].isin(groupes)]


def part_observations(especes: pd.DataFrame, groupes: list[str], liste, pour: int) -> pd.Series:
    """Observations des espèces de la liste pour `pour` observations des groupes, par commune."""
    base = especes_atlas(especes, groupes)
    total = base.groupby("code_insee")["nb_observations"].sum()
    choisies = base[base["espece"].isin(liste)].groupby("code_insee")["nb_observations"].sum()
    return (pour * choisies.reindex(total.index, fill_value=0) / total).rename(None)


def faune_montagne_pour_100(especes: pd.DataFrame) -> pd.Series:
    """Faune de haute montagne sur 100 observations d'oiseaux et de mammifères."""
    return part_observations(especes, FAUNE, HAUTE_MONTAGNE, 100)


def faune_villages_pour_100(especes: pd.DataFrame) -> pd.Series:
    """Faune des villages sur 100 observations d'oiseaux et de mammifères."""
    return part_observations(especes, FAUNE, VILLAGES, 100)


def envahissantes_pour_1000(especes: pd.DataFrame) -> pd.Series:
    """Plantes envahissantes sur 1 000 observations de plantes."""
    return part_observations(especes, PLANTES, ENVAHISSANTES, 1000)


def pietinees_pour_100(especes: pd.DataFrame) -> pd.Series:
    """Plantes des lieux piétinés sur 100 observations de plantes."""
    return part_observations(especes, PLANTES, PIETINEES, 100)


def plantes_montagne_pour_100(especes: pd.DataFrame) -> pd.Series:
    """Plantes de haute montagne sur 100 observations de plantes."""
    return part_observations(especes, PLANTES, PLANTES_MONTAGNE, 100)


def comparaison_mammiferes(especes: pd.DataFrame) -> pd.DataFrame:
    """Mammifères de chaque commune selon la source qui les signale."""
    avec_nom = especes[especes["espece"].notna()]
    atlas = avec_nom[(avec_nom["source"] == "atlas") & (avec_nom["groupe"] == "Mammifères")]
    onm = avec_nom[avec_nom["source"] == "onm"]
    cles = ["code_insee", "espece"]
    atlas = atlas.groupby(cles, as_index=False)["nb_observations"].sum()
    onm = onm.groupby(cles, as_index=False)["nb_observations"].sum()
    compare = atlas.merge(
        onm,
        on=cles,
        how="outer",
        suffixes=("_atlas", "_onm"),
        validate="one_to_one",
        indicator=True,
    )
    compare["origine"] = compare["_merge"].map(
        {
            "both": "les deux sources",
            "left_only": "atlas seulement",
            "right_only": "observatoire seulement",
        }
    )
    return compare.drop(columns="_merge")


def accord_mammiferes(especes: pd.DataFrame) -> pd.Series:
    """Part des espèces de mammifères signalées par les deux sources, par commune (en %)."""
    compare = comparaison_mammiferes(especes)
    accord = compare["origine"] == "les deux sources"
    return (100 * accord.groupby(compare["code_insee"]).mean()).rename(None)


def table_kpis(communes: pd.DataFrame, especes: pd.DataFrame, date_collecte: str) -> pd.DataFrame:
    """Table finale : une ligne par commune avec toutes les variables et tous les indicateurs."""
    t = communes.copy()
    t.insert(0, "date_collecte", date_collecte)
    t["lits_touristiques"] = lits_touristiques(t)
    t["densite_hab_km2"] = densite_population(t)
    t["lits_par_habitant"] = lits_par_habitant(t)
    t["part_residences_secondaires_pct"] = part_residences_secondaires(t)
    par_code = {
        "faune_montagne_pour_100": faune_montagne_pour_100(especes),
        "faune_villages_pour_100": faune_villages_pour_100(especes),
        "envahissantes_pour_1000": envahissantes_pour_1000(especes),
        "pietinees_pour_100": pietinees_pour_100(especes),
        "plantes_montagne_pour_100": plantes_montagne_pour_100(especes),
        "accord_mammiferes_pct": accord_mammiferes(especes),
    }
    for nom, serie in par_code.items():
        t[nom] = t["code_insee"].map(serie)
    return t.sort_values("densite_hab_km2").reset_index(drop=True)


def classement(x: pd.Series, y: pd.Series) -> tuple[float, float]:
    """Corrélation de Spearman : les deux classements des communes se ressemblent-ils ?"""
    rho, p = stats.spearmanr(x, y)
    return float(rho), float(p)


def lecture(rho: float) -> str:
    """Phrase courte qui dit ce que signifie la valeur de rho."""
    if abs(rho) < 0.4:
        return "pas de lien net"
    sens = "même ordre" if rho > 0 else "ordre inversé"
    force = "fort" if abs(rho) >= 0.7 else "moyen"
    return f"lien {force} ({sens})"


def correlations(kpis: pd.DataFrame) -> pd.DataFrame:
    """Corrélations de Spearman entre les couples d'indicateurs de COMPARAISONS."""
    lignes = []
    for x, y in COMPARAISONS:
        rho, p = classement(kpis[x], kpis[y])
        lignes.append(
            {
                "indicateur_1": NOMS_COURTS[x],
                "indicateur_2": NOMS_COURTS[y],
                "rho": round(rho, 2),
                "p_valeur": round(p, 3),
                "n": len(kpis),
                "lecture": lecture(rho),
            }
        )
    return pd.DataFrame(lignes)
