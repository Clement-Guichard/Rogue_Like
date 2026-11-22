"""Ce qui s'affiche par-dessus le jeu : les barres de PV et d'XP.
Les menus (étape 5) viendront ici."""

import pygame

from config import (COULEUR_PV, COULEUR_XP, COULEUR_FOND_BARRE, COULEUR_TEXTE,
                    XP_MAX)

LARGEUR_BARRE, HAUTEUR_BARRE = 300, 22
MARGE = 15


def dessiner_barre(ecran, police, x, y, valeur, maximum, couleur, nom):
    """Une barre de jauge : fond sombre, partie remplie selon valeur/maximum,
    contour clair, et le texte « nom valeur / maximum » dedans."""
    pygame.draw.rect(ecran, COULEUR_FOND_BARRE, (x, y, LARGEUR_BARRE, HAUTEUR_BARRE))
    remplie = LARGEUR_BARRE * valeur / maximum
    pygame.draw.rect(ecran, couleur, (x, y, remplie, HAUTEUR_BARRE))
    pygame.draw.rect(ecran, COULEUR_TEXTE, (x, y, LARGEUR_BARRE, HAUTEUR_BARRE), 2)  # 2 = contour seul
    texte = police.render(f"{nom} {valeur} / {maximum}", True, COULEUR_TEXTE)
    ecran.blit(texte, texte.get_rect(midleft=(x + 10, y + HAUTEUR_BARRE // 2)))


def dessiner_interface(ecran, police, joueur):
    """Barres de PV et d'XP côte à côte, en haut à gauche, dans la marge de roche."""
    y = 12
    dessiner_barre(ecran, police, MARGE, y, joueur.pv, joueur.pv_max, COULEUR_PV, "PV")
    dessiner_barre(ecran, police, 2 * MARGE + LARGEUR_BARRE, y, joueur.xp, XP_MAX,
                   COULEUR_XP, "XP")
