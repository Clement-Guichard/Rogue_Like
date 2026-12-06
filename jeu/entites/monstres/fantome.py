"""Fantôme (classe 2), 3 types : gris, noir, gros noir (sprGhost1 à 3).
Le gros noir lance un rayon rouge (sprAtkGost3).
Il flotte : le décalage des pieds, calculé automatiquement par Monstre, le
fait planer au-dessus de sa hitbox.

Il n'a QUE des attaques à distance : il utilise donc l'IA « à distance »
(il se tient à DISTANCE_TIR_MONSTRES du joueur et tire, sans venir au
contact) : A_DISTANCE = True."""

from config import (STATS_FANTOME, DEGATS_TIR_FANTOME, HITBOX_FANTOME, ECHELLES_FANTOME, AGRO_FANTOME,
                    PORTEE_TIR_FANTOME, TAILLES_TIR_FANTOME, SPRITES_TIR_FANTOME, VITESSES_TIR_FANTOME,
                    ESPACEMENT_TIR_FANTOME, IMMOBILISATION_TIR_FANTOME, POIDS_TIR_FANTOME,
                    POIDS_LASER_CHARGE_FANTOME, DEGATS_LASER_CHARGE_FANTOME, DUREES_CHARGE_FANTOME,
                    PORTEE_LASER_CHARGE_FANTOME, SPRITES_LASER_CHARGE_FANTOME,
                    DUREE_IMAGE_LASER_CHARGE, IMMOBILISATION_LASER_CHARGE_FANTOME, DELAI_VISEE_LASER_CHARGE,
                    SONS_MARCHE_FANTOME, VOLUMES_MARCHE_FANTOME, IMAGE_SON_MARCHE_FANTOME,
                    SONS_TIR_FANTOME, VOLUMES_TIR_FANTOME, FONDUS_TIR_FANTOME, SON_LASER_CHARGE_FANTOME,
                    VOLUME_LASER_CHARGE_FANTOME3, FONDU_LASER_CHARGE_FANTOME, SON_CHARGE_FANTOME,
                    VOLUME_CHARGE_FANTOME3)
from jeu.entites.attaques import AttaqueContact
from jeu.entites.monstres.monstre import Monstre, assembler_attaques, tirs_par_type
from jeu.entites.projectile import AttaqueDistance, sprites


class Fantome(Monstre):
    NOM = "fantome"
    CLASSE = 2
    A_DISTANCE = True
    STATS = STATS_FANTOME
    HITBOX = HITBOX_FANTOME
    ECHELLES = ECHELLES_FANTOME
    AGRO = AGRO_FANTOME
    # Bruit de déplacement (brume qui ondule) : à l'arrivée sur l'image du corps au
    # plus haut (voir Monstre.animer). Le son et son volume dépendent du TYPE : ils
    # sont choisis dans __init__.
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_FANTOME

    def __init__(self, centre, images, puissance):
        super().__init__(centre, images, puissance)
        # Posés sur CE fantôme, ces deux attributs cachent ceux de la classe
        # (Monstre.SON_MARCHE = None) : Monstre.animer trouve le son de son type.
        self.SON_MARCHE = SONS_MARCHE_FANTOME[puissance]
        self.VOLUME_MARCHE = VOLUMES_MARCHE_FANTOME[puissance]

    # Tir : tous les types. Le laser du gros fantôme a une rémanence (une
    # position enregistrée toutes les ESPACEMENT_TIR_FANTOME images) et le
    # cloue sur place 1 s (IMMOBILISATION_TIR_FANTOME), pour qu'il n'avance
    # pas dans sa propre traînée.
    TIRS = tirs_par_type("fantome", STATS, nombre_sprites=SPRITES_TIR_FANTOME,
                         portee=PORTEE_TIR_FANTOME, taille=TAILLES_TIR_FANTOME,
                         vitesse=VITESSES_TIR_FANTOME, espacement=ESPACEMENT_TIR_FANTOME,
                         immobilisation=IMMOBILISATION_TIR_FANTOME, degats=DEGATS_TIR_FANTOME,
                         poids=POIDS_TIR_FANTOME,
                         # Son du vol (boule de brume, petit laser), coupé en fondu s'il touche ;
                         # pas de son d'impact.
                         son=SONS_TIR_FANTOME, volume=VOLUMES_TIR_FANTOME, couper_son=True,
                         fondu_son=FONDUS_TIR_FANTOME)

    # Son tir, et rien d'autre (aucune attaque de contact : le dictionnaire vide {}).
    ATTAQUES = assembler_attaques({}, TIRS)

    # Laser chargé (28/11), fantôme 3 seulement : 40 % de ses attaques.
    # Même vitesse, même taille et même espacement que son laser habituel,
    # mais 12 sprites (traînée plus longue) et une animation en boucle.
    # Un projectile comme les autres, avec une animation de lancement (ses yeux
    # qui se chargent) et une dernière visée DELAI_VISEE_LASER_CHARGE s après
    # le début : le joueur est prévenu, mais doit esquiver au bon moment.
    LASER_CHARGE = AttaqueDistance(sprites("fantome_charge3", SPRITES_LASER_CHARGE_FANTOME),
                                   portee=PORTEE_LASER_CHARGE_FANTOME, taille=TAILLES_TIR_FANTOME[3],
                                   vitesse=VITESSES_TIR_FANTOME[3], espacement=ESPACEMENT_TIR_FANTOME,
                                   immobilisation=IMMOBILISATION_LASER_CHARGE_FANTOME,
                                   degats=DEGATS_LASER_CHARGE_FANTOME, duree_boucle=DUREE_IMAGE_LASER_CHARGE,
                                   lancer=AttaqueContact("fantome_charge3", durees=DUREES_CHARGE_FANTOME,
                                                         son=SON_CHARGE_FANTOME, volume=VOLUME_CHARGE_FANTOME3),
                                   son=SON_LASER_CHARGE_FANTOME, volume=VOLUME_LASER_CHARGE_FANTOME3,
                                   couper_son=True, fondu_son=FONDU_LASER_CHARGE_FANTOME,
                                   visee=DELAI_VISEE_LASER_CHARGE, poids=POIDS_LASER_CHARGE_FANTOME)
    ATTAQUES[3] = ATTAQUES[3] + (LASER_CHARGE,)
