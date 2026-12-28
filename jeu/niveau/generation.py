"""Génération aléatoire d'un étage en forme de caverne.

Étapes (voir generer_etage, en bas) :
  1. poser_massifs : des massifs de roche dans une zone entièrement libre ;
  2. nettoyer      : on retire les murs trop fins, les passages trop étroits, le sol isolé ;
  3. poser_porte   : aux étages suivants, la porte d'arrivée est creusée dans un mur ;
  4. on place l'escalier (voir sorties.py), les monstres et les décors.

Ce fichier n'utilise pas Pygame : il peut être testé sans ouvrir de fenêtre. Les
distances de config.py sont en pixels, et converties ici en cases par en_cases().
"""

import math
from itertools import chain

from config import (MUR, SOL, ESCALIER, TAILLE_CASE, MARGE_BORD, SOL_MIN,
                    SOL_MAX, LARGEUR_PASSAGE_MIN, EPAISSEUR_MUR_MIN,
                    TAILLE_MASSIF, LONGUEUR_MASSIF, PART_MASSIFS_BORD,
                    PERSISTANCE, DEGAGEMENT_MUR, ECART_MIN,
                    NB_MONSTRES,
                    DISTANCE_MIN_MONSTRES, NB_DECORS_MIN, NB_DECORS_MAX)
from niveau.grille import (VOISINES_4, cases_libres, entouree_de_sol,
                           parcours_en_largeur)
from niveau.sorties import (choisir_escalier, mur_derriere, recaler_depart, choisir_sens_sortie,
                            adosser_porte, porte_possible, est_roche, PORTE_POUR_SENS,
                            RAYON_PORTE_MAX)


def en_cases(pixels):
    """Nombre de cases nécessaire pour couvrir `pixels` (arrondi au-dessus)."""
    return math.ceil(pixels / TAILLE_CASE)


# Distances en cases
PASSAGE = en_cases(LARGEUR_PASSAGE_MIN)              # passage le plus étroit
EPAISSEUR = en_cases(EPAISSEUR_MUR_MIN)              # mur le plus fin
MASSIF_MIN, MASSIF_MAX = (en_cases(t) for t in TAILLE_MASSIF)
RAYON_MUR = en_cases(DEGAGEMENT_MUR)                 # sol exigé autour d'un élément
RAYON_DEPART = PASSAGE                               # zone toujours libre autour du départ
ECART = en_cases(ECART_MIN)                          # écart entre deux éléments
DISTANCE_MONSTRES = en_cases(DISTANCE_MIN_MONSTRES)  # en pas de chemin
ESSAIS_MAX = 20                                      # voir creer_caverne


# --- Outils sur la zone jouable ---

def cases_interieures(largeur, hauteur):
    """Toutes les cases de la zone jouable."""
    return [(x, y) for y in range(MARGE_BORD, hauteur - MARGE_BORD)
            for x in range(MARGE_BORD, largeur - MARGE_BORD)]


def proportion_sol(grille):
    """Part de la zone jouable occupée par du sol."""
    interieur = cases_interieures(len(grille[0]), len(grille))
    return sum(grille[y][x] != MUR for x, y in interieur) / len(interieur)


# --- Nettoyage ---

def ouverture(grille, valeur, cote):
    """Supprime les morceaux trop fins d'une matière (sol ou mur), et renvoie le nombre de
    cases changées.

    Une case `valeur` n'est gardée que si elle appartient à au moins un carré de `cote`
    cases de côté entièrement fait de `valeur` (c'est l'« ouverture morphologique » du
    traitement d'image). Avec SOL, il ne reste aucun passage plus étroit que `cote` ;
    avec MUR, aucun mur plus fin."""
    hauteur, largeur = len(grille), len(grille[0])
    gardees = set()
    for y in range(MARGE_BORD, hauteur - MARGE_BORD - cote + 1):
        for x in range(MARGE_BORD, largeur - MARGE_BORD - cote + 1):
            if all(grille[y + j][x + i] == valeur for j in range(cote) for i in range(cote)):
                gardees.update((x + i, y + j) for j in range(cote) for i in range(cote))
    autre = SOL if valeur == MUR else MUR
    changees = 0
    for x, y in cases_interieures(largeur, hauteur):
        if grille[y][x] == valeur and (x, y) not in gardees:
            grille[y][x] = autre
            changees += 1
    return changees


def zone_accessible(grille, depart, libres=None):
    """Cases de sol qu'un personnage peut vraiment atteindre depuis le départ.

    Il ne suffit pas que deux cases se touchent : avec la marge de collision des murs, un
    passage d'une seule case est infranchissable. Une case est donc « praticable » si ses 8
    voisines sont du sol, et on ne passe que d'une case praticable à une autre. Le sol
    accessible est l'ensemble des cases praticables atteintes et de leurs voisines."""
    if libres is None:
        libres = cases_libres(grille)
    praticables = {case for case in libres if entouree_de_sol(grille, case, 1)}
    praticables.add(depart)         # même s'il est collé à un mur
    atteintes = parcours_en_largeur(depart, praticables, VOISINES_4)
    return {(x + dx, y + dy) for x, y in atteintes
            for dy in (-1, 0, 1) for dx in (-1, 0, 1)} & libres


def reboucher_isoles(grille, depart):
    """Transforme en roche le sol inaccessible. Renvoie le nombre de cases changées."""
    accessible = zone_accessible(grille, depart)
    changees = 0
    for x, y in cases_interieures(len(grille[0]), len(grille)):
        if grille[y][x] != MUR and (x, y) not in accessible:
            grille[y][x] = MUR
            changees += 1
    return changees


def nettoyer(grille, depart):
    """Retire les murs trop fins, les passages trop étroits et le sol isolé. Chaque
    opération peut en rendre une autre nécessaire : on recommence jusqu'à ce que plus rien
    ne change. Renvoie True si c'est le cas."""
    for _ in range(10):
        changees = (ouverture(grille, MUR, EPAISSEUR)
                    + ouverture(grille, SOL, PASSAGE)
                    + reboucher_isoles(grille, depart))
        if changees == 0:
            return True
    return False


# --- Création de la caverne ---

def poser_massifs(largeur, hauteur, rng, depart):
    """Part d'une zone jouable entièrement libre et y pose des massifs de roche, jusqu'à ce
    que le sol passe un peu sous SOL_MAX.

    Un massif qui couperait la zone en morceaux, ou qui toucherait la zone libre autour du
    départ, est annulé."""
    grille = [[MUR] * largeur for _ in range(hauteur)]
    interieur = cases_interieures(largeur, hauteur)
    for x, y in interieur:
        grille[y][x] = SOL

    # Zone autour du départ qui doit rester libre
    dans_interieur = set(interieur)
    zone_depart = [(depart[0] + i, depart[1] + j)
                   for j in range(-RAYON_DEPART, RAYON_DEPART + 1)
                   for i in range(-RAYON_DEPART, RAYON_DEPART + 1)
                   if (depart[0] + i, depart[1] + j) in dans_interieur]
    nb_sol = sum(grille[y][x] == SOL for x, y in interieur)
    objectif = (SOL_MAX - 0.02) * len(interieur)   # le nettoyage en retirera un peu

    for _ in range(400):                            # limite de sécurité
        if nb_sol <= objectif:
            break
        cote = rng.randint(MASSIF_MIN, MASSIF_MAX)
        coin_max = (largeur - MARGE_BORD - cote, hauteur - MARGE_BORD - cote)
        copie = [ligne[:] for ligne in grille]      # pour annuler si refusé
        tracer_massif(grille, rng, coin_massif(rng, coin_max), cote, coin_max)

        # Ce test case par case est rapide, mais laisse des passages trop étroits pour un
        # personnage : ils sont traités une seule fois, au nettoyage.
        sol = {(cx, cy) for cx, cy in interieur if grille[cy][cx] == SOL}
        depart_libre = all(case in sol for case in zone_depart)
        if depart_libre and len(parcours_en_largeur(depart, sol, VOISINES_4)) == len(sol):
            nb_sol = len(sol)
        else:
            grille = copie
    return grille


def coin_massif(rng, coin_max):
    """Coin haut-gauche d'un nouveau massif : accroché à un bord de la zone jouable
    (presqu'île), ou n'importe où (îlot)."""
    xmin = ymin = MARGE_BORD
    xmax, ymax = coin_max
    if rng.random() >= PART_MASSIFS_BORD:           # îlot
        return rng.randint(xmin, xmax), rng.randint(ymin, ymax)
    bord = rng.choice("HBGD")
    if bord in "HB":
        return rng.randint(xmin, xmax), (ymin if bord == "H" else ymax)
    return (xmin if bord == "G" else xmax), rng.randint(ymin, ymax)


def tracer_massif(grille, rng, coin, cote, coin_max):
    """Trace un massif : un pinceau carré de `cote` cases part de `coin` et avance au
    hasard, en gardant souvent sa direction."""
    (x, y), (xmax, ymax) = coin, coin_max
    dx, dy = rng.choice(VOISINES_4)
    for _ in range(rng.randint(*LONGUEUR_MASSIF)):
        for cy in range(y, y + cote):
            for cx in range(x, x + cote):
                grille[cy][cx] = MUR
        if rng.random() > PERSISTANCE:
            dx, dy = rng.choice(VOISINES_4)
        if MARGE_BORD <= x + dx <= xmax and MARGE_BORD <= y + dy <= ymax:
            x, y = x + dx, y + dy


def creer_caverne(largeur, hauteur, rng, depart=None):
    """Crée la grille d'un étage, et recommence si la proportion de sol sort de [SOL_MIN,
    SOL_MAX]. Après ESSAIS_MAX essais, garde la dernière grille même si elle en sort : le jeu
    ne reste jamais bloqué, et generer_etage place l'escalier sur le sol accessible.
    Sans `depart` (1er étage), le joueur part du centre.
    Renvoie (grille, case de départ)."""
    if depart is None:
        depart = (largeur // 2, hauteur // 2)
    for _ in range(ESSAIS_MAX):
        grille = poser_massifs(largeur, hauteur, rng, depart)
        stable = nettoyer(grille, depart)
        if stable and SOL_MIN <= proportion_sol(grille) <= SOL_MAX:
            break
    return grille, depart


# --- Placement des éléments ---

def poser_porte(grille, depart, sens):
    """Creuse la porte d'arrivée dans un mur, une fois la caverne créée. Modifie la grille
    et renvoie (case de départ, sens de sortie).

    On essaie le mur qui est derrière le joueur, dans le sens voulu, puis les autres places
    possibles, de la plus proche à la plus lointaine. À chaque essai, on nettoie de nouveau
    la grille ; il est refusé si ce nettoyage recouvre le départ. En dernier recours, un
    bloc de roche est posé derrière le joueur."""
    derriere = adosser_porte(grille, depart, sens)
    premier = [(derriere, sens)] if derriere else []
    # portes_proches est un générateur : son parcours n'est fait que si le 1er choix échoue.
    for nouveau, s in chain(premier, portes_proches(grille, depart, sens)):
        essai = [ligne[:] for ligne in grille]
        poser_roche(essai, mur_derriere(nouveau, s))
        nettoyer(essai, nouveau)
        x, y = nouveau
        if essai[y][x] != MUR:
            grille[:] = essai                        # modifie la liste reçue
            return nouveau, s
    poser_roche(grille, mur_derriere(depart, sens))
    nettoyer(grille, depart)
    return depart, sens


def portes_proches(grille, depart, sens):
    """Toutes les places de porte (case, sens) à au plus RAYON_PORTE_MAX cases de chemin du
    départ, de la plus proche à la plus lointaine, le sens voulu en premier."""
    sol = cases_libres(grille)
    distances = parcours_en_largeur(depart, sol, VOISINES_4, RAYON_PORTE_MAX)
    ordre = [sens] + [s for s in PORTE_POUR_SENS if s != sens]
    for case in sorted(distances, key=distances.get):
        for s in ordre:
            if porte_possible(grille, case, s):
                yield case, s


def poser_roche(grille, cases):
    """Met de la roche sur les `cases` qui sont dans la grille."""
    for x, y in cases:
        if not est_roche(grille, x, y):
            grille[y][x] = MUR


def ecart_cases(a, b):
    """Écart entre deux cases, diagonales comprises : 1 = voisines."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def choisir_cases_espacees(candidates, nombre, posees, rng):
    """Tire au plus `nombre` cases parmi `candidates`, chacune à au moins ECART cases de
    celles de `posees` et des autres cases tirées. Il y en a moins si la place manque.

    Les candidates sont mélangées, puis prises dans l'ordre si elles respectent l'écart.
    Les cases tirées sont ajoutées à `posees`."""
    melange = list(candidates)
    rng.shuffle(melange)
    choisies = []
    for case in melange:
        if len(choisies) == nombre:
            break
        if all(ecart_cases(case, autre) >= ECART for autre in posees):
            choisies.append(case)
            posees.append(case)
    return choisies


def generer_etage(largeur, hauteur, rng, depart=None, arrivee=None):
    """Crée un étage complet de `largeur` × `hauteur` cases.

    rng : générateur aléatoire (random.Random). Une même graine redonne le même étage.
    depart : case de l'escalier pris à l'étage précédent, ou None au 1er étage.
    arrivee : sens de marche du joueur quand il l'a pris, ou None.

    Renvoie un dictionnaire :
      grille          : liste de lignes de MUR / SOL / ESCALIER
      depart          : case d'apparition du joueur
      escalier        : case de l'escalier (centre de son bloc de 3 × 3 cases)
      cote_escalier   : son côté d'ouverture
      cases_monstres  : cases où placer un monstre
      cases_decors    : cases où poser un petit décor
      sens_sortie     : sens dans lequel le joueur sort de la porte (None au 1er étage)"""
    if depart and arrivee:
        arrivee = choisir_sens_sortie(depart, arrivee, largeur, hauteur, MARGE_BORD)
        depart = recaler_depart(depart, arrivee, largeur, hauteur, MARGE_BORD, PASSAGE)
    grille, depart = creer_caverne(largeur, hauteur, rng, depart)
    if depart and arrivee:
        depart, arrivee = poser_porte(grille, depart, arrivee)
    # Seul le sol vraiment accessible compte : l'escalier est donc toujours atteignable.
    distances = parcours_en_largeur(depart, zone_accessible(grille, depart), VOISINES_4)

    escalier, cote_escalier = choisir_escalier(grille, distances)
    grille[escalier[1]][escalier[0]] = ESCALIER

    # Monstres et décors sont loin des murs, du départ, de l'escalier et des éléments de la
    # même famille. Un monstre peut apparaître sur un décor.
    degagees = [c for c in distances if entouree_de_sol(grille, c, RAYON_MUR)]

    candidates = [c for c in degagees if distances[c] >= DISTANCE_MONSTRES]
    cases_monstres = choisir_cases_espacees(
        candidates, NB_MONSTRES, [depart, escalier], rng)

    nb_decors = rng.randint(NB_DECORS_MIN, NB_DECORS_MAX)
    cases_decors = choisir_cases_espacees(
        degagees, nb_decors, [depart, escalier], rng)

    return {
        "grille": grille,
        "depart": depart,
        "escalier": escalier,
        "cote_escalier": cote_escalier,
        "cases_monstres": cases_monstres,
        "cases_decors": cases_decors,
        "sens_sortie": arrivee,
    }
