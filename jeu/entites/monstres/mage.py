"""Mage (classe 3), 2 types : gris (1) et violet (3). Il n'y a pas de type 2.

  - Sceau d'attaque : des piliers jaillissent l'un après l'autre sous le joueur. Le mage
    ne donne que ses réglages, l'étage s'occupe du reste (Etage.atk_en_un_point).
  - Sceau de soutien : soigne et renforce les monstres autour de lui.
  - Frappe du bâton (type 3) : seulement si le joueur vient au contact.

Il reste à distance du joueur pour lancer ses sceaux."""

from config import (STATS_MAGE, HITBOX_MAGE, ECHELLES_MAGE, AGRO_MAGE, DEGATS_CONTACT_MAGE,
                    PORTEE_CONTACT_MAGE, IMAGE_COUP_MAGE, DUREES_CONTACT_MAGE,
                    DECALAGE_BAS_CONTACT_MAGE, SEQUENCES_SCEAU_MAGE, MOMENTS_SCEAU_MAGE,
                    DEGATS_SCEAU_MAGE, REPETITIONS_SCEAU_MAGE, PORTEE_SCEAU_MAGE,
                    DUREES_LANCER_MAGE, PROBA_SOUTIEN_MAGE, DUREES_SOUTIEN_MAGE,
                    IMAGE_EFFET_SOUTIEN_MAGE, RAYONS_SOUTIEN_MAGE, SOIN_SOUTIEN_MAGE,
                    BONUS_SOUTIEN_MAGE, DECALAGE_BAS_SOUTIEN_MAGE, BONUS_MAX_SOUTIEN_MAGE,
                    IMAGES_DESSUS_SCEAU_MAGE, RAYONS_SCEAU_MAGE, CENTRE_SCEAU_MAGE, SON_MARCHE_MAGE,
                    IMAGE_SON_MARCHE_MAGE, SON_SOUTIEN_MAGE, SONS_SCEAU_MAGE)
from entites.attaques import AttaqueContact, AttaqueZone, Zone, coups_autour
from entites.monstres.monstre import Monstre


def sceau_mage(t):
    """Sceau d'attaque du mage de type t.
    C'est une fonction, car une compréhension écrite dans le corps d'une classe ne voit
    pas les autres attributs de cette classe."""
    lancer = AttaqueContact(f"mage_lancer{t}", durees=DUREES_LANCER_MAGE)
    return AttaqueZone(f"mage_sceau_feu{t}", sequence=SEQUENCES_SCEAU_MAGE[t],
                       moment=MOMENTS_SCEAU_MAGE[t], images_dessus=IMAGES_DESSUS_SCEAU_MAGE,
                       rayons=RAYONS_SCEAU_MAGE, centre=CENTRE_SCEAU_MAGE,
                       portee=PORTEE_SCEAU_MAGE, degats=DEGATS_SCEAU_MAGE[t],
                       repetitions=REPETITIONS_SCEAU_MAGE[t], lancer=lancer,
                       poids=1 - PROBA_SOUTIEN_MAGE,
                       son=SONS_SCEAU_MAGE[t])


def renforcer(soin, bonus, attaquant, cible):
    """Effet du sceau de soutien sur un monstre : il retrouve la part `soin` de ses PV
    max et ses dégâts augmentent de `bonus`. Le bonus total est plafonné, même avec
    plusieurs mages."""
    cible.soigner(round(cible.pv_max * soin))
    plafond = cible.degats_depart + BONUS_MAX_SOUTIEN_MAGE
    cible.degats = min(cible.degats + bonus, plafond)
    cible.briller_renfort()


def soutien_mage(t):
    """Sceau de soutien du mage de type t : aucun dégât, et un seul coup qui vise les
    monstres présents dans l'ellipse du cercle, lui compris (rayons du dessin × son
    échelle, centrés sur sa hitbox)."""
    e = ECHELLES_MAGE[t]
    rx, ry = RAYONS_SOUTIEN_MAGE
    zone = Zone("ellipse", (rx * e, ry * e), hauteur=round(HITBOX_MAGE[1] * e) / 2)
    return AttaqueContact(f"mage_soutien{t}", durees=DUREES_SOUTIEN_MAGE, degats=None,
                          coups=((IMAGE_EFFET_SOUTIEN_MAGE, IMAGE_EFFET_SOUTIEN_MAGE, zone),),
                          effet=lambda attaquant, cible: renforcer(SOIN_SOUTIEN_MAGE, BONUS_SOUTIEN_MAGE[t],
                                                                   attaquant, cible),
                          cibles="allies", a_distance=True, portee=PORTEE_SCEAU_MAGE,
                          poids=PROBA_SOUTIEN_MAGE, decalage_bas=DECALAGE_BAS_SOUTIEN_MAGE,
                          son=SON_SOUTIEN_MAGE)


class Mage(Monstre):
    NOM = "mage"
    CLASSE = 3
    STATS = STATS_MAGE
    HITBOX = HITBOX_MAGE
    ECHELLES = ECHELLES_MAGE
    AGRO = AGRO_MAGE
    A_DISTANCE = True
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_MAGE
    SON_MARCHE = SON_MARCHE_MAGE

    FRAPPE = AttaqueContact("mage3", coups=coups_autour((IMAGE_COUP_MAGE,), PORTEE_CONTACT_MAGE),
                            durees=DUREES_CONTACT_MAGE, degats=DEGATS_CONTACT_MAGE[3],
                            decalage_bas=DECALAGE_BAS_CONTACT_MAGE)

    ATTAQUES = {1: (sceau_mage(1), soutien_mage(1)),
                3: (FRAPPE, sceau_mage(3), soutien_mage(3))}
