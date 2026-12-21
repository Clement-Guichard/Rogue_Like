"""Outils sur la grille d'un étage, utilisés par la génération, l'étage et
les monstres.

Ce fichier n'utilise pas Pygame : on peut le tester sans ouvrir de fenêtre.

Convention : une case est désignée par (colonne, ligne), c'est-à-dire (x, y).
La grille est une liste de lignes : on lit une case avec grille[ligne][colonne].
"""

from collections import deque

from config import TAILLE_CASE, MUR

# Déplacements d'une case vers ses voisines.
# L'ordre compte : la génération tire ses directions dans VOISINES_4, donc le
# changer changerait les étages obtenus avec une même graine.
VOISINES_4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]     # droite, gauche, bas, haut
VOISINES_8 = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
              if (dx, dy) != (0, 0)]                # les 4 + les diagonales


# --- Cases et pixels ---

def case_du_point(x, y):
    """Case qui contient le point (x, y), donné en pixels.
    // est la division entière : 37 // 15 = 2."""
    return int(x // TAILLE_CASE), int(y // TAILLE_CASE)


def centre_case(case):
    """Centre d'une case, en pixels (pratique pour placer une entité)."""
    colonne, ligne = case
    return (colonne * TAILLE_CASE + TAILLE_CASE // 2,
            ligne * TAILLE_CASE + TAILLE_CASE // 2)


# --- Questions sur la grille ---

def cases_libres(grille):
    """Ensemble des cases qui ne sont pas du mur (sol ou escalier)."""
    return {(x, y) for y, ligne in enumerate(grille)
            for x, valeur in enumerate(ligne) if valeur != MUR}


def entouree_de_sol(grille, case, rayon, rayon_y=None):
    """Vrai si toutes les cases à au plus `rayon` cases de `case`
    (diagonales comprises) ne sont pas du mur.
    `rayon_y` : un autre rayon pour la hauteur (None = le même). On teste
    alors un rectangle de (2 rayon + 1) × (2 rayon_y + 1) cases : un
    monstre plus large que haut (voir Monstre.gabarit)."""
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
    """Distance (en pas) de chaque case atteignable depuis `depart`.

    C'est un « parcours en largeur » (BFS, breadth-first search) : on part
    de `depart`, on visite ses voisines (distance 1), puis les voisines de
    celles-ci (distance 2), etc. La file d'attente (deque) garantit qu'on
    traite les cases dans l'ordre de leur distance : chaque case reçoit
    donc la plus petite distance possible.

    libres       : cases où l'on a le droit de passer (un ensemble)
    voisines     : VOISINES_4 ou VOISINES_8
    distance_max : on s'arrête à cette distance (None = pas de limite)

    depart       : une case, ou une LISTE de cases (toutes à distance 0 :
                   voir cases_proches)

    Renvoie un dictionnaire {case: distance}. Une case absente est
    inatteignable (ou plus loin que distance_max).
    Utilisé trois fois : vérifier qu'une caverne est d'un seul tenant,
    placer l'escalier le plus loin possible, et guider les monstres.
    """
    departs = depart if isinstance(depart, list) else [depart]
    distances = {case: 0 for case in departs}
    file = deque(departs)
    while file:
        case = file.popleft()           # la plus ancienne case ajoutée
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
    """Cases de `libres` dans le rectangle de `rayons` (rx, ry) cases autour
    de `case`. S'il n'y en a aucune, on élargit le rectangle d'une case, au
    plus `elargir` fois (liste vide si toujours rien).
    Sert de départ à la carte des distances d'un gros monstre : quand le
    joueur est collé à un mur, sa propre case n'est pas une case où ce
    monstre tient (voir Monstre.gabarit), mais celles d'à côté, si."""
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
    """Case voisine de `case` (8 directions) la plus proche du but d'après
    la carte des distances, ou None si aucune voisine n'est sur la carte.
    Un pas en diagonale n'est permis que si les deux cases qu'il « frôle »
    (à côté et au-dessus / en dessous) sont aussi sur la carte : sinon, le
    monstre couperait le coin d'un mur et s'y accrocherait."""
    x, y = case
    voisines = [(x + dx, y + dy) for dx, dy in VOISINES_8
                if (x + dx, y + dy) in carte
                and (x + dx, y) in carte and (x, y + dy) in carte]
    return min(voisines, key=carte.get) if voisines else None
