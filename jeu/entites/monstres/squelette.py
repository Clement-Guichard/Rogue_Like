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
                    IMAGES_OS_SQUELETTE, RAYONS_OS_SQUELETTE, OS_DEVANT_SEULEMENT,
                    DECALAGE_BAS_OS_SQUELETTE,
                    SON_MARCHE_SQUELETTE, VOLUME_MARCHE_SQUELETTE, IMAGES_SON_MARCHE_SQUELETTE,
                    SON_EPEE_SQUELETTE, VOLUME_EPEE_SQUELETTE, SON_TOUCHE_SQUELETTE,
                    VOLUME_TOUCHE_SQUELETTE, SONS_ONDE_SQUELETTE, VOLUMES_ONDE_SQUELETTE,
                    FONDU_ONDE_SQUELETTE, SONS_OS_SQUELETTE, VOLUMES_OS_SQUELETTE)
from jeu.entites.attaques import AttaqueContact, Zone
from jeu.entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                          tirs_par_type)


def os_du_sol(t):
    """2e attaque au contact du squelette de type t (voir config.py) : une
    AttaqueContact comme les autres (planche "squelette_os<t>"). UN coup, des
    images 4 à 8 ; sa zone est l'ellipse de l'anneau le plus large déjà sorti
    (rayon du dessin × échelle du squelette, ry = rx / 2), centrée sur le
    centre de sa hitbox (hauteur = demi-hauteur de la hitbox).
    Une fonction : dans le corps d'une classe, une compréhension ne verrait pas
    les autres attributs."""
    e = ECHELLES_SQUELETTE[t]
    tailles = tuple((image, (r * e, r * e / 2)) for image, r in RAYONS_OS_SQUELETTE)
    zone = Zone("ellipse", tailles[0][1], hauteur=round(HITBOX_SQUELETTE[1] * e) / 2,
                tailles_par_image=tailles, devant_seulement=OS_DEVANT_SEULEMENT[t])
    return AttaqueContact(f"squelette_os{t}", durees=(DUREE_IMAGE_OS_SQUELETTE,) * IMAGES_OS_SQUELETTE,
                          degats=DEGATS_OS_SQUELETTE[t],
                          coups=((RAYONS_OS_SQUELETTE[0][0], RAYONS_OS_SQUELETTE[-1][0], zone),),
                          poids=POIDS_OS_SQUELETTE, portee=PORTEE_OS_SQUELETTE,
                          decalage_bas=DECALAGE_BAS_OS_SQUELETTE[t],
                          # son joué au début de l'animation (le fichier est calé dessus)
                          son=SONS_OS_SQUELETTE[t], volume=VOLUMES_OS_SQUELETTE[t])


class Squelette(Monstre):
    NOM = "squelette"
    CLASSE = 2
    A_DISTANCE = False
    STATS = STATS_SQUELETTE
    HITBOX = HITBOX_SQUELETTE
    ECHELLES = ECHELLES_SQUELETTE
    AGRO = AGRO_SQUELETTE
    # Sons communs aux 4 types : pas (un pied posé aux images 0 et 2 de la
    # marche, voir Monstre.animer) et son quand il est touché.
    SON_MARCHE = SON_MARCHE_SQUELETTE
    VOLUME_MARCHE = VOLUME_MARCHE_SQUELETTE
    IMAGE_SON_MARCHE = IMAGES_SON_MARCHE_SQUELETTE
    SON_TOUCHE = SON_TOUCHE_SQUELETTE
    VOLUME_TOUCHE = VOLUME_TOUCHE_SQUELETTE

    # Tir : seulement les types 3 et 4 (les clés de SPRITES_TIR_SQUELETTE).
    TIRS = tirs_par_type("squelette", SPRITES_TIR_SQUELETTE, nombre_sprites=SPRITES_TIR_SQUELETTE,
                         portee=PORTEE_TIR_SQUELETTE, taille=TAILLES_TIR_SQUELETTE,
                         vitesse=VITESSES_TIR_SQUELETTE, degats=DEGATS_TIR_SQUELETTE,
                         # onde d'air : souffle seul, coupé en fondu s'il touche, aucun impact
                         son=SONS_ONDE_SQUELETTE, volume=VOLUMES_ONDE_SQUELETTE, couper_son=True,
                         fondu_son=FONDU_ONDE_SQUELETTE)

    # Tous les types : leur attaque de contact (coup à l'image
    # IMAGE_COUP_SQUELETTE, lame abattue), puis leur tir s'ils en ont un.
    ATTAQUES = assembler_attaques(
        contacts_par_type("squelette", STATS, image_coup=IMAGE_COUP_SQUELETTE,
                          degats=DEGATS_CONTACT_SQUELETTE, poids=POIDS_CONTACT_SQUELETTE,
                          son=SON_EPEE_SQUELETTE, volume=VOLUME_EPEE_SQUELETTE), TIRS)

    # Os qui jaillissent du sol (types 3 et 4), dessinés dans sa planche
    # Squelette<t>_AtkOs.png. Type 3 : arcs devant lui seulement ; type 4 :
    # anneaux tout autour.
    ATTAQUES[3] = ATTAQUES[3] + (os_du_sol(3),)
    ATTAQUES[4] = ATTAQUES[4] + (os_du_sol(4),)
