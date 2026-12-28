"""Minotaure (classe 3), 3 types : marron, bleu, rouge.

Tous frappent au contact ; les types 2 et 3 lancent aussi une onde de choc à distance.
Le type 3 a une deuxième attaque au contact : le tourbillon."""

from config import (STATS_MINOTAURE, DEGATS_HACHE_MINOTAURE, DEGATS_TIR_MINOTAURE, HITBOX_MINOTAURE,
                    ECHELLES_MINOTAURE, AGRO_MINOTAURE, PORTEE_TIR_MINOTAURE, TAILLES_TIR_MINOTAURE,
                    SPRITES_TIR_MINOTAURE, VITESSES_TIR_MINOTAURE, ESPACEMENT_TIR_MINOTAURE,
                    IMAGE_COUP_MINOTAURE, POIDS_HACHE_MINOTAURE, POIDS_TOURBILLON_MINOTAURE,
                    PORTEE_TOURBILLON_MINOTAURE, DUREES_TOURBILLON_MINOTAURE,
                    IMAGES_COUP_TOURBILLON_MINOTAURE, DEGATS_TOURBILLON_MINOTAURE,
                    SON_MARCHE_MINOTAURE, IMAGE_SON_MARCHE_MINOTAURE, SON_HACHE_MINOTAURE,
                    SON_TOUCHE_MINOTAURE, SONS_ONDE_MINOTAURE, FONDU_ONDE_MINOTAURE,
                    SON_TOURBILLON_MINOTAURE)
from entites.attaques import AttaqueContact, coups_autour
from entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                      tirs_par_type)


class Minotaure(Monstre):
    NOM = "minotaure"
    CLASSE = 3
    A_DISTANCE = False
    STATS = STATS_MINOTAURE
    HITBOX = HITBOX_MINOTAURE
    ECHELLES = ECHELLES_MINOTAURE
    AGRO = AGRO_MINOTAURE
    SON_MARCHE = SON_MARCHE_MINOTAURE
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_MINOTAURE
    SON_TOUCHE = SON_TOUCHE_MINOTAURE

    # Types 2 et 3 seulement (les clés de SPRITES_TIR_MINOTAURE)
    TIRS = tirs_par_type("minotaure", SPRITES_TIR_MINOTAURE, nombre_sprites=SPRITES_TIR_MINOTAURE,
                         portee=PORTEE_TIR_MINOTAURE, taille=TAILLES_TIR_MINOTAURE,
                         vitesse=VITESSES_TIR_MINOTAURE, espacement=ESPACEMENT_TIR_MINOTAURE,
                         degats=DEGATS_TIR_MINOTAURE,
                         son=SONS_ONDE_MINOTAURE, couper_son=True,
                         fondu_son=FONDU_ONDE_MINOTAURE)

    # Tourbillon (type 3) : un coup à chaque tour, puis il reste étourdi. Tout est dans les
    # durées de l'animation.
    TOURBILLON = AttaqueContact("minotaure_tourbillon3",
                                coups=coups_autour(IMAGES_COUP_TOURBILLON_MINOTAURE, PORTEE_TOURBILLON_MINOTAURE),
                                durees=DUREES_TOURBILLON_MINOTAURE,
                                degats=DEGATS_TOURBILLON_MINOTAURE,
                                poids=POIDS_TOURBILLON_MINOTAURE,
                                son=SON_TOURBILLON_MINOTAURE)

    # Le poids de la hache ne sert qu'au type 3, seul à choisir entre deux attaques au contact.
    ATTAQUES = assembler_attaques(
        contacts_par_type("minotaure", STATS, image_coup=IMAGE_COUP_MINOTAURE,
                          poids=POIDS_HACHE_MINOTAURE, degats=DEGATS_HACHE_MINOTAURE,
                          son=SON_HACHE_MINOTAURE), TIRS)
    ATTAQUES[3] = ATTAQUES[3] + (TOURBILLON,)
