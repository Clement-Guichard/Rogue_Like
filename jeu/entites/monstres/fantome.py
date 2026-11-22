"""Fantôme (classe 2), 2 types : gris, sombre (sprGhost2 et sprGhost3).
Il flotte : le décalage des pieds, calculé automatiquement par Monstre, le
fait planer au-dessus de sa hitbox."""

from config import STATS_FANTOME, HITBOX_FANTOME, ECHELLES_FANTOME
from jeu.entites.monstres.monstre import Monstre


class Fantome(Monstre):
    NOM = "fantome"
    CLASSE = 2
    STATS = STATS_FANTOME
    HITBOX = HITBOX_FANTOME
    ECHELLES = ECHELLES_FANTOME

    # Attaque : pour l'instant celle par défaut de Monstre (au contact).
    # Pour lui donner les siennes, redéfinir ici attaquer(self, dt, joueur).
