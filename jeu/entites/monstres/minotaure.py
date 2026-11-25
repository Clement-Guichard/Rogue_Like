"""Minotaure (classe 3), 3 types : marron, bleu, rouge (sprMinotaur1 à 3).

Attaques : le type 1 (faible) frappe seulement au contact ; les types 2 et
3 (puissants) frappent au contact ET tirent. Tous gardent l'IA « contact »."""

from config import (STATS_MINOTAURE, HITBOX_MINOTAURE, ECHELLES_MINOTAURE, AGRO_MINOTAURE,
                    PORTEE_TIR_MINOTAURE, TAILLES_TIR_MINOTAURE, SPRITES_TIR_MINOTAURE, VITESSES_TIR_MINOTAURE,
                    ESPACEMENT_TIR_MINOTAURE, IMAGE_COUP_MINOTAURE)
from jeu.entites.attaques import AttaqueContact
from jeu.entites.monstres.monstre import Monstre, assembler_attaques
from jeu.entites.projectile import AttaqueDistance, sprites


class Minotaure(Monstre):
    NOM = "minotaure"
    CLASSE = 3
    STATS = STATS_MINOTAURE
    HITBOX = HITBOX_MINOTAURE
    ECHELLES = ECHELLES_MINOTAURE
    AGRO = AGRO_MINOTAURE

    # Attaque à distance : seulement pour les types 2 et 3 (les clés de
    # SPRITES_TIR_MINOTAURE). Pour chaque type t (c'est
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
            for t in SPRITES_TIR_MINOTAURE}

    # Liste des attaques de chaque type (voir assembler_attaques) : son
    # attaque de contact, avec SA propre animation ("minotaure1"…), le coup
    # portant à l'image IMAGE_COUP_MINOTAURE (hache abattue) ; puis son tir,
    # s'il en a un (types 2 et 3).
    ATTAQUES = assembler_attaques(
        {t: AttaqueContact(f"minotaure{t}", image_coup=IMAGE_COUP_MINOTAURE) for t in STATS},
        TIRS)
