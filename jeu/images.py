"""Chargement des images : décor du pack « Debts in the Depths » (Reaktori,
CC0) et sprites d'entités rangés par Clément dans le dossier Sprites/.

Dans le pack, plusieurs images sont rangées côte à côte dans une seule
« planche » (sprite sheet) : variantes d'un même bloc, ou images d'une
animation. On découpe la planche, puis on agrandit chaque morceau.
"""

import re
from pathlib import Path

import pygame

from config import ECHELLE, ECHELLE_JOUEUR, ECHELLE_ITEMS, ECHELLE_PROJECTILES

# Dossier du pack, trouvé à partir de l'emplacement de CE fichier : le jeu
# marche donc quel que soit le dossier depuis lequel on lance python.
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_ASSETS = RACINE / "DebtsInTheDepthsAssets"   # décor
DOSSIER_MONSTRES = RACINE / "Sprites" / "Monstres"   # un sous-dossier par espèce
DOSSIER_JOUEUR = RACINE / "Sprites" / "Perssonage jouable"
DOSSIER_ITEMS = RACINE / "Sprites" / "Items"


def charger_planche(chemin, largeur_image, echelle=ECHELLE):
    """Découpe une planche en images de `largeur_image` pixels de large,
    agrandies `echelle` fois (ECHELLE si on ne précise rien : c'est un
    paramètre « par défaut »). Renvoie la liste des images.
    `chemin` : un chemin relatif est pris dans le pack (DOSSIER_ASSETS)."""
    # convert_alpha() convertit l'image au format de l'écran en gardant la
    # transparence : l'affichage est ensuite beaucoup plus rapide.
    # L'opérateur / de Path assemble des chemins ; si `chemin` est déjà
    # complet (absolu), c'est lui qui est gardé.
    planche = pygame.image.load(DOSSIER_ASSETS / chemin).convert_alpha()
    hauteur = planche.get_height()
    images = []
    for i in range(planche.get_width() // largeur_image):
        morceau = planche.subsurface((i * largeur_image, 0, largeur_image, hauteur))
        # transform.scale (et non smoothscale) : pas de lissage, chaque pixel
        # devient un carré net de echelle × echelle, comme il faut en pixel art.
        images.append(pygame.transform.scale(
            morceau, (largeur_image * echelle, hauteur * echelle)))
    return images


def fichiers_numerotes(dossier, prefixe):
    """Fichiers <prefixe><numéro>.png du dossier, rangés par numéro croissant.
    Renvoie une liste de (numéro, chemin).

    Les numéros n'ont pas besoin de se suivre : sprGhost1, sprGhost3 et
    sprGhost4 donnent les types 1, 2 et 3, dans cet ordre. On peut donc
    renommer les fichiers sans toucher au code.
    re.fullmatch vérifie que TOUT le nom suit le modèle (expression
    régulière) : le préfixe, puis (\d+) = un ou plusieurs chiffres, qu'on
    récupère avec group(1), puis « .png ». sprAtkGost3_2.png n'y correspond
    pas (à cause du « _2 ») : ces images-là sont chargées à part.
    rglob (« recherche récursive ») parcourt aussi les sous-dossiers :
    les slimes sont rangés en Slime/Slime1/Slime1.png, Slime/Slime2/…
    """
    trouves = []
    for chemin in (DOSSIER_MONSTRES / dossier).rglob("*.png"):
        correspondance = re.fullmatch(rf"{prefixe}(\d+)\.png", chemin.name)
        if correspondance:
            trouves.append((int(correspondance.group(1)), chemin))
    return sorted(trouves)


def charger_monstre(dossier, prefixe, largeur_image):
    """Planches d'une espèce de monstre : une par type, dans l'ordre des
    numéros des fichiers (Sprites/Monstres/<dossier>/<prefixe>1.png…).
    Elles restent à la taille d'origine (échelle 1) : chaque monstre
    s'agrandit lui-même selon SON échelle (voir Monstre.agrandir)."""
    return [charger_planche(chemin, largeur_image, 1)
            for _, chemin in fichiers_numerotes(dossier, prefixe)]


def charger_projectile(dossier, nom_fichier, largeur_image):
    """Animation d'un projectile (rangée par Clément dans le dossier de
    l'espèce qui le lance), agrandie ECHELLE_PROJECTILES fois.
    Les dessins regardent vers la droite ; Projectile les fait pivoter."""
    return charger_planche(DOSSIER_MONSTRES / dossier / nom_fichier, largeur_image,
                           ECHELLE_PROJECTILES)


def charger_projectiles(nom, dossier, prefixe, largeur_image, suffixe=""):
    """Tous les projectiles d'une espèce : fichiers <prefixe><type><suffixe>.png
    et leurs images de rémanence <prefixe><type><suffixe>_<k>.png (k = 2, 3…),
    cherchés aussi dans les sous-dossiers (rglob). Le suffixe sert aux slimes :
    Slime3_AtkDistance.png = prefixe "Slime", type 3, suffixe "_AtkDistance".
    Renvoie un dictionnaire dont les clés reprennent le nom du fichier avec
    le nom de l'espèce : sprAtkGost3.png -> "fantome3",
    sprAtkGost3_2.png -> "fantome3_2". (?:_(\d+))? = « _ » suivi de
    chiffres, facultatif (le ? final).
    """
    planches = {}
    for chemin in (DOSSIER_MONSTRES / dossier).rglob("*.png"):
        correspondance = re.fullmatch(rf"{prefixe}(\d+){suffixe}(?:_(\d+))?\.png", chemin.name)
        if correspondance:
            type_, k = correspondance.groups()      # k vaut None sans « _k »
            cle = f"{nom}{type_}" + (f"_{k}" if k else "")
            planches[cle] = charger_planche(chemin, largeur_image, ECHELLE_PROJECTILES)
    return planches


def charger_icone(chemin, largeur_image, echelle):
    """Première image d'une planche, agrandie `echelle` fois et rognée au
    plus près du dessin (sans les bords transparents) : une icône pour
    l'interface. subsurface() découpe un morceau de l'image sans la copier."""
    image = charger_planche(chemin, largeur_image, echelle)[0]
    return image.subsurface(image.get_bounding_rect())


def charger_joueur():
    """Les 6 planches du chevalier, 4 images chacune, agrandies ECHELLE_JOUEUR
    fois. La marche vers la gauche n'est pas un miroir de la droite (l'épée
    passerait du côté caché) : chaque sens a donc ses propres images."""
    return {
        "droite": charger_planche(DOSSIER_JOUEUR / "sprChevalierDroite.png", 20, ECHELLE_JOUEUR),
        "gauche": charger_planche(DOSSIER_JOUEUR / "sprChevalierGauche.png", 20, ECHELLE_JOUEUR),
        # Images d'attaque plus grandes (40 × 36) : place pour l'épée levée.
        "attaque_droite": charger_planche(DOSSIER_JOUEUR / "sprChevalierAttaqueDroite.png",
                                          40, ECHELLE_JOUEUR),
        "attaque_gauche": charger_planche(DOSSIER_JOUEUR / "sprChevalierAttaqueGauche.png",
                                          40, ECHELLE_JOUEUR),
        # Protection : un genou à terre derrière le bouclier (4 images identiques).
        "protection_droite": charger_planche(DOSSIER_JOUEUR / "sprChevalierProtectionDroite.png",
                                             20, ECHELLE_JOUEUR),
        "protection_gauche": charger_planche(DOSSIER_JOUEUR / "sprChevalierProtectionGauche.png",
                                             20, ECHELLE_JOUEUR),
    }


def charger_images():
    """Charge toutes les images du jeu, une seule fois au démarrage.
    À appeler APRÈS pygame.display.set_mode (nécessaire pour convert_alpha)."""
    return {
        "mur": charger_planche("Environment/sprRock.png", 20),     # 3 variantes
        "or": charger_planche("Environment/sprGoldVein.png", 20),  # 3 incrustations, à poser sur un mur
        # Petits décors : 7 éléments de marécage (herbes, champignons) + 6 restes.
        # L'addition de deux listes donne une seule liste de 13 images.
        "decors": (charger_planche("Environment/sprPropsSwamp.png", 15)
                   + charger_planche("Environment/sprPropsCorpses.png", 12)),
        "joueur": charger_joueur(),
        # Potions dessinées par Clément : 4 images de 10 × 11 (elles pulsent).
        "potions": {
            "petite": charger_planche(DOSSIER_ITEMS / "sprPotionPetite.png", 10, ECHELLE_ITEMS),
            "moyenne": charger_planche(DOSSIER_ITEMS / "sprPotionMoyenne.png", 10, ECHELLE_ITEMS),
            "grande": charger_planche(DOSSIER_ITEMS / "sprPotionGrosse.png", 10, ECHELLE_ITEMS),
        },
        # Tas de couteaux au sol, dessiné par Clément : 4 images de 10 × 11.
        "couteaux": charger_planche(DOSSIER_ITEMS / "CouteauLoot.png", 10, ECHELLE_ITEMS),
        "icone_couteau": charger_icone(DOSSIER_ITEMS / "CouteauLoot.png", 10, 4),
        # Monstres : une planche par type, 4 images d'animation chacune
        # (6 pour le dragon). Liste[0] = type 1, liste[1] = type 2, etc.
        "slime": charger_monstre("Slime", "Slime", 39),            # Slime/Slime<t>/Slime<t>.png
        "basilic": charger_monstre("Basilisk", "sprBatilisk", 25),
        "fantome": charger_monstre("Fantomes", "sprGhost", 19),
        "squelette": charger_monstre("Squelettes", "sprSkeleton", 19),
        "minotaure": charger_monstre("Minotaure", "sprMinotaur", 31),
        "dragon": [charger_planche(DOSSIER_MONSTRES / "Dragon" / "sprDragon.png", 70, 1)],
        # Projectiles des attaques à distance. Le nombre d'images de chaque
        # planche vient des GIF du pack : largeur d'une image = largeur de
        # la planche / nombre d'images.
        # Projectiles des attaques à distance, un par type de monstre. Le
        # nombre d'images de chaque planche vient des GIF du pack :
        # largeur d'une image = largeur de la planche / nombre d'images.
        # ** « déballe » chaque dictionnaire dans le grand : on obtient
        # {"slime1": …, "slime2": …, "basilic1": …, …, "dragon1": …}.
        "projectiles": {
            **charger_projectiles("slime", "Slime", "Slime", 20, "_AtkDistance"),     # 10 images, types 3 et 4
            **charger_projectiles("basilic", "Basilisk", "sprAtkBasilisk", 18),       # 8 images
            **charger_projectiles("fantome", "Fantomes", "sprAtkGost", 15),           # 4 images
            **charger_projectiles("squelette", "Squelettes", "sprAtkSkeleton", 10),   # 4 images
            **charger_projectiles("minotaure", "Minotaure", "sprAtkMinotaure", 15),   # 4 images
            "dragon1": charger_projectile("Dragon", "sprFirebolt.png", 15),             # 4 images
            # Couteau lancé par le joueur (4 images de 10 × 11, pointe vers la droite).
            "couteau": charger_planche(DOSSIER_JOUEUR / "CouteauAtk.png", 10, ECHELLE_PROJECTILES),
        },
    }
