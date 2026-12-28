"""Escaliers et portes : où les poser, et leur position en pixels.

  - Côté d'ouverture ("bas", "haut", "gauche", "droite") : celui des premières marches
    ou de l'ouverture de la porte, qui donne sur le sol. Le côté opposé est collé au mur.
  - Sens du joueur ("dos", "face", "droite", "gauche") : celui de sa marche. Un escalier
    ouvert en bas est pris en marchant vers le haut, donc de dos.

Un escalier est posé dans un bloc de 3 × 3 cases.
"""

from config import MUR, TAILLE_CASE, TAILLE_ESCALIER

# Direction (dx, dy) de chaque côté d'ouverture ; y descend
DIRECTIONS = {"bas": (0, 1), "haut": (0, -1), "gauche": (-1, 0), "droite": (1, 0)}
# Sens de marche du joueur qui entre dans un escalier, selon son côté d'ouverture
SENS_ENTREE = {"bas": "dos", "haut": "face", "gauche": "droite", "droite": "gauche"}
# Côté d'ouverture de la porte d'où sort un joueur qui marche dans ce sens
PORTE_POUR_SENS = {"dos": "haut", "face": "bas", "droite": "droite", "gauche": "gauche"}
# Distances maximales, en cases, pour trouver un mur où creuser la porte : derrière le joueur
# (voir adosser_porte), sinon dans toutes les directions (voir generation.portes_proches)
RECUL_PORTE_MAX = 12
RAYON_PORTE_MAX = 40

# Dimensions des dessins, en px
PROFONDEUR_ENTREE = 36    # du fond de l'escalier au nez de la 1re marche
PROFONDEUR_PORTE = 40     # partie de la porte posée sur le mur
LONGUEUR_PORTE = 52       # le long du mur
SEUIL_PORTE = 0           # partie de la porte posée sur le sol

# Position du joueur sorti de la porte, en px depuis le bord du mur : hors de sa marge de
# collision (MARGE_MURS)
RECUL_PIEDS_FACE = 23     # pieds, mur au-dessus
RECUL_PIEDS_DOS = 11      # pieds, mur au-dessous
RECUL_CENTRE_COTE = 22    # centre de la hitbox, mur à côté

PROFONDEUR_VUE = 25       # cases regardées devant un escalier (voir place_devant)


def perpendiculaire(direction):
    """Direction à angle droit, pour parcourir la largeur d'un bloc."""
    dx, dy = direction
    return -dy, dx


def axes_porte(sens):
    """Pour un joueur qui sort d'une porte dans le sens `sens` : sa direction de marche,
    et la direction le long du mur."""
    direction = DIRECTIONS[PORTE_POUR_SENS[sens]]
    return direction, perpendiculaire(direction)


def est_roche(grille, x, y):
    """Vrai si la case (x, y) est du mur ou hors de la grille."""
    return not (0 <= x < len(grille[0]) and 0 <= y < len(grille)) or grille[y][x] == MUR


def rect_escalier(case, cote):
    """Rectangle (x, y, largeur, hauteur) de l'escalier en pixels. `case` est le centre de
    son bloc de 3 × 3 cases ; son fond touche le mur, et il est centré dans l'autre sens."""
    x, y = case
    t = TAILLE_ESCALIER
    milieu_x = x * TAILLE_CASE + TAILLE_CASE // 2 - t // 2
    milieu_y = y * TAILLE_CASE + TAILLE_CASE // 2 - t // 2
    if cote == "bas":                      # mur au-dessus
        return milieu_x, (y - 1) * TAILLE_CASE, t, t
    if cote == "haut":                     # mur au-dessous
        return milieu_x, (y + 2) * TAILLE_CASE - t, t, t
    if cote == "droite":                   # mur à gauche
        return (x - 1) * TAILLE_CASE, milieu_y, t, t
    return (x + 2) * TAILLE_CASE - t, milieu_y, t, t           # "gauche" : mur à droite


def zone_declenchement(rect, cote):
    """Partie de l'escalier où l'animation de disparition commence, dès que le pied du
    joueur y entre (voir point_avant)."""
    x, y, l, h = rect
    p = PROFONDEUR_ENTREE
    if cote == "bas":
        return x, y, l, p
    if cote == "haut":
        return x, y + h - p, l, p
    if cote == "droite":
        return x, y, p, h
    return x + l - p, y, p, h


def point_avant(hitbox, sens):
    """Point de la hitbox qui touche la 1re marche en premier."""
    if sens in ("dos", "face"):
        return hitbox.centerx, hitbox.bottom - 1
    if sens == "droite":
        return hitbox.right - 1, hitbox.bottom - 1
    return hitbox.left, hitbox.bottom - 1


# --- Choix de l'escalier ---

def choisir_escalier(grille, distances):
    """Choisit la case et le côté d'ouverture de l'escalier. Parmi les emplacements
    possibles, on prend le plus loin du départ ; à égalité (dans un coin), celui dont les
    marches donnent sur la zone la plus large.

    Un emplacement est possible si :
      1. la rangée de 3 cases derrière l'escalier est du mur ;
      2. son bloc de 3 × 3 cases est du sol ;
      3. les 3 rangées devant ses marches sont accessibles (dans `distances`).
    Le test le moins coûteux, qui élimine presque toutes les cases, est fait en premier.

    S'il n'y en a aucun, on prend la case la plus loin."""
    def est_sol(x, y):
        return not est_roche(grille, x, y)

    candidats = []
    for (x, y), distance in distances.items():
        for cote, (ox, oy) in DIRECTIONS.items():
            px, py = perpendiculaire((ox, oy))
            if (all(est_roche(grille, x - 2 * ox + j * px, y - 2 * oy + j * py) for j in (-1, 0, 1))
                    and all(est_sol(x + i * ox + j * px, y + i * oy + j * py)
                            for i in (-1, 0, 1) for j in (-1, 0, 1))
                    and all((x + i * ox + j * px, y + i * oy + j * py) in distances
                            for i in (2, 3, 4) for j in (-1, 0, 1))):
                candidats.append((distance, place_devant(est_sol, (x, y), cote), (x, y), cote))
    if candidats:
        # max compare la distance, puis la place devant les marches
        _, _, case, cote = max(candidats)
        return case, cote
    case = max(distances, key=distances.get)
    cote = max(DIRECTIONS, key=lambda c: place_devant(est_sol, case, c))
    return case, cote


def place_devant(est_sol, case, cote):
    """Nombre de cases de sol devant les marches, sur une bande de 5 cases de large, chaque
    colonne s'arrêtant au premier mur."""
    (x, y), (ox, oy) = case, DIRECTIONS[cote]
    px, py = perpendiculaire((ox, oy))
    total = 0
    for j in range(-2, 3):
        for i in range(2, PROFONDEUR_VUE):
            if not est_sol(x + i * ox + j * px, y + i * oy + j * py):
                break
            total += 1
    return total


# --- Porte d'arrivée ---

def espace(depart, sens, largeur, hauteur, marge):
    """Nombre de cases de la zone jouable devant `depart` dans le sens de marche `sens`."""
    dx, dy = DIRECTIONS[PORTE_POUR_SENS[sens]]
    x, y = depart
    n = 0
    while marge <= x + dx < largeur - marge and marge <= y + dy < hauteur - marge:
        x, y, n = x + dx, y + dy, n + 1
    return n


def choisir_sens_sortie(depart, sens, largeur, hauteur, marge):
    """Sens dans lequel le joueur sortira de la porte : le même que quand il a pris
    l'escalier, sauf s'il a alors le moins de place devant lui. Il sort dans ce cas du côté
    où il en a le plus."""
    espaces = {s: espace(depart, s, largeur, hauteur, marge) for s in PORTE_POUR_SENS}
    if espaces[sens] == min(espaces.values()):
        return max(espaces, key=espaces.get)
    return sens


def adosser_porte(grille, depart, sens):
    """Case de départ reculée jusqu'au mur qui est derrière le joueur, pour y creuser la
    porte, ou None s'il n'y a pas de mur à moins de RECUL_PORTE_MAX cases.

    On mesure la distance du mur sur les 3 voies du milieu de la porte et on garde la plus
    grande : l'ouverture est ainsi dégagée sur toute sa largeur."""
    (dx, dy), (px, py) = axes_porte(sens)
    x, y = depart
    distances = []
    for j in (-1, 0, 1):
        i = next((i for i in range(1, RECUL_PORTE_MAX + 3)
                  if est_roche(grille, x - i * dx + j * px, y - i * dy + j * py)), None)
        if i is None:
            return None
        distances.append(i)
    recul = max(distances) - 2          # le mur doit être 2 cases derrière lui
    if recul < 0:
        return None
    return x - recul * dx, y - recul * dy


def porte_possible(grille, case, sens):
    """Vrai si une porte peut être creusée derrière `case`, pour un joueur qui en sort dans
    le sens `sens` : sur 3 voies, de la roche 2 cases derrière, et du sol sur les 4 cases
    suivantes."""
    (dx, dy), (px, py) = axes_porte(sens)
    x, y = case
    for j in (-1, 0, 1):
        for i in (2, 1, 0, -1, -2):                   # i > 0 : derrière ; i < 0 : devant
            roche = est_roche(grille, x - i * dx + j * px, y - i * dy + j * py)
            if roche != (i == 2):
                return False
    return True


def mur_derriere(depart, sens):
    """Cases de roche à poser derrière le point d'arrivée, pour y creuser la porte : un
    bloc de 3 cases d'épaisseur sur 5 de long."""
    (dx, dy), (px, py) = axes_porte(sens)
    x, y = depart
    return [(x - i * dx + j * px, y - i * dy + j * py) for i in (2, 3, 4) for j in range(-2, 3)]


def recaler_depart(depart, sens, largeur, hauteur, marge, passage):
    """Point d'arrivée, reculé si besoin pour qu'il reste un passage devant la porte.

    Le joueur arrive là où il a pris l'escalier, en marchant dans le même sens. Si cet
    escalier était dos au bord de la carte, il se retrouve entre ce bord et la porte, dans
    un couloir que le nettoyage de la génération pourrait reboucher. On le recule donc
    jusqu'à ce que `passage` cases soient libres devant la porte."""
    dx, dy = DIRECTIONS[PORTE_POUR_SENS[sens]]
    x, y = depart
    def dedans(cx, cy):
        return marge <= cx < largeur - marge and marge <= cy < hauteur - marge
    while not dedans(x + (passage - 2) * dx, y + (passage - 2) * dy):
        x, y = x - dx, y - dy
    return x, y


def placement_porte(depart, sens, demi_hauteur_hitbox):
    """Où dessiner la porte, et où se tient le joueur quand il en est sorti :
      cote   : côté d'ouverture de la porte
      coin   : coin haut-gauche de son image
      centre : centre de la hitbox du joueur

    Le mur (voir mur_derriere) est à 1,5 case du centre de la case de départ."""
    x, y = depart
    cx = x * TAILLE_CASE + TAILLE_CASE / 2
    cy = y * TAILLE_CASE + TAILLE_CASE / 2
    cote = PORTE_POUR_SENS[sens]
    if sens == "face":                     # porte dans le mur au-dessus
        bord = (y - 1) * TAILLE_CASE
        centre = (cx, bord + RECUL_PIEDS_FACE - demi_hauteur_hitbox)
        coin = (cx - LONGUEUR_PORTE / 2, bord - PROFONDEUR_PORTE)
    elif sens == "dos":                    # porte dans le mur au-dessous
        bord = (y + 2) * TAILLE_CASE
        centre = (cx, bord - RECUL_PIEDS_DOS - demi_hauteur_hitbox)
        coin = (cx - LONGUEUR_PORTE / 2, bord - SEUIL_PORTE)
    elif sens == "droite":                 # porte dans le mur à gauche
        bord = (x - 1) * TAILLE_CASE
        centre = (bord + RECUL_CENTRE_COTE, cy)
        pieds = cy + demi_hauteur_hitbox
        coin = (bord - PROFONDEUR_PORTE, pieds - 40)
    else:                                  # "gauche" : porte dans le mur à droite
        bord = (x + 2) * TAILLE_CASE
        centre = (bord - RECUL_CENTRE_COTE, cy)
        pieds = cy + demi_hauteur_hitbox
        coin = (bord - SEUIL_PORTE, pieds - 40)
    return {"cote": cote, "coin": (round(coin[0]), round(coin[1])), "centre": centre}
