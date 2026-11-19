"""Génération aléatoire d'un étage en forme de caverne.

Ce fichier n'utilise pas Pygame : il ne manipule que des listes et des
nombres. On peut donc le tester sans ouvrir de fenêtre.

Convention : une case est désignée par (colonne, ligne), c'est-à-dire (x, y).
La grille est une liste de lignes, donc on y accède avec grille[ligne][colonne].
"""

from collections import deque

from config import (MUR, SOL, ESCALIER, PROPORTION_SOL, NB_MONSTRES_MIN,
                    NB_MONSTRES_MAX, DISTANCE_MIN_MONSTRES)

# Les 4 déplacements possibles d'une case à sa voisine : droite, gauche, bas, haut
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def creuser_caverne(largeur, hauteur, rng):
    """Marche aléatoire (« drunkard's walk »).

    On part d'une grille entièrement en murs. Un creuseur part du centre,
    fait des pas au hasard et transforme en sol chaque mur sur lequel il
    passe. Comme il avance case par case, tout le sol creusé est relié.
    Renvoie (grille, case_de_depart).
    """
    grille = [[MUR] * largeur for _ in range(hauteur)]

    x, y = largeur // 2, hauteur // 2
    depart = (x, y)
    grille[y][x] = SOL

    # On ne creuse jamais la bordure : l'étage reste fermé par des murs.
    surface_interieure = (largeur - 2) * (hauteur - 2)
    objectif = int(PROPORTION_SOL * surface_interieure)
    nb_sol = 1

    while nb_sol < objectif:
        dx, dy = rng.choice(DIRECTIONS)
        nx, ny = x + dx, y + dy
        if 1 <= nx < largeur - 1 and 1 <= ny < hauteur - 1:
            x, y = nx, ny
            if grille[y][x] == MUR:
                grille[y][x] = SOL
                nb_sol += 1

    return grille, depart


def calculer_distances(grille, depart):
    """Parcours en largeur (BFS) depuis la case de départ.

    Renvoie un dictionnaire {case: distance en nombre de pas} contenant
    TOUTES les cases accessibles. Une case absente du dictionnaire est
    donc inaccessible.
    """
    distances = {depart: 0}
    file = deque([depart])          # file d'attente des cases à explorer

    while file:
        x, y = file.popleft()       # on prend la plus ancienne case ajoutée
        for dx, dy in DIRECTIONS:
            voisin = (x + dx, y + dy)
            vx, vy = voisin
            # Pas de test de sortie de grille : la bordure est toujours en mur.
            if grille[vy][vx] != MUR and voisin not in distances:
                distances[voisin] = distances[(x, y)] + 1
                file.append(voisin)

    return distances


def generer_etage(largeur, hauteur, rng):
    """Crée un étage complet.

    rng est un générateur aléatoire (random.Random) : avec la même graine,
    on obtient exactement le même étage, ce qui aide à reproduire un bug.

    Renvoie un dictionnaire :
      grille          : liste de listes de MUR / SOL / ESCALIER
      depart          : case d'apparition du joueur
      escalier        : case de l'escalier
      cases_monstres  : liste des cases où placer un monstre
    """
    grille, depart = creuser_caverne(largeur, hauteur, rng)
    distances = calculer_distances(grille, depart)

    # Escalier sur la case accessible la plus éloignée du départ.
    escalier = max(distances, key=distances.get)
    ex, ey = escalier
    grille[ey][ex] = ESCALIER

    # Vérification demandée dans le cahier des charges. Elle ne devrait
    # jamais échouer (escalier choisi parmi les cases accessibles), mais
    # elle protège contre une future modification de la génération.
    if escalier not in calculer_distances(grille, depart):
        raise RuntimeError("Escalier inaccessible : génération à corriger")

    # Monstres : assez loin du départ, pas sur l'escalier, un par case.
    candidates = [case for case, d in distances.items()
                  if d >= DISTANCE_MIN_MONSTRES and case != escalier]
    nb_monstres = rng.randint(NB_MONSTRES_MIN, NB_MONSTRES_MAX)
    nb_monstres = min(nb_monstres, len(candidates))   # sécurité, petite carte
    cases_monstres = rng.sample(candidates, nb_monstres)

    return {
        "grille": grille,
        "depart": depart,
        "escalier": escalier,
        "cases_monstres": cases_monstres,
    }
