"""Dragon (classe 4), un seul type : le boss, seul monstre du dernier étage.

Il n'apparaît jamais dans les autres étages (voir apparitions.py). Sa
planche contient 6 images d'animation au lieu de 4 : Monstre.animer
s'adapte tout seul, il compte les images avec len(self.images)."""

from config import STATS_DRAGON, HITBOX_DRAGON, ECHELLES_DRAGON
from jeu.entites.monstres.monstre import Monstre


class Dragon(Monstre):
    NOM = "dragon"
    CLASSE = 4
    STATS = STATS_DRAGON
    HITBOX = HITBOX_DRAGON
    ECHELLES = ECHELLES_DRAGON

    # Attaque : pour l'instant celle par défaut de Monstre (au contact).
    # Pour lui donner les siennes, redéfinir ici attaquer(self, dt, joueur).
