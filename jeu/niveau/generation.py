"""Génération aléatoire d'un étage en forme de caverne.

Ce fichier n'utilise pas Pygame : il ne manipule que des listes et des
nombres. On peut donc le tester sans ouvrir de fenêtre.

Étapes (voir generer_etage, tout en bas) :
  1. poser_massifs : une zone libre où l'on pose des massifs de roche ;
  2. nettoyer      : on retire murs trop fins, passages trop étroits, sol isolé ;
  3. on place l'escalier (collé à un mur, voir sorties.py), les monstres
     et les décors.
Aux étages suivants, le point d'arrivée du joueur est reculé jusqu'au mur
qui est derrière lui, et la porte d'où il sort est creusée dans ce mur
(voir poser_porte et sorties.adosser_porte).

Les distances de config.py sont en PIXELS (largeur d'un couloir, écart
entre monstres…) : elles ne dépendent pas de la taille des cases. On les
convertit ici en nombre de cases avec en_cases().
"""

import math
from itertools import chain

from config import (MUR, SOL, ESCALIER, TAILLE_CASE, MARGE_BORD, SOL_MIN,
                    SOL_MAX, LARGEUR_PASSAGE_MIN, EPAISSEUR_MUR_MIN,
                    TAILLE_MASSIF, LONGUEUR_MASSIF, PART_MASSIFS_BORD,
                    PERSISTANCE, DEGAGEMENT_MUR, ECART_MIN,
                    NB_MONSTRES,
                    DISTANCE_MIN_MONSTRES, NB_DECORS_MIN, NB_DECORS_MAX)
from jeu.niveau.grille import (VOISINES_4, cases_libres, entouree_de_sol,
                               parcours_en_largeur)
from jeu.niveau.sorties import (choisir_escalier, mur_derriere, recaler_depart, choisir_sens_sortie,
                                adosser_porte, porte_possible, est_roche, PORTE_POUR_SENS,
                                RAYON_PORTE_MAX)


def en_cases(pixels):
    """Nombre de cases nécessaire pour couvrir `pixels` (arrondi au-dessus)."""
    return math.ceil(pixels / TAILLE_CASE)


# Conversions faites une fois pour toutes, au chargement du fichier.
PASSAGE = en_cases(LARGEUR_PASSAGE_MIN)              # passage le plus étroit, en cases
EPAISSEUR = en_cases(EPAISSEUR_MUR_MIN)              # mur le plus fin, en cases
MASSIF_MIN, MASSIF_MAX = (en_cases(t) for t in TAILLE_MASSIF)
RAYON_MUR = en_cases(DEGAGEMENT_MUR)                 # sol exigé autour d'un élément
RAYON_DEPART = PASSAGE                               # zone toujours libre autour du départ
ECART = en_cases(ECART_MIN)                          # écart entre deux éléments
DISTANCE_MONSTRES = en_cases(DISTANCE_MIN_MONSTRES)  # en pas de chemin
ESSAIS_MAX = 20                                      # tentatives pour tomber dans [SOL_MIN, SOL_MAX]


# --- Outils sur la zone jouable ---

def cases_interieures(largeur, hauteur):
    """Toutes les cases de la zone jouable (la grille moins la marge)."""
    return [(x, y) for y in range(MARGE_BORD, hauteur - MARGE_BORD)
            for x in range(MARGE_BORD, largeur - MARGE_BORD)]


def proportion_sol(grille):
    """Part de la zone jouable occupée par du sol (entre 0 et 1)."""
    interieur = cases_interieures(len(grille[0]), len(grille))
    return sum(grille[y][x] != MUR for x, y in interieur) / len(interieur)


# --- Nettoyage ---

def ouverture(grille, valeur, cote):
    """Supprime les morceaux trop fins d'une matière (sol ou mur).

    Une case `valeur` n'est gardée que si elle appartient à au moins un
    carré cote × cote entièrement fait de `valeur`. Les autres changent de
    matière. Avec valeur=SOL : plus aucun passage plus étroit que `cote`.
    Avec valeur=MUR : plus aucun mur plus fin que `cote`.
    (En traitement d'image, on appelle ça une « ouverture morphologique ».)
    Renvoie le nombre de cases changées.
    La liste des cases du carré n'est construite que s'il est bon (la plupart
    des carrés ne le sont pas) : c'est nettement plus rapide.
    """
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
    """Cases de sol qu'un personnage peut VRAIMENT atteindre depuis le départ.

    Il ne suffit pas que deux cases de sol se touchent : avec la marge de
    collision des murs (MARGE_MURS), un passage d'une seule case (15 px)
    est infranchissable. On raisonne donc comme la recherche de chemin
    des monstres (Etage.praticables) :
      1. une case est « praticable » si ses 8 voisines sont du sol : un
         personnage centré sur elle (hitbox + marge : 40 × 32 px pour le
         joueur) tient dans ce carré de 3 × 3 cases (45 × 45 px) ;
      2. on va d'une case praticable à une case praticable voisine (le
         personnage reste alors dans les deux carrés, tout en sol) ;
      3. le sol accessible = les cases praticables atteintes ET leurs 8
         voisines (le personnage peut s'approcher du mur).
    Exemple (graine 660058, écran à 125 %) : deux salles reliées seulement
    par deux coins de roche presque collés ; l'ancien test, case par
    case, les croyait reliées, et l'escalier était de l'autre côté.
    `libres` : cases de sol, si on les a déjà (sinon on les calcule).
    """
    if libres is None:
        libres = cases_libres(grille)
    praticables = {case for case in libres if entouree_de_sol(grille, case, 1)}
    praticables.add(depart)         # on part toujours de là, même collé à un mur
    atteintes = parcours_en_largeur(depart, praticables, VOISINES_4)
    return {(x + dx, y + dy) for x, y in atteintes
            for dy in (-1, 0, 1) for dx in (-1, 0, 1)} & libres


def reboucher_isoles(grille, depart):
    """Transforme en roche le sol qu'on ne peut pas atteindre depuis le
    départ (voir zone_accessible). Renvoie le nombre de cases changées."""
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

    # Zone autour du départ qui doit rester libre (sa partie dans la zone jouable).
    dans_interieur = set(interieur)
    zone_depart = [(depart[0] + i, depart[1] + j)
                   for j in range(-RAYON_DEPART, RAYON_DEPART + 1)
                   for i in range(-RAYON_DEPART, RAYON_DEPART + 1)
                   if (depart[0] + i, depart[1] + j) in dans_interieur]
    nb_sol = sum(grille[y][x] == SOL for x, y in interieur)
    objectif = (SOL_MAX - 0.02) * len(interieur)   # le nettoyage en retirera un peu

    for _ in range(400):                            # garde-fou
        if nb_sol <= objectif:
            break
        cote = rng.randint(MASSIF_MIN, MASSIF_MAX)
        coin_max = (largeur - MARGE_BORD - cote, hauteur - MARGE_BORD - cote)
        copie = [ligne[:] for ligne in grille]      # pour annuler si refusé
        tracer_massif(grille, rng, coin_massif(rng, coin_max), cote, coin_max)

        # Massif accepté si la zone du départ reste libre ET si tout le sol
        # reste d'un seul tenant (le parcours depuis le départ atteint
        # toutes les cases de sol). Ce test case par case est rapide mais
        # laisse passer des passages trop étroits : le vrai test (largeur
        # d'un personnage) est fait une fois, au nettoyage (reboucher_isoles).
        sol = {(cx, cy) for cx, cy in interieur if grille[cy][cx] == SOL}
        depart_libre = all(case in sol for case in zone_depart)
        if depart_libre and len(parcours_en_largeur(depart, sol, VOISINES_4)) == len(sol):
            nb_sol = len(sol)
        else:
            grille = copie                          # refusé : on annule
    return grille


def coin_massif(rng, coin_max):
    """Coin haut-gauche d'un nouveau massif (au plus `coin_max`) : accroché à
    un bord de la zone jouable (presqu'île), ou n'importe où (îlot)."""
    xmin = ymin = MARGE_BORD
    xmax, ymax = coin_max
    if rng.random() >= PART_MASSIFS_BORD:           # îlot
        return rng.randint(xmin, xmax), rng.randint(ymin, ymax)
    bord = rng.choice("HBGD")
    if bord in "HB":
        return rng.randint(xmin, xmax), (ymin if bord == "H" else ymax)
    return (xmin if bord == "G" else xmax), rng.randint(ymin, ymax)


def tracer_massif(grille, rng, coin, cote, coin_max):
    """Le « dessinateur » part de `coin` et avance au hasard (en gardant
    souvent sa direction, PERSISTANCE), en posant à chaque pas un carré de
    roche de `cote` cases, sans sortir de la zone jouable."""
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
    """Crée la grille d'un étage : massifs de roche, puis nettoyage.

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


# --- Placement des éléments ---

def poser_porte(grille, depart, sens):
    """Place la porte d'arrivée dans un vrai mur, une fois la caverne créée.
    Renvoie (case de départ, sens de sortie) ; la grille est modifiée sur place.

    Avant, on posait un bloc de roche derrière le joueur AVANT de créer la
    caverne, et la caverne se construisait autour : le bloc restait souvent
    seul au milieu du sol, ou collé au mur en faisant une bosse. Maintenant,
    on crée d'abord la caverne, puis on cherche le mur derrière le joueur
    (adosser_porte) et on y pose le bloc de la porte.

    1er choix : le mur droit derrière lui, dans le sens voulu (il sort de la
    porte dans le sens où il a pris l'escalier). S'il n'y en a pas assez près
    (grande salle), on prend la place de porte la plus proche, dans n'importe
    quel sens (portes_proches). Après avoir posé le bloc, on renettoie la
    grille (un petit creux de sol entre le bloc et un mur irrégulier est
    rebouché) ; un essai est refusé si ce nettoyage recouvre le départ.
    Repli, s'il n'y a aucune place à moins de RAYON_PORTE_MAX cases : le bloc
    est posé tel quel derrière le joueur (l'ancien comportement, jamais vu au test)."""
    derriere = adosser_porte(grille, depart, sens)
    premier = [(derriere, sens)] if derriere else []
    # chain enchaîne les deux suites. portes_proches est un générateur (yield) :
    # son parcours n'est fait que si le 1er choix échoue.
    for nouveau, s in chain(premier, portes_proches(grille, depart, sens)):
        essai = [ligne[:] for ligne in grille]       # copie, au cas où on refuse
        poser_roche(essai, mur_derriere(nouveau, s))
        nettoyer(essai, nouveau)
        x, y = nouveau
        if essai[y][x] != MUR:
            grille[:] = essai                        # grille[:] : remplace le CONTENU de la liste
            return nouveau, s
    poser_roche(grille, mur_derriere(depart, sens))
    nettoyer(grille, depart)
    return depart, sens


def portes_proches(grille, depart, sens):
    """Toutes les places de porte (case, sens) à au plus RAYON_PORTE_MAX
    cases de chemin du départ, de la plus proche à la plus lointaine. À
    distance égale, le sens voulu passe en premier.
    Le parcours en largeur donne la distance de chaque case de sol au départ ;
    on trie les cases par distance et on teste les 4 sens sur chacune.
    C'est un générateur : chaque place est donnée (yield) dès qu'elle est
    trouvée, et le calcul s'arrête dès que poser_porte en accepte une."""
    sol = cases_libres(grille)          # déjà un ensemble (set)
    distances = parcours_en_largeur(depart, sol, VOISINES_4, RAYON_PORTE_MAX)
    ordre = [sens] + [s for s in PORTE_POUR_SENS if s != sens]
    for case in sorted(distances, key=distances.get):
        for s in ordre:
            if porte_possible(grille, case, s):
                yield case, s


def poser_roche(grille, cases):
    """Met de la roche sur les cases données qui sont dans la grille."""
    for x, y in cases:
        if not est_roche(grille, x, y):         # dans la grille, et pas déjà de la roche
            grille[y][x] = MUR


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


def generer_etage(largeur, hauteur, rng, depart=None, arrivee=None):
    """Crée un étage complet de `largeur` × `hauteur` cases.

    rng est un générateur aléatoire (random.Random) : avec la même graine,
    on obtient exactement le même étage, ce qui aide à reproduire un bug.
    depart : case d'arrivée du joueur. Pour les étages suivants, c'est la
    case de l'escalier de l'étage du dessus (on « descend » sur place).
    arrivee : sens de marche du joueur quand il a pris cet escalier ("dos",
    "face", "droite", "gauche"), ou None au 1er étage. Il sortira d'une
    porte en marchant dans ce même sens (si possible), creusée dans le mur
    qui est derrière lui (voir poser_porte).

    Renvoie un dictionnaire :
      grille          : liste de listes de MUR / SOL / ESCALIER
      depart          : case d'apparition du joueur
      escalier        : case de l'escalier (centre de son bloc de 3 × 3 cases)
      cote_escalier   : côté d'ouverture de l'escalier ("bas", "haut"…)
      cases_monstres  : liste des cases où placer un monstre
      cases_decors    : liste des cases où poser un petit élément de décor
      sens_sortie     : sens dans lequel il sort de la porte (None au 1er étage)
    """
    if depart and arrivee:
        # Sens de sortie voulu : le même qu'à l'entrée, sauf vers le bord le plus proche.
        arrivee = choisir_sens_sortie(depart, arrivee, largeur, hauteur, MARGE_BORD)
        depart = recaler_depart(depart, arrivee, largeur, hauteur, MARGE_BORD, PASSAGE)
    grille, depart = creer_caverne(largeur, hauteur, rng, depart)
    if depart and arrivee:
        # La caverne existe : on recule le joueur jusqu'au mur derrière lui
        # et on y creuse la porte.
        depart, arrivee = poser_porte(grille, depart, arrivee)
    # Parcours limité au sol VRAIMENT accessible (voir zone_accessible).
    # Normalement, le nettoyage a déjà rebouché tout le reste ; mais si
    # creer_caverne a dû garder une grille pas tout à fait stable, cette
    # précaution garantit quand même un escalier atteignable.
    distances = parcours_en_largeur(depart, zone_accessible(grille, depart), VOISINES_4)

    # Escalier : collé à un mur, le plus loin possible du départ, les marches
    # tournées vers la zone la plus large (voir sorties.choisir_escalier).
    # Les cases devant les marches sont choisies parmi celles atteintes par
    # le parcours : l'escalier est donc forcément accessible (exigence du
    # cahier des charges), sans autre vérification.
    escalier, cote_escalier = choisir_escalier(grille, distances)
    grille[escalier[1]][escalier[0]] = ESCALIER

    # Règles de placement des monstres et des décors :
    #  1. assez loin des murs (DEGAGEMENT_MUR) ;
    #  2. assez loin d'un élément de la MÊME famille (ECART_MIN). Un monstre
    #     peut apparaître sur un décor : il le révélera en se déplaçant.
    # Le départ et l'escalier comptent comme déjà posés pour les deux familles.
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
