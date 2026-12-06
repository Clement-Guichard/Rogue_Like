"""Basilic (classe 1), 3 types : marron, bleu, bleu aux yeux rouges
(sprBatilisk1 à 3 du dossier Sprites ; « Batilisk » est le nom du pack).
Il vole : le décalage des pieds le fait planer au-dessus de sa hitbox.

Il n'a QUE des attaques à distance : il utilise donc l'IA « à distance »
(il se tient à DISTANCE_TIR_MONSTRES du joueur et tire, sans venir au
contact) : A_DISTANCE = True."""

from config import (STATS_BASILIC, DEGATS_TIR_BASILIC, HITBOX_BASILIC, ECHELLES_BASILIC, AGRO_BASILIC,
                    PORTEE_TIR_BASILIC, TAILLES_TIR_BASILIC, SPRITES_TIR_BASILIC, VITESSES_TIR_BASILIC,
                    POIDS_REGARD_BASILIC,
                    IMAGES_REGARD_BASILIC, DUREE_IMAGE_REGARD, IMAGES_COUP_REGARD, LONGUEUR_REGARD,
                    DEMI_ANGLE_REGARD, DECALAGES_BAS_REGARD, PETRIFICATION,
                    SON_AILES_BASILIC, VOLUME_AILES_BASILIC, IMAGE_AILES_BASILIC,
                    SON_REGARD_BASILIC, VOLUME_REGARD_BASILIC,
                    SON_CRACHAT_BASILIC, SON_IMPACT_CRACHAT_BASILIC, VOLUME_CRACHAT_BASILIC,
                    SON_TOUCHE_BASILIC, VOLUME_TOUCHE_BASILIC)
from jeu.entites.attaques import AttaqueContact, Variantes, Zone
from jeu.entites.monstres.monstre import Monstre, assembler_attaques, tirs_par_type


def petrifier(duree, attaquant, cible):
    """Effet du regard : la cible est pétrifiée `duree` s, sauf si elle pare
    (dos tourné, bouclier : voir Joueur.petrifier). Renvoie False si elle a
    paré : le regard réessaie tant que la lumière dure."""
    return cible.petrifier(duree, attaquant)


def regard(direction, angle):
    """Regard pétrifiant dans une direction (planche "basilic_regard_<direction>3",
    le basilic et son cône) : aucun dégât, un coup pendant les IMAGES_COUP_REGARD,
    zone en cône orientée de `angle` degrés, effet : pétrifier."""
    return AttaqueContact(f"basilic_regard_{direction}3", durees=(DUREE_IMAGE_REGARD,) * IMAGES_REGARD_BASILIC,
                          degats=None,
                          coups=((IMAGES_COUP_REGARD[0], IMAGES_COUP_REGARD[-1],
                                  Zone("cone", (LONGUEUR_REGARD, DEMI_ANGLE_REGARD), angle=angle)),),
                          effet=lambda attaquant, cible: petrifier(PETRIFICATION, attaquant, cible),
                          a_distance=True, decalage_bas=DECALAGES_BAS_REGARD[direction],
                          son=SON_REGARD_BASILIC, volume=VOLUME_REGARD_BASILIC)   # le « scanner »


class Basilic(Monstre):
    NOM = "basilic"
    CLASSE = 1
    A_DISTANCE = True
    STATS = STATS_BASILIC
    HITBOX = HITBOX_BASILIC
    ECHELLES = ECHELLES_BASILIC
    AGRO = AGRO_BASILIC
    # Battement d'ailes à chaque tour de son animation de marche (voir Monstre.animer).
    SON_MARCHE = SON_AILES_BASILIC
    VOLUME_MARCHE = VOLUME_AILES_BASILIC
    IMAGE_SON_MARCHE = IMAGE_AILES_BASILIC
    SON_TOUCHE = SON_TOUCHE_BASILIC            # cri quand il est touché (même son pour les 3 types)
    VOLUME_TOUCHE = VOLUME_TOUCHE_BASILIC

    # Tir : tous les types.
    TIRS = tirs_par_type("basilic", STATS, nombre_sprites=SPRITES_TIR_BASILIC,
                         portee=PORTEE_TIR_BASILIC, taille=TAILLES_TIR_BASILIC,
                         vitesse=VITESSES_TIR_BASILIC, degats=DEGATS_TIR_BASILIC,
                         # crachat acide : son du départ et de l'impact (sur le joueur), un seul volume
                         son=SON_CRACHAT_BASILIC, volume=VOLUME_CRACHAT_BASILIC,
                         son_impact=SON_IMPACT_CRACHAT_BASILIC, volume_impact=VOLUME_CRACHAT_BASILIC)

    # Son tir seulement (aucune attaque de contact : le dictionnaire vide {}).
    # Il garde l'IA « à distance ». (Le sceau du basilic 3 a été retiré le
    # 28/11 : il est réservé aux mages, classe 3.)
    ATTAQUES = assembler_attaques({}, TIRS)

    # Regard pétrifiant, basilic 3 seulement : 33 % de ses attaques de loin
    # (tir : poids 1, regard : 0,5). Trois directions : droit devant, en
    # diagonale vers le haut, vers le bas (un basilic n'est tourné que vers la
    # droite ou la gauche : pas de regard vertical).
    REGARD = Variantes((regard("droite", 0), regard("diag_haut", 45), regard("diag_bas", -45)),
                       poids=POIDS_REGARD_BASILIC)
    ATTAQUES[3] = ATTAQUES[3] + (REGARD,)
