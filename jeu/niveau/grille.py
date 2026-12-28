"""Outils sur la grille d'un étage, utilisés par la génération, l'étage et les monstres.

Convention : une case est désignée par (colonne, ligne), c'est-à-dire (x, y), mais la
grille est une liste de lignes : on lit une case avec grille[ligne][colonne].
"""

from collections import deque

from config import TAILLE_CASE, MUR

# Déplacements d'une case vers ses voisines. L'ordre compte : la génération tire ses
# directions dans VOISINES_4, le changer donnerait d'autres étages avec une même graine.
VOISINES_4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]     # droite, gauche, bas, haut
VOISINES_8 = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
              if (dx, dy) != (0, 0)]                # les 4 + les diagonales


# --- Cases et pixels ---

def case_du_point(x, y):
    """Case qui contient le point (x, y), donné en pixels."""
    return int(x // TAILLE_CASE), int(y // TAILLE_CASE)


def centre_case(case):
    """Centre d'une case, en pixels."""
    colonne, ligne = case
    return (colonne * TAILLE_CASE + TAILLE_CASE // 2,
            ligne * TAILLE_CASE + TAILLE_CASE // 2)


# --- Questions sur la grille ---

def cases_libres(grille):
    """Ensemble des cases qui ne sont pas du mur."""
    return {(x, y) for y, ligne in enumerate(grille)
            for x, valeur in enumerate(ligne) if valeur != MUR}


def entouree_de_sol(grille, case, rayon, rayon_y=None):
    """Vrai si toutes les cases à au plus `rayon` cases de `case`, diagonales comprises,
    ne sont pas du mur. rayon_y : rayon en hauteur, s'il est différent."""
    if rayon_y is None:
        rayon_y = rayon
    x, y = case
    hauteur, largeur = len(grille), len(grille[0])
    if not (rayon <= x < largeur - rayon and rayon_y <= y < hauteur - rayon_y):
        return False
    return all(grille[y + dy][x + dx] != MUR
               for dy in range(-rayon_y, rayon_y + 1)
               for dx in range(-rayon, rayon + 1))


# --- Parcours en largeur ---

def parcours_en_largeur(depart, libres, voisines, distance_max=None):
    """Distance (en pas) de chaque case atteignable depuis `depart`, sous la forme d'un
    dictionnaire {case: distance}. Une case absente est inatteignable.

    Parcours en largeur (BFS) : on visite les voisines du départ, puis les voisines de
    celles-ci, etc. La file traite les cases par distance croissante, donc chacune
    reçoit la plus petite distance possible.

    depart       : une case, ou une liste de cases (toutes à distance 0)
    libres       : ensemble des cases où l'on a le droit de passer
    voisines     : VOISINES_4 ou VOISINES_8
    distance_max : distance à laquelle on s'arrête (None = pas de limite)"""
    departs = depart if isinstance(depart, list) else [depart]
    distances = {case: 0 for case in departs}
    file = deque(departs)
    while file:
        case = file.popleft()
        d = distances[case]
        if distance_max is not None and d >= distance_max:
            continue
        x, y = case
        for dx, dy in voisines:
            voisine = (x + dx, y + dy)
            if voisine in libres and voisine not in distances:
                distances[voisine] = d + 1
                file.append(voisine)
    return distances


def cases_proches(case, libres, rayons, elargir=3):
    """Cases de `libres` dans le rectangle de `rayons` (rx, ry) cases autour de `case`,
    élargi d'une case à la fois, au plus `elargir` fois, tant qu'il n'y en a aucune.

    Sert de départ à la carte des distances d'un gros monstre : quand le joueur est
    collé à un mur, ce monstre ne tient pas sur sa case, mais tient à côté."""
    x, y = case
    rx, ry = rayons
    for marge in range(elargir + 1):
        proches = [(x + dx, y + dy)
                   for dy in range(-ry - marge, ry + marge + 1)
                   for dx in range(-rx - marge, rx + marge + 1)
                   if (x + dx, y + dy) in libres]
        if proches:
            return proches
    return []


def prochaine_case(carte, case):
    """Case voisine de `case` la plus proche du but d'après la carte des distances, ou
    None. Un pas en diagonale n'est permis que si les deux cases qu'il frôle sont aussi
    sur la carte : le monstre s'accrocherait sinon au coin d'un mur."""
    x, y = case
    voisines = [(x + dx, y + dy) for dx, dy in VOISINES_8
                if (x + dx, y + dy) in carte
                and (x + dx, y) in carte and (x, y + dy) in carte]
    return min(voisines, key=carte.get) if voisines else None
