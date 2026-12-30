"""Listes d'espèces repères, choisies d'après les guides naturalistes des Alpes du Nord."""

# Faune de haute montagne : vit au-dessus de la forêt, sensible au dérangement
HAUTE_MONTAGNE = {
    "Capra ibex": "Bouquetin des Alpes",
    "Rupicapra rupicapra": "Chamois",
    "Marmota marmota": "Marmotte des Alpes",
    "Lepus timidus": "Lièvre variable",
    "Mustela erminea": "Hermine",
    "Lagopus muta": "Lagopède alpin",
    "Lyrurus tetrix": "Tétras-lyre",
    "Aquila chrysaetos": "Aigle royal",
    "Gypaetus barbatus": "Gypaète barbu",
    "Prunella collaris": "Accenteur alpin",
    "Montifringilla nivalis": "Niverolle alpine",
    "Tichodroma muraria": "Tichodrome échelette",
}

# Faune des villages : vit près des maisons et profite de l'homme
VILLAGES = {
    "Passer domesticus": "Moineau domestique",
    "Columba livia": "Pigeon biset",
    "Streptopelia decaocto": "Tourterelle turque",
    "Delichon urbicum": "Hirondelle de fenêtre",
    "Hirundo rustica": "Hirondelle rustique",
    "Apus apus": "Martinet noir",
    "Sturnus vulgaris": "Étourneau sansonnet",
    "Pica pica": "Pie bavarde",
    "Coloeus monedula": "Choucas des tours",
    "Rattus norvegicus": "Rat surmulot",
    "Mus musculus": "Souris grise",
    "Martes foina": "Fouine",
}

# Plantes exotiques envahissantes, arrivées avec les activités humaines
ENVAHISSANTES = {
    "Reynoutria japonica": "Renouée du Japon",
    "Reynoutria sachalinensis": "Renouée de Sakhaline",
    "Impatiens glandulifera": "Balsamine de l'Himalaya",
    "Impatiens parviflora": "Balsamine à petites fleurs",
    "Solidago canadensis": "Solidage du Canada",
    "Solidago gigantea": "Solidage géant",
    "Buddleja davidii": "Buddleia (arbre aux papillons)",
    "Robinia pseudoacacia": "Robinier faux-acacia",
    "Ailanthus altissima": "Ailante",
    "Ambrosia artemisiifolia": "Ambroisie à feuilles d'armoise",
    "Erigeron canadensis": "Vergerette du Canada",
    "Erigeron annuus": "Vergerette annuelle",
    "Heracleum mantegazzianum": "Berce du Caucase",
    "Senecio inaequidens": "Séneçon du Cap",
    "Prunus laurocerasus": "Laurier-cerise",
    "Parthenocissus inserta": "Vigne-vierge commune",
    "Galinsoga quadriradiata": "Galinsoga cilié",
}

# Plantes des lieux piétinés : chemins, bords de route, abords des habitations
PIETINEES = {
    "Plantago major": "Plantain majeur",
    "Poa annua": "Pâturin annuel",
    "Polygonum aviculare": "Renouée des oiseaux",
    "Lolium perenne": "Ray-grass anglais",
    "Capsella bursa-pastoris": "Bourse-à-pasteur",
    "Matricaria discoidea": "Matricaire odorante",
    "Sagina procumbens": "Sagine couchée",
    "Chenopodium album": "Chénopode blanc",
    "Senecio vulgaris": "Séneçon commun",
    "Urtica dioica": "Grande ortie",
    "Stellaria media": "Mouron des oiseaux",
    "Trifolium repens": "Trèfle blanc",
    "Artemisia vulgaris": "Armoise commune",
    "Rumex obtusifolius": "Patience à feuilles obtuses",
    "Convolvulus arvensis": "Liseron des champs",
}

# Plantes de haute montagne : pelouses alpines, éboulis, bords des glaciers
PLANTES_MONTAGNE = {
    "Ranunculus glacialis": "Renoncule des glaciers",
    "Silene acaulis": "Silène acaule",
    "Saxifraga oppositifolia": "Saxifrage à feuilles opposées",
    "Androsace alpina": "Androsace des Alpes",
    "Linaria alpina": "Linaire des Alpes",
    "Soldanella alpina": "Soldanelle des Alpes",
    "Dryas octopetala": "Dryade à huit pétales",
    "Salix herbacea": "Saule herbacé",
    "Geum reptans": "Benoîte rampante",
    "Gentiana nivalis": "Gentiane des neiges",
    "Saxifraga bryoides": "Saxifrage faux-bryum",
    "Leontopodium nivale": "Édelweiss",
    "Achillea nana": "Achillée naine",
    "Pulsatilla vernalis": "Pulsatille printanière",
    "Primula hirsuta": "Primevère hérissée",
    "Campanula cenisia": "Campanule du mont Cenis",
    "Doronicum grandiflorum": "Doronic à grandes fleurs",
}

# Grands mammifères suivis dans l'onglet des espèces emblématiques
GRANDE_FAUNE = {
    "Rupicapra rupicapra": "Chamois",
    "Capra ibex": "Bouquetin des Alpes",
    "Cervus elaphus": "Cerf élaphe",
    "Capreolus capreolus": "Chevreuil",
    "Sus scrofa": "Sanglier",
    "Marmota marmota": "Marmotte des Alpes",
    "Lepus timidus": "Lièvre variable",
    "Canis lupus": "Loup gris",
    "Lynx lynx": "Lynx boréal",
    "Lutra lutra": "Loutre d'Europe",
    "Castor fiber": "Castor d'Eurasie",
}

# Plantes emblématiques des Alpes
FLORE_EMBLEMATIQUE = {
    "Larix decidua": "Mélèze d'Europe",
    "Pinus cembra": "Pin cembro (arolle)",
    "Rhododendron ferrugineum": "Rhododendron ferrugineux",
    "Arnica montana": "Arnica des montagnes",
    "Lilium martagon": "Lis martagon",
    "Gentiana lutea": "Gentiane jaune",
    "Gentiana acaulis": "Gentiane acaule",
    "Artemisia umbelliformis": "Génépi blanc",
    "Ranunculus glacialis": "Renoncule des glaciers",
    "Silene acaulis": "Silène acaule",
    "Leontopodium nivale": "Édelweiss",
    "Cypripedium calceolus": "Sabot-de-Vénus",
}
