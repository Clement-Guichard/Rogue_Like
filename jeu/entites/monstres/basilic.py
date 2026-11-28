"""Basilic (classe 1), 3 types : marron, bleu, bleu aux yeux rouges
(sprBatilisk1 à 3 du dossier Sprites ; « Batilisk » est le nom du pack).
Il vole : le décalage des pieds le fait planer au-dessus de sa hitbox.

Il n'a QUE des attaques à distance : il utilise donc l'IA « à distance »
(il se tient à DISTANCE_TIR_MONSTRES du joueur et tire, sans venir au
contact). Monstre le déduit tout seul de sa liste d'attaques (a_distance)."""

from config import (STATS_BASILIC, DEGATS_TIR_BASILIC, HITBOX_BASILIC, ECHELLES_BASILIC, AGRO_BASILIC,
                    PORTEE_TIR_BASILIC, TAILLES_TIR_BASILIC, SPRITES_TIR_BASILIC, VITESSES_TIR_BASILIC,
                    POIDS_TIR_BASILIC, POIDS_REGARD_BASILIC, PORTEE_REGARD_BASILIC,
                    IMAGES_REGARD_BASILIC, DUREE_IMAGE_REGARD, IMAGES_COUP_REGARD, LONGUEUR_REGARD,
                    DEMI_ANGLE_REGARD, OEIL_REGARD_BASILIC, DECALAGE_BAS_REGARD, PETRIFICATION)
from jeu.entites.attaques import AttaqueContact, AttaqueRegard
from jeu.entites.monstres.monstre import Monstre, assembler_attaques, tirs_par_type


class Basilic(Monstre):
    NOM = "basilic"
    CLASSE = 1
    STATS = STATS_BASILIC
    HITBOX = HITBOX_BASILIC
    ECHELLES = ECHELLES_BASILIC
    AGRO = AGRO_BASILIC

    # Tir : tous les types.
    TIRS = tirs_par_type("basilic", STATS, nombre_sprites=SPRITES_TIR_BASILIC,
                         portee=PORTEE_TIR_BASILIC, taille=TAILLES_TIR_BASILIC,
                         vitesse=VITESSES_TIR_BASILIC, poids=POIDS_TIR_BASILIC,
                         degats=DEGATS_TIR_BASILIC)

    # Son tir seulement (aucune attaque de contact : le dictionnaire vide {}).
    # Il garde l'IA « à distance ». (Le sceau du basilic 3 a été retiré le
    # 28/11 : il est réservé aux mages, classe 3.)
    ATTAQUES = assembler_attaques({}, TIRS)

    # Regard pétrifiant (28/11), basilic 3 seulement : son œil s'allume
    # (animation Basilisk3_AtkRegard, sans coup) et un cône de lumière rouge
    # part vers le joueur (Basilisk3_Regard). Voir zone.py (Regard).
    REGARD = AttaqueRegard(
        cone="basilic_cone3",
        lancer=AttaqueContact("basilic_regard3", blesse=False,
                              durees=(DUREE_IMAGE_REGARD,) * IMAGES_REGARD_BASILIC,
                              decalage_bas=DECALAGE_BAS_REGARD),
        duree_image=DUREE_IMAGE_REGARD, images_coup=IMAGES_COUP_REGARD,
        longueur=LONGUEUR_REGARD, demi_angle=DEMI_ANGLE_REGARD, oeil=OEIL_REGARD_BASILIC,
        portee=PORTEE_REGARD_BASILIC, petrification=PETRIFICATION, poids=POIDS_REGARD_BASILIC)
    ATTAQUES[3] = ATTAQUES[3] + (REGARD,)
