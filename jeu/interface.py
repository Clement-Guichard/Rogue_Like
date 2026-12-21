"""Ce qui s'affiche autour du jeu : la bande du haut (barres de PV, de PM et
d'XP, nombre de couteaux, réserves de potions, symboles des attaques
spéciales) et les écrans de fin (victoire, mort). Les autres menus (étape 5)
viendront ici."""

import pygame

from config import (COULEUR_PV, COULEUR_PM, COULEUR_XP, COULEUR_FOND_BARRE, COULEUR_TEXTE,
                    COULEUR_VICTOIRE, OPACITE_VOILE, XP_MAX, COULEUR_IMMORTEL, COULEUR_MORT,
                    RESERVE_POTIONS_MAX, HAUTEUR_BANDEAU, COULEUR_BANDEAU,
                    COULEUR_BORD_BANDEAU, ECART_SYMBOLES, ECART_GROUPES_SYMBOLES,
                    COULEUR_CADRE_CATEGORIE, EPAISSEUR_CADRE_CATEGORIE,
                    TAILLE_BOUTON_PAUSE, MARGE_BOUTON_PAUSE)
from jeu import commandes

LARGEUR_BARRE, HAUTEUR_BARRE = 300, 22
LARGEUR_COMPTEUR = 90
MARGE = 15
LARGEUR_CASE_POTION = 24      # px : une case de la réserve (potion de 20 × 22 dedans)
ECART_RESERVES = 12           # px entre la réserve de vie et celle de mana


def dessiner_barre(ecran, police, x, y, valeur, maximum, couleur, nom):
    """Une barre de jauge : fond sombre, partie remplie selon valeur/maximum,
    contour clair, et le texte « nom valeur / maximum » dedans.
    Valeur au-delà du maximum (XP en Ascension illimitée) : barre pleine, et
    le texte « nom valeur » seul."""
    pygame.draw.rect(ecran, COULEUR_FOND_BARRE, (x, y, LARGEUR_BARRE, HAUTEUR_BARRE))
    remplie = LARGEUR_BARRE * min(valeur, maximum) / maximum
    pygame.draw.rect(ecran, couleur, (x, y, remplie, HAUTEUR_BARRE))
    pygame.draw.rect(ecran, COULEUR_TEXTE, (x, y, LARGEUR_BARRE, HAUTEUR_BARRE), 2)  # 2 = contour seul
    ecrit = f"{nom} {valeur}" if valeur > maximum else f"{nom} {valeur} / {maximum}"
    texte = police.render(ecrit, True, COULEUR_TEXTE)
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
    ECART_GROUPES_SYMBOLES px, puis les attaques au contact (1 à 4).
    Si la molette choisit l'attaque (config 2), un cadre vert entoure la
    catégorie choisie (joueur.categorie)."""
    droite_tirs = ecran.get_width() - MARGE
    x = dessiner_symboles(ecran, images["symboles_tirs"], joueur.tir_choisi, droite_tirs)
    milieu = x - ECART_GROUPES_SYMBOLES // 2
    pygame.draw.rect(ecran, COULEUR_BORD_BANDEAU, (milieu - 1, 8, 2, HAUTEUR_BANDEAU - 18))
    droite_techniques = x - ECART_GROUPES_SYMBOLES
    gauche_techniques = dessiner_symboles(ecran, images["symboles_techniques"],
                                          joueur.technique_choisie, droite_techniques)
    if commandes.configuration()["molette"]:
        # (bord gauche, bord droit) du groupe choisi, puis un cadre un peu plus large.
        gauche, droite = ((gauche_techniques, droite_techniques) if joueur.categorie == "contact"
                          else (x, droite_tirs))
        marge = 6
        pygame.draw.rect(ecran, COULEUR_CADRE_CATEGORIE,
                         (gauche - marge, 2, droite - gauche + 2 * marge, HAUTEUR_BANDEAU - 6),
                         EPAISSEUR_CADRE_CATEGORIE)
    return gauche_techniques            # bord gauche des symboles (voir dessiner_interface)


def dessiner_interface(ecran, police, joueur, images, police_etage, numero_etage):
    """La bande du haut (HAUTEUR_BANDEAU px), au-dessus du jeu : barres de PV
    et d'XP côte à côte à gauche, puis le nombre de couteaux en poche. La
    barre de PM est juste sous celle des PV, les réserves de potions sous
    celle d'XP. Les symboles des attaques spéciales sont à droite. Au
    milieu de l'espace libre entre les couteaux et les symboles : le numéro
    de l'étage, en or (police_etage, plus grande)."""
    largeur = ecran.get_width()
    pygame.draw.rect(ecran, COULEUR_BANDEAU, (0, 0, largeur, HAUTEUR_BANDEAU))
    # Trait de 2 px tout en bas de la bande : la limite avec le jeu.
    pygame.draw.rect(ecran, COULEUR_BORD_BANDEAU, (0, HAUTEUR_BANDEAU - 2, largeur, 2))
    gauche_symboles = dessiner_tous_les_symboles(ecran, joueur, images)
    y = 12
    # Compteur d'étage : centré entre le bord droit du compteur de couteaux et
    # le premier symbole.
    droite_couteaux = 3 * MARGE + 2 * LARGEUR_BARRE + LARGEUR_COMPTEUR
    texte = police_etage.render(f"Étage {numero_etage}", True, COULEUR_VICTOIRE)
    ecran.blit(texte, texte.get_rect(center=((droite_couteaux + gauche_symboles) // 2,
                                             HAUTEUR_BANDEAU // 2)))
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


def rect_bouton_pause(ecran):
    """La place du bouton pause : en haut à droite de la vue, juste sous la
    bande, à MARGE_BOUTON_PAUSE px des bords."""
    rect = pygame.Rect(0, 0, TAILLE_BOUTON_PAUSE, TAILLE_BOUTON_PAUSE)
    rect.topright = (ecran.get_width() - MARGE_BOUTON_PAUSE, HAUTEUR_BANDEAU + MARGE_BOUTON_PAUSE)
    return rect


def fabriquer_icone_pause(reprendre, survol):
    """L'image du bouton pause : un disque sombre transparent cerclé de
    blanc, avec deux barres (pause) ou un triangle (reprendre=True : le jeu
    est en pause, un clic le relance). survol : souris dessus, un peu plus
    opaque.

    pygame.draw ne lisse pas les bords (les cercles sont « en escalier »).
    Astuce : on dessine 4 fois plus grand, puis smoothscale réduit l'image
    en faisant la moyenne des pixels, ce qui adoucit les bords. Tout est
    calculé depuis le centre : le dessin est symétrique.
    Sur une Surface SRCALPHA, draw remplace les pixels (transparence
    comprise) sans mélanger : le disque intérieur, dessiné par-dessus le
    disque blanc, ne laisse du blanc que l'anneau du bord."""
    zoom = 4
    taille = TAILLE_BOUTON_PAUSE * zoom
    image = pygame.Surface((taille, taille), pygame.SRCALPHA)
    centre = taille // 2
    fond = (15, 15, 20, 175 if survol else 120)
    blanc = (235, 235, 235, 240 if survol else 200)
    pygame.draw.circle(image, blanc, (centre, centre), centre)              # anneau (2 px une fois réduit)
    pygame.draw.circle(image, fond, (centre, centre), centre - 2 * zoom)    # disque
    if reprendre:
        # Triangle « lecture » : son centre de gravité est à 1/3 de sa
        # largeur ; on le décale pour qu'il ait l'air centré dans le rond.
        h = taille * 0.36                   # hauteur du triangle
        l = h * 0.87                        # largeur (triangle équilatéral)
        x0 = centre - l / 3
        pygame.draw.polygon(image, blanc, [(x0, centre - h / 2), (x0, centre + h / 2), (x0 + l, centre)])
    else:
        largeur_barre, hauteur_barre, ecart = taille * 0.11, taille * 0.38, taille * 0.11
        for x in (centre - ecart / 2 - largeur_barre, centre + ecart / 2):
            pygame.draw.rect(image, blanc, (round(x), round(centre - hauteur_barre / 2),
                                           round(largeur_barre), round(hauteur_barre)),
                             border_radius=round(largeur_barre * 0.3))
    return pygame.transform.smoothscale(image, (TAILLE_BOUTON_PAUSE, TAILLE_BOUTON_PAUSE))


def dessiner_bouton_pause(ecran, icones, en_pause, souris):
    """Le bouton pause (ou « reprendre » pendant la pause). icones : les
    images déjà fabriquées, rangées par (reprendre, survol)."""
    rect = rect_bouton_pause(ecran)
    ecran.blit(icones[(en_pause, rect.collidepoint(souris))], rect)


def ecrire_centre(ecran, police, texte, couleur, y):
    """Écrit `texte` centré horizontalement, son milieu à la hauteur `y`."""
    image = police.render(texte, True, couleur)
    ecran.blit(image, image.get_rect(center=(ecran.get_width() // 2, y)))


def voiler(ecran):
    """Pose un voile noir à moitié transparent sur tout l'écran (une Surface
    avec transparence, SRCALPHA) : le jeu, figé, reste visible derrière
    l'écran de fin."""
    voile = pygame.Surface(ecran.get_size(), pygame.SRCALPHA)
    voile.fill((0, 0, 0, OPACITE_VOILE))
    ecran.blit(voile, (0, 0))


def texte_temps(temps):
    """Durée de la partie (s) en minutes et secondes : 135 -> "2 min 15 s".
    divmod donne le quotient et le reste ; :02d écrit au moins 2 chiffres (5 -> « 05 »)."""
    minutes, secondes = divmod(int(temps), 60)
    return f"{minutes} min {secondes:02d} s"


def dessiner_mort(ecran, polices, joueur, temps, numero_etage):
    """Écran de fin quand le joueur est mort (après son animation de mort) :
    voile sombre, titre, un mot de consolation, résumé de la partie, et les deux
    choix (Entrée : relancer une partie ; Échap : quitter, voir Jeu.gerer_evenements)."""
    voiler(ecran)
    milieu = ecran.get_height() // 2
    ecrire_centre(ecran, polices["titre"], "Vous êtes mort", COULEUR_MORT, milieu - 100)
    ecrire_centre(ecran, polices["texte"], "Ne vous en faites pas, ça arrive même aux meilleurs",
                  COULEUR_TEXTE, milieu - 20)
    resume = f"Étage {numero_etage}   -   Temps : {texte_temps(temps)}   -   XP : {joueur.xp}"
    ecrire_centre(ecran, polices["petit"], resume, COULEUR_TEXTE, milieu + 40)
    ecrire_centre(ecran, polices["petit"], "Entrée : relancer        Échap : quitter",
                  COULEUR_VICTOIRE, milieu + 110)


def dessiner_victoire(ecran, polices, joueur, temps):
    """Écran de fin, quand on sort du donjon : un voile sombre sur le jeu,
    puis les félicitations et un résumé.
    polices : dictionnaire {"titre", "texte", "petit"} créé une fois par Jeu.
    temps : durée de la partie, en secondes."""
    voiler(ecran)
    milieu = ecran.get_height() // 2
    ecrire_centre(ecran, polices["titre"], "Victoire !", COULEUR_VICTOIRE, milieu - 120)
    ecrire_centre(ecran, polices["texte"], "Le dragon est vaincu et vous êtes sorti du donjon.",
                  COULEUR_TEXTE, milieu - 30)
    ecrire_centre(ecran, polices["texte"], "Félicitations, chevalier !", COULEUR_TEXTE, milieu + 15)
    resume = f"Temps : {texte_temps(temps)}   -   XP : {joueur.xp}   -   PV : {joueur.pv} / {joueur.pv_max}"
    ecrire_centre(ecran, polices["petit"], resume, COULEUR_TEXTE, milieu + 80)
    ecrire_centre(ecran, polices["petit"], "Entrée : rejouer        Échap : quitter",
                  COULEUR_VICTOIRE, milieu + 150)
