"""Slime (classe 1), 4 types : mini, moyen, gros, gros slime de feu
(sprBogslium1 à 4, le 4 retouché par Clément).

Sa seule attaque est celle par défaut de Monstre : au contact. Il n'a donc
rien à redéfinir."""

from config import STATS_SLIME, HITBOX_SLIME, ECHELLES_SLIME
from jeu.entites.monstres.monstre import Monstre


class Slime(Monstre):
    NOM = "slime"
    CLASSE = 1
    STATS = STATS_SLIME
    HITBOX = HITBOX_SLIME
    ECHELLES = ECHELLES_SLIME

