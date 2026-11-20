"""Chargement des images du pack « Debts in the Depths » (Reaktori, CC0).

Dans le pack, plusieurs images sont rangées côte à côte dans une seule
« planche » (sprite sheet) : variantes d'un même bloc, ou images d'une
animation. On découpe la planche, puis on agrandit chaque morceau.
"""

from pathlib import Path

import pygame

from config import ECHELLE

# Dossier du pack, trouvé à partir de l'emplacement de CE fichier : le jeu
# marche donc quel que soit le dossier depuis lequel on lance python.
DOSSIER_ASSETS = Path(__file__).resolve().parent.parent / "DebtsInTheDepthsAssets"


def charger_planche(chemin_relatif, largeur_image):
    """Découpe une planche en images de `largeur_image` pixels de large,
    agrandies ECHELLE fois. Renvoie la liste des images."""
    # convert_alpha() convertit l'image au format de l'écran en gardant la
    # transparence : l'affichage est ensuite beaucoup plus rapide.
    planche = pygame.image.load(DOSSIER_ASSETS / chemin_relatif).convert_alpha()
    hauteur = planche.get_height()
    images = []
    for i in range(planche.get_width() // largeur_image):
        morceau = planche.subsurface((i * largeur_image, 0, largeur_image, hauteur))
        # transform.scale (et non smoothscale) : pas de lissage, chaque pixel
        # devient un carré net de ECHELLE × ECHELLE, comme il faut en pixel art.
        grand = pygame.transform.scale(
            morceau, (largeur_image * ECHELLE, hauteur * ECHELLE))
        images.append(grand)
    return images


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
        "slime": charger_planche("Characters/sprBogslium2.png", 39),  # 4 images d'animation
    }
