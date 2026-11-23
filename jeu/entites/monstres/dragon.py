"""Dragon (classe 4), un seul type : le boss, seul monstre du dernier étage.

Il n'apparaît jamais dans les autres étages (voir apparitions.py). Sa
planche contient 6 images d'animation au lieu de 4 : Monstre.animer
s'adapte tout seul, il compte les images avec len(self.images)."""

from config import (STATS_DRAGON, HITBOX_DRAGON, ECHELLES_DRAGON, AGRO_DRAGON,
                    PORTEE_TIR_DRAGON, TAILLES_TIR_DRAGON, SPRITES_TIR_DRAGON, VITESSES_TIR_DRAGON)
from jeu.entites.monstres.monstre import Monstre
from jeu.entites.projectile import AttaqueDistance, sprites


class Dragon(Monstre):
    NOM = "dragon"
    CLASSE = 4
    STATS = STATS_DRAGON
    HITBOX = HITBOX_DRAGON
    ECHELLES = ECHELLES_DRAGON
    AGRO = AGRO_DRAGON

    # Attaque à distance : une par type. Pour chaque type t de STATS (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "dragon1", "dragon2"… (f"dragon{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_DRAGON) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_DRAGON, VITESSES_TIR_DRAGON).
    TIRS = {t: AttaqueDistance(sprites(f"dragon{t}", SPRITES_TIR_DRAGON[t]),
                               portee=PORTEE_TIR_DRAGON, taille=TAILLES_TIR_DRAGON[t],
                               vitesse=VITESSES_TIR_DRAGON[t])
            for t in STATS}
