"""Basilic (classe 1), 3 types : marron, bleu, bleu aux yeux rouges
(sprBatilisk1 à 3 du dossier Sprites ; « Batilisk » est le nom du pack).
Il vole : le décalage des pieds le fait planer au-dessus de sa hitbox."""

from config import STATS_BASILIC, HITBOX_BASILIC, ECHELLES_BASILIC
from jeu.entites.monstres.monstre import Monstre


class Basilic(Monstre):
    NOM = "basilic"
    CLASSE = 1
    STATS = STATS_BASILIC
    HITBOX = HITBOX_BASILIC
    ECHELLES = ECHELLES_BASILIC

    # Attaque : pour l'instant celle par défaut de Monstre (au contact).
    # Pour lui donner les siennes, redéfinir ici attaquer(self, dt, joueur).
