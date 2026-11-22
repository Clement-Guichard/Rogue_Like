"""Chargement des images : décor du pack « Debts in the Depths » (Reaktori,
CC0) et sprites d'entités rangés par Clément dans le dossier Sprites/.

Dans le pack, plusieurs images sont rangées côte à côte dans une seule
« planche » (sprite sheet) : variantes d'un même bloc, ou images d'une
animation. On découpe la planche, puis on agrandit chaque morceau.
"""

from pathlib import Path

import pygame

from config import ECHELLE, ECHELLE_JOUEUR, ECHELLE_ITEMS

# Dossier du pack, trouvé à partir de l'emplacement de CE fichier : le jeu
# marche donc quel que soit le dossier depuis lequel on lance python.
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_ASSETS = RACINE / "DebtsInTheDepthsAssets"   # décor
DOSSIER_MONSTRES = RACINE / "Sprites" / "Monstres"   # un fichier par type de monstre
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


def charger_monstre(prefixe, nombre, largeur_image):
    """Planches d'une espèce de monstre : une par type, de 1 à `nombre`
    (fichiers Sprites/Monstres/<prefixe>1.png, <prefixe>2.png…).
    Elles restent à la taille d'origine (échelle 1) : chaque monstre
    s'agrandit lui-même selon SON échelle (voir Monstre.agrandir)."""
    return [charger_planche(DOSSIER_MONSTRES / f"{prefixe}{n}.png", largeur_image, 1)
            for n in range(1, nombre + 1)]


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
        # Monstres : une planche par type, 4 images d'animation chacune
        # (6 pour le dragon). Liste[0] = type 1, liste[1] = type 2, etc.
        "slime": charger_monstre("sprBogslium", 4, 39),
        "basilic": charger_monstre("sprBatilisk", 3, 25),
        # Fantômes : le dossier contient sprGhost2 et sprGhost3 (pas de 1).
        "fantome": [charger_planche(DOSSIER_MONSTRES / f"sprGhost{n}.png", 19, 1)
                    for n in (2, 3)],
        "squelette": charger_monstre("sprSkeleton", 4, 19),
        "minotaure": charger_monstre("sprMinotaur", 3, 31),
        "dragon": [charger_planche(DOSSIER_MONSTRES / "sprDragon.png", 70, 1)],
    }
