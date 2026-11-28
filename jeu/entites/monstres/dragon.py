"""Dragon (classe 4), un seul type : le boss, seul monstre du dernier étage.

Il n'apparaît jamais dans les autres étages (voir apparitions.py). Sa
planche contient 6 images d'animation au lieu de 4 : Monstre.animer
s'adapte tout seul, il compte les images avec len(self.images).

Attaques : au contact, onde de choc (60 %, battement d'ailes, portée
160 px) ou combustion (40 %, flammes autour du corps, portée 60 px) ; à
distance, boule de feu (70 %) ou traînée de flammes (30 %). Il garde l'IA
« contact »."""

from config import (STATS_DRAGON, HITBOX_DRAGON, ECHELLES_DRAGON, AGRO_DRAGON,
                    PORTEE_TIR_DRAGON, TAILLES_TIR_DRAGON, SPRITES_TIR_DRAGON, VITESSES_TIR_DRAGON,
                    IMAGE_COUP_COMBUSTION_DRAGON, PORTEE_COMBUSTION_DRAGON, POIDS_COMBUSTION_DRAGON,
                    IMAGE_COUP_ONDE_DRAGON, PORTEE_ONDE_DRAGON, POIDS_ONDE_DRAGON, POIDS_TIR_DRAGON,
                    POIDS_TRAINEE_DRAGON, SPRITES_TRAINEE_DRAGON, PORTEE_TRAINEE_DRAGON,
                    TAILLE_TRAINEE_DRAGON, VITESSE_TRAINEE_DRAGON, ESPACEMENT_TRAINEE_DRAGON,
                    IMMOBILISATION_TRAINEE_DRAGON, DUREES_MORT_DRAGON, BARRE_VIE_DRAGON,
                    DEGATS_ONDE_DRAGON, DEGATS_COMBUSTION_DRAGON, DEGATS_TIR_DRAGON,
                    DEGATS_TRAINEE_DRAGON)
from jeu.entites.attaques import AttaqueContact
from jeu.entites.monstres.monstre import Monstre, tirs_par_type
from jeu.entites.projectile import AttaqueDistance, sprites


class Dragon(Monstre):
    NOM = "dragon"
    CLASSE = 4
    STATS = STATS_DRAGON
    HITBOX = HITBOX_DRAGON
    ECHELLES = ECHELLES_DRAGON
    AGRO = AGRO_DRAGON
    # Sa mort (compression, explosion, dissipation) n'a pas des images de
    # même durée : l'explosion va plus vite.
    DUREES_MORT = DUREES_MORT_DRAGON
    # Barre de vie du boss : 50 × 4 px, 1 px de moins tous les 2 % de PV perdus.
    BARRE_VIE = BARRE_VIE_DRAGON

    # Premier tir : la boule de feu, choisie 70 % du temps (poids).
    TIRS = tirs_par_type("dragon", STATS, nombre_sprites=SPRITES_TIR_DRAGON,
                         portee=PORTEE_TIR_DRAGON, taille=TAILLES_TIR_DRAGON,
                         vitesse=VITESSES_TIR_DRAGON, poids=POIDS_TIR_DRAGON,
                         degats=DEGATS_TIR_DRAGON)

    # Deuxième tir : la traînée de flammes, sur le modèle du laser du gros
    # fantôme. La tête ("dragon_trainee1") est suivie de 9 sprites de
    # rémanence ("dragon_trainee1_2"… "_10") : des flammes de plus en plus
    # petites, posées à intervalles réguliers derrière elle.
    # orientable=False : l'image ne pivote pas librement, elle est seulement
    # retournée vers la gauche. Deux dessins de Clément : à l'horizontale, et
    # en diagonale montante ; la diagonale descendante est la même tournée de
    # 90° (voir AttaqueDistance.preparer_images). Pas de traînée verticale :
    # vers le haut ou le bas, il lance sa boule de feu à la place
    # (en_verticale). Une seule attaque : les probabilités ne changent pas.
    TRAINEE = AttaqueDistance(sprites("dragon_trainee1", SPRITES_TRAINEE_DRAGON),
                              sprites_diag_haut=sprites("dragon_trainee_diag1", SPRITES_TRAINEE_DRAGON),
                              en_verticale=TIRS[1],
                              portee=PORTEE_TRAINEE_DRAGON, taille=TAILLE_TRAINEE_DRAGON,
                              vitesse=VITESSE_TRAINEE_DRAGON,
                              espacement=ESPACEMENT_TRAINEE_DRAGON,
                              immobilisation=IMMOBILISATION_TRAINEE_DRAGON,
                              poids=POIDS_TRAINEE_DRAGON, orientable=False,
                              degats=DEGATS_TRAINEE_DRAGON)

    # Ses deux attaques au contact, chacune avec SA portée (c'est aussi la
    # distance où il s'arrête pour la lancer) et son poids :
    # - combustion : les flammes autour de son corps (animation "dragon1") ;
    # - onde de choc : il bat des ailes, l'onde part tout autour de lui
    #   (animation "dragon_onde1"), 100 px plus loin que les flammes.
    COMBUSTION = AttaqueContact("dragon1", portee=PORTEE_COMBUSTION_DRAGON,
                                image_coup=IMAGE_COUP_COMBUSTION_DRAGON,
                                poids=POIDS_COMBUSTION_DRAGON, degats=DEGATS_COMBUSTION_DRAGON)
    ONDE = AttaqueContact("dragon_onde1", portee=PORTEE_ONDE_DRAGON,
                          image_coup=IMAGE_COUP_ONDE_DRAGON, poids=POIDS_ONDE_DRAGON,
                          degats=DEGATS_ONDE_DRAGON)

    # Toutes ses attaques. Un seul type (1) : on écrit la table directement,
    # sans passer par assembler_attaques.
    ATTAQUES = {1: (ONDE, COMBUSTION, TIRS[1], TRAINEE)}
