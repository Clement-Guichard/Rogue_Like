"""Basilic (classe 1), 3 types : marron, bleu, bleu aux yeux rouges
(sprBatilisk1 à 3 du dossier Sprites ; « Batilisk » est le nom du pack).
Il vole : le décalage des pieds le fait planer au-dessus de sa hitbox."""

from config import (STATS_BASILIC, HITBOX_BASILIC, ECHELLES_BASILIC, AGRO_BASILIC,
                    PORTEE_TIR_BASILIC, TAILLES_TIR_BASILIC, SPRITES_TIR_BASILIC, VITESSES_TIR_BASILIC)
from jeu.entites.monstres.monstre import Monstre
from jeu.entites.projectile import AttaqueDistance, sprites


class Basilic(Monstre):
    NOM = "basilic"
    CLASSE = 1
    STATS = STATS_BASILIC
    HITBOX = HITBOX_BASILIC
    ECHELLES = ECHELLES_BASILIC
    AGRO = AGRO_BASILIC

    # Attaque à distance : une par type. Pour chaque type t de STATS (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "basilic1", "basilic2"… (f"basilic{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_BASILIC) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_BASILIC, VITESSES_TIR_BASILIC).
    TIRS = {t: AttaqueDistance(sprites(f"basilic{t}", SPRITES_TIR_BASILIC[t]),
                               portee=PORTEE_TIR_BASILIC, taille=TAILLES_TIR_BASILIC[t],
                               vitesse=VITESSES_TIR_BASILIC[t])
            for t in STATS}
