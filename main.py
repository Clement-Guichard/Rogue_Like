"""Point d'entrée du jeu.

Flèches = se déplacer (combinables en diagonale)
A = coup d'épée
E (maintenue) = se protéger derrière le bouclier
R = nouvel étage (outil de test), Échap = quitter.
La graine de l'étage est affichée dans le titre de la fenêtre.
"""

from jeu.jeu import Jeu

if __name__ == "__main__":
    Jeu().lancer()
