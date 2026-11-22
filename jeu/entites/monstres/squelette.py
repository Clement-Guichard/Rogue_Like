"""Squelette (classe 2), 4 types : petit, couronné (or), couronné (bleu),
couronné (bleu, yeux rouges) (sprSkeleton1 à 4, le 4 retouché par Clément).
Dessiné plus grand que les autres (voir ECHELLES_SQUELETTE)."""

from config import STATS_SQUELETTE, HITBOX_SQUELETTE, ECHELLES_SQUELETTE
from jeu.entites.monstres.monstre import Monstre


class Squelette(Monstre):
    NOM = "squelette"
    CLASSE = 2
    STATS = STATS_SQUELETTE
    HITBOX = HITBOX_SQUELETTE
    ECHELLES = ECHELLES_SQUELETTE

    # Attaque : pour l'instant celle par défaut de Monstre (au contact).
    # Pour lui donner les siennes, redéfinir ici attaquer(self, dt, joueur).
