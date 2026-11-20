"""Constantes du jeu, regroupées ici pour être modifiées à un seul endroit."""

# --- Fenêtre et grille ---
# La fenêtre occupe PART_ECRAN de l'écran du joueur ; le nombre de cases en
# découle (calculé au lancement, dans Jeu). Plus l'écran est grand, plus
# les étages sont grands.
PART_ECRAN = 0.9
TAILLE_CASE = 15          # côté d'une case, en pixels, indépendant des sprites

# --- Sprites ---
# Les images du pack sont agrandies d'un facteur ENTIER (2) : avec 1,6 par
# exemple, certains pixels deviendraient 1 pixel écran et d'autres 2, et le
# pixel art aurait l'air déformé.
TAILLE_BLOC_PACK = 20
ECHELLE = 2
TAILLE_BLOC = TAILLE_BLOC_PACK * ECHELLE   # un bloc de roche fait 40 px à l'écran

FPS = 60
DT_MAX = 0.05             # pas de temps maximal par image, en secondes

# --- Joueur ---
TAILLE_HITBOX_JOUEUR = 26     # en pixels, plus petit qu'une case pour passer les couloirs
VITESSE_JOUEUR = 225          # en pixels par seconde (environ 5,6 cases/s)

# --- Types de cases (ce que contient grille[ligne][colonne]) ---
MUR = 0
SOL = 1
ESCALIER = 2

# --- Partie ---
NB_ETAGES = 5                 # prendre l'escalier du dernier étage termine la partie

# --- Génération ---
MARGE_BORD = 3                # cases de roche entre le bord de la fenêtre et la zone jouable
SOL_MIN = 0.70                # part de la zone jouable occupée par du sol : entre SOL_MIN…
SOL_MAX = 0.80                # … et SOL_MAX
# Massifs de roche posés dans la zone jouable :
PART_MASSIFS_BORD = 0.6       # part des massifs qui partent d'un bord (les autres = îlots)
LONGUEUR_MASSIF = (15, 60)    # nombre de pas du dessinateur d'un massif (min, max)
PERSISTANCE = 0.5             # probabilité que le dessinateur garde sa direction
# Distances en PIXELS, converties en cases par la génération :
TAILLE_MASSIF = (60, 120)     # épaisseur du pinceau d'un massif (min, max)
EPAISSEUR_MUR_MIN = 30        # mur le plus fin possible
LARGEUR_PASSAGE_MIN = 60      # couloir le plus étroit possible
DEGAGEMENT_MUR = 40           # espace libre minimal entre un monstre/décor et un mur
ECART_MIN = 80                # écart minimal entre deux monstres (ou deux décors)
DISTANCE_MIN_MONSTRES = 240   # chemin minimal entre le départ et un monstre
NB_MONSTRES_MIN = 5
NB_MONSTRES_MAX = 10
NB_DECORS_MIN = 25            # petits éléments de décor (herbes, os…), sans collision
NB_DECORS_MAX = 35

# --- Couleurs (R, V, B) ---
COULEUR_SOL = (26, 31, 46)        # sol uni, comme dans la scène du créateur du pack
PROBA_VEINE_OR = 0                # part des murs décorés d'une veine d'or (0.08 pour les remettre)
TAILLE_ESCALIER = 28              # côté du carré d'escalier, en pixels
COULEUR_ESCALIER = (230, 190, 60) # provisoire, pas encore de sprite
COULEUR_SORTIE = (200, 40, 40)    # escalier du dernier étage
COULEUR_JOUEUR = (40, 110, 220)   # provisoire, carré bleu
