"""Squelette (classe 2), 4 types : petit, couronné (or), couronné (bleu),
couronné (bleu, yeux rouges) (sprSkeleton1 à 4, le 4 retouché par Clément).
Dessiné plus grand que les autres (voir ECHELLES_SQUELETTE).

Attaques : les types 1 et 2 (faibles) frappent seulement au contact ; les
types 3 et 4 (puissants) frappent au contact ET tirent. Comme ils ont une
attaque de contact, tous gardent l'IA « contact » (ils viennent au corps à corps)."""

from config import (STATS_SQUELETTE, HITBOX_SQUELETTE, ECHELLES_SQUELETTE, AGRO_SQUELETTE,
                    PORTEE_TIR_SQUELETTE, TAILLES_TIR_SQUELETTE, SPRITES_TIR_SQUELETTE, VITESSES_TIR_SQUELETTE,
                    IMAGE_COUP_SQUELETTE)
from jeu.entites.attaques import AttaqueContact
from jeu.entites.monstres.monstre import Monstre, assembler_attaques
from jeu.entites.projectile import AttaqueDistance, sprites


class Squelette(Monstre):
    NOM = "squelette"
    CLASSE = 2
    STATS = STATS_SQUELETTE
    HITBOX = HITBOX_SQUELETTE
    ECHELLES = ECHELLES_SQUELETTE
    AGRO = AGRO_SQUELETTE

    # Attaque à distance : seulement pour les types 3 et 4 (les clés de
    # SPRITES_TIR_SQUELETTE). Pour chaque type t (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "squelette1", "squelette2"… (f"squelette{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_SQUELETTE) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_SQUELETTE, VITESSES_TIR_SQUELETTE).
    TIRS = {t: AttaqueDistance(sprites(f"squelette{t}", SPRITES_TIR_SQUELETTE[t]),
                               portee=PORTEE_TIR_SQUELETTE, taille=TAILLES_TIR_SQUELETTE[t],
                               vitesse=VITESSES_TIR_SQUELETTE[t])
            for t in SPRITES_TIR_SQUELETTE}

    # Liste des attaques de chaque type (voir assembler_attaques) : son
    # attaque de contact, avec SA propre animation ("squelette1"… : clé dans
    # images["contacts"]), le coup portant à l'image IMAGE_COUP_SQUELETTE
    # (lame abattue) ; puis son tir, s'il en a un (types 3 et 4).
    ATTAQUES = assembler_attaques(
        {t: AttaqueContact(f"squelette{t}", image_coup=IMAGE_COUP_SQUELETTE) for t in STATS},
        TIRS)
