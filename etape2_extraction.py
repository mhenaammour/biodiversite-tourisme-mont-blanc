# Étape 2 : extrait avec BeautifulSoup les champs des pages enregistrées, sans les modifier.
import json

import pandas as pd
from bs4 import BeautifulSoup

import config


# Lit une page commune (atlas ou observatoire) : compteurs affichés et liste des espèces
def extraire_page_commune(chemin_html, source, code):
    html = chemin_html.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "lxml")

    # Titre et compteurs en haut de la page
    titre = soup.find("h4").get_text(strip=True)
    totaux = {"source": source, "code_insee": code, "titre_page": titre}
    for bloc in soup.find_all("div", class_="col-sm"):
        nombre = bloc.find("strong")
        if nombre is None:
            continue
        texte = bloc.get_text(" ", strip=True)
        for mot in ["observations", "espèces", "observateurs"]:
            if mot in texte:
                totaux[mot + "_affiche"] = nombre.get_text(strip=True)

    # Une ligne par espèce listée
    especes = []
    for item in soup.find_all("li", id="taxonListItem"):
        gras = item.find_all("strong")
        nom_sci = item.find("span", id="name")
        especes.append({
            "source": source,
            "code_insee": code,
            "cd_ref": item.get("cdref"),
            "groupe": item.find("span", class_="d-none").get_text(strip=True),
            "nom_commun": gras[0].get_text(strip=True) if len(gras) > 0 else None,
            "nom_scientifique_complet": nom_sci.get_text(" ", strip=True) if nom_sci else None,
            "nom_scientifique": nom_sci.find("i").get_text(strip=True) if nom_sci and nom_sci.find("i") else None,
            "nb_observations": gras[1].get_text(strip=True) if len(gras) > 1 else None,
            "annee_derniere_obs": gras[2].get_text(strip=True) if len(gras) > 2 else None,
        })
    return especes, totaux


# Transforme une réponse JSON de l'INSEE en une ligne par mesure
def extraire_json_insee(chemin_json, jeu, code):
    contenu = json.loads(chemin_json.read_text(encoding="utf-8"))
    lignes = []
    for obs in contenu.get("observations", []):
        ligne = {"jeu": jeu, "code_insee_demande": code}
        ligne.update(obs["dimensions"])
        ligne["valeur"] = obs["measures"]["OBS_VALUE_NIVEAU"]["value"]
        lignes.append(ligne)
    return lignes


# Extrait tous les fichiers bruts et écrit les trois tableaux dans donnees/extrait/
def main():
    toutes_especes, tous_totaux, tout_insee = [], [], []

    for code in config.COMMUNES:
        # Pages HTML de l'atlas et de l'observatoire
        for source in ["atlas", "onm"]:
            fichier = config.DOSSIER_BRUT / source / ("commune_" + code + ".html")
            if not fichier.exists():
                print("  fichier absent (collecte échouée ?) :", fichier.name, source)
                continue
            especes, totaux = extraire_page_commune(fichier, source, code)
            toutes_especes.extend(especes)
            tous_totaux.append(totaux)
            print("  ", source, code, ":", len(especes), "espèces extraites")

        # Fichiers JSON de l'INSEE
        for jeu in config.JEUX_INSEE:
            fichier = config.DOSSIER_BRUT / "insee" / (jeu + "_" + code + ".json")
            if not fichier.exists():
                print("  fichier absent (collecte échouée ?) :", fichier.name)
                continue
            tout_insee.extend(extraire_json_insee(fichier, jeu, code))

    # Enregistrement (texte gardé tel quel pour les pages web)
    config.DOSSIER_EXTRAIT.mkdir(parents=True, exist_ok=True)
    especes = pd.DataFrame(toutes_especes, dtype=str)
    totaux = pd.DataFrame(tous_totaux, dtype=str)
    insee = pd.DataFrame(tout_insee)

    especes.to_csv(config.DOSSIER_EXTRAIT / "especes_brutes.csv", index=False, encoding="utf-8")
    totaux.to_csv(config.DOSSIER_EXTRAIT / "totaux_pages_bruts.csv", index=False, encoding="utf-8")
    insee.to_csv(config.DOSSIER_EXTRAIT / "insee_brut.csv", index=False, encoding="utf-8")

    print("\nExtraction terminée :")
    print("  especes_brutes.csv     :", len(especes), "lignes")
    print("  totaux_pages_bruts.csv :", len(totaux), "lignes")
    print("  insee_brut.csv         :", len(insee), "lignes")


if __name__ == "__main__":
    main()
