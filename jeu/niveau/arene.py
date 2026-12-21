"""Salle du dragon (dernier étage) : toujours la même, sans hasard (sauf la
place des petits décors), de taille fixe LARGEUR_ARENE × HAUTEUR_ARENE.

Ce fichier n'utilise pas Pygame (comme generation.py) : il ne fait que
remplir une grille. Il renvoie le même dictionnaire que generer_etage, plus
les cases de lave : Etage n'a donc presque rien à changer pour l'utiliser.

Forme (réglages dans config.py, en pixels, convertis en cases) :
  - toute la zone jouable est du sol : une grande salle pour le combat ;
  - ses quatre coins sont « en escalier » (COINS_ARENE) ;
  - au centre, une flaque de lave (sa forme est lue sur le dessin, voir
    images.cases_flaque), posée sur l'escalier de sortie ;
  - le dragon apparaît au centre de la lave : il vole (Dragon.VOLE), la lave
    ne l'arrête pas ;
  - le joueur entre toujours par une porte dans le mur de gauche, en
    marchant vers la droite (de profil).
La lave s'évapore quand le dragon est vaincu : voir Etage.mettre_a_jour_lave.
"""

from config import (MUR, SOL, LAVE, MARGE_BORD, COINS_ARENE, PASSAGE_ARENE,
                    NB_DECORS_MIN, NB_DECORS_MAX)
from jeu.niveau.generation import RAYON_MUR, choisir_cases_espacees, en_cases
from jeu.niveau.grille import entouree_de_sol

SENS_ENTREE_ARENE = "droite"    # il sort de la porte en marchant vers la droite
COTE_ESCALIER_ARENE = "bas"     # marches tournées vers le bas : on le prend en montant


def sans_lave(grille):
    """Copie de la grille où la lave compte comme du mur : pour savoir où
    l'on peut MARCHER (la lave bloque les pas, pas les tirs)."""
    return [[MUR if valeur == LAVE else valeur for valeur in ligne] for ligne in grille]


def generer_arene(largeur, hauteur, rng, forme_lave):
    """La salle du dragon, pour une grille de `largeur` × `hauteur` cases
    (LARGEUR_ARENE × HAUTEUR_ARENE : tout est placé par rapport au centre et
    aux bords). `forme_lave` : la forme de la flaque (images.cases_flaque).
    Renvoie le même dictionnaire que generation.generer_etage, plus
    "cases_lave" (ensemble des cases de lave) et "coin_lave" (case du coin
    haut-gauche du rectangle de la flaque)."""
    grille = [[MUR] * largeur for _ in range(hauteur)]
    # Zone jouable : de `gauche` à `droite` (exclu) et de `haut` à `bas` (exclu).
    gauche, droite = MARGE_BORD, largeur - MARGE_BORD
    haut, bas = MARGE_BORD, hauteur - MARGE_BORD
    for y in range(haut, bas):
        for x in range(gauche, droite):
            grille[y][x] = SOL

    # Coins en escalier : chaque rectangle (x, y, largeur, hauteur), mesuré
    # depuis le coin haut-gauche de la zone jouable, est reporté dans les
    # quatre coins par symétrie (droite - 1 - x : la même distance depuis
    # le bord droit ; bas - 1 - y : depuis le bas).
    for rect in COINS_ARENE:
        rx, ry, rl, rh = (en_cases(v) for v in rect)
        for dy in range(rh):
            for dx in range(rl):
                x, y = rx + dx, ry + dy
                for cx, cy in ((gauche + x, haut + y), (droite - 1 - x, haut + y),
                               (gauche + x, bas - 1 - y), (droite - 1 - x, bas - 1 - y)):
                    grille[cy][cx] = MUR

    cx, cy = largeur // 2, hauteur // 2     # centre de la salle
    # Passage à mi-hauteur : on rend au sol les lignes cy - demi à cy + demi
    # (PASSAGE_ARENE px de haut), même si les coins y avaient mis de la roche.
    # Sans ça, sur un petit écran, les coins du haut et du bas se rejoignent
    # presque et la porte du joueur débouche dans un couloir trop étroit.
    demi = en_cases(PASSAGE_ARENE) // 2
    for y in range(cy - demi, cy + demi + 1):
        for x in range(gauche, droite):
            grille[y][x] = SOL

    # Escalier au centre, sous la lave.
    escalier = (cx, cy)

    # Lave : la forme du dessin (forme_lave = (cases, (colonnes, lignes)), voir
    # images.cases_flaque), son rectangle centré sur la case du centre, donc
    # sur l'escalier. coin_lave : case du coin haut-gauche de ce rectangle.
    cases_dessin, (colonnes, lignes) = forme_lave
    coin_lave = (cx - colonnes // 2, cy - lignes // 2)
    cases_lave = set()
    for dx, dy in cases_dessin:
        x, y = coin_lave[0] + dx, coin_lave[1] + dy
        grille[y][x] = LAVE
        cases_lave.add((x, y))

    # Le dragon : au centre de la lave (le centre de sa hitbox sur la case
    # du milieu de la flaque, qui est aussi celle de l'escalier).
    case_dragon = (cx, cy)
    # Le joueur : contre le mur de gauche, à mi-hauteur. Deux cases derrière
    # lui, c'est la roche du bord : la porte y est creusée (voir
    # sorties.placement_porte, qui met le bord du mur 1,5 case derrière lui).
    depart = (gauche + 1, cy)

    # Petits décors (os, crânes…) au hasard, loin des murs ET de la lave.
    marche = sans_lave(grille)
    degagees = [(x, y) for y in range(hauteur) for x in range(largeur)
                if entouree_de_sol(marche, (x, y), RAYON_MUR)]
    cases_decors = choisir_cases_espacees(degagees, rng.randint(NB_DECORS_MIN, NB_DECORS_MAX),
                                          [depart, escalier, case_dragon], rng)
    return {
        "grille": grille,
        "depart": depart,
        "escalier": escalier,
        "cote_escalier": COTE_ESCALIER_ARENE,
        "cases_monstres": [case_dragon],
        "cases_decors": cases_decors,
        "sens_sortie": SENS_ENTREE_ARENE,
        "cases_lave": cases_lave,
        "coin_lave": coin_lave,
    }
