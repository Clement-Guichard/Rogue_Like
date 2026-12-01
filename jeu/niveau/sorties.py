"""Escaliers et portes : où les poser, et où se trouvent-ils en pixels.

Ce fichier n'utilise pas Pygame (que des nombres et des tuples) : on peut le
tester sans ouvrir de fenêtre, comme generation.py et grille.py.

Vocabulaire :
  - côté d'ouverture d'un escalier ou d'une porte : "bas", "haut", "gauche"
    ou "droite". C'est le côté des premières marches (ou de l'ouverture de
    la porte), donc celui qui donne sur le sol. Le côté opposé est collé au
    mur. Les images portent ce nom : Escalier_OuvertBas.png, etc.
  - sens du joueur : "dos", "face", "droite", "gauche" (celui de sa marche).

Un escalier est un carré de TAILLE_ESCALIER px (40) posé dans un bloc de
3 × 3 cases (45 px), le fond collé à une rangée de mur. Le joueur entre
toujours par les marches : un escalier ouvert en bas est pris en marchant
vers le haut (de dos), etc.
"""

from config import MUR, TAILLE_CASE, TAILLE_ESCALIER

# Direction (dx, dy) vers laquelle regarde l'ouverture (y vers le bas de l'écran).
DIRECTIONS = {"bas": (0, 1), "haut": (0, -1), "gauche": (-1, 0), "droite": (1, 0)}
# Sens de marche du joueur qui entre dans un escalier ouvert de ce côté.
SENS_ENTREE = {"bas": "dos", "haut": "face", "gauche": "droite", "droite": "gauche"}
# Côté d'ouverture de la porte d'où il sort en marchant dans ce sens
# (en marchant vers la droite, il sort d'une porte ouverte à droite,
# creusée dans un mur à sa gauche).
PORTE_POUR_SENS = {"dos": "haut", "face": "bas", "droite": "droite", "gauche": "gauche"}
# Porte d'arrivée : le point d'arrivée du joueur peut reculer d'au plus RECUL_PORTE_MAX cases
# pour que la porte soit creusée dans un vrai mur (voir adosser_porte).
RECUL_PORTE_MAX = 12
# Sinon, on cherche le mur le plus proche dans toutes les directions, à au plus
# RAYON_PORTE_MAX cases de chemin (voir generation.portes_proches).
RAYON_PORTE_MAX = 40

PROFONDEUR_ENTREE = 36    # px : du fond de l'escalier jusqu'au nez de la 1re marche
PROFONDEUR_PORTE = 40     # px de la porte (affichée x2) posés sur le mur : toute la porte (linteau au fond)
LONGUEUR_PORTE = 52       # px de la porte le long du mur
SEUIL_PORTE = 0           # px de la porte sur le sol (8 avec l'ancienne porte à seuil, archivée)
# Position finale du joueur après sa sortie de la porte (voir placement_porte) :
# assez loin du mur pour être hors de sa marge de collision (MARGE_MURS = 10 px).
RECUL_PIEDS_FACE = 23     # porte dans un mur au-dessus : pieds 23 px sous le bord du mur
RECUL_PIEDS_DOS = 11      # porte dans un mur au-dessous : pieds 11 px au-dessus du bord
RECUL_CENTRE_COTE = 22    # porte dans un mur à côté : centre de la hitbox à 22 px du bord
PROFONDEUR_VUE = 25       # cases regardées devant un escalier pour mesurer la place


def perpendiculaire(direction):
    """Direction à angle droit : sert à parcourir la largeur d'un bloc."""
    dx, dy = direction
    return -dy, dx


def axes_porte(sens):
    """Pour un joueur qui sort d'une porte en marchant dans le sens `sens` :
    (dx, dy) = sa direction de marche, (px, py) = la direction le long du mur."""
    direction = DIRECTIONS[PORTE_POUR_SENS[sens]]
    return direction, perpendiculaire(direction)


def est_roche(grille, x, y):
    """Vrai si la case (x, y) est du mur. Hors de la grille, c'est de la
    roche aussi : le bord de la carte compte comme un mur."""
    return not (0 <= x < len(grille[0]) and 0 <= y < len(grille)) or grille[y][x] == MUR


def rect_escalier(case, cote):
    """Rectangle (x, y, largeur, hauteur) de l'escalier en pixels.

    `case` est le centre de son bloc de 3 × 3 cases. Le fond de l'escalier
    est posé sur la limite entre le bloc et la rangée de mur ; dans l'autre
    sens, il est centré sur la case."""
    x, y = case
    t = TAILLE_ESCALIER
    milieu_x = x * TAILLE_CASE + TAILLE_CASE // 2 - t // 2     # centré sur la case
    milieu_y = y * TAILLE_CASE + TAILLE_CASE // 2 - t // 2
    if cote == "bas":                      # mur au-dessus
        return milieu_x, (y - 1) * TAILLE_CASE, t, t
    if cote == "haut":                     # mur au-dessous
        return milieu_x, (y + 2) * TAILLE_CASE - t, t, t
    if cote == "droite":                   # mur à gauche
        return (x - 1) * TAILLE_CASE, milieu_y, t, t
    return (x + 2) * TAILLE_CASE - t, milieu_y, t, t           # "gauche" : mur à droite


def zone_declenchement(rect, cote):
    """Partie de l'escalier au-delà du nez de la 1re marche. L'animation de
    disparition commence quand le pied du joueur y entre (voir point_avant)."""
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
    """Point de la hitbox qui touche la 1re marche en premier : le milieu de
    ses pieds en montant ou en descendant, le bord avant de côté.
    `hitbox` : n'importe quel objet avec left, right, centerx, bottom (Rect)."""
    if sens in ("dos", "face"):
        return hitbox.centerx, hitbox.bottom - 1
    if sens == "droite":
        return hitbox.right - 1, hitbox.bottom - 1
    return hitbox.left, hitbox.bottom - 1


# --- Choix de l'escalier ---

def choisir_escalier(grille, distances):
    """Choisit la case et le côté d'ouverture de l'escalier.

    Règles :
      1. le bloc de 3 × 3 cases de l'escalier est du sol ;
      2. la rangée de 3 cases derrière lui est du mur (escalier collé au mur ;
         dans un coin, il touche aussi un mur sur le côté) ;
      3. devant les marches, 3 rangées de 3 cases sont du sol ACCESSIBLE
         (dans `distances`) : on peut toujours entrer par les marches ;
      4. parmi ces emplacements, le plus loin du départ (en chemin) ;
      5. s'il y a plusieurs côtés possibles à cet endroit (un coin), les
         marches regardent vers la zone la plus large (voir place_devant).
    Renvoie (case, côté). S'il n'y a aucun emplacement contre un mur (cela
    ne devrait pas arriver), on revient à l'ancienne règle : la case la plus
    loin, l'escalier ouvert vers la zone la plus large.

    Les trois règles sont testées de la moins chère à la plus chère (3 cases,
    puis 9, puis 9) : « and » s'arrête au premier Faux, et presque toutes les
    cases échouent dès la première (elles ne sont pas à 2 cases d'un mur).
    """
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
        # max compare d'abord la distance, puis la place devant les marches.
        _, _, case, cote = max(candidats)
        return case, cote
    case = max(distances, key=distances.get)
    cote = max(DIRECTIONS, key=lambda c: place_devant(est_sol, case, c))
    return case, cote


def place_devant(est_sol, case, cote):
    """Place libre devant les marches : sur une bande de 5 cases de large,
    nombre de cases de sol devant le bloc, chaque colonne s'arrêtant au
    premier mur (au plus PROFONDEUR_VUE cases)."""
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
    """Nombre de cases de la zone jouable devant la case `depart` dans le
    sens de marche `sens`, jusqu'à son bord (la zone jouable va de `marge` à
    largeur - marge : au-delà, c'est la roche du bord de la carte)."""
    dx, dy = DIRECTIONS[PORTE_POUR_SENS[sens]]
    x, y = depart
    n = 0
    while marge <= x + dx < largeur - marge and marge <= y + dy < hauteur - marge:
        x, y, n = x + dx, y + dy, n + 1
    return n


def choisir_sens_sortie(depart, sens, largeur, hauteur, marge):
    """Sens dans lequel il sortira de la porte (règle de Clément, 28/11) :
    de préférence le même que quand il a pris l'escalier, SAUF si c'est la
    direction où il y a le moins d'espace (il foncerait vers le bord tout
    proche) : il sort alors dans la direction où il y en a le plus.
    min / max sur un dictionnaire avec key=espaces.get : la clé (le sens)
    dont la valeur (l'espace) est la plus petite / la plus grande."""
    espaces = {s: espace(depart, s, largeur, hauteur, marge) for s in PORTE_POUR_SENS}
    if espaces[sens] == min(espaces.values()):
        return max(espaces, key=espaces.get)
    return sens


def adosser_porte(grille, depart, sens):
    """Point d'arrivée reculé jusqu'au mur qui est DERRIÈRE le joueur, pour
    que la porte soit creusée dans ce mur (et pas dans un bloc posé au milieu
    du sol). Renvoie la nouvelle case de départ, ou None s'il n'y a pas
    de mur à moins de RECUL_PORTE_MAX cases derrière lui.

    On regarde les 3 voies du milieu de la porte (elle fait 52 px, un peu
    plus de 3 cases) et, sur chacune, la distance de la première case de
    roche derrière le départ. On garde la PLUS GRANDE : le devant du bloc de
    la porte (2 cases derrière le départ, voir mur_derriere) arrive au fond
    du mur, l'ouverture de la porte est dégagée sur toute sa largeur. Là où
    le mur avance un peu plus, la roche recouvre simplement le bloc.
    Hors de la grille, c'est de la roche (voir est_roche)."""
    (dx, dy), (px, py) = axes_porte(sens)             # sens de marche, le long du mur
    x, y = depart
    distances = []
    for j in (-1, 0, 1):
        # next(…, None) : la première distance i où il y a de la roche, None si aucune.
        i = next((i for i in range(1, RECUL_PORTE_MAX + 3)
                  if est_roche(grille, x - i * dx + j * px, y - i * dy + j * py)), None)
        if i is None:
            return None
        distances.append(i)
    recul = max(distances) - 2                        # le mur arrive à 2 cases derrière lui
    if recul < 0:
        return None
    return x - recul * dx, y - recul * dy


def porte_possible(grille, case, sens):
    """Vrai si une porte peut être creusée juste derrière `case`, pour un
    joueur qui en sort en marchant dans le sens `sens` : sur les 3 voies du
    milieu de la porte, de la roche 2 cases derrière (le mur), et du sol sur
    la case derrière, la case elle-même et les deux devant (pour sortir)."""
    (dx, dy), (px, py) = axes_porte(sens)
    x, y = case
    for j in (-1, 0, 1):
        for i in (2, 1, 0, -1, -2):                   # i > 0 : derrière ; i < 0 : devant
            roche = est_roche(grille, x - i * dx + j * px, y - i * dy + j * py)
            if roche != (i == 2):                     # roche en i = 2, sol partout ailleurs
                return False
    return True


def mur_derriere(depart, sens):
    """Cases de roche à poser derrière le point d'arrivée, pour y creuser la
    porte : un bloc de 3 cases d'épaisseur (la porte s'enfonce de 32 px) sur
    5 de long (la porte en fait 52), à 2 cases du départ, du côté opposé au
    sens de marche."""
    (dx, dy), (px, py) = axes_porte(sens)
    x, y = depart
    return [(x - i * dx + j * px, y - i * dy + j * py) for i in (2, 3, 4) for j in range(-2, 3)]


def recaler_depart(depart, sens, largeur, hauteur, marge, passage):
    """Point d'arrivée, reculé si besoin pour qu'il reste un passage devant la porte.

    Le joueur arrive là où il a pris l'escalier de l'étage du dessus, en
    marchant dans le même sens. Si cet escalier était dos au bord de la
    carte, il arrive face à ce même bord, et le bloc de la porte est derrière
    lui : entre les deux, le couloir peut être plus étroit que `passage`
    cases, et le nettoyage de la génération le reboucherait (le joueur serait
    emmuré). On le recule alors d'une case à la fois, jusqu'à ce que les
    `passage` cases qui vont du pied du bloc vers l'avant soient dans la
    zone jouable (entre `marge` et le bord moins `marge`)."""
    dx, dy = DIRECTIONS[PORTE_POUR_SENS[sens]]
    x, y = depart
    def dedans(cx, cy):
        return marge <= cx < largeur - marge and marge <= cy < hauteur - marge
    while not dedans(x + (passage - 2) * dx, y + (passage - 2) * dy):
        x, y = x - dx, y - dy
    return x, y


def placement_porte(depart, sens, demi_hauteur_hitbox):
    """Où dessiner la porte, et où se tient le joueur quand il en est sorti.

    Le bord du mur (posé par mur_derriere) est à 1,5 case du centre de la
    case de départ. Renvoie un dictionnaire :
      cote   : côté d'ouverture de la porte (nom de son image) ;
      coin   : coin haut-gauche de l'image de la porte (affichée x2) ;
      centre : centre de la hitbox du joueur à la fin de l'apparition.
    """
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
