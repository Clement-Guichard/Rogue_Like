"""Génération aléatoire d'un étage en forme de caverne.

Ce fichier n'utilise pas Pygame : il ne manipule que des listes et des
nombres. On peut donc le tester sans ouvrir de fenêtre.

Convention : une case est désignée par (colonne, ligne), c'est-à-dire (x, y).
La grille est une liste de lignes, donc on y accède avec grille[ligne][colonne].

Les distances de config.py sont en PIXELS (largeur d'un couloir, écart
entre monstres…) : elles ne dépendent pas de la taille des cases. On les
convertit ici en nombre de cases avec en_cases().
"""

import math
from collections import deque

from config import (MUR, SOL, ESCALIER, TAILLE_CASE, MARGE_BORD, SOL_MIN,
                    SOL_MAX, LARGEUR_PASSAGE_MIN, EPAISSEUR_MUR_MIN,
                    TAILLE_MASSIF, LONGUEUR_MASSIF, PART_MASSIFS_BORD,
                    PERSISTANCE, DEGAGEMENT_MUR, ECART_MIN,
                    TAILLE_HITBOX_JOUEUR, NB_MONSTRES_MIN, NB_MONSTRES_MAX,
                    DISTANCE_MIN_MONSTRES, NB_DECORS_MIN, NB_DECORS_MAX)

# Les 4 déplacements possibles d'une case à sa voisine : droite, gauche, bas, haut
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def en_cases(pixels):
    """Nombre de cases nécessaire pour couvrir `pixels` (arrondi au-dessus)."""
    return math.ceil(pixels / TAILLE_CASE)


# Conversions faites une fois pour toutes, au chargement du fichier.
PASSAGE = en_cases(LARGEUR_PASSAGE_MIN)              # passage le plus étroit, en cases
EPAISSEUR = en_cases(EPAISSEUR_MUR_MIN)              # mur le plus fin, en cases
MASSIF_MIN, MASSIF_MAX = (en_cases(t) for t in TAILLE_MASSIF)
RAYON_MUR = en_cases(DEGAGEMENT_MUR)                 # sol exigé autour d'un élément
RAYON_JOUEUR = en_cases(TAILLE_HITBOX_JOUEUR / 2)    # sol exigé autour du départ/escalier
RAYON_DEPART = PASSAGE                               # zone toujours libre autour du départ
ECART = en_cases(ECART_MIN)                          # écart entre deux éléments
DISTANCE_MONSTRES = en_cases(DISTANCE_MIN_MONSTRES)  # en pas de chemin
ESSAIS_MAX = 20                                      # tentatives pour tomber dans [SOL_MIN, SOL_MAX]


# --- Outils sur la grille ---

def cases_interieures(largeur, hauteur):
    """Toutes les cases de la zone jouable (la grille moins la marge)."""
    return [(x, y) for y in range(MARGE_BORD, hauteur - MARGE_BORD)
            for x in range(MARGE_BORD, largeur - MARGE_BORD)]


def proportion_sol(grille):
    """Part de la zone jouable occupée par du sol (entre 0 et 1)."""
    interieur = cases_interieures(len(grille[0]), len(grille))
    return sum(grille[y][x] != MUR for x, y in interieur) / len(interieur)


def zone_accessible(grille, depart):
    """Ensemble des cases de sol qu'on peut atteindre depuis `depart`."""
    vues = {depart}
    file = deque([depart])
    while file:
        x, y = file.popleft()
        for dx, dy in DIRECTIONS:
            voisin = (x + dx, y + dy)
            if grille[voisin[1]][voisin[0]] != MUR and voisin not in vues:
                vues.add(voisin)
                file.append(voisin)
    return vues


def ouverture(grille, valeur, cote):
    """Supprime les morceaux trop fins d'une matière (sol ou mur).

    Une case `valeur` n'est gardée que si elle appartient à au moins un
    carré cote × cote entièrement fait de `valeur`. Les autres changent de
    matière. Avec valeur=SOL : plus aucun passage plus étroit que `cote`.
    Avec valeur=MUR : plus aucun mur plus fin que `cote`.
    (En traitement d'image, on appelle ça une « ouverture morphologique ».)
    Renvoie le nombre de cases changées.
    """
    hauteur, largeur = len(grille), len(grille[0])
    gardees = set()
    for y in range(MARGE_BORD, hauteur - MARGE_BORD - cote + 1):
        for x in range(MARGE_BORD, largeur - MARGE_BORD - cote + 1):
            carre = [(x + i, y + j) for j in range(cote) for i in range(cote)]
            if all(grille[cy][cx] == valeur for cx, cy in carre):
                gardees.update(carre)
    autre = SOL if valeur == MUR else MUR
    changees = 0
    for x, y in cases_interieures(largeur, hauteur):
        if grille[y][x] == valeur and (x, y) not in gardees:
            grille[y][x] = autre
            changees += 1
    return changees


def reboucher_isoles(grille, depart):
    """Transforme en roche le sol qu'on ne peut pas atteindre depuis le
    départ. Renvoie le nombre de cases changées."""
    accessible = zone_accessible(grille, depart)
    changees = 0
    for x, y in cases_interieures(len(grille[0]), len(grille)):
        if grille[y][x] != MUR and (x, y) not in accessible:
            grille[y][x] = MUR
            changees += 1
    return changees


def nettoyer(grille, depart):
    """Retire les murs trop fins, les passages trop étroits et le sol isolé.
    Chaque opération peut en rendre une autre nécessaire : on recommence
    jusqu'à ce que plus rien ne change. Renvoie True si c'est stable."""
    for _ in range(10):
        changees = (ouverture(grille, MUR, EPAISSEUR)
                    + ouverture(grille, SOL, PASSAGE)
                    + reboucher_isoles(grille, depart))
        if changees == 0:
            return True
    return False


# --- Création de la caverne ---

def poser_massifs(largeur, hauteur, rng, depart):
    """Part d'une zone jouable entièrement libre et y pose des massifs de
    roche, jusqu'à descendre un peu sous SOL_MAX.

    Un massif est tracé par un petit « dessinateur » qui avance au hasard
    (en gardant souvent sa direction) avec un pinceau carré de roche.
    Une partie des massifs part du bord de la zone (presqu'îles, bords
    irréguliers), les autres d'un point au hasard (îlots).
    Un massif est REFUSÉ s'il couperait la zone en morceaux, ou s'il
    toucherait la zone libre autour du départ.
    """
    grille = [[MUR] * largeur for _ in range(hauteur)]
    interieur = cases_interieures(largeur, hauteur)
    for x, y in interieur:
        grille[y][x] = SOL

    xmin, ymin = MARGE_BORD, MARGE_BORD
    # Zone autour du départ qui doit rester libre (sa partie dans la zone jouable).
    dans_interieur = set(interieur)
    zone_depart = [(depart[0] + i, depart[1] + j)
                   for j in range(-RAYON_DEPART, RAYON_DEPART + 1)
                   for i in range(-RAYON_DEPART, RAYON_DEPART + 1)
                   if (depart[0] + i, depart[1] + j) in dans_interieur]
    nb_sol = len(interieur)
    objectif = (SOL_MAX - 0.02) * len(interieur)   # le nettoyage en retirera un peu

    for _ in range(400):                            # garde-fou
        if nb_sol <= objectif:
            break
        cote = rng.randint(MASSIF_MIN, MASSIF_MAX)
        xmax, ymax = largeur - MARGE_BORD - cote, hauteur - MARGE_BORD - cote
        if rng.random() < PART_MASSIFS_BORD:        # accroché à un bord
            bord = rng.choice("HBGD")
            if bord in "HB":
                x, y = rng.randint(xmin, xmax), (ymin if bord == "H" else ymax)
            else:
                x, y = (xmin if bord == "G" else xmax), rng.randint(ymin, ymax)
        else:                                       # îlot
            x, y = rng.randint(xmin, xmax), rng.randint(ymin, ymax)

        copie = [ligne[:] for ligne in grille]      # pour annuler si refusé
        dx, dy = rng.choice(DIRECTIONS)
        for _ in range(rng.randint(*LONGUEUR_MASSIF)):
            for cy in range(y, y + cote):
                for cx in range(x, x + cote):
                    grille[cy][cx] = MUR
            if rng.random() > PERSISTANCE:
                dx, dy = rng.choice(DIRECTIONS)
            if xmin <= x + dx <= xmax and ymin <= y + dy <= ymax:
                x, y = x + dx, y + dy

        depart_libre = all(grille[cy][cx] == SOL for cx, cy in zone_depart)
        nouveau_nb = sum(grille[cy][cx] == SOL for cx, cy in interieur)
        if not depart_libre or len(zone_accessible(grille, depart)) != nouveau_nb:
            grille = copie                          # refusé : on annule
        else:
            nb_sol = nouveau_nb
    return grille


def creer_caverne(largeur, hauteur, rng, depart=None):
    """Crée la grille d'un étage : massifs de roche, puis nettoyage (murs
    trop fins, passages trop étroits, sol isolé).

    Si la proportion de sol finale sort de [SOL_MIN, SOL_MAX], on recommence
    (le générateur aléatoire continue sa suite : une même graine redonne
    toujours le même résultat).
    Sans `depart` (1er étage), le joueur part du centre.
    Renvoie (grille, case_de_depart).
    """
    if depart is None:
        depart = (largeur // 2, hauteur // 2)
    for _ in range(ESSAIS_MAX):
        grille = poser_massifs(largeur, hauteur, rng, depart)
        stable = nettoyer(grille, depart)
        if stable and SOL_MIN <= proportion_sol(grille) <= SOL_MAX:
            break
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


def entouree_de_sol(grille, case, rayon):
    """Vrai si toutes les cases à moins de `rayon` cases de `case`
    (diagonales comprises) sont du sol."""
    x, y = case
    hauteur, largeur = len(grille), len(grille[0])
    if not (rayon <= x < largeur - rayon and rayon <= y < hauteur - rayon):
        return False
    return all(grille[y + dy][x + dx] != MUR
               for dy in range(-rayon, rayon + 1)
               for dx in range(-rayon, rayon + 1))


def ecart_cases(a, b):
    """Écart entre deux cases, diagonales comprises : 1 = voisines."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def choisir_cases_espacees(candidates, nombre, posees, rng):
    """Tire au plus `nombre` cases parmi `candidates`, chacune à au moins
    ECART cases de toutes celles de `posees` et des autres cases tirées.

    Méthode « gloutonne » : on mélange les candidates, puis on les prend
    dans l'ordre en gardant chaque case qui respecte la règle. S'il n'y a
    pas assez de place, on en obtient moins que demandé.
    `posees` est une liste modifiée sur place : chaque case tirée y est
    ajoutée, pour que les suivantes s'en écartent.
    """
    melange = list(candidates)      # copie : on ne mélange pas la liste d'origine
    rng.shuffle(melange)
    choisies = []
    for case in melange:
        if len(choisies) == nombre:
            break
        if all(ecart_cases(case, autre) >= ECART for autre in posees):
            choisies.append(case)
            posees.append(case)
    return choisies


def generer_etage(largeur, hauteur, rng, depart=None):
    """Crée un étage complet de `largeur` × `hauteur` cases.

    rng est un générateur aléatoire (random.Random) : avec la même graine,
    on obtient exactement le même étage, ce qui aide à reproduire un bug.
    depart : case d'arrivée du joueur. Pour les étages suivants, c'est la
    case de l'escalier de l'étage du dessus (on « descend » sur place).

    Renvoie un dictionnaire :
      grille          : liste de listes de MUR / SOL / ESCALIER
      depart          : case d'apparition du joueur
      escalier        : case de l'escalier
      cases_monstres  : liste des cases où placer un monstre
      cases_decors    : liste des cases où poser un petit élément de décor
    """
    grille, depart = creer_caverne(largeur, hauteur, rng, depart)
    distances = calculer_distances(grille, depart)

    # Escalier : la case la plus éloignée du départ (en chemin), parmi celles
    # où le joueur tient sans toucher de mur. Il y arrivera à l'étage suivant.
    possibles = [c for c in distances if entouree_de_sol(grille, c, RAYON_JOUEUR)]
    escalier = max(possibles, key=distances.get)
    ex, ey = escalier
    grille[ey][ex] = ESCALIER

    # Vérification demandée dans le cahier des charges.
    if escalier not in calculer_distances(grille, depart):
        raise RuntimeError("Escalier inaccessible : génération à corriger")

    # Règles de placement des monstres et des décors :
    #  1. assez loin des murs (DEGAGEMENT_MUR) ;
    #  2. assez loin d'un élément de la MÊME famille (ECART_MIN). Un monstre
    #     peut apparaître sur un décor : il le révélera en se déplaçant.
    # Le départ et l'escalier comptent comme déjà posés pour les deux familles.
    degagees = [c for c in distances if entouree_de_sol(grille, c, RAYON_MUR)]

    candidates = [c for c in degagees if distances[c] >= DISTANCE_MONSTRES]
    nb_monstres = rng.randint(NB_MONSTRES_MIN, NB_MONSTRES_MAX)
    cases_monstres = choisir_cases_espacees(
        candidates, nb_monstres, [depart, escalier], rng)

    nb_decors = rng.randint(NB_DECORS_MIN, NB_DECORS_MAX)
    cases_decors = choisir_cases_espacees(
        degagees, nb_decors, [depart, escalier], rng)

    return {
        "grille": grille,
        "depart": depart,
        "escalier": escalier,
        "cases_monstres": cases_monstres,
        "cases_decors": cases_decors,
    }
