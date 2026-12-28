"""Chargement des images du dossier « Sprites et musiques ».

Le décor vient du pack « Debts in the Depths » (Reaktori, CC0). Une planche (sprite
sheet) contient plusieurs images côte à côte : les variantes d'un bloc, ou les images
d'une animation. On la découpe, puis on agrandit chaque image.
"""

import re

import pygame

from config import (DOSSIER_RESSOURCES, ECHELLE, ECHELLE_JOUEUR, ECHELLE_ITEMS, ECHELLE_PROJECTILES,
                    ECHELLE_COUTEAUX, ECHELLE_ICONE_COUTEAU, IMAGES_TOURBILLON_MINOTAURE,
                    IMAGES_ESCALIER, IMAGES_CONTACT_MAGE,
                    IMAGES_SCEAU_MAGE, IMAGES_LANCER_MAGE, IMAGES_OS_SQUELETTE, IMAGES_SOUTIEN_MAGE,
                    IMAGES_REGARD_BASILIC, IMAGES_CHARGE_FANTOME, IMAGES_TRANSITION_DRAGON,
                    IMAGES_EXPLOSION_DRAGON2, IMAGES_COLONNE_DRAGON2, HAUTEUR_SYMBOLE,
                    IMAGES_RUGISSEMENT_DRAGON, IMAGES_LAVE, MARGE_HAUT_LAVE, TAILLE_CASE)
from entites.techniques import PLANCHES_TECHNIQUES

DOSSIER_MONSTRES = DOSSIER_RESSOURCES / "Monstres"   # un sous-dossier par espèce, puis par type
DOSSIER_DRAGON = DOSSIER_MONSTRES / "Dragon"
DOSSIER_JOUEUR = DOSSIER_RESSOURCES / "Personnage jouable"

# Armures du chevalier : (sous-dossier, suffixe de ses fichiers, fichier de son couteau)
ARMURES = {
    "normale": ("Armure_normale", "", "CouteauAtk.png"),
    "anthracite": ("Armure_Anthracite", "_Sombre", "CouteauAtk_Anthracite.png"),
    "doree": ("Armure dorée", "_Or", "CouteauAtk_Or.png"),
}


def cle_armure(armure):
    """Fin des clés d'images propres à une armure :
    "couteau_comete" + cle_armure("doree") -> "couteau_comete_doree"."""
    return "" if armure == "normale" else f"_{armure}"


# Images des tirs spéciaux : (fichier, nombre d'images). Le suffixe de l'armure est ajouté au nom.
IMAGES_TIRS_SPECIAUX = {
    "couteau_comete": ("Comete_Projectile.png", 4),
    "couteau_comete_impact": ("Explosion.png", 10),
    "couteau_eclair": ("Eclair_Projectile.png", 4),
    "couteau_eclair_impact": ("Eclair_Impact.png", 5),
    "lame_lumiere": ("LameLumiere_Projectile.png", 4),      # éventail et couronne
    "petit_impact": ("Petit_Impact.png", 5),
}

# Explosion de lumière jouée quand le joueur passe à cette armure
EXPLOSIONS_ARMURE = {
    "anthracite": "ExplosionArmure_RougeNoir.png",
    "doree": "ExplosionArmure_Or.png",
}
DOSSIER_ITEMS = DOSSIER_RESSOURCES / "Items"
DOSSIER_DECOR = DOSSIER_RESSOURCES / "Etage" / "Éléments de décor"
COTES = ("bas", "haut", "gauche", "droite")     # côtés d'ouverture, voir niveau/sorties.py

# Partie du nom de fichier d'une potion qui dépend de sa taille
FICHIERS_POTIONS = {"petite": "Petite", "moyenne": "Moyenne", "grande": "Grosse"}


def agrandir(image, facteur):
    """Image agrandie `facteur` fois, sans lissage (scale et non smoothscale) pour garder
    des pixels nets."""
    if facteur == 1:
        return image
    return pygame.transform.scale(image, (round(image.get_width() * facteur),
                                          round(image.get_height() * facteur)))


def miroir(images):
    """Les mêmes images retournées de gauche à droite."""
    return [pygame.transform.flip(image, True, False) for image in images]


def deux_cotes(nom, images):
    """{"<nom>_droite": images, "<nom>_gauche": leur miroir}, pour les planches dessinées
    seulement vers la droite."""
    return {f"{nom}_droite": images, f"{nom}_gauche": miroir(images)}


def charger_planche(chemin, largeur_image=None, echelle=ECHELLE, nombre_images=None):
    """Découpe une planche en une liste d'images, agrandies `echelle` fois. On donne soit la
    largeur d'une image, soit leur nombre (utile quand la largeur change d'un type à l'autre)."""
    # convert_alpha : même format que l'écran, l'affichage est beaucoup plus rapide
    planche = pygame.image.load(chemin).convert_alpha()
    if largeur_image is None:
        largeur_image = planche.get_width() // nombre_images
    hauteur = planche.get_height()
    return [agrandir(planche.subsurface((i * largeur_image, 0, largeur_image, hauteur)), echelle)
            for i in range(planche.get_width() // largeur_image)]


def chercher(dossier, modele):
    """Les fichiers de Monstres/<dossier>, sous-dossiers compris, dont le nom suit `modele`
    (une expression régulière). Renvoie une liste de (groupes, chemin), où les groupes
    sont les parties du nom entre parenthèses dans le modèle : numéro de type…"""
    trouves = []
    for chemin in (DOSSIER_MONSTRES / dossier).rglob("*.png"):
        correspondance = re.fullmatch(modele, chemin.name)
        if correspondance:
            trouves.append((correspondance.groups(), chemin))
    return trouves


def charger_monstre(dossier, prefixe, largeur_image):
    """Planches de marche d'une espèce, une par type : <prefixe>1.png, <prefixe>2.png…
    Elles restent à la taille d'origine : chaque monstre les agrandit à son échelle."""
    trouves = sorted((int(numero), chemin)
                     for (numero,), chemin in chercher(dossier, rf"{prefixe}(\d+)\.png"))
    return [charger_planche(chemin, largeur_image, 1) for _, chemin in trouves]


def charger_monstre_par_type(dossier, prefixe, largeur_image):
    """Comme charger_monstre, pour une espèce dont les types ne se suivent pas : liste[t - 1]
    est la planche du type t, ou None s'il n'existe pas."""
    trouves = {int(numero): chemin
               for (numero,), chemin in chercher(dossier, rf"{prefixe}(\d+)\.png")}
    if not trouves:
        return []
    return [charger_planche(trouves[t], largeur_image, 1) if t in trouves else None
            for t in range(1, max(trouves) + 1)]


def charger_projectiles(nom, dossier, prefixe, largeur_image=None, suffixe="", nombre_images=None):
    """Tous les projectiles d'une espèce, têtes et traînées : {clé: planche}.

    Les fichiers s'appellent <prefixe><type><suffixe>.png pour la tête, puis
    <prefixe><type><suffixe>_<k>.png pour la traînée. Un type absent vaut 1, et « _1 »
    désigne aussi la tête : sprAtkGhost3.png -> "fantome3", sprAtkGhost3_2.png ->
    "fantome3_2", sprFirebolt.png -> "dragon1"."""
    planches = {}
    for (type_, k), chemin in chercher(dossier, rf"{prefixe}(\d*){suffixe}(?:_(\d+))?\.png"):
        cle = f"{nom}{type_ or '1'}" + (f"_{k}" if k and k != "1" else "")
        planches[cle] = charger_planche(chemin, largeur_image, ECHELLE_PROJECTILES, nombre_images)
    return planches


def charger_animations(nom, dossier, prefixe, suffixe, nombre_images):
    """Animations d'une espèce jouées une fois (attaques, morts), à la taille d'origine.
    Fichiers <prefixe><type><suffixe>.png : Squelette3_AtkContact.png -> "squelette3". Un
    type absent vaut 1."""
    return {f"{nom}{type_ or '1'}": charger_planche(chemin, echelle=1, nombre_images=nombre_images)
            for (type_,), chemin in chercher(dossier, rf"{prefixe}(\d*){suffixe}\.png")}


def charger_icone(chemin, nombre_images, echelle):
    """Première image d'une planche, agrandie et sans ses bords transparents."""
    image = charger_planche(chemin, echelle=echelle, nombre_images=nombre_images)[0]
    return image.subsurface(image.get_bounding_rect())


# Symboles des attaques spéciales : (sous-dossier, début du nom). <nom>Symbole1.png est le
# disque bleu (attaque sélectionnée), <nom>Symbole2.png le rouge.
SYMBOLES_TECHNIQUES = {"lame": ("AttaquesContact/AtkContactSpé1", "LameDeLumiere"),
                       "tourbillon": ("AttaquesContact/AtkContactSpé2", "Tourbillon"),
                       "ruee": ("AttaquesContact/AtkContactSpé3", "Ruee"),
                       "eclairs": ("AttaquesContact/AtkContactSpé4", "Deluge")}
SYMBOLES_TIRS = {"comete": ("AttaquesDistance/AtkDistanceSpé1", "Comete"),
                 "eclair": ("AttaquesDistance/AtkDistanceSpé2", "Eclair_Projectile"),
                 "eventail": ("AttaquesDistance/AtkDistanceSpé3", "Eventail"),
                 "couronne": ("AttaquesDistance/AtkDistanceSpé4", "Couronne")}


def charger_symbole(chemin, hauteur):
    """Un symbole pour la bande du haut, sans ses bords transparents et réduit à `hauteur`
    px. La réduction est lissée, pour préserver les traits fins."""
    image = pygame.image.load(chemin).convert_alpha()
    image = image.subsurface(image.get_bounding_rect())
    largeur = round(image.get_width() * hauteur / image.get_height())
    return pygame.transform.smoothscale(image, (largeur, hauteur))


def charger_symboles(fichiers, hauteur):
    """{attaque: {"bleu": image, "rouge": image}} pour les attaques de `fichiers`."""
    dossier = DOSSIER_JOUEUR / ARMURES["normale"][0]
    return {nom: {couleur: charger_symbole(dossier / sous_dossier / f"{debut}Symbole{n}.png", hauteur)
                  for couleur, n in (("bleu", 1), ("rouge", 2))}
            for nom, (sous_dossier, debut) in fichiers.items()}


def chemin_joueur(dossier, nom_fichier):
    """Chemin d'un fichier du dossier d'armure `dossier`, sous-dossiers compris."""
    trouves = sorted((DOSSIER_JOUEUR / dossier).rglob(nom_fichier))
    if not trouves:
        raise FileNotFoundError(f"{nom_fichier} introuvable dans {DOSSIER_JOUEUR / dossier} (ni ses sous-dossiers)")
    return trouves[0]


def planche_joueur(dossier, nom_fichier, nombre_images, echelle=ECHELLE_JOUEUR):
    """Planche du dossier d'armure `dossier`, à l'échelle du joueur."""
    return charger_planche(chemin_joueur(dossier, nom_fichier), echelle=echelle, nombre_images=nombre_images)


def planche_dragon(chemin, nombre_images):
    """Planche du dragon, à la taille d'origine. chemin : à partir de Monstres/Dragon."""
    return charger_planche(DOSSIER_DRAGON / chemin, echelle=1, nombre_images=nombre_images)


def charger_joueur(dossier, suffixe):
    """Les planches du chevalier pour une armure (voir ARMURES). À part la marche, elles ne
    sont dessinées que vers la droite : la gauche est leur miroir."""
    def planche(nom, nombre):
        return planche_joueur(dossier, f"{nom}{suffixe}.png", nombre)

    # Esquives, toujours de profil : "esquive_<côté>_<mouvement>"
    esquives = {f"esquive_droite_{m}": planche(f"Esquive{m.capitalize()}_Droite", 6)
                for m in ("arriere", "avant", "haut", "bas")}
    esquives.update({f"esquive_gauche_{m}": miroir(esquives[f"esquive_droite_{m}"])
                     for m in ("arriere", "avant", "haut", "bas")})

    planches = {
        "droite": planche("MarcheDroite", 6),
        "gauche": planche("MarcheGauche", 6),
        "face": planche("MarcheFace", 5),
        "dos": planche("MarcheDos", 5),
        **deux_cotes("attaque", planche("AttaqueDroite", 4)),
        **deux_cotes("lancer", planche("LancerCouteau", 2)),
        **deux_cotes("protection", planche("Protégé", 1)),
        **deux_cotes("mort", planche("Mort", 16)),
        **esquives,
    }
    # Techniques au contact et lancers des tirs spéciaux
    for nom, (fichier, nombre) in PLANCHES_TECHNIQUES.items():
        planches.update(deux_cotes(nom, planche(fichier.replace(".png", ""), nombre)))
    return planches


def charger_escalier_joueur(dossier, suffixe):
    """Animations du chevalier qui disparaît dans un escalier ("disparition_dos"…) et sort
    d'une porte ("apparition_dos"…), pour une armure."""
    def planche(nom):
        return planche_joueur(dossier, f"{nom}{suffixe}.png", IMAGES_ESCALIER)

    animations = {}
    for sens in ("dos", "face"):
        animations["disparition_" + sens] = planche("DisparitionEscalier" + sens.capitalize())
        animations["apparition_" + sens] = planche("ApparitionPorte" + sens.capitalize())
    animations.update(deux_cotes("disparition", planche("DisparitionEscalierDroite")))
    animations.update(deux_cotes("apparition", planche("ApparitionPorteDroite")))
    return animations


def cases_flaque(images_lave):
    """Forme de la flaque de lave, lue sur son dessin : (cases, (colonnes, lignes)). Une case
    (dx, dy) en fait partie si le pixel de son centre est opaque sur toutes les images :
    les bulles et la fumée ne comptent donc pas."""
    marge = MARGE_HAUT_LAVE * ECHELLE
    colonnes = images_lave[0].get_width() // TAILLE_CASE
    lignes = (images_lave[0].get_height() - marge) // TAILLE_CASE
    milieu = TAILLE_CASE // 2
    cases = {(dx, dy) for dy in range(lignes) for dx in range(colonnes)
             if all(image.get_at((dx * TAILLE_CASE + milieu, marge + dy * TAILLE_CASE + milieu))[3] > 0
                    for image in images_lave)}
    return cases, (colonnes, lignes)


def charger_images():
    """Charge toutes les images du jeu, une seule fois au démarrage. À appeler après
    pygame.display.set_mode, nécessaire à convert_alpha."""
    joueur = {armure: charger_joueur(dossier, suffixe)
              for armure, (dossier, suffixe, _) in ARMURES.items()}
    return {
        # Décor
        "mur": charger_planche(DOSSIER_DECOR / "sprRock.png", 20),
        "lave": charger_planche(DOSSIER_DECOR / "LaveFlaque.png", nombre_images=IMAGES_LAVE),
        "decors": (charger_planche(DOSSIER_DECOR / "sprPropsSwamp.png", 15)
                   + charger_planche(DOSSIER_DECOR / "sprPropsCorpses.png", 12)),
        "joueur": joueur,
        "escalier_joueur": {armure: charger_escalier_joueur(dossier, suffixe)
                            for armure, (dossier, suffixe, _) in ARMURES.items()},
        "escaliers": {cote: charger_planche(DOSSIER_DECOR / f"Escalier_Ouvert{cote.capitalize()}.png",
                                            nombre_images=1)[0] for cote in COTES},
        "portes": {cote: charger_planche(DOSSIER_DECOR / f"PorteMur_Ouvert{cote.capitalize()}.png",
                                         nombre_images=1)[0] for cote in COTES},
        "explosions_armure": {armure: planche_joueur(ARMURES[armure][0], fichier, 5)
                              for armure, fichier in EXPLOSIONS_ARMURE.items()},

        # Objets au sol
        "potions": {taille: charger_planche(DOSSIER_ITEMS / f"sprPotion{nom}.png", 10, ECHELLE_ITEMS)
                    for taille, nom in FICHIERS_POTIONS.items()},
        "potions_mana": {taille: charger_planche(DOSSIER_ITEMS / f"sprPotionMana{nom}.png", 10, ECHELLE_ITEMS)
                         for taille, nom in FICHIERS_POTIONS.items()},
        "couteaux": charger_planche(DOSSIER_ITEMS / "CouteauLoot.png",
                                    echelle=ECHELLE_COUTEAUX, nombre_images=4),
        "icone_couteau": charger_icone(DOSSIER_ITEMS / "CouteauLoot.png", 4, ECHELLE_ICONE_COUTEAU),

        # Symboles des attaques spéciales
        "symboles_techniques": charger_symboles(SYMBOLES_TECHNIQUES, HAUTEUR_SYMBOLE),
        "symboles_tirs": charger_symboles(SYMBOLES_TIRS, HAUTEUR_SYMBOLE),

        # Marche des monstres : une planche par type (deux phases pour le dragon)
        "slime": charger_monstre("Slime", "Slime", 39),
        "basilic": charger_monstre("Basilisk", "sprBasilisk", 25),
        "fantome": charger_monstre("Fantômes", "sprGhost", 19),
        "squelette": charger_monstre("Squelettes", "sprSkeleton", 19),
        "minotaure": charger_monstre("Minotaure", "sprMinotaur", 31),
        "mage": charger_monstre_par_type("Mage", "sprMage", 34),
        "dragon": [planche_dragon("Dragon1/DeplacementsEtActions/Vol/sprDragon.png", 6),
                   planche_dragon("Dragon2/DeplacementsEtActions/Vol/sprDragon2.png", 6)],

        # Animations d'attaque et de lancement (clés d'AttaqueContact.animation)
        "contacts": {
            **charger_animations("slime", "Slime", "Slime", "_AtkContact", 4),
            **charger_animations("squelette", "Squelettes", "Squelette", "_AtkContact", 4),
            **charger_animations("minotaure", "Minotaure", "Minotaure", "_AtkContact", 4),
            **charger_animations("minotaure_tourbillon", "Minotaure", "Minotaure", "_AtkTourbillon",
                                 IMAGES_TOURBILLON_MINOTAURE),
            "dragon1": planche_dragon("Dragon1/AttaquesContact/Combustion/Dragon_AtkContact.png", 5),
            "dragon_onde1": planche_dragon("Dragon1/AttaquesContact/BattementAiles/Dragon_AtkContact2.png", 4),
            "dragon_transition1": planche_dragon("Dragon1/DeplacementsEtActions/Transition/Dragon_Transition.png",
                                                 IMAGES_TRANSITION_DRAGON),
            "dragon_rugissement1": planche_dragon("Dragon1/DeplacementsEtActions/Rugissement/Dragon_Rugissement.png",
                                                  IMAGES_RUGISSEMENT_DRAGON),
            "dragon_rugissement2": planche_dragon("Dragon2/DeplacementsEtActions/Rugissement/Dragon2_Rugissement.png",
                                                  IMAGES_RUGISSEMENT_DRAGON),
            "dragon2": planche_dragon("Dragon2/AttaquesContact/Explosion/Dragon2_AtkContact.png",
                                      IMAGES_EXPLOSION_DRAGON2),
            "dragon_onde2": planche_dragon("Dragon2/AttaquesContact/BattementAiles/Dragon2_AtkContact2.png", 4),
            **charger_animations("mage", "Mage", "Mage", "_AtkContact", IMAGES_CONTACT_MAGE),
            **charger_animations("mage_lancer", "Mage", "Mage", "_LancerSceau", IMAGES_LANCER_MAGE),
            **charger_animations("mage_soutien", "Mage", "Mage", "_Sceau", IMAGES_SOUTIEN_MAGE),
            # Regard du basilic : une planche par direction, avec le cône de lumière
            **{cle: planche
               for direction, fichier in (("droite", "Droite"), ("diag_haut", "DiagHaut"), ("diag_bas", "DiagBas"))
               for cle, planche in charger_animations(f"basilic_regard_{direction}", "Basilisk", "Basilisk",
                                                      f"_AtkRegard_{fichier}", IMAGES_REGARD_BASILIC).items()},
            **charger_animations("fantome_charge", "Fantômes", "Ghost", "_AtkCharge", IMAGES_CHARGE_FANTOME),
            **charger_animations("squelette_os", "Squelettes", "Squelette", "_AtkOs", IMAGES_OS_SQUELETTE),
        },

        # Attaques qui sortent du sol (voir zone.py)
        "zones": {
            **charger_animations("mage_sceau_feu", "Mage", "Mage", "_SceauFeu", IMAGES_SCEAU_MAGE),
            "dragon_colonne2": planche_dragon("Dragon2/AttaquesDistance/ColonneDeMagma/Dragon_Colonne.png",
                                              IMAGES_COLONNE_DRAGON2),
        },

        # Morts (voir Depouille)
        "morts": {
            **charger_animations("slime", "Slime", "Slime", "_mort", 9),
            **charger_animations("basilic", "Basilisk", "Basilisk", "_mort", 9),
            **charger_animations("fantome", "Fantômes", "Ghost", "_mort", 9),
            **charger_animations("squelette", "Squelettes", "Squelette", "_mort", 10),
            **charger_animations("minotaure", "Minotaure", "Minotaure", "_mort", 10),
            **charger_animations("mage", "Mage", "Mage", "_mort", 9),
            # Le dragon ne meurt qu'en phase 2.
            "dragon2": planche_dragon("Dragon2/DeplacementsEtActions/Mort/Dragon_mort.png", 12),
        },

        # Projectiles
        "projectiles": {
            **charger_projectiles("slime", "Slime", "Slime", 20, "_AtkDistance"),
            **charger_projectiles("basilic", "Basilisk", "sprAtkBasilisk", 18),
            **charger_projectiles("fantome", "Fantômes", "sprAtkGhost", 15),
            **charger_projectiles("fantome_charge", "Fantômes", "sprAtkGhost", 15, "Charge"),
            **charger_projectiles("squelette", "Squelettes", "Skeleton", 10, "_AtkDistance"),
            **charger_projectiles("minotaure", "Minotaure", "Minotaure", 15, "_AtkDistance"),
            **charger_projectiles("dragon", "Dragon", "sprFirebolt", 15),
            # Traînées du dragon : leur largeur change d'une phase à l'autre, pas leur nombre d'images.
            **charger_projectiles("dragon_trainee", "Dragon", "sprAtkDragon", suffixe="Trainee",
                                  nombre_images=4),
            **charger_projectiles("dragon_trainee_diag", "Dragon", "sprAtkDragon", suffixe="TraineeDiagHaut",
                                  nombre_images=4),
            # Couteaux et tirs spéciaux du joueur, une série par armure (voir cle_armure)
            **{"couteau" + cle_armure(armure): planche_joueur(dossier, couteau, 4, ECHELLE_COUTEAUX)
               for armure, (dossier, _, couteau) in ARMURES.items()},
            **{cle + cle_armure(armure): planche_joueur(dossier, fichier.replace(".png", f"{suffixe}.png"), nombre)
               for armure, (dossier, suffixe, _) in ARMURES.items()
               for cle, (fichier, nombre) in IMAGES_TIRS_SPECIAUX.items()},
        },
    }
