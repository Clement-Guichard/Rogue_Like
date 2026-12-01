"""Point d'entrée du jeu.

Flèches = se déplacer (combinables en diagonale) ; deux appuis rapides sur
une flèche = esquive (en combat)
A = coup d'épée ; S = lancer un couteau
A + 1, 2, 3, 4 = techniques : lame de lumière, tourbillon, ruée offensive,
déchaînement d'éclairs (elles coûtent des PM)
E (maintenue) = se protéger derrière le bouclier
D = boire une potion de vie de la réserve, F = une potion de mana
R = nouvel étage (outil de test), M = immortel jusqu'à la fin de la partie
(outil de test), Échap = quitter.
La graine de l'étage est affichée dans le titre de la fenêtre.
"""

from jeu.jeu import Jeu

if __name__ == "__main__":
    Jeu().lancer()
