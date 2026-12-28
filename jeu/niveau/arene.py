"""Salle du dragon : toujours la même, sauf la place des petits décors.

  - une grande salle aux coins en escalier (COINS_ARENE) ;
  - au centre, une flaque de lave posée sur l'escalier de sortie ;
  - le dragon apparaît au-dessus de la lave, qui s'évapore quand il est vaincu
    (voir Etage.mettre_a_jour_lave) ;
  - le joueur entre par une porte dans le mur de gauche.

Comme generation.py, ce fichier ne fait que remplir une grille, sans Pygame.
"""

from config import (MUR, SOL, LAVE, MARGE_BORD, COINS_ARENE, PASSAGE_ARENE,
                    NB_DECORS_MIN, NB_DECORS_MAX)
from niveau.generation import RAYON_MUR, choisir_cases_espacees, en_cases
from niveau.grille import entouree_de_sol

SENS_ENTREE_ARENE = "droite"    # sens de marche du joueur qui sort de la porte
COTE_ESCALIER_ARENE = "bas"


def sans_lave(grille):
    """Copie de la grille où la lave compte comme du mur, pour savoir où l'on peut marcher."""
    return [[MUR if valeur == LAVE else valeur for valeur in ligne] for ligne in grille]


def generer_arene(largeur, hauteur, rng, forme_lave):
    """La salle du dragon, pour une grille de `largeur` × `hauteur` cases.
    forme_lave : cases et dimensions de la flaque (voir images.cases_flaque).
    Renvoie le même dictionnaire que generation.generer_etage, plus "cases_lave" et
    "coin_lave" (case du coin haut-gauche de la flaque)."""
    grille = [[MUR] * largeur for _ in range(hauteur)]
    gauche, droite = MARGE_BORD, largeur - MARGE_BORD
    haut, bas = MARGE_BORD, hauteur - MARGE_BORD
    for y in range(haut, bas):
        for x in range(gauche, droite):
            grille[y][x] = SOL

    # Coins : chaque rectangle est reporté dans les quatre coins par symétrie.
    for rect in COINS_ARENE:
        rx, ry, rl, rh = (en_cases(v) for v in rect)
        for dy in range(rh):
            for dx in range(rl):
                x, y = rx + dx, ry + dy
                for cx, cy in ((gauche + x, haut + y), (droite - 1 - x, haut + y),
                               (gauche + x, bas - 1 - y), (droite - 1 - x, bas - 1 - y)):
                    grille[cy][cx] = MUR

    cx, cy = largeur // 2, hauteur // 2     # centre de la salle
    # Passage libre à mi-hauteur, devant la porte, même si les coins l'avaient bouché
    demi = en_cases(PASSAGE_ARENE) // 2
    for y in range(cy - demi, cy + demi + 1):
        for x in range(gauche, droite):
            grille[y][x] = SOL

    escalier = (cx, cy)

    # Lave : la forme du dessin, centrée sur l'escalier
    cases_dessin, (colonnes, lignes) = forme_lave
    coin_lave = (cx - colonnes // 2, cy - lignes // 2)
    cases_lave = set()
    for dx, dy in cases_dessin:
        x, y = coin_lave[0] + dx, coin_lave[1] + dy
        grille[y][x] = LAVE
        cases_lave.add((x, y))

    case_dragon = (cx, cy)
    # Le joueur part contre le mur de gauche, où la porte sera creusée (sorties.placement_porte).
    depart = (gauche + 1, cy)

    # Petits décors au hasard, loin des murs et de la lave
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
