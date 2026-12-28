"""Basilic (classe 1), 3 types : marron, bleu, bleu aux yeux rouges.

Il n'a que des attaques à distance : il se tient à DISTANCE_TIR_MONSTRES du joueur
sans venir au contact. Le type 3 a en plus un regard pétrifiant."""

from config import (STATS_BASILIC, DEGATS_TIR_BASILIC, HITBOX_BASILIC, ECHELLES_BASILIC,
                    AGRO_BASILIC, PORTEE_TIR_BASILIC, TAILLES_TIR_BASILIC, SPRITES_TIR_BASILIC,
                    VITESSES_TIR_BASILIC, POIDS_REGARD_BASILIC, IMAGES_REGARD_BASILIC,
                    DUREE_IMAGE_REGARD, IMAGES_COUP_REGARD, LONGUEUR_REGARD, DEMI_ANGLE_REGARD,
                    DECALAGES_BAS_REGARD, PETRIFICATION, SON_AILES_BASILIC, IMAGE_AILES_BASILIC,
                    SON_REGARD_BASILIC, SON_CRACHAT_BASILIC, SON_IMPACT_CRACHAT_BASILIC,
                    SON_TOUCHE_BASILIC)
from entites.attaques import AttaqueContact, Variantes, Zone
from entites.monstres.monstre import Monstre, assembler_attaques, tirs_par_type


def regard(direction, angle):
    """Regard pétrifiant dans une direction : aucun dégât, mais la cible qui se trouve
    dans le cône, orienté de `angle` degrés, est pétrifiée. Si elle pare (dos tourné ou
    bouclier), petrifier renvoie False, et le regard réessaie tant que la lumière dure."""
    return AttaqueContact(f"basilic_regard_{direction}3", durees=(DUREE_IMAGE_REGARD,) * IMAGES_REGARD_BASILIC,
                          degats=None,
                          coups=((IMAGES_COUP_REGARD[0], IMAGES_COUP_REGARD[-1],
                                  Zone("cone", (LONGUEUR_REGARD, DEMI_ANGLE_REGARD), angle=angle)),),
                          effet=lambda attaquant, cible: cible.petrifier(PETRIFICATION, attaquant),
                          a_distance=True, decalage_bas=DECALAGES_BAS_REGARD[direction],
                          son=SON_REGARD_BASILIC)


class Basilic(Monstre):
    NOM = "basilic"
    CLASSE = 1
    A_DISTANCE = True
    STATS = STATS_BASILIC
    HITBOX = HITBOX_BASILIC
    ECHELLES = ECHELLES_BASILIC
    AGRO = AGRO_BASILIC
    SON_MARCHE = SON_AILES_BASILIC
    IMAGE_SON_MARCHE = IMAGE_AILES_BASILIC
    SON_TOUCHE = SON_TOUCHE_BASILIC

    TIRS = tirs_par_type("basilic", STATS, nombre_sprites=SPRITES_TIR_BASILIC,
                         portee=PORTEE_TIR_BASILIC, taille=TAILLES_TIR_BASILIC,
                         vitesse=VITESSES_TIR_BASILIC, degats=DEGATS_TIR_BASILIC,
                         son=SON_CRACHAT_BASILIC,
                         son_impact=SON_IMPACT_CRACHAT_BASILIC)

    ATTAQUES = assembler_attaques({}, TIRS)     # {} : aucune attaque au contact

    # Regard pétrifiant (type 3) : droit devant, ou en diagonale vers le haut ou le bas
    REGARD = Variantes((regard("droite", 0), regard("diag_haut", 45), regard("diag_bas", -45)),
                       poids=POIDS_REGARD_BASILIC)
    ATTAQUES[3] = ATTAQUES[3] + (REGARD,)
