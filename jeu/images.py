"""Chargement des images : décor du pack « Debts in the Depths » (Reaktori,
CC0) et sprites d'entités rangés par Clément dans le dossier Sprites/.

Dans le pack, plusieurs images sont rangées côte à côte dans une seule
« planche » (sprite sheet) : variantes d'un même bloc, ou images d'une
animation. On découpe la planche, puis on agrandit chaque morceau.
"""

import re
from pathlib import Path

import pygame

from config import (ECHELLE, ECHELLE_JOUEUR, ECHELLE_ITEMS, ECHELLE_PROJECTILES,
                    ECHELLE_COUTEAUX, ECHELLE_ICONE_COUTEAU, IMAGES_TOURBILLON_MINOTAURE,
                    IMAGES_ESCALIER, IMAGES_CONTACT_MAGE,
                    IMAGES_SCEAU_MAGE, IMAGES_LANCER_MAGE, IMAGES_OS_SQUELETTE, IMAGES_SOUTIEN_MAGE,
                    IMAGES_REGARD_BASILIC, IMAGES_CHARGE_FANTOME, IMAGES_TRANSITION_DRAGON,
                    IMAGES_EXPLOSION_DRAGON2, IMAGES_COLONNE_DRAGON2, HAUTEUR_SYMBOLE)
from jeu.entites.techniques import PLANCHES_TECHNIQUES

# Dossier du pack, trouvé à partir de l'emplacement de CE fichier : le jeu
# marche donc quel que soit le dossier depuis lequel on lance python.
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_ASSETS = RACINE / "DebtsInTheDepthsAssets"   # décor
DOSSIER_MONSTRES = RACINE / "Sprites" / "Monstres"   # un sous-dossier par espèce
# Le dragon : un sous-dossier par phase (Dragon1/, Dragon2/), chargés un par un
# (leurs planches n'ont pas le même nombre d'images d'une phase à l'autre).
DOSSIER_DRAGON = DOSSIER_MONSTRES / "Dragon"
DOSSIER_JOUEUR = RACINE / "Sprites" / "Perssonage jouable"
# Les armures du chevalier : un dossier par armure, mêmes noms de fichiers
# suivis d'un suffixe (MarcheDroite.png, MarcheDroite_Or.png…), et le
# fichier de son couteau (son nom ne suit pas toujours le suffixe).
# nom dans le code : (sous-dossier, suffixe des fichiers, fichier du couteau)
ARMURES = {
    "normale": ("Armure_normale", "", "CouteauAtk.png"),
    "anthracite": ("Armure_Antracite", "_Sombre", "CouteauAtk_Anthracite.png"),
    "doree": ("Armure dorée", "_Or", "CouteauAtk_Or.png"),
}


def cle_armure(armure):
    """Fin des clés d'images propres à une armure : rien pour l'armure
    normale, "_anthracite" ou "_doree" pour les autres. Exemple :
    "couteau_comete" + cle_armure("doree") -> "couteau_comete_doree"."""
    return "" if armure == "normale" else f"_{armure}"


# Images des tirs spéciaux du joueur (voir tirs_speciaux.py) : clé -> (fichier
# de l'armure normale, nombre d'images). Chaque armure a les siennes, aux
# couleurs de sa magie : même nom suivi du suffixe de l'armure
# (Comete_Projectile_Or.png), rangé n'importe où dans son dossier.
IMAGES_TIRS_SPECIAUX = {
    "couteau_comete": ("Comete_Projectile.png", 4),        # 100 × 30, pointe à droite (S + 1)
    "couteau_comete_impact": ("Explosion.png", 10),         # son explosion, 150 × 120
    "couteau_eclair": ("Eclair_Projectile.png", 4),         # pointe à droite (S + 2)
    "couteau_eclair_impact": ("Eclair_Impact.png", 5),      # sa décharge
    "lame_lumiere": ("LameLumiere_Projectile.png", 4),      # 42 × 15 : éventail et couronne (S + 3, S + 4)
    "petit_impact": ("Petit_Impact.png", 5),                # 32 × 32 : impact des lames
}
# Explosion de lumière jouée quand il PASSE à cette armure (5 images,
# centrées sur son corps ; voir Joueur.avancer_transition). L'armure normale
# n'en a pas : on ne revient jamais vers elle.
EXPLOSIONS_ARMURE = {
    "anthracite": "Armure_Antracite/ExplosionArmure_RougeNoir.png",
    "doree": "Armure dorée/ExplosionArmure_Or.png",
}
DOSSIER_ITEMS = RACINE / "Sprites" / "Items"
DOSSIER_DECOR = RACINE / "Sprites" / "Eléments de décorts"   # escaliers et portes
# Côtés d'ouverture des escaliers et des portes (voir niveau/sorties.py) :
# "bas" -> Escalier_OuvertBas.png, etc.
COTES = ("bas", "haut", "gauche", "droite")
# Fichiers des potions selon leur taille : sprPotion<Taille>.png (vie, vertes)
# et sprPotionMana<Taille>.png (mana, bleues).
FICHIERS_POTIONS = {"petite": "Petite", "moyenne": "Moyenne", "grande": "Grosse"}


def agrandir(image, facteur):
    """Image agrandie `facteur` fois (tailles arrondies au pixel).
    transform.scale (et non smoothscale) : pas de lissage, chaque pixel
    devient un carré net, comme il faut en pixel art. Sert partout : planches
    du pack, monstres (à leur échelle), projectiles (à leur taille)."""
    if facteur == 1:
        return image
    return pygame.transform.scale(image, (round(image.get_width() * facteur),
                                          round(image.get_height() * facteur)))


def miroir(images):
    """Les mêmes images retournées de gauche à droite (pour aller à gauche)."""
    return [pygame.transform.flip(image, True, False) for image in images]


def deux_cotes(nom, images):
    """{"<nom>_droite": images, "<nom>_gauche": leur miroir} : pour les planches
    dessinées seulement vers la droite (attaque, lancer, techniques…)."""
    return {f"{nom}_droite": images, f"{nom}_gauche": miroir(images)}


def charger_planche(chemin, largeur_image=None, echelle=ECHELLE, nombre_images=None):
    """Découpe une planche en images, agrandies `echelle` fois (ECHELLE si on
    ne précise rien : c'est un paramètre « par défaut »). Renvoie la liste
    des images.
    On donne SOIT la largeur d'une image (`largeur_image`), SOIT leur nombre
    (`nombre_images`) : la largeur vaut alors largeur de la planche // nombre.
    C'est utile quand la largeur change d'un type à l'autre (attaques au
    contact : minotaure 1 : 41 px, minotaures 2 et 3 : 45 px).
    `chemin` : un chemin relatif est pris dans le pack (DOSSIER_ASSETS)."""
    # convert_alpha() convertit l'image au format de l'écran en gardant la
    # transparence : l'affichage est ensuite beaucoup plus rapide.
    # L'opérateur / de Path assemble des chemins ; si `chemin` est déjà
    # complet (absolu), c'est lui qui est gardé.
    planche = pygame.image.load(DOSSIER_ASSETS / chemin).convert_alpha()
    if largeur_image is None:
        largeur_image = planche.get_width() // nombre_images
    hauteur = planche.get_height()
    return [agrandir(planche.subsurface((i * largeur_image, 0, largeur_image, hauteur)), echelle)
            for i in range(planche.get_width() // largeur_image)]


def chercher(dossier, modele):
    """Les fichiers de Sprites/Monstres/<dossier> (sous-dossiers compris)
    dont le nom suit `modele` (une expression régulière). Renvoie une liste
    de (morceaux, chemin) : `morceaux` = les parties du nom entre
    parenthèses dans le modèle (numéro de type, numéro de rémanence…).

    C'est la recherche commune à tous les chargements de monstres : chacun
    ne donne plus que son modèle de nom.
    re.fullmatch vérifie que TOUT le nom suit le modèle. Dans un modèle :
      (\\d+)  un ou plusieurs chiffres, récupérés ;
      (\\d*)  zéro chiffre ou plus (numéro facultatif : Dragon_mort.png) ;
      (?:_(\\d+))?  « _ » suivi de chiffres, le tout facultatif (le ? final).
    rglob (« recherche récursive ») parcourt aussi les sous-dossiers :
    les slimes sont rangés en Slime/Slime1/Slime1.png, Slime/Slime2/…
    """
    trouves = []
    for chemin in (DOSSIER_MONSTRES / dossier).rglob("*.png"):
        correspondance = re.fullmatch(modele, chemin.name)
        if correspondance:
            trouves.append((correspondance.groups(), chemin))
    return trouves


def charger_monstre(dossier, prefixe, largeur_image):
    """Planches de marche d'une espèce : une par type, dans l'ordre des
    numéros des fichiers (<prefixe>1.png, <prefixe>2.png…).

    Les numéros n'ont pas besoin de se suivre : sprGhost1, sprGhost3 et
    sprGhost4 donnent les types 1, 2 et 3, dans cet ordre. On peut donc
    renommer les fichiers sans toucher au code. sprAtkGost3_2.png ne suit
    pas le modèle (à cause du « _2 ») : ces images-là sont chargées à part.
    Elles restent à la taille d'origine (échelle 1) : chaque monstre
    s'agrandit lui-même selon SON échelle (voir Monstre.__init__)."""
    trouves = sorted((int(numero), chemin)
                     for (numero,), chemin in chercher(dossier, rf"{prefixe}(\d+)\.png"))
    return [charger_planche(chemin, largeur_image, 1) for _, chemin in trouves]


def charger_monstre_par_type(dossier, prefixe, largeur_image):
    """Comme charger_monstre, mais la place dans la liste suit le NUMÉRO du
    fichier : liste[t - 1] = type t, None pour un type qui n'existe pas.
    Pour une espèce dont les types ne se suivent pas : le mage a les types
    1 et 3 (sprMage1.png, sprMage3.png) -> [planche 1, None, planche 3]."""
    trouves = {int(numero): chemin
               for (numero,), chemin in chercher(dossier, rf"{prefixe}(\d+)\.png")}
    if not trouves:
        return []
    return [charger_planche(trouves[t], largeur_image, 1) if t in trouves else None
            for t in range(1, max(trouves) + 1)]


def charger_projectiles(nom, dossier, prefixe, largeur_image=None, suffixe="", nombre_images=None):
    """Tous les projectiles d'une espèce : fichiers <prefixe><type><suffixe>.png
    et leurs images de rémanence <prefixe><type><suffixe>_<k>.png (k = 2, 3…),
    agrandis ECHELLE_PROJECTILES fois. Les dessins regardent vers la droite ;
    Projectile les fait pivoter. Le suffixe sert aux slimes :
    Slime3_AtkDistance.png = prefixe "Slime", type 3, suffixe "_AtkDistance".

    Renvoie un dictionnaire dont les clés reprennent le nom du fichier avec
    le nom de l'espèce : sprAtkGost3.png -> "fantome3", sprAtkGost3_2.png ->
    "fantome3_2". « _1 » est la tête, comme un fichier sans numéro
    (Minotaure3_AtkDistance_1.png -> "minotaure3"). Le numéro de type est
    facultatif ; vide, il vaut 1 : sprFirebolt.png -> "dragon1",
    sprAtkDragonTrainee_4.png -> "dragon_trainee1_4".
    On donne soit la largeur d'une image, soit leur nombre (nombre_images,
    comme pour charger_planche) : la traînée du dragon n'a pas la même
    largeur en phase 1 (54 px) et en phase 2 (82 px), mais toujours 4 images.
    """
    planches = {}
    for (type_, k), chemin in chercher(dossier, rf"{prefixe}(\d*){suffixe}(?:_(\d+))?\.png"):
        cle = f"{nom}{type_ or '1'}" + (f"_{k}" if k and k != "1" else "")
        planches[cle] = charger_planche(chemin, largeur_image, ECHELLE_PROJECTILES, nombre_images)
    return planches


def charger_animations(nom, dossier, prefixe, suffixe, nombre_images):
    """Animations d'une espèce jouées une fois : attaques au contact
    (suffixe "_AtkContact") et morts (suffixe "_mort"). Fichiers
    <prefixe><type><suffixe>.png, à l'échelle 1 (chaque monstre les agrandit
    à SON échelle). Renvoie {"<nom><type>": planche}, ex.
    Squelette3_AtkContact.png -> "squelette3", Dragon_mort.png -> "dragon1"
    (le numéro de type est facultatif ; vide, il vaut 1).

    On donne le NOMBRE d'images de la planche, pas leur largeur : elle
    change d'un type à l'autre (minotaure 1 : 41 px, minotaures 2 et 3 : 45).

    Une version retouchée peut s'appeler <...>_v2.png (v3…) : s'il y en a
    plusieurs pour un même type, on garde le plus grand numéro de version.
    Ex. Slime2_mort.png et Slime2_mort_v2.png -> _v2 ;
    Dragon_AtkContact_ailes_v2.png (suffixe "_AtkContact_ailes").
    sorted range les fichiers par version croissante : la dernière lue,
    donc la plus haute, écrase les autres dans le dictionnaire."""
    trouves = sorted((int(version or 1), type_ or "1", chemin)
                     for (type_, version), chemin
                     in chercher(dossier, rf"{prefixe}(\d*){suffixe}(?:_v(\d+))?\.png"))
    return {f"{nom}{type_}": charger_planche(chemin, echelle=1, nombre_images=nombre_images)
            for _, type_, chemin in trouves}


def charger_icone(chemin, nombre_images, echelle):
    """Première image d'une planche de `nombre_images` images, agrandie
    `echelle` fois et rognée au plus près du dessin (sans les bords
    transparents) : une icône pour l'interface. subsurface() découpe un
    morceau de l'image sans la copier."""
    image = charger_planche(chemin, echelle=echelle, nombre_images=nombre_images)[0]
    return image.subsurface(image.get_bounding_rect())


# Symboles des attaques spéciales (images fixes de Clément, 368 × 190), rangés
# dans le dossier de l'armure normale : attaque -> (sous-dossier, début du nom).
# <nom>Symbole1.png = disque bleu (sélectionnée), <nom>Symbole2.png = disque
# rouge (les autres). Au contact, numéros 1 à 4 ; tirs spéciaux, 5 à 8.
SYMBOLES_TECHNIQUES = {"lame": ("AtaquesContact/AtkContactSpé1", "LameDeLumiere"),
                       "tourbillon": ("AtaquesContact/AtkContactSpé2", "Tourbillon"),
                       "ruee": ("AtaquesContact/AtkContactSpé3", "Ruee"),
                       "eclairs": ("AtaquesContact/AtkContactSpé4", "Deluge")}
SYMBOLES_TIRS = {"comete": ("AtaquesDistance/AtkDistanceSpé1", "Comete"),
                 "eclair": ("AtaquesDistance/AtkDistanceSpé2", "Eclair_Projectile"),
                 "eventail": ("AtaquesDistance/AtkDistanceSpé3", "Eventail"),
                 "couronne": ("AtaquesDistance/AtkDistanceSpé4", "Couronne")}


def charger_symbole(chemin, hauteur):
    """Un symbole pour la bande du haut : rogné au plus près du dessin (les
    bords transparents ôtés, comme charger_icone), puis réduit à `hauteur`
    px de haut en gardant ses proportions. smoothscale (et non scale) :
    réduction lissée, sinon les fins cercles dorés seraient tout dentelés."""
    image = pygame.image.load(chemin).convert_alpha()
    image = image.subsurface(image.get_bounding_rect())
    largeur = round(image.get_width() * hauteur / image.get_height())
    return pygame.transform.smoothscale(image, (largeur, hauteur))


def charger_symboles(fichiers, hauteur):
    """{attaque: {"bleu": image, "rouge": image}} pour les attaques de
    `fichiers` (SYMBOLES_TECHNIQUES ou SYMBOLES_TIRS)."""
    dossier = DOSSIER_JOUEUR / ARMURES["normale"][0]
    return {nom: {couleur: charger_symbole(dossier / sous_dossier / f"{debut}Symbole{n}.png", hauteur)
                  for couleur, n in (("bleu", 1), ("rouge", 2))}
            for nom, (sous_dossier, debut) in fichiers.items()}


def trouver_joueur(dossier, nom_fichier):
    """Chemin du fichier `nom_fichier` dans le dossier d'armure `dossier`,
    cherché dans TOUS ses sous-dossiers (rglob, comme pour les monstres), ou
    None s'il n'y est pas. Clément range les planches en sous-dossiers
    (AtaquesContact/AtkContact/, DeplacementsEtActions/Esquives/…) : le code
    n'a pas besoin de connaître ce rangement, seulement le nom du fichier.
    Une planche présente en double (LancerMagique.png est dans plusieurs
    dossiers d'attaques) : on prend la première dans l'ordre alphabétique des
    chemins (sorted), toujours la même d'une partie à l'autre."""
    trouves = sorted((DOSSIER_JOUEUR / dossier).rglob(nom_fichier))
    return trouves[0] if trouves else None


def chemin_joueur(dossier, nom_fichier):
    """Comme trouver_joueur, mais le fichier est obligatoire : s'il manque,
    on arrête le jeu avec un message clair (au lieu d'une erreur obscure)."""
    chemin = trouver_joueur(dossier, nom_fichier)
    if chemin is None:
        raise FileNotFoundError(f"{nom_fichier} introuvable dans {DOSSIER_JOUEUR / dossier} (ni ses sous-dossiers)")
    return chemin


def charger_joueur(dossier, suffixe):
    """Les planches du chevalier pour UNE armure : fichiers <nom><suffixe>.png
    du sous-dossier `dossier` de Sprites/Perssonage jouable/ (voir ARMURES),
    agrandies ECHELLE_JOUEUR fois. On donne le NOMBRE d'images de chaque
    planche : la largeur d'une case s'en déduit (76, 52, 92 ou 64 px).

    Marche : 4 sens. De profil : 6 images (la 1re, jambes serrées, sert
    aussi à l'arrêt) ; de face et de dos : 5. La marche vers la gauche est
    le miroir de la droite, image par image (fichier à part, fait avec
    claude/outils/recaler_marche.py). Attaque, lancer et protection
    n'existent que vers la droite : la gauche est leur miroir (miroir(),
    plus haut)."""
    def planche(nom, nombre):
        # f"{nom}{suffixe}.png" : "MarcheDroite" + "_Or" + ".png" -> MarcheDroite_Or.png
        return charger_planche(chemin_joueur(dossier, f"{nom}{suffixe}.png"),
                               echelle=ECHELLE_JOUEUR, nombre_images=nombre)

    # Esquives (6 images chacune, voir Joueur.commencer_esquive) :
    # "esquive_<vue>_<mouvement>". Vue de profil : arriere, avant, haut, bas ;
    # de dos et de face : avant, arriere. Profil gauche = miroir du profil droit
    # (le miroir d'un recul vers la gauche est un recul vers la droite : toujours un recul).
    esquives = {f"esquive_droite_{m}": planche(f"Esquive{m.capitalize()}_Droite", 6)
                for m in ("arriere", "avant", "haut", "bas")}
    esquives.update({f"esquive_gauche_{m}": miroir(esquives[f"esquive_droite_{m}"])
                     for m in ("arriere", "avant", "haut", "bas")})
    for vue in ("dos", "face"):
        for m in ("avant", "arriere"):
            esquives[f"esquive_{vue}_{m}"] = planche(f"Esquive{m.capitalize()}_{vue.capitalize()}", 6)

    planches = {
        "droite": planche("MarcheDroite", 6),       # 6 × 76 × 71
        "gauche": planche("MarcheGauche", 6),       # miroir de la droite
        "face": planche("MarcheFace", 5),           # 5 × 52 × 71 (il descend)
        "dos": planche("MarcheDos", 5),             # 5 × 52 × 67 (il monte)
        **deux_cotes("attaque", planche("AtaqueDroite", 4)),     # 4 × 92 × 79
        **deux_cotes("lancer", planche("LancerCouteau", 2)),     # 2 × 92 × 71 : élan, puis bras tendu
        **deux_cotes("protection", planche("Protégé", 1)),       # 1 × 64 × 71 : à genou derrière le bouclier
        **deux_cotes("mort", planche("Mort", 16)),               # 16 × 126 × 82 : tombe en avant, part en poussière
        **esquives,                                 # ** : ajoute toutes les esquives au dictionnaire
    }
    # Techniques au contact (voir techniques.py) : "lame_droite", "lame_gauche"…
    # Facultatives : une armure qui n'a pas encore les siennes prend celles de
    # l'armure normale (voir charger_images).
    for nom, (fichier, nombre) in PLANCHES_TECHNIQUES.items():
        chemin = trouver_joueur(dossier, fichier.replace(".png", f"{suffixe}.png"))
        if chemin:
            planches.update(deux_cotes(nom, charger_planche(chemin, echelle=ECHELLE_JOUEUR,
                                                            nombre_images=nombre)))
    return planches


def charger_escalier_joueur(dossier, suffixe):
    """Animations du chevalier pour UNE armure, rangées dans le sous-dossier
    Escalier/ de l'armure (10 images chacune, à l'échelle du joueur) :
      - disparition dans l'escalier : "disparition_dos", "_face", "_droite" ;
      - apparition par la porte de l'étage suivant : "apparition_dos", etc.
    Vers la gauche : le miroir de la droite (comme l'attaque).
    Le nom du sens dans le fichier prend une majuscule : "dos" -> Dos."""
    def planche(nom):
        return charger_planche(chemin_joueur(dossier, f"{nom}{suffixe}.png"),
                               echelle=ECHELLE_JOUEUR, nombre_images=IMAGES_ESCALIER)

    animations = {}
    for sens in ("dos", "face"):
        animations["disparition_" + sens] = planche("DisparitionEscalier" + sens.capitalize())
        animations["apparition_" + sens] = planche("ApparitionPorte" + sens.capitalize())
    animations.update(deux_cotes("disparition", planche("DisparitionEscalierDroite")))
    animations.update(deux_cotes("apparition", planche("ApparitionPorteDroite")))
    return animations


def charger_images():
    """Charge toutes les images du jeu, une seule fois au démarrage.
    À appeler APRÈS pygame.display.set_mode (nécessaire pour convert_alpha)."""
    # Une série de planches par armure : {"normale": {...}, "doree": {...}}.
    # dict compréhension : pour chaque armure, ses planches.
    joueur = {armure: charger_joueur(dossier, suffixe)
              for armure, (dossier, suffixe, _) in ARMURES.items()}
    # Planches qui manquent à une armure (techniques pas encore dessinées pour
    # elle) : celles de l'armure normale. setdefault n'ajoute que les clés absentes.
    for planches in joueur.values():
        for cle, images in joueur["normale"].items():
            planches.setdefault(cle, images)
    return {
        "mur": charger_planche("Environment/sprRock.png", 20),     # 3 variantes
        "or": charger_planche("Environment/sprGoldVein.png", 20),  # 3 incrustations, à poser sur un mur
        # Lave de la salle du dragon : 3 images d'animation (comme sprLava.gif), 20 px -> 40 px.
        "lave": charger_planche("Environment/sprLava.png", nombre_images=3),
        # Petits décors : 7 éléments de marécage (herbes, champignons) + 6 restes.
        # L'addition de deux listes donne une seule liste de 13 images.
        "decors": (charger_planche("Environment/sprPropsSwamp.png", 15)
                   + charger_planche("Environment/sprPropsCorpses.png", 12)),
        "joueur": joueur,
        # Disparition dans l'escalier et apparition par la porte, par armure.
        "escalier_joueur": {armure: charger_escalier_joueur(dossier, suffixe)
                            for armure, (dossier, suffixe, _) in ARMURES.items()},
        # Escaliers (20 × 20) et portes encastrées dans un mur (26 × 20 ou
        # 20 × 26), une image par côté d'ouverture, agrandies ECHELLE fois.
        # capitalize() met une majuscule : "bas" -> "Bas".
        "escaliers": {cote: charger_planche(DOSSIER_DECOR / f"Escalier_Ouvert{cote.capitalize()}.png",
                                            nombre_images=1)[0] for cote in COTES},
        "portes": {cote: charger_planche(DOSSIER_DECOR / f"PorteMur_Ouvert{cote.capitalize()}.png",
                                         nombre_images=1)[0] for cote in COTES},
        # Explosions de lumière du changement d'armure : 5 images de 104 × 138.
        "explosions_armure": {armure: charger_planche(DOSSIER_JOUEUR / fichier,
                                                      echelle=ECHELLE_JOUEUR, nombre_images=5)
                              for armure, fichier in EXPLOSIONS_ARMURE.items()},
        # Potions dessinées par Clément : 4 images de 10 × 11 (elles pulsent).
        # Fioles de mana : les mêmes, recolorées en bleu (Claude, 30/11).
        "potions": {taille: charger_planche(DOSSIER_ITEMS / f"sprPotion{nom}.png", 10, ECHELLE_ITEMS)
                    for taille, nom in FICHIERS_POTIONS.items()},
        "potions_mana": {taille: charger_planche(DOSSIER_ITEMS / f"sprPotionMana{nom}.png", 10, ECHELLE_ITEMS)
                         for taille, nom in FICHIERS_POTIONS.items()},
        # Tas de couteaux au sol, dessiné par Clément.
        # Planche de 4 images (24 × 11 depuis le couteau détaillé du 27/11) :
        # on donne le NOMBRE d'images, la largeur s'en déduit.
        "couteaux": charger_planche(DOSSIER_ITEMS / "CouteauLoot.png",
                                    echelle=ECHELLE_COUTEAUX, nombre_images=4),
        "icone_couteau": charger_icone(DOSSIER_ITEMS / "CouteauLoot.png", 4, ECHELLE_ICONE_COUTEAU),
        # Symboles des attaques spéciales (bande du haut, voir interface.py).
        "symboles_techniques": charger_symboles(SYMBOLES_TECHNIQUES, HAUTEUR_SYMBOLE),
        "symboles_tirs": charger_symboles(SYMBOLES_TIRS, HAUTEUR_SYMBOLE),
        # Monstres : une planche par type, 4 images d'animation chacune
        # (6 pour le dragon). Liste[0] = type 1, liste[1] = type 2, etc.
        "slime": charger_monstre("Slime", "Slime", 39),            # Slime/Slime<t>/Slime<t>.png
        "basilic": charger_monstre("Basilisk", "sprBatilisk", 25),
        "fantome": charger_monstre("Fantomes", "sprGhost", 19),
        # (?:spr)? = « spr » facultatif : Clément a renommé sprSkeleton3.png
        # en Skeleton3.png, les autres gardent leur nom.
        "squelette": charger_monstre("Squelettes", "(?:spr)?Skeleton", 19),
        "minotaure": charger_monstre("Minotaure", "sprMinotaur", 31),
        "mage": charger_monstre_par_type("Mage", "sprMage", 34),   # types 1 et 3 : [1, None, 3]
        # Dragon : phase 1 (type 1) puis phase 2 (type 2, couleurs « Sang »), 6 images de 70 px.
        "dragon": [charger_planche(DOSSIER_DRAGON / "Dragon1" / "sprDragon.png", echelle=1, nombre_images=6),
                   charger_planche(DOSSIER_DRAGON / "Dragon2" / "sprDragon2.png", echelle=1, nombre_images=6)],
        # Animations d'attaque au contact (clés utilisées par AttaqueContact.animation).
        # Les espèces qui n'en ont pas encore jouent leur animation classique.
        "contacts": {
            **charger_animations("slime", "Slime", "Slime", "_AtkContact", 4),               # types 1 à 4
            **charger_animations("squelette", "Squelettes", "Squelette", "_AtkContact", 4),  # types 1 à 4
            **charger_animations("minotaure", "Minotaure", "Minotaure", "_AtkContact", 4),   # types 1 à 3
            # Tourbillon du minotaure 3 (38 images de 49 px) -> "minotaure_tourbillon3"
            **charger_animations("minotaure_tourbillon", "Minotaure", "Minotaure", "_AtkTourbillon",
                                 IMAGES_TOURBILLON_MINOTAURE),
            # Dragon. Phase 1 : combustion (5 × 112 px) -> "dragon1" ; battement
            # d'ailes (4 × 150 px) -> "dragon_onde1" ; transition vers la phase 2
            # (18 × 126 px) -> "dragon_transition1". Phase 2 : explosion de feu
            # (9 × 160 px) -> "dragon2" ; grand battement d'ailes (4 × 190 px) -> "dragon_onde2".
            "dragon1": charger_planche(DOSSIER_DRAGON / "Dragon1" / "Contact" / "Dragon_AtkContact.png",
                                       echelle=1, nombre_images=5),
            "dragon_onde1": charger_planche(DOSSIER_DRAGON / "Dragon1" / "Contact" / "Dragon_AtkContact2.png",
                                            echelle=1, nombre_images=4),
            "dragon_transition1": charger_planche(DOSSIER_DRAGON / "Dragon1" / "Dragon_Transition.png",
                                                  echelle=1, nombre_images=IMAGES_TRANSITION_DRAGON),
            "dragon2": charger_planche(DOSSIER_DRAGON / "Dragon2" / "Contact" / "Dragon2_AtkContact.png",
                                       echelle=1, nombre_images=IMAGES_EXPLOSION_DRAGON2),
            "dragon_onde2": charger_planche(DOSSIER_DRAGON / "Dragon2" / "Contact" / "Dragon2_AtkContact2.png",
                                            echelle=1, nombre_images=4),
            # Mage : frappe du bâton + onde ("mage3"), et l'animation de lancer
            # d'un sceau ("mage_lancer1", "mage_lancer3"), sans coup.
            **charger_animations("mage", "Mage", "Mage", "_AtkContact", IMAGES_CONTACT_MAGE),
            **charger_animations("mage_lancer", "Mage", "Mage", "_LancerSceau", IMAGES_LANCER_MAGE),
            **charger_animations("mage_soutien", "Mage", "Mage", "_Sceau", IMAGES_SOUTIEN_MAGE),   # sceau de soutien
            # Basilic 3 : regard pétrifiant, une planche par direction (le basilic et
            # son cône) -> "basilic_regard_droite3", "basilic_regard_diag_haut3"…
            **{cle: planche
               for direction, fichier in (("droite", "Droite"), ("diag_haut", "DiagHaut"), ("diag_bas", "DiagBas"))
               for cle, planche in charger_animations(f"basilic_regard_{direction}", "Basilisk", "Basilisk",
                                                      f"_AtkRegard_{fichier}", IMAGES_REGARD_BASILIC).items()},
            # Fantôme 3 : ses yeux qui se chargent avant le laser chargé -> "fantome_charge3"
            **charger_animations("fantome_charge", "Fantomes", "Gost", "_AtkCharge", IMAGES_CHARGE_FANTOME),
            # Squelettes 3 et 4 : os qui jaillissent du sol, une planche avec le
            # squelette (11 images de 73 × 56) -> "squelette_os3", "squelette_os4"
            **charger_animations("squelette_os", "Squelettes", "Squelette", "_AtkOs", IMAGES_OS_SQUELETTE),
        },
        # Attaques au sol et effets (voir zone.py).
        "zones": {
            # Sceaux d'attaque des mages -> "mage_sceau_feu1", "mage_sceau_feu3".
            **charger_animations("mage_sceau_feu", "Mage", "Mage", "_SceauFeu", IMAGES_SCEAU_MAGE),
            # Colonne de feu du dragon en phase 2 (17 images de 48 × 112) -> "dragon_colonne2".
            "dragon_colonne2": charger_planche(DOSSIER_DRAGON / "Dragon2" / "Distance" / "ColonneDeMagma"
                                               / "Dragon_Colonne.png",
                                               echelle=1, nombre_images=IMAGES_COLONNE_DRAGON2),
        },
        # Animations de mort (voir Depouille) : 9 images pour les monstres qui
        # pâlissent et partent en poussière, 10 pour ceux qui tombent et se
        # décomposent, 12 pour l'explosion du dragon.
        "morts": {
            **charger_animations("slime", "Slime", "Slime", "_mort", 9),
            **charger_animations("basilic", "Basilisk", "Basilisk", "_mort", 9),
            **charger_animations("fantome", "Fantomes", "Gost", "_mort", 9),
            **charger_animations("squelette", "Squelettes", "Squelette", "_mort", 10),
            **charger_animations("minotaure", "Minotaure", "Minotaure", "_mort", 10),
            # Le dragon ne peut mourir qu'en phase 2 : sa mort est celle du type 2.
            "dragon2": charger_planche(DOSSIER_DRAGON / "Dragon2" / "Dragon_mort.png",
                                       echelle=1, nombre_images=12),
        },
        # Projectiles des attaques à distance, un par type de monstre. Le
        # nombre d'images de chaque planche vient des GIF du pack :
        # largeur d'une image = largeur de la planche / nombre d'images.
        # ** « déballe » chaque dictionnaire dans le grand : on obtient
        # {"slime1": …, "slime2": …, "basilic1": …, …, "dragon1": …}.
        "projectiles": {
            **charger_projectiles("slime", "Slime", "Slime", 20, "_AtkDistance"),     # 10 images, types 3 et 4
            **charger_projectiles("basilic", "Basilisk", "sprAtkBasilisk", 18),       # 8 images
            **charger_projectiles("fantome", "Fantomes", "sprAtkGost", 15),           # 4 images
            # Laser chargé du fantôme 3 : sprAtkGost3Charge.png, _2 à _12 -> "fantome_charge3", "_2"…
            **charger_projectiles("fantome_charge", "Fantomes", "sprAtkGost", 15, "Charge"),   # 4 images
            **charger_projectiles("squelette", "Squelettes", "Skeleton", 10, "_AtkDistance"),   # 4 images, types 3 et 4
            **charger_projectiles("minotaure", "Minotaure", "Minotaure", 15, "_AtkDistance"),   # 4 images, types 2 et 3
            **charger_projectiles("dragon", "Dragon", "sprFirebolt", 15),             # 4 images
            # Traînée de flammes du dragon, 4 images par fichier, à l'horizontale
            # et en diagonale montante « / » (la descendante est la même, tournée
            # par le code : voir AttaqueDistance.preparer_images ; les dossiers
            # TrainéeDiagonaleBas ne sont pas lus).
            #   phase 1 : sprAtkDragonTrainee[_2.._10] (54 × 22) -> "dragon_trainee1", "_2"…
            #             sprAtkDragonTraineeDiagHaut[_k] (47 × 16) -> "dragon_trainee_diag1"…
            #   phase 2 : sprAtkDragon2Trainee[_2.._16] (82 × 50) -> "dragon_trainee2", "_2"…
            #             sprAtkDragon2TraineeDiagHaut[_k] (83 × 16) -> "dragon_trainee_diag2"…
            # Le numéro de phase est placé avant « Trainee » : il sert de numéro de type.
            **charger_projectiles("dragon_trainee", "Dragon", "sprAtkDragon", suffixe="Trainee",
                                  nombre_images=4),
            **charger_projectiles("dragon_trainee_diag", "Dragon", "sprAtkDragon", suffixe="TraineeDiagHaut",
                                  nombre_images=4),
            # Couteau lancé par le joueur : 4 images, pointe vers la droite
            # (24 × 11 depuis la version détaillée du 27/11). On donne le
            # NOMBRE d'images : la largeur s'en déduit, même si on le redessine.
            # Un couteau par armure, rangé dans le dossier de l'armure :
            # "couteau" (armure normale), "couteau_anthracite", "couteau_doree".
            # (_ : le suffixe ne sert pas ici ; on met _ pour une valeur ignorée.)
            **{("couteau" if armure == "normale" else f"couteau_{armure}"):
               charger_planche(chemin_joueur(dossier, couteau),
                               echelle=ECHELLE_COUTEAUX, nombre_images=4)
               for armure, (dossier, _, couteau) in ARMURES.items()},
            # Tirs spéciaux du joueur (voir tirs_speciaux.py), à la taille du
            # dessin (comme le chevalier), UNE SÉRIE PAR ARMURE (IMAGES_TIRS_SPECIAUX,
            # plus haut) : "couteau_comete" (normale), "couteau_comete_anthracite",
            # "couteau_comete_doree"… Deux boucles « for » dans le même dictionnaire :
            # pour chaque armure, pour chaque image.
            **{cle + cle_armure(armure):
               charger_planche(chemin_joueur(dossier, fichier.replace(".png", f"{suffixe}.png")),
                               echelle=ECHELLE_JOUEUR, nombre_images=nombre)
               for armure, (dossier, suffixe, _) in ARMURES.items()
               for cle, (fichier, nombre) in IMAGES_TIRS_SPECIAUX.items()},
        },
    }
