"""Ce qui s'affiche par-dessus le jeu : les barres de PV et d'XP, le
nombre de couteaux, et
l'écran de victoire. Les autres menus (étape 5) viendront ici."""

import pygame

from config import (COULEUR_PV, COULEUR_XP, COULEUR_FOND_BARRE, COULEUR_TEXTE,
                    COULEUR_VICTOIRE, OPACITE_VOILE, XP_MAX)

LARGEUR_BARRE, HAUTEUR_BARRE = 300, 22
LARGEUR_COMPTEUR = 90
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


def dessiner_compteur(ecran, police, x, y, icone, nombre):
    """Une case de la hauteur des barres : une icône puis « × nombre »."""
    pygame.draw.rect(ecran, COULEUR_FOND_BARRE, (x, y, LARGEUR_COMPTEUR, HAUTEUR_BARRE))
    pygame.draw.rect(ecran, COULEUR_TEXTE, (x, y, LARGEUR_COMPTEUR, HAUTEUR_BARRE), 2)
    milieu = y + HAUTEUR_BARRE // 2
    ecran.blit(icone, icone.get_rect(midleft=(x + 8, milieu)))
    texte = police.render(f"× {nombre}", True, COULEUR_TEXTE)
    ecran.blit(texte, texte.get_rect(midleft=(x + 16 + icone.get_width(), milieu)))


def dessiner_interface(ecran, police, joueur, icone_couteau):
    """Barres de PV et d'XP côte à côte, en haut à gauche, dans la marge de
    roche, puis le nombre de couteaux en poche."""
    y = 12
    dessiner_barre(ecran, police, MARGE, y, joueur.pv, joueur.pv_max, COULEUR_PV, "PV")
    dessiner_barre(ecran, police, 2 * MARGE + LARGEUR_BARRE, y, joueur.xp, XP_MAX,
                   COULEUR_XP, "XP")
    dessiner_compteur(ecran, police, 3 * MARGE + 2 * LARGEUR_BARRE, y,
                      icone_couteau, joueur.couteaux)


def ecrire_centre(ecran, police, texte, couleur, y):
    """Écrit `texte` centré horizontalement, son milieu à la hauteur `y`."""
    image = police.render(texte, True, couleur)
    ecran.blit(image, image.get_rect(center=(ecran.get_width() // 2, y)))


def dessiner_victoire(ecran, polices, joueur, temps, graine):
    """Écran de fin, quand on sort du donjon : un voile sombre sur le jeu
    (qui reste visible derrière, figé), puis les félicitations et un résumé.

    Le voile est une Surface de la taille de l'écran, avec transparence
    (SRCALPHA), remplie de noir à moitié opaque : posée sur l'écran, elle
    l'assombrit sans le cacher.
    polices : dictionnaire {"titre", "texte", "petit"} créé une fois par Jeu.
    temps : durée de la partie, en secondes.
    """
    voile = pygame.Surface(ecran.get_size(), pygame.SRCALPHA)
    voile.fill((0, 0, 0, OPACITE_VOILE))
    ecran.blit(voile, (0, 0))

    milieu = ecran.get_height() // 2
    # divmod(a, b) donne le quotient et le reste : 135 s -> (2, 15) = 2 min 15 s.
    minutes, secondes = divmod(int(temps), 60)
    ecrire_centre(ecran, polices["titre"], "Victoire !", COULEUR_VICTOIRE, milieu - 120)
    ecrire_centre(ecran, polices["texte"], "Le dragon est vaincu et vous êtes sorti du donjon.",
                  COULEUR_TEXTE, milieu - 30)
    ecrire_centre(ecran, polices["texte"], "Félicitations, chevalier !", COULEUR_TEXTE, milieu + 15)
    # :02d = nombre entier écrit sur 2 chiffres au moins (5 -> « 05 »).
    resume = f"Temps : {minutes} min {secondes:02d} s   -   XP : {joueur.xp}   -   PV : {joueur.pv} / {joueur.pv_max}"
    ecrire_centre(ecran, polices["petit"], resume, COULEUR_TEXTE, milieu + 80)
    ecrire_centre(ecran, polices["petit"], f"Graine du donjon : {graine}", COULEUR_TEXTE, milieu + 110)
    ecrire_centre(ecran, polices["petit"], "Entrée : rejouer        Échap : quitter",
                  COULEUR_VICTOIRE, milieu + 170)
