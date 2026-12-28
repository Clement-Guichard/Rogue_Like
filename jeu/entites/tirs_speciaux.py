"""Tirs spéciaux du joueur : comète, couteau-éclair, éventail et couronne de lames.

Un TirSpecial réunit une animation de lancer (AttaqueContact) et un ou plusieurs
projectiles (AttaqueDistance) qui partent à une image donnée de ce lancer. Il coûte
des PM et un couteau par projectile.

Les planches des lancers sont décrites avec celles des techniques (techniques.py).
"""

from dataclasses import dataclass
from functools import partial

from config import (COUTS_PM_TIRS, DEGATS_TIRS, PORTEE_COUTEAU_ECLAIR, VITESSE_COUTEAU_ECLAIR,
                    PARALYSIE_COUTEAU_ECLAIR, HITBOX_COUTEAU, PORTEE_COMETE, VITESSE_COMETE,
                    DUREE_IMAGE_EXPLOSION_COMETE, DECALAGE_COMETE, ANGLE_EVENTAIL,
                    NB_LAMES_EVENTAIL, PORTEE_EVENTAIL, VITESSE_EVENTAIL, ANGLE_COURONNE,
                    NB_LAMES_COURONNE, PORTEE_COURONNE, VITESSE_COURONNE, DEGATS_CONTACT_COURONNE,
                    RAYONS_COURONNE, SONS_TIRS)
from entites.attaques import AttaqueContact, Zone
from entites.projectile import AttaqueDistance
from entites.ricochet import COULEURS_ARC, Ricochet
from images import ARMURES, cle_armure


@dataclass(frozen=True)
class TirSpecial:
    lancer: AttaqueContact          # animation du chevalier et coût en PM ; ses coups éventuels
                                    # blessent au contact (la couronne)
    image_depart: int               # image du lancer où les projectiles partent
    projectile: AttaqueDistance
    angle: float = 0                # degrés sur lesquels les projectiles sont répartis
    nombre: int = 1                 # nombre de projectiles, chacun coûte un couteau

    def directions(self, visee):
        """Les directions des projectiles, réparties autour de `visee`. Sur un tour
        complet, on divise par `nombre` et non par `nombre` - 1 : le premier et le
        dernier seraient sinon confondus."""
        if self.nombre <= 1:
            return [visee]
        if self.angle >= 360:
            pas, debut = 360 / self.nombre, 0
        else:
            pas, debut = self.angle / (self.nombre - 1), -self.angle / 2
        return [visee.rotate(debut + i * pas) for i in range(self.nombre)]


def lancer(animation, durees, nom, coups=(), degats=None):
    """Animation de lancer du tir `nom`, avec son coût en PM et son bruitage de chargement."""
    return AttaqueContact(animation, durees=durees, degats=degats, coups=coups,
                          cout_pm=COUTS_PM_TIRS[nom],
                          son=SONS_TIRS[nom][0])


def projectile(nom, sprite, portee, vitesse, couper, **reglages):
    """L'AttaqueDistance du tir `nom`, avec ses dégâts et ses bruitages de vol et
    d'impact. couper : le son du vol s'arrête quand le projectile touche ; False pour
    les tirs multiples, où il est commun à toute la volée."""
    _, vol, impact = SONS_TIRS[nom]
    return AttaqueDistance((sprite,), portee=portee, vitesse=vitesse, degats=DEGATS_TIRS[nom],
                           agrandissement_hitbox=HITBOX_COUTEAU,
                           son=vol, couper_son=couper,
                           son_impact=impact, **reglages)


# Élan et charge (0-3), le projectile part à l'image 4, le cercle s'éteint (5-7)
DUREES_LANCER_MAGIQUE = (0.1,) * 4 + (0.05,) + (0.1,) * 3
# Les lames se forment (0-8), font deux tours (9-24, puis 25-40) et partent à l'image 41
DUREES_LANCER_COURONNE = (0.1,) * 4 + (0.05,) * 40
TOUR_COURONNE = Zone("ellipse", RAYONS_COURONNE)
PREMIERE_IMAGE_TOURS_COURONNE = 9
IMAGES_PAR_TOUR_COURONNE = 16
NB_TOURS_COURONNE = 2


def coups_couronne():
    """Un coup à chaque lame qui passe : les images de chaque tour sont découpées en
    NB_LAMES_COURONNE fenêtres, aux limites arrondies. Au 1er tour : (9, 11), (12, 13),
    (14, 16), (17, 19), (20, 21), (22, 24)."""
    coups = []
    for tour in range(NB_TOURS_COURONNE):
        debut = PREMIERE_IMAGE_TOURS_COURONNE + tour * IMAGES_PAR_TOUR_COURONNE
        limites = [debut + round(k * IMAGES_PAR_TOUR_COURONNE / NB_LAMES_COURONNE)
                   for k in range(NB_LAMES_COURONNE + 1)]
        for premiere, suivante in zip(limites, limites[1:]):
            coups.append((premiere, suivante - 1, TOUR_COURONNE))
    return tuple(coups)


# --- Couteau-éclair ---

def paralyser_monstre(monstre):
    """Effet de l'éclair sur chaque monstre touché."""
    monstre.paralyser(PARALYSIE_COUTEAU_ECLAIR)


def eclair_touche(projectile, cible, etage, couleurs=COULEURS_ARC["normale"]):
    """Fonction quand_touche du couteau-éclair : le monstre touché est paralysé, puis
    l'éclair ricoche depuis le point d'impact."""
    paralyser_monstre(cible)
    etage.projectiles.append(Ricochet(etage, cible, projectile.source, projectile.degats, projectile.impact,
                                      depart=projectile.point_impact, effet=paralyser_monstre,
                                      son=projectile.son_impact,
                                      couleurs=couleurs))


def tirs_speciaux(armure):
    """Les 4 tirs spéciaux d'une armure. Seules changent les images et la couleur de
    l'arc du ricochet."""
    fin = cle_armure(armure)
    # partial : eclair_touche dont l'argument couleurs est déjà rempli
    eclair_touche_armure = partial(eclair_touche, couleurs=COULEURS_ARC[armure])
    return {
        # L'image est longue : decalage place la hitbox sur la lame, à la pointe.
        "comete": TirSpecial(
            lancer=lancer("lancer_magique", DUREES_LANCER_MAGIQUE, "comete"),
            image_depart=4,
            projectile=projectile("comete", "couteau_comete" + fin, PORTEE_COMETE, VITESSE_COMETE,
                                  couper=True, impact="couteau_comete_impact" + fin,
                                  duree_impact=DUREE_IMAGE_EXPLOSION_COMETE, decalage=DECALAGE_COMETE)),
        "eclair": TirSpecial(
            lancer=lancer("lancer_magique", DUREES_LANCER_MAGIQUE, "eclair"),
            image_depart=4,
            projectile=projectile("eclair", "couteau_eclair" + fin, PORTEE_COUTEAU_ECLAIR,
                                  VITESSE_COUTEAU_ECLAIR, couper=True, impact="couteau_eclair_impact" + fin,
                                  quand_touche=eclair_touche_armure)),
        "eventail": TirSpecial(
            lancer=lancer("lancer_eventail", DUREES_LANCER_MAGIQUE, "eventail"),
            image_depart=4,
            projectile=projectile("eventail", "lame_lumiere" + fin, PORTEE_EVENTAIL, VITESSE_EVENTAIL,
                                  couper=False, impact="petit_impact" + fin),
            angle=ANGLE_EVENTAIL, nombre=NB_LAMES_EVENTAIL),
        # Pendant les deux tours, les lames blessent au contact (voir coups_couronne).
        "couronne": TirSpecial(
            lancer=lancer("lancer_couronne", DUREES_LANCER_COURONNE, "couronne",
                          coups=coups_couronne(),
                          degats=DEGATS_CONTACT_COURONNE),
            image_depart=41,
            projectile=projectile("couronne", "lame_lumiere" + fin, PORTEE_COURONNE, VITESSE_COURONNE,
                                  couper=False, impact="petit_impact" + fin),
            angle=ANGLE_COURONNE, nombre=NB_LAMES_COURONNE),
    }


# TIRS_SPECIAUX_PAR_ARMURE["doree"]["comete"]…
TIRS_SPECIAUX_PAR_ARMURE = {armure: tirs_speciaux(armure) for armure in ARMURES}
