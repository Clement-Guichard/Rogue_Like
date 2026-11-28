"""Slime (classe 1), 4 types : mini, moyen, gros, gros slime de feu
(Slime1 à 4 ; le slime de feu a été redessiné le 24/11).

Attaques : types 1 et 2 au contact seulement, types 3 et 4 au contact et
à distance. Tous ont une attaque de contact : IA « contact »."""

from config import (STATS_SLIME, DEGATS_CONTACT_SLIME, DEGATS_TIR_SLIME, HITBOX_SLIME, ECHELLES_SLIME, IMAGE_COUP_SLIME, AGRO_SLIME,
                    PORTEE_TIR_SLIME, TAILLES_TIR_SLIME, SPRITES_TIR_SLIME, VITESSES_TIR_SLIME)
from jeu.entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                          tirs_par_type)


class Slime(Monstre):
    NOM = "slime"
    CLASSE = 1
    STATS = STATS_SLIME
    HITBOX = HITBOX_SLIME
    ECHELLES = ECHELLES_SLIME
    AGRO = AGRO_SLIME

    # Tir : seulement les types 3 et 4 (les clés de SPRITES_TIR_SLIME).
    TIRS = tirs_par_type("slime", SPRITES_TIR_SLIME, nombre_sprites=SPRITES_TIR_SLIME,
                         portee=PORTEE_TIR_SLIME, taille=TAILLES_TIR_SLIME,
                         vitesse=VITESSES_TIR_SLIME, degats=DEGATS_TIR_SLIME)

    # Tous les types : leur attaque de contact (coup à l'image IMAGE_COUP_SLIME),
    # puis leur tir s'ils en ont un.
    ATTAQUES = assembler_attaques(contacts_par_type("slime", STATS, image_coup=IMAGE_COUP_SLIME,
                                                    degats=DEGATS_CONTACT_SLIME),
                                  TIRS)
