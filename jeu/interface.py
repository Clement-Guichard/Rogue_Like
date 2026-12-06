"""Ce qui s'affiche autour du jeu : la bande du haut (barres de PV, de PM et
d'XP, nombre de couteaux, réserves de potions, symboles des attaques
spéciales) et les écrans de fin (victoire, mort). Les autres menus (étape 5)
viendront ici."""

import pygame

from config import (COULEUR_PV, COULEUR_PM, COULEUR_XP, COULEUR_FOND_BARRE, COULEUR_TEXTE,
                    COULEUR_VICTOIRE, OPACITE_VOILE, XP_MAX, COULEUR_IMMORTEL, COULEUR_MORT,
                    RESERVE_POTIONS_MAX, HAUTEUR_BANDEAU, COULEUR_BANDEAU,
                    COULEUR_BORD_BANDEAU, ECART_SYMBOLES, ECART_GROUPES_SYMBOLES)

LARGEUR_BARRE, HAUTEUR_BARRE = 300, 22
LARGEUR_COMPTEUR = 90
MARGE = 15
LARGEUR_CASE_POTION = 24      # px : une case de la réserve (potion de 20 × 22 dedans)
ECART_RESERVES = 12           # px entre la réserve de vie et celle de mana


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


def dessiner_reserve(ecran, x, y, tailles, images_tailles):
    """RESERVE_POTIONS_MAX cases côte à côte ; une potion (1re image de son
    animation) dans chaque case occupée. Renvoie le x où la rangée se termine."""
    for i in range(RESERVE_POTIONS_MAX):
        case = pygame.Rect(x + i * LARGEUR_CASE_POTION, y, LARGEUR_CASE_POTION, HAUTEUR_BARRE)
        pygame.draw.rect(ecran, COULEUR_FOND_BARRE, case)
        pygame.draw.rect(ecran, COULEUR_TEXTE, case, 1)
        if i < len(tailles):
            image = images_tailles[tailles[i]][0]
            ecran.blit(image, image.get_rect(center=case.center))
    return x + RESERVE_POTIONS_MAX * LARGEUR_CASE_POTION


def dessiner_symboles(ecran, symboles, choisie, x):
    """Un groupe de symboles d'attaques spéciales, dont le bord DROIT est à
    `x`, dans l'ordre des touches (ordre du dictionnaire). L'attaque choisie
    a son symbole bleu, les autres le rouge. On part de la droite et on
    recule d'un symbole à chaque fois : la rangée est donc dessinée de
    droite à gauche (reversed). Renvoie le x du bord GAUCHE du groupe."""
    for nom, images in reversed(list(symboles.items())):
        image = images["bleu" if nom == choisie else "rouge"]
        x -= image.get_width()
        ecran.blit(image, image.get_rect(midleft=(x, HAUTEUR_BANDEAU // 2)))
        x -= ECART_SYMBOLES
    return x + ECART_SYMBOLES


def dessiner_tous_les_symboles(ecran, joueur, images):
    """En haut à droite : les tirs spéciaux (5 à 8) contre le bord droit,
    puis, à leur gauche, un trait vertical au milieu d'un écart de
    ECART_GROUPES_SYMBOLES px, puis les attaques au contact (1 à 4)."""
    x = dessiner_symboles(ecran, images["symboles_tirs"], joueur.tir_choisi,
                          ecran.get_width() - MARGE)
    milieu = x - ECART_GROUPES_SYMBOLES // 2
    pygame.draw.rect(ecran, COULEUR_BORD_BANDEAU, (milieu - 1, 8, 2, HAUTEUR_BANDEAU - 18))
    dessiner_symboles(ecran, images["symboles_techniques"], joueur.technique_choisie,
                      x - ECART_GROUPES_SYMBOLES)


def dessiner_interface(ecran, police, joueur, images):
    """La bande du haut (HAUTEUR_BANDEAU px), au-dessus du jeu : barres de PV
    et d'XP côte à côte à gauche, puis le nombre de couteaux en poche. La
    barre de PM est juste sous celle des PV, les réserves de potions sous
    celle d'XP. Les symboles des attaques spéciales sont à droite."""
    largeur = ecran.get_width()
    pygame.draw.rect(ecran, COULEUR_BANDEAU, (0, 0, largeur, HAUTEUR_BANDEAU))
    # Trait de 2 px tout en bas de la bande : la limite avec le jeu.
    pygame.draw.rect(ecran, COULEUR_BORD_BANDEAU, (0, HAUTEUR_BANDEAU - 2, largeur, 2))
    dessiner_tous_les_symboles(ecran, joueur, images)
    y = 12
    dessiner_barre(ecran, police, MARGE, y, joueur.pv, joueur.pv_max, COULEUR_PV, "PV")
    dessiner_barre(ecran, police, 2 * MARGE + LARGEUR_BARRE, y, joueur.xp, XP_MAX,
                   COULEUR_XP, "XP")
    dessiner_compteur(ecran, police, 3 * MARGE + 2 * LARGEUR_BARRE, y,
                      images["icone_couteau"], joueur.couteaux)
    y_pm = y + HAUTEUR_BARRE + 6
    dessiner_barre(ecran, police, MARGE, y_pm, joueur.pm, joueur.pm_max, COULEUR_PM, "PM")
    # Réserves de potions, sous la barre d'XP : 5 cases de vie, puis 5 de mana.
    x = 2 * MARGE + LARGEUR_BARRE
    x = dessiner_reserve(ecran, x, y_pm, joueur.reserve["vie"], images["potions"])
    dessiner_reserve(ecran, x + ECART_RESERVES, y_pm, joueur.reserve["mana"], images["potions_mana"])
    if joueur.immortel:                 # outil de test (touche M) : on le rappelle à l'écran
        # Dans la bande, à droite du compteur de couteaux.
        texte = police.render("IMMORTEL (test)", True, COULEUR_IMMORTEL)
        x_texte = 4 * MARGE + 2 * LARGEUR_BARRE + LARGEUR_COMPTEUR
        ecran.blit(texte, texte.get_rect(midleft=(x_texte, y + HAUTEUR_BARRE // 2)))


def ecrire_centre(ecran, police, texte, couleur, y):
    """Écrit `texte` centré horizontalement, son milieu à la hauteur `y`."""
    image = police.render(texte, True, couleur)
    ecran.blit(image, image.get_rect(center=(ecran.get_width() // 2, y)))


def voiler(ecran):
    """Pose un voile noir à moitié transparent sur tout l'écran : le jeu,
    figé, reste visible derrière l'écran de fin."""
    voile = pygame.Surface(ecran.get_size(), pygame.SRCALPHA)
    voile.fill((0, 0, 0, OPACITE_VOILE))
    ecran.blit(voile, (0, 0))


def dessiner_mort(ecran, polices, joueur, temps, graine, numero_etage):
    """Écran de fin quand le joueur est mort (après son animation de mort) :
    voile sombre, titre, résumé de la partie, graine du donjon, et les deux
    choix (Entrée : relancer une partie ; Échap : quitter, voir Jeu.gerer_evenements)."""
    voiler(ecran)
    milieu = ecran.get_height() // 2
    minutes, secondes = divmod(int(temps), 60)
    ecrire_centre(ecran, polices["titre"], "Vous êtes mort", COULEUR_MORT, milieu - 100)
    resume = f"Étage {numero_etage}   -   Temps : {minutes} min {secondes:02d} s   -   XP : {joueur.xp}"
    ecrire_centre(ecran, polices["petit"], resume, COULEUR_TEXTE, milieu - 10)
    ecrire_centre(ecran, polices["texte"], f"Graine du donjon : {graine}", COULEUR_TEXTE, milieu + 35)
    ecrire_centre(ecran, polices["petit"], "Entrée : relancer        Échap : quitter",
                  COULEUR_VICTOIRE, milieu + 110)


def dessiner_victoire(ecran, polices, joueur, temps, graine):
    """Écran de fin, quand on sort du donjon : un voile sombre sur le jeu
    (qui reste visible derrière, figé), puis les félicitations et un résumé.

    Le voile est une Surface de la taille de l'écran, avec transparence
    (SRCALPHA), remplie de noir à moitié opaque : posée sur l'écran, elle
    l'assombrit sans le cacher.
    polices : dictionnaire {"titre", "texte", "petit"} créé une fois par Jeu.
    temps : durée de la partie, en secondes.
    """
    voiler(ecran)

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
