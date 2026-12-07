# Étape 3 : nettoie les tableaux extraits et réunit les trois sources par le code INSEE.
import pandas as pd

import config

# Noms de groupes écrits sans accent par les sites
ACCENTS = {
    "Mammiferes": "Mammifères", "Pteridophytes": "Ptéridophytes",
    "Hepatiques et Anthocerotes": "Hépatiques et anthocérotes",
    "Gasteropodes": "Gastéropodes", "Crustaces": "Crustacés",
    "Annelides": "Annélides", "Chlorophytes et Charophytes": "Chlorophytes et charophytes",
}

bilan = []


# Note le nombre de lignes avant et après une étape
def noter(jeu, etape, avant, apres, commentaire=""):
    bilan.append({"jeu": jeu, "etape": etape, "lignes_avant": avant, "lignes_apres": apres,
                  "lignes_perdues": avant - apres, "commentaire": commentaire})
    print("  [" + jeu + "]", etape, ":", avant, "->", apres)


# Convertit un texte comme "109 341" en entier
def en_entier(serie):
    return serie.str.replace(r"[^0-9]", "", regex=True).astype(int)


# Jeu 2 : une ligne par espèce observée dans une commune
def nettoyer_especes():
    print("JEU 2 - taxons par commune")
    df = pd.read_csv(config.DOSSIER_EXTRAIT / "especes_brutes.csv", dtype=str)
    noter("especes", "0. lignes extraites des pages", len(df), len(df))

    # Doublons
    avant = len(df)
    df = df.drop_duplicates()
    noter("especes", "1. suppression des doublons exacts", avant, len(df),
          "taxon affiché deux fois sur la même page")
    assert not df.duplicated(["source", "code_insee", "cd_ref"]).any()

    # Textes convertis en nombres
    df["nb_observations"] = en_entier(df["nb_observations"])
    df["annee_derniere_obs"] = en_entier(df["annee_derniere_obs"])
    df["cd_ref"] = df["cd_ref"].astype(int)

    # Nom français absent "-" laissé vide, nom latin utilisé pour l'afichage
    df["nom_commun"] = df["nom_commun"].replace("-", pd.NA)
    df["nom_affiche"] = df["nom_commun"].fillna(df["nom_scientifique"])

    # Accents des groupes
    df["groupe"] = df["groupe"].replace(ACCENTS)

    # Espèce = genre + espèce du nom latin (vide si le nom n'a qu'un mots)
    mots = df["nom_scientifique"].str.split()
    df["espece"] = mots.str[:2].str.join(" ")
    df.loc[mots.str.len().fillna(0) < 2, "espece"] = pd.NA

    # Nom officiel de la commune
    df["commune"] = df["code_insee"].map(config.COMMUNES)

    colonnes = ["source", "code_insee", "commune", "cd_ref", "groupe", "nom_commun",
                "nom_scientifique", "nom_scientifique_complet", "espece", "nom_affiche",
                "nb_observations", "annee_derniere_obs"]
    df = df[colonnes].sort_values(["source", "code_insee", "nb_observations"],
                                  ascending=[True, True, False])
    noter("especes", "2. jeu final (aucune ligne supprimée pour valeur manquante)", len(df), len(df),
          str(int(df["nom_commun"].isna().sum())) + " noms français manquants gardés en NaN")
    return df


# Données INSEE : passage d'une ligne par mesure à une ligne par commune
def preparer_insee():
    print("INSEE - une ligne par commune")
    df = pd.read_csv(config.DOSSIER_EXTRAIT / "insee_brut.csv", dtype={"UNIT_LOC_RANKING": str})
    noter("insee", "0. lignes renvoyées par l'API", len(df), len(df))

    df["code_insee"] = df["GEO"].str.split("-").str[-1]
    assert (df["code_insee"] == df["code_insee_demande"].astype(str)).all()

    # Garde une mesure en vérifiant qu'il y a une valeur par commune
    def garder(nom, masque):
        sous = df[masque]
        assert sous["code_insee"].is_unique and len(sous) == 8, nom
        return sous.set_index("code_insee")["valeur"].rename(nom)

    pop = df["jeu"] == "DS_POPULATIONS_REFERENCE"
    rp = (df["jeu"] == "DS_RP_SERIE_HISTORIQUE") & (df["TIME_PERIOD"] == 2023)
    tour = (df["jeu"] == "DS_TOUR_CAP") & (df["UNIT_LOC_RANKING"] == "_T") & (df["L_STAY"] == "_T")
    hotel, camping, autre = df["ACTIVITY"] == "I551", df["ACTIVITY"] == "I553", df["ACTIVITY"] == "I552"
    mesure = df["TOUR_MEASURE"]

    insee = pd.concat([
        garder("population", pop & (df["POPREF_MEASURE"] == "PMUN")),
        garder("superficie_km2", rp & (df["RP_MEASURE"] == "SUP")),
        garder("logements", rp & (df["RP_MEASURE"] == "DWELLINGS") & (df["OCS"] == "_T")),
        garder("residences_secondaires", rp & (df["RP_MEASURE"] == "DWELLINGS") & (df["OCS"] == "DW_SEC_DW_OCC")),
        garder("nb_hotels", tour & hotel & (mesure == "UNIT_LOC")),
        garder("chambres_hotels", tour & hotel & (mesure == "PLACE")),
        garder("nb_campings", tour & camping & (mesure == "UNIT_LOC")),
        garder("emplacements_campings", tour & camping & (mesure == "PLACE")),
        garder("nb_autres_hebergements", tour & autre & (mesure == "UNIT_LOC")),
        garder("lits_autres_hebergements", tour & autre & (mesure == "BEDPLACE")),
    ], axis=1).reset_index()

    for col in insee.columns.drop(["code_insee", "superficie_km2"]):
        insee[col] = insee[col].round().astype(int)
    noter("insee", "1. 10 indicateurs, une ligne par commune", len(df), len(insee))
    return insee


# Jeu 1 : une ligne par commune, avec les trois sources réunies
def construire_communes(especes, insee):
    print("JEU 1 - communes")
    totaux = pd.read_csv(config.DOSSIER_EXTRAIT / "totaux_pages_bruts.csv", dtype=str)
    for col in ["observations_affiche", "espèces_affiche", "observateurs_affiche"]:
        totaux[col] = en_entier(totaux[col])

    # Compteurs affichés par les sites
    atlas = totaux[totaux["source"] == "atlas"][["code_insee", "espèces_affiche", "observateurs_affiche"]]
    atlas.columns = ["code_insee", "taxons_affiches_atlas", "nb_observateurs"]
    onm = totaux[totaux["source"] == "onm"][["code_insee", "observations_affiche", "espèces_affiche"]]
    onm.columns = ["code_insee", "obs_mammiferes_onm", "taxons_mammiferes_onm"]

    # Comptages recalculés à partir du jeu 2
    a = especes[especes["source"] == "atlas"]
    recalcul = pd.DataFrame({
        "nb_taxons": a.groupby("code_insee")["cd_ref"].nunique(),
        "nb_especes": a.groupby("code_insee")["espece"].nunique(),
        "nb_observations": a.groupby("code_insee")["nb_observations"].sum(),
        "nb_especes_mammiferes": a[a["groupe"] == "Mammifères"].groupby("code_insee")["espece"].nunique(),
        "nb_especes_oiseaux": a[a["groupe"] == "Oiseaux"].groupby("code_insee")["espece"].nunique(),
    }).reset_index()

    # Jointures contrôlées sur le code INSEE
    communes = pd.DataFrame({"code_insee": list(config.COMMUNES), "commune": list(config.COMMUNES.values())})
    for nom, table in [("atlas (compteurs)", atlas), ("atlas (recalcul)", recalcul),
                       ("observatoire mammifères", onm), ("INSEE", insee)]:
        avant = len(communes)
        communes = communes.merge(table, on="code_insee", how="left", validate="one_to_one")
        noter("communes", "jointure avec " + nom, avant, len(communes))
    assert len(communes) == 8 and not communes.isna().any().any()

    # Variables calculées (lits touristiques selon la convention de l'INSEE)
    c = communes
    c["densite_hab_km2"] = (c["population"] / c["superficie_km2"]).round(1)
    c["part_residences_secondaires_pct"] = (100 * c["residences_secondaires"] / c["logements"]).round(1)
    c["lits_touristiques"] = (2 * c["chambres_hotels"] + 3 * c["emplacements_campings"]
                              + c["lits_autres_hebergements"] + 5 * c["residences_secondaires"])
    c["taux_fonction_touristique"] = (100 * c["lits_touristiques"] / c["population"]).round(0)
    return c


# Lance le nettoyage et écrit les deux jeux finaux et le bilan dans donnees/final/
def main():
    config.DOSSIER_FINAL.mkdir(parents=True, exist_ok=True)
    especes = nettoyer_especes()
    insee = preparer_insee()
    communes = construire_communes(especes, insee)

    especes.to_csv(config.DOSSIER_FINAL / "especes_par_commune.csv", index=False, encoding="utf-8")
    communes.to_csv(config.DOSSIER_FINAL / "communes.csv", index=False, encoding="utf-8")
    pd.DataFrame(bilan).to_csv(config.DOSSIER_FINAL / "bilan_nettoyage.csv", index=False, encoding="utf-8")
    print("\nNettoyage terminé :")
    print("  especes_par_commune.csv :", len(especes), "lignes,", especes.shape[1], "colonnes")
    print("  communes.csv            :", len(communes), "lignes,", communes.shape[1], "colonnes")


if __name__ == "__main__":
    main()
