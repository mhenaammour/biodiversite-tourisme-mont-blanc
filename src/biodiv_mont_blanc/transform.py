"""Nettoyage des tables extraites et réunion des trois sources par le code INSEE."""

import pandas as pd

# Noms de groupes écrits sans accent par les sites
ACCENTS = {
    "Mammiferes": "Mammifères",
    "Pteridophytes": "Ptéridophytes",
    "Hepatiques et Anthocerotes": "Hépatiques et anthocérotes",
    "Gasteropodes": "Gastéropodes",
    "Crustaces": "Crustacés",
    "Annelides": "Annélides",
    "Chlorophytes et Charophytes": "Chlorophytes et charophytes",
}

COLONNES_ESPECES = [
    "source",
    "code_insee",
    "commune",
    "cd_ref",
    "groupe",
    "nom_commun",
    "nom_scientifique",
    "nom_scientifique_complet",
    "espece",
    "nom_affiche",
    "nb_observations",
    "annee_derniere_obs",
]


def en_entier(serie: pd.Series) -> pd.Series:
    """Convertit un texte comme « 109 341 » en entier."""
    return serie.astype(str).str.replace(r"[^0-9]", "", regex=True).astype("int64")


def supprimer_doublons(brut: pd.DataFrame) -> pd.DataFrame:
    """Retire les lignes identiques : un taxon parfois affiché deux fois sur la même page."""
    return brut.drop_duplicates().reset_index(drop=True)


def nom_espece(nom_scientifique: pd.Series) -> pd.Series:
    """Genre + espèce du nom latin ; vide si le nom n'a qu'un mot."""
    mots = nom_scientifique.str.split()
    espece = mots.str[:2].str.join(" ")
    return espece.where(mots.str.len().fillna(0) >= 2, pd.NA)


def nettoyer_especes(brut: pd.DataFrame, communes: dict[str, str]) -> pd.DataFrame:
    """Une ligne par taxon et par page : nombres, accents, nom d'espèce, nom de commune."""
    df = supprimer_doublons(brut)
    df["nb_observations"] = en_entier(df["nb_observations"])
    df["annee_derniere_obs"] = en_entier(df["annee_derniere_obs"])
    df["cd_ref"] = df["cd_ref"].astype("int64")
    df["nom_commun"] = df["nom_commun"].replace("-", pd.NA)
    df["nom_affiche"] = df["nom_commun"].fillna(df["nom_scientifique"])
    df["groupe"] = df["groupe"].replace(ACCENTS)
    df["espece"] = nom_espece(df["nom_scientifique"])
    df["commune"] = df["code_insee"].map(communes)
    df = df[COLONNES_ESPECES].sort_values(
        ["source", "code_insee", "nb_observations"], ascending=[True, True, False]
    )
    return df.reset_index(drop=True)


def garder(insee: pd.DataFrame, nom: str, masque: pd.Series) -> pd.Series:
    """Une mesure INSEE, en vérifiant qu'il y a exactement une valeur par commune."""
    sous = insee[masque]
    if not sous["code_insee"].is_unique or len(sous) != insee["code_insee"].nunique():
        raise ValueError(f"mesure INSEE « {nom} » : {len(sous)} valeurs au lieu d'une par commune")
    return sous.set_index("code_insee")["valeur"].rename(nom)


def preparer_insee(brut: pd.DataFrame) -> pd.DataFrame:
    """Passe d'une ligne par mesure à une ligne par commune, avec 10 indicateurs."""
    df = brut.copy()
    df["code_insee"] = df["GEO"].str.split("-").str[-1]
    if not (df["code_insee"] == df["code_insee_demande"].astype(str)).all():
        raise ValueError("l'INSEE a renvoyé une commune différente de celle demandée")
    df["TIME_PERIOD"] = df["TIME_PERIOD"].astype(str)

    pop = df["jeu"] == "DS_POPULATIONS_REFERENCE"
    rp = df["jeu"] == "DS_RP_SERIE_HISTORIQUE"
    rp = rp & (df["TIME_PERIOD"] == df.loc[rp, "TIME_PERIOD"].max())  # dernier recensement
    tour = (df["jeu"] == "DS_TOUR_CAP") & (df["UNIT_LOC_RANKING"] == "_T") & (df["L_STAY"] == "_T")
    hotel, camping, autre = (
        df["ACTIVITY"] == "I551",
        df["ACTIVITY"] == "I553",
        df["ACTIVITY"] == "I552",
    )
    mesure, logement = df["TOUR_MEASURE"], df["RP_MEASURE"] == "DWELLINGS"

    insee = pd.concat(
        [
            garder(df, "population", pop & (df["POPREF_MEASURE"] == "PMUN")),
            garder(df, "superficie_km2", rp & (df["RP_MEASURE"] == "SUP")),
            garder(df, "logements", rp & logement & (df["OCS"] == "_T")),
            garder(df, "residences_secondaires", rp & logement & (df["OCS"] == "DW_SEC_DW_OCC")),
            garder(df, "nb_hotels", tour & hotel & (mesure == "UNIT_LOC")),
            garder(df, "chambres_hotels", tour & hotel & (mesure == "PLACE")),
            garder(df, "nb_campings", tour & camping & (mesure == "UNIT_LOC")),
            garder(df, "emplacements_campings", tour & camping & (mesure == "PLACE")),
            garder(df, "nb_autres_hebergements", tour & autre & (mesure == "UNIT_LOC")),
            garder(df, "lits_autres_hebergements", tour & autre & (mesure == "BEDPLACE")),
        ],
        axis=1,
    ).reset_index()

    for col in insee.columns.drop(["code_insee", "superficie_km2"]):
        insee[col] = insee[col].round().astype("int64")
    return insee


def compteurs_pages(totaux: pd.DataFrame) -> pd.DataFrame:
    """Compteurs affichés en haut des pages : une ligne par commune."""
    t = totaux.copy()
    for col in ["observations_affiche", "espèces_affiche", "observateurs_affiche"]:
        t[col] = t[col].fillna("0")
    atlas = t[t["source"] == "atlas"]
    onm = t[t["source"] == "onm"]
    atlas = pd.DataFrame(
        {
            "code_insee": atlas["code_insee"],
            "taxons_affiches_atlas": en_entier(atlas["espèces_affiche"]),
            "nb_observateurs": en_entier(atlas["observateurs_affiche"]),
        }
    )
    onm = pd.DataFrame(
        {
            "code_insee": onm["code_insee"],
            "obs_mammiferes_onm": en_entier(onm["observations_affiche"]),
            "taxons_mammiferes_onm": en_entier(onm["espèces_affiche"]),
        }
    )
    return atlas.merge(onm, on="code_insee", how="outer", validate="one_to_one")


def comptages_atlas(especes: pd.DataFrame) -> pd.DataFrame:
    """Comptages recalculés à partir des espèces de l'atlas."""
    a = especes[especes["source"] == "atlas"]
    return pd.DataFrame(
        {
            "nb_taxons": a.groupby("code_insee")["cd_ref"].nunique(),
            "nb_especes": a.groupby("code_insee")["espece"].nunique(),
            "nb_observations": a.groupby("code_insee")["nb_observations"].sum(),
            "nb_especes_mammiferes": a[a["groupe"] == "Mammifères"]
            .groupby("code_insee")["espece"]
            .nunique(),
            "nb_especes_oiseaux": a[a["groupe"] == "Oiseaux"]
            .groupby("code_insee")["espece"]
            .nunique(),
        }
    ).reset_index()


def construire_communes(
    especes: pd.DataFrame, totaux: pd.DataFrame, insee: pd.DataFrame, communes: dict[str, str]
) -> pd.DataFrame:
    """Une ligne par commune : compteurs des pages, comptages recalculés et données INSEE."""
    table = pd.DataFrame({"code_insee": list(communes), "commune": list(communes.values())})
    for morceau in [compteurs_pages(totaux), comptages_atlas(especes), insee]:
        table = table.merge(morceau, on="code_insee", how="left", validate="one_to_one")
    return table
