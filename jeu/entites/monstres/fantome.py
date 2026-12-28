"""Fantôme (classe 2), 3 types : gris, noir, gros noir.

Il n'a que des attaques à distance : il se tient à DISTANCE_TIR_MONSTRES du joueur
sans venir au contact. Le type 3 tire un laser, et parfois un laser chargé."""

from config import (STATS_FANTOME, DEGATS_TIR_FANTOME, HITBOX_FANTOME, ECHELLES_FANTOME,
                    AGRO_FANTOME, PORTEE_TIR_FANTOME, TAILLES_TIR_FANTOME, SPRITES_TIR_FANTOME,
                    VITESSES_TIR_FANTOME, ESPACEMENT_TIR_FANTOME, IMMOBILISATION_TIR_FANTOME,
                    POIDS_TIR_FANTOME, POIDS_LASER_CHARGE_FANTOME, DEGATS_LASER_CHARGE_FANTOME,
                    DUREES_CHARGE_FANTOME, PORTEE_LASER_CHARGE_FANTOME,
                    SPRITES_LASER_CHARGE_FANTOME, DUREE_IMAGE_LASER_CHARGE,
                    IMMOBILISATION_LASER_CHARGE_FANTOME, DELAI_VISEE_LASER_CHARGE,
                    SONS_MARCHE_FANTOME, IMAGE_SON_MARCHE_FANTOME, SONS_TIR_FANTOME,
                    FONDUS_TIR_FANTOME, SON_LASER_CHARGE_FANTOME, FONDU_LASER_CHARGE_FANTOME,
                    SON_CHARGE_FANTOME)
from entites.attaques import AttaqueContact
from entites.monstres.monstre import Monstre, assembler_attaques, tirs_par_type
from entites.projectile import AttaqueDistance, sprites


class Fantome(Monstre):
    NOM = "fantome"
    CLASSE = 2
    A_DISTANCE = True
    STATS = STATS_FANTOME
    HITBOX = HITBOX_FANTOME
    ECHELLES = ECHELLES_FANTOME
    AGRO = AGRO_FANTOME
    # Un Son par type : Monstre.__init__ prend celui du sien (voir par_type).
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_FANTOME
    SON_MARCHE = SONS_MARCHE_FANTOME

    # Le laser du type 3 a une longue traînée : le fantôme reste sur place après le tir
    # pour ne pas avancer dedans.
    TIRS = tirs_par_type("fantome", STATS, nombre_sprites=SPRITES_TIR_FANTOME,
                         portee=PORTEE_TIR_FANTOME, taille=TAILLES_TIR_FANTOME,
                         vitesse=VITESSES_TIR_FANTOME, espacement=ESPACEMENT_TIR_FANTOME,
                         immobilisation=IMMOBILISATION_TIR_FANTOME, degats=DEGATS_TIR_FANTOME,
                         poids=POIDS_TIR_FANTOME,
                         son=SONS_TIR_FANTOME, couper_son=True,
                         fondu_son=FONDUS_TIR_FANTOME)

    ATTAQUES = assembler_attaques({}, TIRS)     # {} : aucune attaque au contact

    # Laser chargé (type 3) : une animation prévient le joueur, puis le fantôme vise une
    # dernière fois DELAI_VISEE_LASER_CHARGE s après son début. Traînée plus longue et
    # animation en boucle, le reste comme le laser habituel.
    LASER_CHARGE = AttaqueDistance(sprites("fantome_charge3", SPRITES_LASER_CHARGE_FANTOME),
                                   portee=PORTEE_LASER_CHARGE_FANTOME, taille=TAILLES_TIR_FANTOME[3],
                                   vitesse=VITESSES_TIR_FANTOME[3], espacement=ESPACEMENT_TIR_FANTOME,
                                   immobilisation=IMMOBILISATION_LASER_CHARGE_FANTOME,
                                   degats=DEGATS_LASER_CHARGE_FANTOME, duree_boucle=DUREE_IMAGE_LASER_CHARGE,
                                   lancer=AttaqueContact("fantome_charge3", durees=DUREES_CHARGE_FANTOME,
                                                         son=SON_CHARGE_FANTOME),
                                   son=SON_LASER_CHARGE_FANTOME,
                                   couper_son=True, fondu_son=FONDU_LASER_CHARGE_FANTOME,
                                   visee=DELAI_VISEE_LASER_CHARGE, poids=POIDS_LASER_CHARGE_FANTOME)
    ATTAQUES[3] = ATTAQUES[3] + (LASER_CHARGE,)
