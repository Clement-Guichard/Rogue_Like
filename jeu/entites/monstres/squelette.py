"""Squelette (classe 2), 4 types : petit, couronné or, couronné bleu, bleu aux yeux rouges.

Tous frappent au contact ; les types 3 et 4 font aussi jaillir des os du sol et
lancent une onde de choc à distance."""

from config import (STATS_SQUELETTE, DEGATS_CONTACT_SQUELETTE, DEGATS_TIR_SQUELETTE,
                    HITBOX_SQUELETTE, ECHELLES_SQUELETTE, AGRO_SQUELETTE, PORTEE_TIR_SQUELETTE,
                    TAILLES_TIR_SQUELETTE, SPRITES_TIR_SQUELETTE, VITESSES_TIR_SQUELETTE,
                    IMAGE_COUP_SQUELETTE, POIDS_CONTACT_SQUELETTE, POIDS_OS_SQUELETTE,
                    DEGATS_OS_SQUELETTE, PORTEE_OS_SQUELETTE, DUREE_IMAGE_OS_SQUELETTE,
                    IMAGES_OS_SQUELETTE, RAYONS_OS_SQUELETTE, OS_DEVANT_SEULEMENT,
                    DECALAGE_BAS_OS_SQUELETTE, SON_MARCHE_SQUELETTE, IMAGES_SON_MARCHE_SQUELETTE,
                    SON_EPEE_SQUELETTE, SON_TOUCHE_SQUELETTE, SONS_ONDE_SQUELETTE,
                    FONDU_ONDE_SQUELETTE, SONS_OS_SQUELETTE)
from entites.attaques import AttaqueContact, Zone
from entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                      tirs_par_type)


def os_du_sol(t):
    """Os qui jaillissent du sol autour du squelette de type t. La zone de l'unique coup
    grandit avec les anneaux d'os (rayon du dessin × échelle) ; elle est centrée sur sa
    hitbox.
    C'est une fonction, car une compréhension écrite dans le corps d'une classe ne voit
    pas les autres attributs de cette classe."""
    e = ECHELLES_SQUELETTE[t]
    tailles = tuple((image, (r * e, r * e / 2)) for image, r in RAYONS_OS_SQUELETTE)
    zone = Zone("ellipse", tailles[0][1], hauteur=round(HITBOX_SQUELETTE[1] * e) / 2,
                tailles_par_image=tailles, devant_seulement=OS_DEVANT_SEULEMENT[t])
    return AttaqueContact(f"squelette_os{t}", durees=(DUREE_IMAGE_OS_SQUELETTE,) * IMAGES_OS_SQUELETTE,
                          degats=DEGATS_OS_SQUELETTE[t],
                          coups=((RAYONS_OS_SQUELETTE[0][0], RAYONS_OS_SQUELETTE[-1][0], zone),),
                          poids=POIDS_OS_SQUELETTE, portee=PORTEE_OS_SQUELETTE,
                          decalage_bas=DECALAGE_BAS_OS_SQUELETTE[t],
                          son=SONS_OS_SQUELETTE[t])


class Squelette(Monstre):
    NOM = "squelette"
    CLASSE = 2
    A_DISTANCE = False
    STATS = STATS_SQUELETTE
    HITBOX = HITBOX_SQUELETTE
    ECHELLES = ECHELLES_SQUELETTE
    AGRO = AGRO_SQUELETTE
    SON_MARCHE = SON_MARCHE_SQUELETTE
    IMAGE_SON_MARCHE = IMAGES_SON_MARCHE_SQUELETTE
    SON_TOUCHE = SON_TOUCHE_SQUELETTE

    # Types 3 et 4 seulement (les clés de SPRITES_TIR_SQUELETTE)
    TIRS = tirs_par_type("squelette", SPRITES_TIR_SQUELETTE, nombre_sprites=SPRITES_TIR_SQUELETTE,
                         portee=PORTEE_TIR_SQUELETTE, taille=TAILLES_TIR_SQUELETTE,
                         vitesse=VITESSES_TIR_SQUELETTE, degats=DEGATS_TIR_SQUELETTE,
                         son=SONS_ONDE_SQUELETTE, couper_son=True,
                         fondu_son=FONDU_ONDE_SQUELETTE)

    ATTAQUES = assembler_attaques(
        contacts_par_type("squelette", STATS, image_coup=IMAGE_COUP_SQUELETTE,
                          degats=DEGATS_CONTACT_SQUELETTE, poids=POIDS_CONTACT_SQUELETTE,
                          son=SON_EPEE_SQUELETTE), TIRS)

    # Os du sol : devant lui pour le type 3, tout autour pour le type 4
    ATTAQUES[3] = ATTAQUES[3] + (os_du_sol(3),)
    ATTAQUES[4] = ATTAQUES[4] + (os_du_sol(4),)
