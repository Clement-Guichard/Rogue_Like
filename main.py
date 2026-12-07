"""Point d'entrée du jeu.

Flèches = se déplacer (combinables en diagonale) ; deux appuis rapides sur
une flèche = esquive (en combat)
A = coup d'épée ; S = lancer un couteau
1, 2, 3, 4 = choisir la technique au contact (lame de lumière, tourbillon,
ruée offensive, déchaînement d'éclairs), lancée en gardant A enfoncée
5, 6, 7, 8 = choisir le tir spécial (comète, éclair, éventail, couronne),
lancé en gardant S enfoncée (techniques et tirs coûtent des PM)
E (maintenue) = se protéger derrière le bouclier
D = boire une potion de vie de la réserve, F = une potion de mana
R = nouvel étage (outil de test), M = immortel jusqu'à la fin de la partie
(outil de test), F11 = plein écran, Échap = quitter.
La graine de l'étage est affichée dans le titre de la fenêtre.
"""

from jeu.jeu import Jeu

if __name__ == "__main__":
    Jeu().lancer()
