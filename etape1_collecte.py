# Étape 1 : télécharge les pages des 3 sources, les enregistre telles quelles et tient un journal.
import csv
import time
from datetime import datetime
from urllib import robotparser

import httpx

import config


# Vérifie dans robots.txt que la page peut être téléchargée
def autorise_par_robots(client, url):
    racine = url.split("/")[0] + "//" + url.split("/")[2]
    try:
        reponse = client.get(racine + "/robots.txt")
        if reponse.status_code != 200:
            print("   (pas de robots.txt lisible sur", racine, "- code", reponse.status_code, ")")
            return True
        regles = robotparser.RobotFileParser()
        regles.parse(reponse.text.splitlines())
        return regles.can_fetch(config.EN_TETES["User-Agent"], url)
    except httpx.HTTPError as erreur:
        print("   (robots.txt inaccessible :", erreur, ")")
        return True


# Télécharge une page, l'enregistre si le code HTTP commence par 2 et note le résultat
def telecharger(client, source, code, url, fichier, journal):
    ligne = {
        "source": source, "code_insee": code, "commune": config.COMMUNES[code],
        "url": url, "date_collecte": datetime.now().isoformat(timespec="seconds"),
        "status_code": None, "taille_octets": 0, "fichier": "", "erreur": "",
    }
    try:
        reponse = client.get(url)
        ligne["status_code"] = reponse.status_code
        if str(reponse.status_code).startswith("2"):
            fichier.parent.mkdir(parents=True, exist_ok=True)
            fichier.write_bytes(reponse.content)
            ligne["taille_octets"] = len(reponse.content)
            ligne["fichier"] = str(fichier.relative_to(config.RACINE)).replace("\\", "/")
        else:
            ligne["erreur"] = "code HTTP " + str(reponse.status_code)
    except httpx.HTTPError as erreur:
        ligne["erreur"] = type(erreur).__name__ + " : " + str(erreur)

    print("  ", source, code, "->", ligne["status_code"], ligne["taille_octets"], "octets", ligne["erreur"])
    journal.append(ligne)
    time.sleep(config.PAUSE_SECONDES)


# Collecte les 40 pages puis écrit le journal de collecte
def main():
    journal = []

    with httpx.Client(headers=config.EN_TETES, follow_redirects=True, timeout=180) as client:

        # Source 1 : atlas Biodiv'AURA (HTML)
        print("Source 1 - Biodiv'AURA Atlas")
        ok = autorise_par_robots(client, config.URL_ATLAS.format(code="74056"))
        print("   autorisé par robots.txt :", ok)
        if ok:
            for code in config.COMMUNES:
                telecharger(client, "atlas", code, config.URL_ATLAS.format(code=code),
                            config.DOSSIER_BRUT / "atlas" / ("commune_" + code + ".html"), journal)

        # Source 2 : Observatoire national des mammifères (HTML)
        print("Source 2 - Observatoire National des Mammifères")
        ok = autorise_par_robots(client, config.URL_ONM.format(code="74056"))
        print("   autorisé par robots.txt :", ok)
        if ok:
            for code in config.COMMUNES:
                telecharger(client, "onm", code, config.URL_ONM.format(code=code),
                            config.DOSSIER_BRUT / "onm" / ("commune_" + code + ".html"), journal)

        # Source 3 : API Melodi de l'INSEE (JSON)
        print("Source 3 - INSEE (API Melodi)")
        client.headers["Accept"] = "application/json"
        for jeu in config.JEUX_INSEE:
            for code in config.COMMUNES:
                telecharger(client, "insee_" + jeu, code, config.URL_INSEE.format(jeu=jeu, code=code),
                            config.DOSSIER_BRUT / "insee" / (jeu + "_" + code + ".json"), journal)

    # Journal de collecte
    config.DOSSIER_BRUT.mkdir(parents=True, exist_ok=True)
    with open(config.JOURNAL_COLLECTE, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(journal[0].keys()))
        ecrivain.writeheader()
        ecrivain.writerows(journal)

    reussies = sum(1 for ligne in journal if ligne["fichier"] != "")
    print("\nCollecte terminée :", reussies, "requêtes réussies sur", len(journal))
    print("Journal écrit dans", config.JOURNAL_COLLECTE)


if __name__ == "__main__":
    main()
