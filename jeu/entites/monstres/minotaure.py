"""Minotaure (classe 3), 3 types : marron, bleu, rouge (sprMinotaur1 à 3)."""

from config import (STATS_MINOTAURE, HITBOX_MINOTAURE, ECHELLES_MINOTAURE, AGRO_MINOTAURE,
                    PORTEE_TIR_MINOTAURE, TAILLES_TIR_MINOTAURE, SPRITES_TIR_MINOTAURE, VITESSES_TIR_MINOTAURE,
                    ESPACEMENT_TIR_MINOTAURE)
from jeu.entites.monstres.monstre import Monstre
from jeu.entites.projectile import AttaqueDistance, sprites


class Minotaure(Monstre):
    NOM = "minotaure"
    CLASSE = 3
    STATS = STATS_MINOTAURE
    HITBOX = HITBOX_MINOTAURE
    ECHELLES = ECHELLES_MINOTAURE
    AGRO = AGRO_MINOTAURE

    # Attaque à distance : une par type. Pour chaque type t de STATS (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "minotaure1", "minotaure2"… (f"minotaure{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_MINOTAURE) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_MINOTAURE, VITESSES_TIR_MINOTAURE) ;
    #   - l'espacement de la rémanence (une image sur ESPACEMENT_TIR_MINOTAURE).
    TIRS = {t: AttaqueDistance(sprites(f"minotaure{t}", SPRITES_TIR_MINOTAURE[t]),
                               portee=PORTEE_TIR_MINOTAURE, taille=TAILLES_TIR_MINOTAURE[t],
                               vitesse=VITESSES_TIR_MINOTAURE[t],
                               espacement=ESPACEMENT_TIR_MINOTAURE)
            for t in STATS}
