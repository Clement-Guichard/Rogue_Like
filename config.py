"""Constantes du jeu, regroupées ici pour être modifiées à un seul endroit."""

# --- Grille ---
TAILLE_CASE = 32          # taille d'une case à l'écran, en pixels
LARGEUR_GRILLE = 40       # nombre de colonnes
HAUTEUR_GRILLE = 25       # nombre de lignes

LARGEUR_ECRAN = TAILLE_CASE * LARGEUR_GRILLE   # 1280 px
HAUTEUR_ECRAN = TAILLE_CASE * HAUTEUR_GRILLE   # 800 px
FPS = 60
DT_MAX = 0.05             # pas de temps maximal par image, en secondes

# --- Joueur ---
TAILLE_HITBOX_JOUEUR = 22     # en pixels, plus petit qu'une case pour passer les couloirs
VITESSE_JOUEUR = 180          # en pixels par seconde (environ 5,6 cases/s)

# --- Types de cases (ce que contient grille[ligne][colonne]) ---
MUR = 0
SOL = 1
ESCALIER = 2

# --- Génération ---
PROPORTION_SOL = 0.40         # part de l'intérieur de la grille creusée en sol
NB_MONSTRES_MIN = 5
NB_MONSTRES_MAX = 10
DISTANCE_MIN_MONSTRES = 6     # en cases (chemin réel), depuis le départ du joueur

# --- Couleurs (R, V, B) : provisoires, avant les sprites ---
COULEUR_MUR = (55, 45, 40)
COULEUR_SOL = (150, 135, 115)
COULEUR_ESCALIER = (230, 190, 60)
COULEUR_MONSTRE = (0, 0, 0)
COULEUR_JOUEUR = (40, 110, 220)
