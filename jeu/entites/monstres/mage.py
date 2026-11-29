"""Mage (classe 3), 2 types : gris (1, faible) et violet (3). Pas de type 2.

Attaques (liste « Attaques des monstres » de Clément) :
  - sceau d'attaque (types 1 et 3) : un cercle se trace sous le joueur, puis
    un pilier en jaillit ; plusieurs colonnes à la suite, chacune sous la
    nouvelle position du joueur. C'est l'étage qui s'en occupe
    (Etage.atk_en_un_point) : le mage lui donne seulement ses réglages. En
    même temps, il frappe le sol de son bâton (animation « lancer », sans
    coup) pour qu'on voie qui attaque ;
  - frappe du bâton au contact (type 3 seulement), avec une onde magique.
  - (à venir) sceau de soutien : soigne les monstres de la zone.

Les deux types prennent l'IA « à distance » (ils se tiennent à distance du
joueur pour lancer leurs sceaux). Le mage 3 a aussi une frappe au contact :
Monstre en déduirait l'IA « contact » (il viendrait se coller au joueur et
ne lancerait presque plus de sceaux). On impose donc IA_A_DISTANCE = True :
il garde ses distances, et sa frappe ne sert que si le joueur vient au
contact (attaquer essaie toujours le contact en premier)."""

from config import (STATS_MAGE, HITBOX_MAGE, ECHELLES_MAGE, AGRO_MAGE,
                    DEGATS_CONTACT_MAGE, PORTEE_CONTACT_MAGE, IMAGE_COUP_MAGE, DUREES_CONTACT_MAGE,
                    DECALAGE_BAS_CONTACT_MAGE, SEQUENCES_SCEAU_MAGE, MOMENTS_SCEAU_MAGE,
                    DEGATS_SCEAU_MAGE, REPETITIONS_SCEAU_MAGE,
                    PORTEE_SCEAU_MAGE, DUREES_LANCER_MAGE, PROBA_SOUTIEN_MAGE,
                    DUREES_SOUTIEN_MAGE, IMAGE_EFFET_SOUTIEN_MAGE, RAYONS_SOUTIEN_MAGE,
                    SOIN_SOUTIEN_MAGE, BONUS_SOUTIEN_MAGE, DECALAGE_BAS_SOUTIEN_MAGE,
                    IMAGES_DESSUS_SCEAU_BASILIC, RAYONS_SCEAU_BASILIC, CENTRE_SCEAU_BASILIC)
from jeu.entites.attaques import AttaqueContact, AttaqueZone, EffetBuff
from jeu.entites.monstres.monstre import Monstre


def sceau_mage(t):
    """Sceau d'attaque du mage de type t. Même dessin et même cercle que le
    sceau écarlate (centre, rayons, pilier devant tout le monde) ; durées,
    dégâts et nombre de colonnes propres à chaque type (l'intervalle entre
    deux colonnes est le même pour tous : il est réglé dans l'étage).
    Une fonction plutôt qu'une compréhension dans la classe : dans le corps
    d'une classe, une compréhension ne voit pas les autres attributs."""
    lancer = AttaqueContact(f"mage_lancer{t}", blesse=False, durees=DUREES_LANCER_MAGE)
    # Sceau de soutien (20 %) : animation sans coup ; à l'image de l'effet,
    # l'étage soigne et renforce les monstres de l'ellipse (Etage.buff_de_zone).
    soutien = AttaqueContact(f"mage_soutien{t}", blesse=False, durees=DUREES_SOUTIEN_MAGE,
                             decalage_bas=DECALAGE_BAS_SOUTIEN_MAGE,
                             buff=EffetBuff(IMAGE_EFFET_SOUTIEN_MAGE, RAYONS_SOUTIEN_MAGE,
                                            SOIN_SOUTIEN_MAGE, BONUS_SOUTIEN_MAGE[t]))
    return AttaqueZone(f"mage_sceau_feu{t}", sequence=SEQUENCES_SCEAU_MAGE[t],
                       moment=MOMENTS_SCEAU_MAGE[t], images_dessus=IMAGES_DESSUS_SCEAU_BASILIC,
                       rayons=RAYONS_SCEAU_BASILIC, centre=CENTRE_SCEAU_BASILIC,
                       portee=PORTEE_SCEAU_MAGE, degats=DEGATS_SCEAU_MAGE[t],
                       repetitions=REPETITIONS_SCEAU_MAGE[t],
                       lancer=lancer, soutien=soutien, proba_soutien=PROBA_SOUTIEN_MAGE)


class Mage(Monstre):
    NOM = "mage"
    CLASSE = 3
    STATS = STATS_MAGE
    HITBOX = HITBOX_MAGE
    ECHELLES = ECHELLES_MAGE
    AGRO = AGRO_MAGE
    IA_A_DISTANCE = True    # lanceur de sorts, même le mage 3 qui frappe au contact

    # Frappe du bâton du mage 3 : le coup porte à l'image du choc au sol ; son
    # image (avec l'onde) descend sous ses pieds de decalage_bas px.
    FRAPPE = AttaqueContact("mage3", portee=PORTEE_CONTACT_MAGE, image_coup=IMAGE_COUP_MAGE,
                            durees=DUREES_CONTACT_MAGE, degats=DEGATS_CONTACT_MAGE[3],
                            decalage_bas=DECALAGE_BAS_CONTACT_MAGE)

    ATTAQUES = {1: (sceau_mage(1),),
                3: (FRAPPE, sceau_mage(3))}
