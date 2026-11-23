"""Slime (classe 1), 4 types : mini, moyen, gros, gros slime de feu
(sprBogslium1 à 4, le 4 retouché par Clément).

Ses attaques sont celles par défaut de Monstre (au contact, ou à distance
avec son projectile TIRS) : il n'a rien à redéfinir."""

from config import (STATS_SLIME, HITBOX_SLIME, ECHELLES_SLIME, AGRO_SLIME,
                    PORTEE_TIR_SLIME, TAILLES_TIR_SLIME, SPRITES_TIR_SLIME, VITESSES_TIR_SLIME)
from jeu.entites.monstres.monstre import Monstre
from jeu.entites.projectile import AttaqueDistance, sprites


class Slime(Monstre):
    NOM = "slime"
    CLASSE = 1
    STATS = STATS_SLIME
    HITBOX = HITBOX_SLIME
    ECHELLES = ECHELLES_SLIME
    AGRO = AGRO_SLIME

    # Attaque à distance : seulement pour les types 3 et 4 (les mini et
    # moyens slimes n'attaquent qu'au contact). Pour chaque type t de
    # SPRITES_TIR_SLIME (c'est une compréhension de dictionnaire), une
    # AttaqueDistance avec :
    #   - ses sprites : "slime1", "slime2"… (f"slime{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_SLIME) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_SLIME, VITESSES_TIR_SLIME).
    TIRS = {t: AttaqueDistance(sprites(f"slime{t}", SPRITES_TIR_SLIME[t]),
                               portee=PORTEE_TIR_SLIME, taille=TAILLES_TIR_SLIME[t],
                               vitesse=VITESSES_TIR_SLIME[t])
            for t in SPRITES_TIR_SLIME}
