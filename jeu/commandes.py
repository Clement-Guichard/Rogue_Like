"""Les commandes du jeu : la touche ou le bouton de souris de chaque action.

Le reste du jeu parle d'ACTIONS ("epee", "droite"…) et non de touches : il
appelle enfoncee("epee"), et ce fichier cherche la touche correspondante.
"""

import pygame

from config import NAVIGATEUR

# Un bouton de la souris est noté ("souris", place dans pygame.mouse.get_pressed()).
CLIC_GAUCHE = ("souris", 0)
CLIC_DROIT = ("souris", 2)

TOUCHES = {
    "haut": pygame.K_z, "bas": pygame.K_s, "gauche": pygame.K_q, "droite": pygame.K_d,
    "epee": CLIC_GAUCHE, "couteau": CLIC_DROIT, "bouclier": pygame.K_SPACE,
    "vie": pygame.K_e, "mana": pygame.K_r,
}
# Dans un navigateur, get_pressed désigne les touches par leur PLACE sur un clavier QWERTY,
# où W et A occupent celles de Z et Q. Le jeu se joue donc aussi bien sur les deux claviers.
if NAVIGATEUR:
    TOUCHES.update(haut=pygame.K_w, gauche=pygame.K_a)


def enfoncee(action):
    """True si la touche (ou le bouton de souris) de `action` est enfoncée en ce moment."""
    touche = TOUCHES[action]
    if isinstance(touche, tuple):                      # un bouton de la souris
        return bool(pygame.mouse.get_pressed()[touche[1]])
    return bool(pygame.key.get_pressed()[touche])


def action_de_la_touche(touche, actions):
    """Parmi `actions`, celle dont la touche du clavier est `touche`, ou None."""
    return next((action for action in actions if TOUCHES[action] == touche), None)
