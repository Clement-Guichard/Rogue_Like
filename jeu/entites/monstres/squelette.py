"""Squelette (classe 2), 4 types : petit, couronné (or), couronné (bleu),
couronné (bleu, yeux rouges) (sprSkeleton1 à 4, le 4 retouché par Clément).
Dessiné plus grand que les autres (voir ECHELLES_SQUELETTE)."""

from config import (STATS_SQUELETTE, HITBOX_SQUELETTE, ECHELLES_SQUELETTE, AGRO_SQUELETTE,
                    PORTEE_TIR_SQUELETTE, TAILLES_TIR_SQUELETTE, SPRITES_TIR_SQUELETTE, VITESSES_TIR_SQUELETTE)
from jeu.entites.monstres.monstre import Monstre
from jeu.entites.projectile import AttaqueDistance, sprites


class Squelette(Monstre):
    NOM = "squelette"
    CLASSE = 2
    STATS = STATS_SQUELETTE
    HITBOX = HITBOX_SQUELETTE
    ECHELLES = ECHELLES_SQUELETTE
    AGRO = AGRO_SQUELETTE

    # Attaque à distance : une par type. Pour chaque type t de STATS (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "squelette1", "squelette2"… (f"squelette{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_SQUELETTE) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_SQUELETTE, VITESSES_TIR_SQUELETTE).
    TIRS = {t: AttaqueDistance(sprites(f"squelette{t}", SPRITES_TIR_SQUELETTE[t]),
                               portee=PORTEE_TIR_SQUELETTE, taille=TAILLES_TIR_SQUELETTE[t],
                               vitesse=VITESSES_TIR_SQUELETTE[t])
            for t in STATS}
