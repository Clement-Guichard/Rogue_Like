"""Squelette (classe 2), 4 types : petit, couronné (or), couronné (bleu),
couronné (bleu, yeux rouges) (sprSkeleton1 à 4, le 4 retouché par Clément).
Dessiné plus grand que les autres (voir ECHELLES_SQUELETTE).

Attaques : les types 1 et 2 (faibles) frappent seulement au contact ; les
types 3 et 4 (puissants) frappent au contact ET tirent. Comme ils ont une
attaque de contact, tous gardent l'IA « contact » (ils viennent au corps à corps)."""

from config import (STATS_SQUELETTE, DEGATS_CONTACT_SQUELETTE, DEGATS_TIR_SQUELETTE, HITBOX_SQUELETTE, ECHELLES_SQUELETTE, AGRO_SQUELETTE,
                    PORTEE_TIR_SQUELETTE, TAILLES_TIR_SQUELETTE, SPRITES_TIR_SQUELETTE, VITESSES_TIR_SQUELETTE,
                    IMAGE_COUP_SQUELETTE, POIDS_CONTACT_SQUELETTE, POIDS_OS_SQUELETTE,
                    DEGATS_OS_SQUELETTE, PORTEE_OS_SQUELETTE, DUREE_IMAGE_OS_SQUELETTE,
                    ORDRE_ANIM_OS_SQUELETTE, CENTRE_OS_SQUELETTE, RAYONS_OS_SQUELETTE,
                    OS_DEVANT_SEULEMENT)
from jeu.entites.attaques import AttaqueContact, EffetAuSol
from jeu.entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                          tirs_par_type)


def os_du_sol(t):
    """2e attaque au contact du squelette de type t (voir config.py). Une
    fonction : dans le corps d'une classe, une compréhension ne verrait pas
    les autres attributs."""
    effet = EffetAuSol(f"squelette_os_derriere{t}", f"squelette_os_devant{t}",
                       duree_image=DUREE_IMAGE_OS_SQUELETTE, centre=CENTRE_OS_SQUELETTE,
                       rayons=RAYONS_OS_SQUELETTE, devant_seulement=OS_DEVANT_SEULEMENT[t])
    return AttaqueContact(f"squelette{t}", portee=PORTEE_OS_SQUELETTE, blesse=False,
                          ordre=ORDRE_ANIM_OS_SQUELETTE,
                          durees=(DUREE_IMAGE_OS_SQUELETTE,) * len(ORDRE_ANIM_OS_SQUELETTE),
                          degats=DEGATS_OS_SQUELETTE[t], poids=POIDS_OS_SQUELETTE, effet_sol=effet)


class Squelette(Monstre):
    NOM = "squelette"
    CLASSE = 2
    STATS = STATS_SQUELETTE
    HITBOX = HITBOX_SQUELETTE
    ECHELLES = ECHELLES_SQUELETTE
    AGRO = AGRO_SQUELETTE

    # Tir : seulement les types 3 et 4 (les clés de SPRITES_TIR_SQUELETTE).
    TIRS = tirs_par_type("squelette", SPRITES_TIR_SQUELETTE, nombre_sprites=SPRITES_TIR_SQUELETTE,
                         portee=PORTEE_TIR_SQUELETTE, taille=TAILLES_TIR_SQUELETTE,
                         vitesse=VITESSES_TIR_SQUELETTE, degats=DEGATS_TIR_SQUELETTE)

    # Tous les types : leur attaque de contact (coup à l'image
    # IMAGE_COUP_SQUELETTE, lame abattue), puis leur tir s'ils en ont un.
    ATTAQUES = assembler_attaques(
        contacts_par_type("squelette", STATS, image_coup=IMAGE_COUP_SQUELETTE,
                          degats=DEGATS_CONTACT_SQUELETTE, poids=POIDS_CONTACT_SQUELETTE), TIRS)

    # Os qui jaillissent du sol (types 3 et 4) : il rejoue son attaque (lame
    # abattue tenue, voir ORDRE_ANIM_OS_SQUELETTE) sans frapper lui-même
    # (blesse=False) ; ce sont les os posés à ses pieds qui blessent (EffetSol).
    # Type 3 : arcs devant lui seulement ; type 4 : anneaux tout autour.
    ATTAQUES[3] = ATTAQUES[3] + (os_du_sol(3),)
    ATTAQUES[4] = ATTAQUES[4] + (os_du_sol(4),)
