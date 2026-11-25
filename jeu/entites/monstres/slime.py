"""Slime (classe 1), 4 types : mini, moyen, gros, gros slime de feu
(sprBogslium1 à 4, le 4 retouché par Clément).

Attaques : types 1 et 2 au contact seulement, types 3 et 4 au contact et
à distance. Tous ont une attaque de contact : IA « contact »."""

from config import (STATS_SLIME, HITBOX_SLIME, ECHELLES_SLIME, IMAGE_COUP_SLIME, AGRO_SLIME,
                    PORTEE_TIR_SLIME, TAILLES_TIR_SLIME, SPRITES_TIR_SLIME, VITESSES_TIR_SLIME)
from jeu.entites.attaques import AttaqueContact
from jeu.entites.monstres.monstre import Monstre, assembler_attaques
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

    # Liste des attaques de chaque type (voir assembler_attaques) :
    #   - son attaque de contact, avec SA propre animation ("slime1"… : clé dans
    #     images["contacts"]), le coup portant à l'image IMAGE_COUP_SLIME ;
    #   - puis son tir, s'il en a un (types 3 et 4).
    # La compréhension n'utilise que STATS (parcouru après le « for », il est
    # lu dans la classe) et des constantes du module : elle est permise ici.
    ATTAQUES = assembler_attaques(
        {t: AttaqueContact(f"slime{t}", image_coup=IMAGE_COUP_SLIME) for t in STATS},
        TIRS)
