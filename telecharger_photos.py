# Télécharge sur Wikimedia Commons les photos libres des espèces citées, avec auteur et licence.
import csv
import re
import sys
import time
from pathlib import Path

import httpx

DOSSIER = Path(__file__).parent / "figures" / "photos"
API_WIKIPEDIA = "https://fr.wikipedia.org/w/api.php"
API_COMMONS = "https://commons.wikimedia.org/w/api.php"
EN_TETES = {"User-Agent": "ProjetEtudiant-M2SID-AMU/1.0 (https://www.univ-amu.fr; projet universitaire, usage pedagogique) httpx"}
PAUSE = 1.0
LARGEUR = 960

# Espèces : nom scientifique et titres d'articles Wikipédia à essayer
ESPECES = [
    # animaux de haute montagne
    ("Capra ibex", ["Bouquetin des Alpes", "Capra ibex"]),
    ("Rupicapra rupicapra", ["Chamois", "Rupicapra rupicapra"]),
    ("Marmota marmota", ["Marmotte des Alpes", "Marmota marmota"]),
    ("Lagopus muta", ["Lagopède alpin", "Lagopus muta"]),
    ("Lyrurus tetrix", ["Tétras lyre", "Lyrurus tetrix"]),
    ("Montifringilla nivalis", ["Niverolle alpine", "Montifringilla nivalis"]),
    # animaux des villages
    ("Passer domesticus", ["Moineau domestique", "Passer domesticus"]),
    ("Delichon urbicum", ["Hirondelle de fenêtre", "Delichon urbicum"]),
    ("Sturnus vulgaris", ["Étourneau sansonnet", "Sturnus vulgaris"]),
    # plantes exotiques envahissantes
    ("Reynoutria japonica", ["Renouée du Japon", "Reynoutria japonica"]),
    ("Impatiens glandulifera", ["Balsamine de l'Himalaya", "Impatiens glandulifera"]),
    ("Buddleja davidii", ["Buddleja davidii", "Arbre aux papillons"]),
    ("Solidago gigantea", ["Solidage géant", "Solidago gigantea"]),
    # plante des lieux piétinés
    ("Plantago major", ["Plantain majeur", "Plantago major"]),
    # plantes de haute montagne
    ("Silene acaulis", ["Silène acaule", "Silene acaulis"]),
    ("Soldanella alpina", ["Soldanelle des Alpes", "Soldanella alpina"]),
    ("Ranunculus glacialis", ["Renoncule des glaciers", "Ranunculus glacialis"]),
    # espèces emblématiques
    ("Leontopodium nivale", ["Edelweiss", "Leontopodium nivale subsp. alpinum", "Leontopodium alpinum"]),
    ("Cypripedium calceolus", ["Sabot de Vénus", "Cypripedium calceolus"]),
    ("Canis lupus", ["Loup gris", "Canis lupus"]),
    ("Lynx lynx", ["Lynx boréal", "Lynx lynx"]),
    ("Castor fiber", ["Castor d'Eurasie", "Castor fiber"]),
]


# Renvoie le JSON de la réponse, ou {} si la réponse n'est pas exploitable
def lire_json(reponse):
    if reponse.status_code // 100 != 2 or "json" not in reponse.headers.get("content-type", ""):
        print(f"  réponse inattendue : code {reponse.status_code} - {reponse.text[:200]!r}")
        return {}
    return reponse.json()


# Mots qui signalent un dessin ou une carte plutôt qu'une photo
MOTS_A_EVITER = ("illustration", "köhler", "kohler", "thomé", "drawing", "map", "carte",
                 "distribution", "range", "planche")


# Vrai si le fichier ressemble à une photo (JPEG, pas un dessin ni une carte)
def est_une_photo(fichier):
    nom = fichier.lower()
    return nom.endswith((".jpg", ".jpeg")) and not any(mot in nom for mot in MOTS_A_EVITER)


# Liste les fichiers affichés dans un article Wikipédia
def images_de_l_article(client, titre):
    params = {"action": "query", "format": "json", "titles": titre, "redirects": 1,
              "prop": "images", "imlimit": 50}
    reponse = client.get(API_WIKIPEDIA, params=params)
    fichiers = []
    for page in lire_json(reponse).get("query", {}).get("pages", {}).values():
        for image in page.get("images", []):
            fichiers.append(image["title"].split(":", 1)[1])
    return fichiers


# Enlève les balises HTML d'un texte
def sans_html(texte):
    texte = re.sub(r"<[^>]+>", "", texte or "")
    return re.sub(r"\s+", " ", texte).strip()


# Nom du fichier de la photo principale d'un article Wikipédia
def photo_principale(client, titre):
    params = {"action": "query", "format": "json", "titles": titre, "redirects": 1,
              "prop": "pageimages", "piprop": "name", "pilicense": "free"}
    reponse = client.get(API_WIKIPEDIA, params=params)
    for page in lire_json(reponse).get("query", {}).get("pages", {}).values():
        if "pageimage" in page:
            return page["pageimage"]
    return None


# Cherche une photo directement sur Wikimedia Commons
def recherche_commons(client, nom_scientifique):
    params = {"action": "query", "format": "json", "list": "search", "srnamespace": 6,
              "srsearch": f'"{nom_scientifique}" filetype:bitmap', "srlimit": 5}
    reponse = client.get(API_COMMONS, params=params)
    for resultat in lire_json(reponse).get("query", {}).get("search", []):
        titre = resultat["title"].replace("File:", "").replace("Fichier:", "")
        if est_une_photo(titre):
            return titre
    return None


# Récupère l'adresse de la vignette, l'auteur et la licence d'un fichier Commons
def infos_fichier(client, fichier):
    params = {"action": "query", "format": "json", "titles": "File:" + fichier,
              "prop": "imageinfo", "iiprop": "url|extmetadata|mime", "iiurlwidth": LARGEUR}
    reponse = client.get(API_COMMONS, params=params)
    for page in lire_json(reponse).get("query", {}).get("pages", {}).values():
        if "imageinfo" in page:
            info = page["imageinfo"][0]
            meta = info.get("extmetadata", {})
            return {
                "mime": info.get("mime", ""),
                "vignette": info.get("thumburl") or info.get("url"),
                "page": info.get("descriptionurl", ""),
                "auteur": sans_html(meta.get("Artist", {}).get("value", "")),
                "licence": sans_html(meta.get("LicenseShortName", {}).get("value", "")),
            }
    return None


# Trouve, télécharge et enregistre la photo d'une espèce
def une_espece(client, nom, titres):
    fichier = None
    for titre in titres:
        fichier = photo_principale(client, titre)
        time.sleep(PAUSE)
        if fichier:
            break
    if fichier and not est_une_photo(fichier):
        photos = [f for f in images_de_l_article(client, titre) if est_une_photo(f)]
        time.sleep(PAUSE)
        fichier = photos[0] if photos else None
    if not fichier:
        fichier = recherche_commons(client, nom)
        time.sleep(PAUSE)
    if not fichier:
        print(f"{nom:28s} aucune photo trouvée")
        return None
    info = infos_fichier(client, fichier)
    time.sleep(PAUSE)
    if not info or not info["vignette"]:
        print(f"{nom:28s} pas d'informations pour {fichier}")
        return None
    image = client.get(info["vignette"])
    time.sleep(PAUSE)
    if image.status_code // 100 != 2:
        print(f"{nom:28s} code {image.status_code}")
        return None
    sortie = DOSSIER / (nom.replace(" ", "_") + ".jpg")
    sortie.write_bytes(image.content)
    print(f"{nom:28s} {len(image.content) // 1024:4d} Ko  {info['licence']}  {info['auteur'][:40]}")
    return {"espece": nom, "fichier_commons": fichier, "auteur": info["auteur"],
            "licence": info["licence"], "page": info["page"]}


# Télécharge toutes les photos et écrit le fichier des crédits
def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    DOSSIER.mkdir(parents=True, exist_ok=True)
    lignes = []
    with httpx.Client(headers=EN_TETES, timeout=30, follow_redirects=True) as client:
        for nom, titres in ESPECES:
            try:
                ligne = une_espece(client, nom, titres)
            except httpx.HTTPError as erreur:
                print(f"{nom:28s} erreur réseau : {erreur}")
                ligne = None
            if ligne:
                lignes.append(ligne)

    with open(DOSSIER / "credits_photos.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=["espece", "fichier_commons", "auteur", "licence", "page"])
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(f"{len(lignes)} photos sur {len(ESPECES)} espèces -> {DOSSIER}")


if __name__ == "__main__":
    main()
