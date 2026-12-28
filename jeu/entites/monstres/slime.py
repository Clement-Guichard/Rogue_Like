"""Slime (classe 1), 4 types : mini, moyen, gros, gros slime de feu.

Tous attaquent au contact ; les types 3 et 4 tirent aussi. Les attaques du slime de
feu brûlent le joueur (voir brulure.py)."""

from config import (STATS_SLIME, DEGATS_CONTACT_SLIME, DEGATS_TIR_SLIME, HITBOX_SLIME,
                    ECHELLES_SLIME, IMAGE_COUP_SLIME, AGRO_SLIME, PORTEE_TIR_SLIME,
                    TAILLES_TIR_SLIME, SPRITES_TIR_SLIME, VITESSES_TIR_SLIME, SONS_MARCHE_SLIME,
                    IMAGE_SON_MARCHE_SLIME, SONS_VOL_SLIME, SONS_IMPACT_SLIME, SONS_TOUCHE_SLIME,
                    SONS_ATTAQUE_SLIME, TYPES_BRULANTS_SLIME)
from entites.brulure import bruler, bruler_au_tir
from entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                      tirs_par_type)


class Slime(Monstre):
    NOM = "slime"
    CLASSE = 1
    A_DISTANCE = False
    STATS = STATS_SLIME
    HITBOX = HITBOX_SLIME
    ECHELLES = ECHELLES_SLIME
    AGRO = AGRO_SLIME
    # Un Son par type : Monstre.__init__ prend celui du sien (voir par_type).
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_SLIME
    SON_MARCHE = SONS_MARCHE_SLIME
    SON_TOUCHE = SONS_TOUCHE_SLIME

    # Types 3 et 4 seulement (les clés de SPRITES_TIR_SLIME)
    TIRS = tirs_par_type("slime", SPRITES_TIR_SLIME, nombre_sprites=SPRITES_TIR_SLIME,
                         portee=PORTEE_TIR_SLIME, taille=TAILLES_TIR_SLIME,
                         vitesse=VITESSES_TIR_SLIME, degats=DEGATS_TIR_SLIME,
                         son=SONS_VOL_SLIME, couper_son=True,
                         son_impact=SONS_IMPACT_SLIME,
                         quand_touche={t: (bruler_au_tir if t in TYPES_BRULANTS_SLIME else None)
                                       for t in SPRITES_TIR_SLIME})

    ATTAQUES = assembler_attaques(contacts_par_type("slime", STATS, image_coup=IMAGE_COUP_SLIME,
                                                    degats=DEGATS_CONTACT_SLIME,
                                                    son=SONS_ATTAQUE_SLIME,
                                                    effet={t: (bruler if t in TYPES_BRULANTS_SLIME else None)
                                                           for t in STATS_SLIME}),
                                  TIRS)
