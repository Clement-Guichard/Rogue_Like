"""Mage (classe 3), 2 types : gris (1, faible) et violet (3). Pas de type 2.

Attaques (liste « Attaques des monstres » de Clément) :
  - sceau d'attaque (types 1 et 3) : un cercle se trace sous le joueur, puis
    un pilier en jaillit ; plusieurs colonnes à la suite, chacune sous la
    nouvelle position du joueur. C'est l'étage qui s'en occupe
    (Etage.atk_en_un_point) : le mage lui donne seulement ses réglages. En
    même temps, il frappe le sol de son bâton (animation « lancer », sans
    coup) pour qu'on voie qui attaque ;
  - frappe du bâton au contact (type 3 seulement), avec une onde magique ;
  - sceau de soutien (PROBA_SOUTIEN_MAGE de ses sorts, à la place du sceau
    d'attaque) : soigne et renforce les monstres autour de lui.

Les deux types sont « à distance » (A_DISTANCE = True) : ils se tiennent à
distance du joueur pour lancer leurs sceaux. La frappe du mage 3 ne sert que
si le joueur vient au contact (attaquer essaie toujours le contact en premier)."""

from config import (STATS_MAGE, HITBOX_MAGE, ECHELLES_MAGE, AGRO_MAGE,
                    DEGATS_CONTACT_MAGE, PORTEE_CONTACT_MAGE, IMAGE_COUP_MAGE, DUREES_CONTACT_MAGE,
                    DECALAGE_BAS_CONTACT_MAGE, SEQUENCES_SCEAU_MAGE, MOMENTS_SCEAU_MAGE,
                    DEGATS_SCEAU_MAGE, REPETITIONS_SCEAU_MAGE,
                    PORTEE_SCEAU_MAGE, DUREES_LANCER_MAGE, PROBA_SOUTIEN_MAGE,
                    DUREES_SOUTIEN_MAGE, IMAGE_EFFET_SOUTIEN_MAGE, RAYONS_SOUTIEN_MAGE,
                    SOIN_SOUTIEN_MAGE, BONUS_SOUTIEN_MAGE, DECALAGE_BAS_SOUTIEN_MAGE, BONUS_MAX_SOUTIEN_MAGE,
                    IMAGES_DESSUS_SCEAU_MAGE, RAYONS_SCEAU_MAGE, CENTRE_SCEAU_MAGE,
                    SON_MARCHE_MAGE, VOLUME_MARCHE_MAGE, IMAGE_SON_MARCHE_MAGE,
                    SON_SOUTIEN_MAGE, VOLUME_SOUTIEN_MAGE, SONS_SCEAU_MAGE, VOLUME_SCEAU_MAGE)
from jeu.entites.attaques import AttaqueContact, AttaqueZone, Zone, coups_autour
from jeu.entites.monstres.monstre import Monstre


def sceau_mage(t):
    """Sceau d'attaque du mage de type t. Même cercle pour tous (centre,
    rayons, pilier devant tout le monde) ; durées, dégâts et nombre de
    colonnes propres à chaque type (l'intervalle entre
    deux colonnes est le même pour tous : il est réglé dans l'étage).
    Une fonction plutôt qu'une compréhension dans la classe : dans le corps
    d'une classe, une compréhension ne voit pas les autres attributs."""
    lancer = AttaqueContact(f"mage_lancer{t}", durees=DUREES_LANCER_MAGE)      # sans coup
    return AttaqueZone(f"mage_sceau_feu{t}", sequence=SEQUENCES_SCEAU_MAGE[t],
                       moment=MOMENTS_SCEAU_MAGE[t], images_dessus=IMAGES_DESSUS_SCEAU_MAGE,
                       rayons=RAYONS_SCEAU_MAGE, centre=CENTRE_SCEAU_MAGE,
                       portee=PORTEE_SCEAU_MAGE, degats=DEGATS_SCEAU_MAGE[t],
                       repetitions=REPETITIONS_SCEAU_MAGE[t], lancer=lancer,
                       poids=1 - PROBA_SOUTIEN_MAGE,
                       son=SONS_SCEAU_MAGE[t], volume=VOLUME_SCEAU_MAGE)   # un son à chaque colonne


def renforcer(soin, bonus, attaquant, cible):
    """Effet du sceau de soutien sur un monstre : il retrouve `soin` de ses PV
    max (sans dépasser le maximum) et ses dégâts propres augmentent de `bonus`,
    sans dépasser ses dégâts de départ (3e valeur de sa fiche STATS) +
    BONUS_MAX_SOUTIEN_MAGE, même avec plusieurs mages. Il brille en violet."""
    cible.soigner(round(cible.pv_max * soin))
    plafond = cible.STATS[cible.puissance][2] + BONUS_MAX_SOUTIEN_MAGE
    cible.degats = min(cible.degats + bonus, plafond)
    cible.briller_renfort()


def soutien_mage(t):
    """Sceau de soutien du mage de type t (PROBA_SOUTIEN_MAGE de ses attaques de
    loin) : sa planche (le mage et le grand cercle à ses pieds), aucun dégât, un
    coup à l'image IMAGE_EFFET_SOUTIEN_MAGE dans l'ellipse du cercle (rayons du
    dessin × son échelle, centrée sur le centre de sa hitbox), qui vise les
    MONSTRES (lui compris) ; effet : renforcer."""
    e = ECHELLES_MAGE[t]
    rx, ry = RAYONS_SOUTIEN_MAGE
    zone = Zone("ellipse", (rx * e, ry * e), hauteur=round(HITBOX_MAGE[1] * e) / 2)
    return AttaqueContact(f"mage_soutien{t}", durees=DUREES_SOUTIEN_MAGE, degats=None,
                          coups=((IMAGE_EFFET_SOUTIEN_MAGE, IMAGE_EFFET_SOUTIEN_MAGE, zone),),
                          effet=lambda attaquant, cible: renforcer(SOIN_SOUTIEN_MAGE, BONUS_SOUTIEN_MAGE[t],
                                                                   attaquant, cible),
                          cibles="allies", a_distance=True, portee=PORTEE_SCEAU_MAGE,
                          poids=PROBA_SOUTIEN_MAGE, decalage_bas=DECALAGE_BAS_SOUTIEN_MAGE,
                          son=SON_SOUTIEN_MAGE, volume=VOLUME_SOUTIEN_MAGE)


class Mage(Monstre):
    NOM = "mage"
    CLASSE = 3
    STATS = STATS_MAGE
    HITBOX = HITBOX_MAGE
    ECHELLES = ECHELLES_MAGE
    AGRO = AGRO_MAGE
    A_DISTANCE = True       # lanceur de sorts, même le mage 3 qui frappe au contact
    # Bruit de déplacement (anneau d'air) : à l'arrivée sur l'image IMAGE_SON_MARCHE
    # (voir Monstre.animer), même son pour les 2 types. Pas de son quand il est touché.
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_MAGE
    SON_MARCHE = SON_MARCHE_MAGE
    VOLUME_MARCHE = VOLUME_MARCHE_MAGE

    # Frappe du bâton du mage 3 : le coup porte à l'image du choc au sol ; son
    # image (avec l'onde) descend sous ses pieds de decalage_bas px.
    FRAPPE = AttaqueContact("mage3", coups=coups_autour((IMAGE_COUP_MAGE,), PORTEE_CONTACT_MAGE),
                            durees=DUREES_CONTACT_MAGE, degats=DEGATS_CONTACT_MAGE[3],
                            decalage_bas=DECALAGE_BAS_CONTACT_MAGE)

    ATTAQUES = {1: (sceau_mage(1), soutien_mage(1)),
                3: (FRAPPE, sceau_mage(3), soutien_mage(3))}
