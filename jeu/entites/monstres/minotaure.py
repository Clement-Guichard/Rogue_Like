"""Minotaure (classe 3), 3 types : marron, bleu, rouge (sprMinotaur1 à 3).
Attaques : le type 1 (faible) frappe seulement au contact ; les types 2 et
3 (puissants) frappent au contact ET tirent. Tous gardent l'IA « contact ».
Le minotaure 3 a aussi une deuxième attaque au contact : le tourbillon
(30 % de ses attaques au contact, 70 % pour le coup de hache)."""

from config import (STATS_MINOTAURE, DEGATS_HACHE_MINOTAURE, DEGATS_TIR_MINOTAURE, HITBOX_MINOTAURE, ECHELLES_MINOTAURE, AGRO_MINOTAURE,
                    PORTEE_TIR_MINOTAURE, TAILLES_TIR_MINOTAURE, SPRITES_TIR_MINOTAURE, VITESSES_TIR_MINOTAURE,
                    ESPACEMENT_TIR_MINOTAURE, IMAGE_COUP_MINOTAURE,
                    POIDS_HACHE_MINOTAURE,
                    POIDS_TOURBILLON_MINOTAURE, PORTEE_TOURBILLON_MINOTAURE,
                    DUREES_TOURBILLON_MINOTAURE, IMAGES_COUP_TOURBILLON_MINOTAURE,
                    DEGATS_TOURBILLON_MINOTAURE,
                    SON_MARCHE_MINOTAURE, VOLUME_MARCHE_MINOTAURE, IMAGE_SON_MARCHE_MINOTAURE,
                    SON_HACHE_MINOTAURE, VOLUME_HACHE_MINOTAURE, SON_TOUCHE_MINOTAURE,
                    VOLUME_TOUCHE_MINOTAURE, SONS_ONDE_MINOTAURE, VOLUMES_ONDE_MINOTAURE,
                    FONDU_ONDE_MINOTAURE, SON_TOURBILLON_MINOTAURE, VOLUME_TOURBILLON_MINOTAURE)
from jeu.entites.attaques import AttaqueContact, coups_autour
from jeu.entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                          tirs_par_type)


class Minotaure(Monstre):
    NOM = "minotaure"
    CLASSE = 3
    A_DISTANCE = False
    STATS = STATS_MINOTAURE
    HITBOX = HITBOX_MINOTAURE
    ECHELLES = ECHELLES_MINOTAURE
    AGRO = AGRO_MINOTAURE
    # Sons communs aux 3 types : pas (un sabot posé à l'image IMAGE_SON_MARCHE
    # de la marche, voir Monstre.animer) et son quand il est touché.
    SON_MARCHE = SON_MARCHE_MINOTAURE
    VOLUME_MARCHE = VOLUME_MARCHE_MINOTAURE
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_MINOTAURE
    SON_TOUCHE = SON_TOUCHE_MINOTAURE
    VOLUME_TOUCHE = VOLUME_TOUCHE_MINOTAURE

    # Tir : seulement les types 2 et 3 (les clés de SPRITES_TIR_MINOTAURE),
    # avec une rémanence espacée de ESPACEMENT_TIR_MINOTAURE images.
    TIRS = tirs_par_type("minotaure", SPRITES_TIR_MINOTAURE, nombre_sprites=SPRITES_TIR_MINOTAURE,
                         portee=PORTEE_TIR_MINOTAURE, taille=TAILLES_TIR_MINOTAURE,
                         vitesse=VITESSES_TIR_MINOTAURE, espacement=ESPACEMENT_TIR_MINOTAURE,
                         degats=DEGATS_TIR_MINOTAURE,
                         # onde d'air : souffle seul, coupé en fondu s'il touche, aucun impact
                         son=SONS_ONDE_MINOTAURE, volume=VOLUMES_ONDE_MINOTAURE, couper_son=True,
                         fondu_son=FONDU_ONDE_MINOTAURE)

    # Tourbillon du minotaure 3 : il lève sa hache, tourne 6 fois sur lui-même
    # puis reste étourdi (tout est dans l'animation, 38 images de durées
    # différentes : durees). Un coup à chaque tour (un coup par image de coup), de
    # DEGATS_TOURBILLON_MINOTAURE dégâts (degats). La portée compte
    # tout autour de lui, comme pour toutes les attaques au contact (voir
    # Monstre.joueur_a_portee) : pas besoin d'être en face.
    TOURBILLON = AttaqueContact("minotaure_tourbillon3",
                                coups=coups_autour(IMAGES_COUP_TOURBILLON_MINOTAURE, PORTEE_TOURBILLON_MINOTAURE),
                                durees=DUREES_TOURBILLON_MINOTAURE,
                                degats=DEGATS_TOURBILLON_MINOTAURE,
                                poids=POIDS_TOURBILLON_MINOTAURE,
                                # son joué au début de l'animation (le fichier est calé dessus)
                                son=SON_TOURBILLON_MINOTAURE, volume=VOLUME_TOURBILLON_MINOTAURE)

    # Tous les types : leur attaque de contact (coup à l'image
    # IMAGE_COUP_MINOTAURE, hache abattue), puis leur tir s'ils en ont un.
    # Le poids du coup de hache ne sert qu'au 3 (seul à avoir deux attaques
    # au contact : un monstre qui n'en a qu'une ne tire pas au sort).
    ATTAQUES = assembler_attaques(
        contacts_par_type("minotaure", STATS, image_coup=IMAGE_COUP_MINOTAURE,
                          poids=POIDS_HACHE_MINOTAURE, degats=DEGATS_HACHE_MINOTAURE,
                          son=SON_HACHE_MINOTAURE, volume=VOLUME_HACHE_MINOTAURE), TIRS)
    # Le 3 ajoute le tourbillon à ses attaques (+ met deux tuples bout à
    # bout ; l'ordre ne compte pas, Monstre les trie par sorte).
    ATTAQUES[3] = ATTAQUES[3] + (TOURBILLON,)
