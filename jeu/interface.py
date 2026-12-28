"""Interface affichée pendant la partie (bande du haut, bouton pause) et écrans de fin."""

import pygame

from config import (NAVIGATEUR, COULEUR_PV, COULEUR_PM, COULEUR_XP, COULEUR_FOND_BARRE, COULEUR_TEXTE,
                    COULEUR_VICTOIRE, OPACITE_VOILE, XP_MAX, COULEUR_MORT,
                    RESERVE_POTIONS_MAX, HAUTEUR_BANDEAU, COULEUR_BANDEAU,
                    COULEUR_BORD_BANDEAU, ECART_SYMBOLES, ECART_GROUPES_SYMBOLES,
                    COULEUR_CADRE_CATEGORIE, EPAISSEUR_CADRE_CATEGORIE,
                    TAILLE_BOUTON_PAUSE, MARGE_BOUTON_PAUSE)

LARGEUR_BARRE, HAUTEUR_BARRE = 300, 22
LARGEUR_COMPTEUR = 90
MARGE = 15
LARGEUR_CASE_POTION = 24
ECART_RESERVES = 12           # px entre la réserve de vie et celle de mana

# Ce que fait Échap sur les écrans de fin
ECHAP_FIN = "accueil" if NAVIGATEUR else "quitter"


def dessiner_barre(ecran, police, x, y, valeur, maximum, couleur, nom):
    """Une jauge, avec le texte « nom valeur / maximum ». Au-delà du maximum (l'XP en mode
    Ascension), elle reste pleine et le texte ne montre que la valeur."""
    pygame.draw.rect(ecran, COULEUR_FOND_BARRE, (x, y, LARGEUR_BARRE, HAUTEUR_BARRE))
    remplie = LARGEUR_BARRE * min(valeur, maximum) / maximum
    pygame.draw.rect(ecran, couleur, (x, y, remplie, HAUTEUR_BARRE))
    pygame.draw.rect(ecran, COULEUR_TEXTE, (x, y, LARGEUR_BARRE, HAUTEUR_BARRE), 2)
    ecrit = f"{nom} {valeur}" if valeur > maximum else f"{nom} {valeur} / {maximum}"
    texte = police.render(ecrit, True, COULEUR_TEXTE)
    ecran.blit(texte, texte.get_rect(midleft=(x + 10, y + HAUTEUR_BARRE // 2)))


def dessiner_compteur(ecran, police, x, y, icone, nombre):
    """Une icône puis « × nombre »."""
    pygame.draw.rect(ecran, COULEUR_FOND_BARRE, (x, y, LARGEUR_COMPTEUR, HAUTEUR_BARRE))
    pygame.draw.rect(ecran, COULEUR_TEXTE, (x, y, LARGEUR_COMPTEUR, HAUTEUR_BARRE), 2)
    milieu = y + HAUTEUR_BARRE // 2
    ecran.blit(icone, icone.get_rect(midleft=(x + 8, milieu)))
    texte = police.render(f"× {nombre}", True, COULEUR_TEXTE)
    ecran.blit(texte, texte.get_rect(midleft=(x + 16 + icone.get_width(), milieu)))


def dessiner_reserve(ecran, x, y, tailles, images_tailles):
    """Une rangée de cases, avec une potion dans chaque case occupée. Renvoie le x où elle
    se termine."""
    for i in range(RESERVE_POTIONS_MAX):
        case = pygame.Rect(x + i * LARGEUR_CASE_POTION, y, LARGEUR_CASE_POTION, HAUTEUR_BARRE)
        pygame.draw.rect(ecran, COULEUR_FOND_BARRE, case)
        pygame.draw.rect(ecran, COULEUR_TEXTE, case, 1)
        if i < len(tailles):
            image = images_tailles[tailles[i]][0]
            ecran.blit(image, image.get_rect(center=case.center))
    return x + RESERVE_POTIONS_MAX * LARGEUR_CASE_POTION


def dessiner_symboles(ecran, symboles, choisie, x):
    """Un groupe de symboles d'attaques spéciales, dessiné de droite à gauche à partir de
    son bord droit `x`. L'attaque choisie est en bleu, les autres en rouge. Renvoie le x de
    son bord gauche."""
    for nom, images in reversed(list(symboles.items())):
        image = images["bleu" if nom == choisie else "rouge"]
        x -= image.get_width()
        ecran.blit(image, image.get_rect(midleft=(x, HAUTEUR_BANDEAU // 2)))
        x -= ECART_SYMBOLES
    return x + ECART_SYMBOLES


def dessiner_tous_les_symboles(ecran, joueur, images):
    """En haut à droite : les attaques au contact, un trait, puis les tirs spéciaux. Un
    cadre entoure la catégorie que la molette fait défiler. Renvoie le bord gauche des
    symboles."""
    droite_tirs = ecran.get_width() - MARGE
    x = dessiner_symboles(ecran, images["symboles_tirs"], joueur.tir_choisi, droite_tirs)
    milieu = x - ECART_GROUPES_SYMBOLES // 2
    pygame.draw.rect(ecran, COULEUR_BORD_BANDEAU, (milieu - 1, 8, 2, HAUTEUR_BANDEAU - 18))
    droite_techniques = x - ECART_GROUPES_SYMBOLES
    gauche_techniques = dessiner_symboles(ecran, images["symboles_techniques"],
                                          joueur.technique_choisie, droite_techniques)
    gauche, droite = ((gauche_techniques, droite_techniques) if joueur.categorie == "contact"
                      else (x, droite_tirs))
    marge = 6
    pygame.draw.rect(ecran, COULEUR_CADRE_CATEGORIE,
                     (gauche - marge, 2, droite - gauche + 2 * marge, HAUTEUR_BANDEAU - 6),
                     EPAISSEUR_CADRE_CATEGORIE)
    return gauche_techniques


def dessiner_interface(ecran, police, joueur, images, police_etage, numero_etage):
    """La bande du haut, de gauche à droite : barres de PV et de PM, barre d'XP et réserves
    de potions, couteaux, numéro de l'étage, symboles des attaques spéciales."""
    largeur = ecran.get_width()
    pygame.draw.rect(ecran, COULEUR_BANDEAU, (0, 0, largeur, HAUTEUR_BANDEAU))
    pygame.draw.rect(ecran, COULEUR_BORD_BANDEAU, (0, HAUTEUR_BANDEAU - 2, largeur, 2))
    gauche_symboles = dessiner_tous_les_symboles(ecran, joueur, images)
    y = 12
    # Numéro de l'étage, centré entre les couteaux et les symboles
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
    x = 2 * MARGE + LARGEUR_BARRE
    x = dessiner_reserve(ecran, x, y_pm, joueur.reserve["vie"], images["potions"])
    dessiner_reserve(ecran, x + ECART_RESERVES, y_pm, joueur.reserve["mana"], images["potions_mana"])


def rect_bouton_pause(ecran):
    """La place du bouton pause, dans le coin en haut à droite de la vue."""
    rect = pygame.Rect(0, 0, TAILLE_BOUTON_PAUSE, TAILLE_BOUTON_PAUSE)
    rect.topright = (ecran.get_width() - MARGE_BOUTON_PAUSE, HAUTEUR_BANDEAU + MARGE_BOUTON_PAUSE)
    return rect


def fabriquer_icone_pause(reprendre, survol):
    """L'image du bouton pause : un disque transparent avec deux barres, ou un triangle si
    le jeu est déjà en pause. survol : plus opaque quand la souris est dessus.

    pygame.draw ne lisse pas les bords : on dessine 4 fois plus grand, puis smoothscale
    réduit l'image en faisant la moyenne des pixels."""
    zoom = 4
    taille = TAILLE_BOUTON_PAUSE * zoom
    image = pygame.Surface((taille, taille), pygame.SRCALPHA)
    centre = taille // 2
    fond = (15, 15, 20, 175 if survol else 120)
    blanc = (235, 235, 235, 240 if survol else 200)
    pygame.draw.circle(image, blanc, (centre, centre), centre)
    pygame.draw.circle(image, fond, (centre, centre), centre - 2 * zoom)    # laisse un anneau blanc
    if reprendre:
        # Le centre de gravité du triangle, à 1/3 de sa largeur, est au centre du disque.
        h = taille * 0.36
        l = h * 0.87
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
    """Dessine l'icône du bouton. icones : images rangées par (reprendre, survol)."""
    rect = rect_bouton_pause(ecran)
    ecran.blit(icones[(en_pause, rect.collidepoint(souris))], rect)


def ecrire_centre(ecran, police, texte, couleur, y):
    """Écrit `texte` centré horizontalement, à la hauteur `y`."""
    image = police.render(texte, True, couleur)
    ecran.blit(image, image.get_rect(center=(ecran.get_width() // 2, y)))


def voiler(ecran):
    """Pose un voile noir transparent sur tout l'écran : le jeu reste visible derrière."""
    voile = pygame.Surface(ecran.get_size(), pygame.SRCALPHA)
    voile.fill((0, 0, 0, OPACITE_VOILE))
    ecran.blit(voile, (0, 0))


def texte_temps(temps):
    """Durée (s) en minutes et secondes : 135 -> « 2 min 15 s »."""
    minutes, secondes = divmod(int(temps), 60)
    return f"{minutes} min {secondes:02d} s"


def dessiner_mort(ecran, polices, joueur, temps, numero_etage):
    """Écran de fin quand le joueur est mort."""
    voiler(ecran)
    milieu = ecran.get_height() // 2
    ecrire_centre(ecran, polices["titre"], "Vous êtes mort", COULEUR_MORT, milieu - 100)
    ecrire_centre(ecran, polices["texte"], "Ne vous en faites pas, ça arrive même aux meilleurs",
                  COULEUR_TEXTE, milieu - 20)
    resume = f"Étage {numero_etage}   -   Temps : {texte_temps(temps)}   -   XP : {joueur.xp}"
    ecrire_centre(ecran, polices["petit"], resume, COULEUR_TEXTE, milieu + 40)
    ecrire_centre(ecran, polices["petit"], f"Entrée : relancer        Échap : {ECHAP_FIN}",
                  COULEUR_VICTOIRE, milieu + 110)


def dessiner_victoire(ecran, polices, joueur, temps):
    """Écran de fin quand le joueur est sorti du donjon."""
    voiler(ecran)
    milieu = ecran.get_height() // 2
    ecrire_centre(ecran, polices["titre"], "Victoire !", COULEUR_VICTOIRE, milieu - 120)
    ecrire_centre(ecran, polices["texte"], "Le dragon est vaincu et vous êtes sorti du donjon.",
                  COULEUR_TEXTE, milieu - 30)
    ecrire_centre(ecran, polices["texte"], "Félicitations, chevalier !", COULEUR_TEXTE, milieu + 15)
    resume = f"Temps : {texte_temps(temps)}   -   XP : {joueur.xp}   -   PV : {joueur.pv} / {joueur.pv_max}"
    ecrire_centre(ecran, polices["petit"], resume, COULEUR_TEXTE, milieu + 80)
    ecrire_centre(ecran, polices["petit"], f"Entrée : rejouer        Échap : {ECHAP_FIN}",
                  COULEUR_VICTOIRE, milieu + 150)
