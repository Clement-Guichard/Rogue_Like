"""Les deux configurations de touches, et celle qui est utilisée en ce moment.

Le reste du jeu ne parle plus de touches (A, flèche droite…) mais d'ACTIONS
("epee", "droite"…). Pour savoir si une action est demandée, il appelle
enfoncee("epee") : ce fichier regarde quelle touche (ou quel bouton de la
souris) correspond à cette action dans la configuration en cours.
La touche L passe d'une configuration à l'autre (voir changer, appelée par
Jeu.gerer_evenements). La configuration choisie reste la même d'une partie
à l'autre, tant que le jeu est ouvert.
"""

import pygame

# Les boutons de la souris ne sont pas des touches du clavier : on leur donne
# un nom à part. pygame.mouse.get_pressed() renvoie (gauche, milieu, droit) :
# le nombre est la place du bouton dans ce triplet.
CLIC_GAUCHE = ("souris", 0)
CLIC_DROIT = ("souris", 2)

# Pour chaque configuration : son nom (titre de la fenêtre) et la touche de
# chaque action. "molette" : True si la molette de la souris choisit
# l'attaque spéciale. La page des règles décrit la config 2 (voir menu.py).
# K_z, K_q… sont les touches marquées Z, Q… sur le clavier (AZERTY compris).
CONFIGURATIONS = (
    {"nom": "flèches et clavier",
     "haut": pygame.K_UP, "bas": pygame.K_DOWN, "gauche": pygame.K_LEFT, "droite": pygame.K_RIGHT,
     "epee": pygame.K_a, "couteau": pygame.K_s, "bouclier": pygame.K_e,
     "vie": pygame.K_d, "mana": pygame.K_f, "molette": False},
    {"nom": "ZQSD et souris",
     "haut": pygame.K_z, "bas": pygame.K_s, "gauche": pygame.K_q, "droite": pygame.K_d,
     "epee": CLIC_GAUCHE, "couteau": CLIC_DROIT, "bouclier": pygame.K_SPACE,
     "vie": pygame.K_e, "mana": pygame.K_r, "molette": True},
)

# Place dans CONFIGURATIONS de la configuration utilisée : 1 = la config 2
# (ZQSD et souris), celle du jeu par défaut. La touche L passe à l'autre.
courante = 1


def configuration():
    """La configuration utilisée en ce moment (un dictionnaire)."""
    return CONFIGURATIONS[courante]


def changer():
    """Passe à l'autre configuration (touche L). Avec deux configurations,
    1 - 0 = 1 et 1 - 1 = 0 : on alterne."""
    global courante
    courante = 1 - courante


def enfoncee(action):
    """True si la touche (ou le bouton de souris) de `action` est enfoncée
    EN CE MOMENT (comme pygame.key.get_pressed, voir Joueur.lire_clavier)."""
    touche = configuration()[action]
    if isinstance(touche, tuple):                      # un bouton de la souris
        return bool(pygame.mouse.get_pressed()[touche[1]])
    return bool(pygame.key.get_pressed()[touche])


def action_de_la_touche(touche, actions):
    """Parmi `actions`, celle dont la touche du clavier est `touche` (pour
    les événements KEYDOWN, ex. les potions), ou None."""
    return next((action for action in actions if configuration()[action] == touche), None)

