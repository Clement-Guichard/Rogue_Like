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
Outils de test : P = nouvel étage, M = immortel jusqu'à la fin de la partie,
G = armure dorée, couteaux et potions (pour essayer le dragon).
F11 = plein écran, Échap = quitter.
Le jeu s'ouvre sur une fenêtre de lancement (jeu/menu.py) : on clique sur un
mode de jeu, puis sur une difficulté pour commencer, ou sur « Règles du jeu ».
Le mode, la difficulté et la graine sont affichés dans le titre de la fenêtre.
"""

from jeu.jeu import Jeu

if __name__ == "__main__":
    Jeu(avec_menu=True).lancer()
