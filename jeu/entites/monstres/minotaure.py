"""Minotaure (classe 3), 3 types : marron, bleu, rouge (sprMinotaur1 à 3)."""

from config import STATS_MINOTAURE, HITBOX_MINOTAURE, ECHELLES_MINOTAURE
from jeu.entites.monstres.monstre import Monstre


class Minotaure(Monstre):
    NOM = "minotaure"
    CLASSE = 3
    STATS = STATS_MINOTAURE
    HITBOX = HITBOX_MINOTAURE
    ECHELLES = ECHELLES_MINOTAURE

    # Attaque : pour l'instant celle par défaut de Monstre (au contact).
    # Pour lui donner les siennes, redéfinir ici attaquer(self, dt, joueur).
