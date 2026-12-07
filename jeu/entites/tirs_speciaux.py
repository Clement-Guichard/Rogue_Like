"""Tirs spéciaux du joueur : S gardée, tir choisi par 5 à 8 (voir Joueur.commencer_tir_special).

Un tir spécial, c'est (règle de Clément : planche de LANCER + planche de
PROJECTILE + planche d'IMPACT) :
  - lancer : l'animation du chevalier (une AttaqueContact jouée comme les
    techniques), avec son coût en PM (cout_pm). Elle peut blesser au contact
    pendant certaines images (ses `coups` : zone + dégâts, comme une
    technique) ; par défaut, aucun coup (seule la couronne en a) ;
  - image_depart : l'image de ce lancer où les projectiles partent ;
  - projectile : une AttaqueDistance ordinaire (sprite, impact, dégâts,
    portée, vitesse…), avec sa fonction quand_touche si elle fait quelque
    chose de plus quand elle touche ;
  - angle et nombre : TIR MULTIPLE. `nombre` projectiles répartis
    uniformément sur `angle` degrés, centrés sur la direction visée, chacun
    lancé droit devant lui. Par défaut 1 projectile (un tir simple).
    Exemples : éventail = 5 sur 180°, couronne = 6 sur 360°.
Un tir spécial coûte des PM et UN couteau (même s'il lance plusieurs lames).
Pendant le lancer, il remplace le couteau normal pas encore parti.

Planches des lancers : dans PLANCHES_TECHNIQUES / REPERES_TECHNIQUES
(techniques.py), chargées et calées comme celles des techniques.
"""

from dataclasses import dataclass
from functools import partial

from config import (COUTS_PM_TIRS, DEGATS_TIRS, PORTEE_COUTEAU_ECLAIR, VITESSE_COUTEAU_ECLAIR,
                    PARALYSIE_COUTEAU_ECLAIR, HITBOX_COUTEAU,
                    PORTEE_COMETE, VITESSE_COMETE, DUREE_IMAGE_EXPLOSION_COMETE, DECALAGE_COMETE,
                    ANGLE_EVENTAIL, NB_LAMES_EVENTAIL, PORTEE_EVENTAIL, VITESSE_EVENTAIL,
                    ANGLE_COURONNE, NB_LAMES_COURONNE, PORTEE_COURONNE, VITESSE_COURONNE,
                    DEGATS_CONTACT_COURONNE, RAYONS_COURONNE, SONS_TIRS, VOLUMES_TIRS)
from jeu.entites.attaques import AttaqueContact, Zone
from jeu.entites.projectile import AttaqueDistance
from jeu.entites.ricochet import COULEURS_ARC, Ricochet
from jeu.images import ARMURES, cle_armure


@dataclass(frozen=True)
class TirSpecial:
    lancer: AttaqueContact          # animation du chevalier ; son coût : lancer.cout_pm ;
                                    # ses coups (s'il en a) blessent au contact
    image_depart: int               # image du lancer où les projectiles partent
    projectile: AttaqueDistance     # ce qui est lancé (le même pour toutes les lames)
    angle: float = 0                # tir multiple : degrés couverts par les projectiles
    nombre: int = 1                 # nombre de projectiles (1 = tir simple)

    def directions(self, visee):
        """Les directions des projectiles, autour de `visee` (un Vector2).
        Sur 360°, ils font le tour complet : un tous les 360 / nombre degrés
        (sinon le premier et le dernier seraient au même endroit). Sur un
        angle plus petit, le premier et le dernier sont aux deux bords :
        un tous les angle / (nombre - 1) degrés, de -angle/2 à +angle/2.
        rotate() fait tourner un vecteur de tant de degrés."""
        if self.nombre <= 1:
            return [visee]
        if self.angle >= 360:
            pas, debut = 360 / self.nombre, 0
        else:
            pas, debut = self.angle / (self.nombre - 1), -self.angle / 2
        return [visee.rotate(debut + i * pas) for i in range(self.nombre)]


def lancer(animation, durees, nom, coups=(), degats=None):
    """Animation de lancer du tir `nom` (son coût en PM pris dans config.py).
    Son bruitage : le CHARGEMENT (1er son du trio SONS_TIRS[nom]), joué au
    début du lancer par commencer_attaque, au volume VOLUMES_TIRS[nom]."""
    return AttaqueContact(animation, durees=durees, degats=degats, coups=coups,
                          cout_pm=COUTS_PM_TIRS[nom],
                          son=SONS_TIRS[nom][0], volume=VOLUMES_TIRS[nom])


def sons_projectile(nom, couper):
    """Les champs « son » de l'AttaqueDistance du tir `nom` : le VOL (2e son
    du trio) et l'IMPACT (3e), au volume du tir. couper : True si le vol est
    coupé quand le projectile touche (tir simple), False s'il va au bout (tir
    multiple). S'utilise avec ** : AttaqueDistance(..., **sons_projectile(…)),
    qui « déplie » le dictionnaire en arguments nommés (son=…, volume=…)."""
    _, vol, impact = SONS_TIRS[nom]
    volume = VOLUMES_TIRS[nom]
    return dict(son=vol, volume=volume, couper_son=couper,
                son_impact=impact, volume_impact=volume)


# LancerMagique et LancerEventail : 8 images ; élan et charge (0-3), le couteau
# part à l'image 4, le cercle s'éteint (5-7). 0,75 s en tout.
DUREES_LANCER_MAGIQUE = (0.1,) * 4 + (0.05,) + (0.1,) * 3
# LancerCouronne : 44 images ; cercle (0-3, 0,1 s), les 6 lames se forment (4-8),
# elles tournent 2 tours (9-24, puis 25-40 : 16 images par tour), elles partent à
# l'image 41, le cercle s'éteint (42-43). 0,05 s à partir de l'image 4 : 2,4 s en tout.
DUREES_LANCER_COURONNE = (0.1,) * 4 + (0.05,) * 40
TOUR_COURONNE = Zone("ellipse", RAYONS_COURONNE)       # ellipse au sol, centrée sur ses pieds


# --- Couteau-éclair (S + 2) ---

def paralyser_monstre(monstre):
    """Effet de l'éclair sur chaque monstre touché (voir Monstre.paralyser)."""
    monstre.paralyser(PARALYSIE_COUTEAU_ECLAIR)


def eclair_touche(projectile, cible, etage, couleurs=COULEURS_ARC["normale"]):
    """Fonction quand_touche du couteau-éclair : le monstre touché est
    paralysé, puis l'éclair ricoche (voir ricochet.py) depuis le point où le
    couteau a touché, avec les dégâts et les images d'impact du couteau ; il
    paralyse aussi chaque monstre sur lequel il saute. couleurs : celles de
    l'arc, aux couleurs de l'armure (voir tirs_speciaux plus bas).
    Le Ricochet est rangé avec les projectiles de l'étage : Jeu le fait
    avancer et le dessine comme eux."""
    paralyser_monstre(cible)
    etage.projectiles.append(Ricochet(etage, cible, projectile.source, projectile.degats, projectile.impact,
                                      depart=projectile.point_impact, effet=paralyser_monstre,
                                      son=(projectile.son_impact, projectile.volume_impact),
                                      couleurs=couleurs))


def tirs_speciaux(armure):
    """Les 4 tirs spéciaux d'UNE armure. Les fiches sont les mêmes pour les
    3 armures (dégâts, PM, portées, sons…) : seules les IMAGES changent
    (clés + cle_armure(armure), voir images.py), et la couleur de l'arc du
    ricochet (COULEURS_ARC[armure]). Les planches de lancer, elles, sont
    déjà prises dans l'armure portée (comme les techniques)."""
    fin = cle_armure(armure)
    # partial (module functools) : eclair_touche avec l'argument couleurs
    # déjà rempli ; le projectile l'appellera avec (projectile, cible, etage).
    eclair_touche_armure = partial(eclair_touche, couleurs=COULEURS_ARC[armure])
    return {
        # S + 1 : couteau météore. Un tir ordinaire : pas de quand_touche ; son
        # impact est l'explosion (Explosion.png, 10 images de 150 × 120). L'image
        # fait 100 px de long : decalage pose sa hitbox sur la lame, à la pointe.
        "comete": TirSpecial(
            lancer=lancer("lancer_magique", DUREES_LANCER_MAGIQUE, "comete"),
            image_depart=4,
            projectile=AttaqueDistance(("couteau_comete" + fin,), portee=PORTEE_COMETE,
                                       vitesse=VITESSE_COMETE, degats=DEGATS_TIRS["comete"],
                                       agrandissement_hitbox=HITBOX_COUTEAU,
                                       impact="couteau_comete_impact" + fin,
                                       duree_impact=DUREE_IMAGE_EXPLOSION_COMETE,
                                       decalage=DECALAGE_COMETE,
                                       **sons_projectile("comete", couper=True))),
        # S + 2 : couteau-éclair.
        "eclair": TirSpecial(
            lancer=lancer("lancer_magique", DUREES_LANCER_MAGIQUE, "eclair"),
            image_depart=4,
            projectile=AttaqueDistance(("couteau_eclair" + fin,), portee=PORTEE_COUTEAU_ECLAIR,
                                       vitesse=VITESSE_COUTEAU_ECLAIR, degats=DEGATS_TIRS["eclair"],
                                       agrandissement_hitbox=HITBOX_COUTEAU,     # comme le couteau normal
                                       impact="couteau_eclair_impact" + fin, quand_touche=eclair_touche_armure,
                                       **sons_projectile("eclair", couper=True))),
        # S + 3 : éventail de lames (tir multiple). Le lancer ne blesse pas.
        "eventail": TirSpecial(
            lancer=lancer("lancer_eventail", DUREES_LANCER_MAGIQUE, "eventail"),
            image_depart=4,
            projectile=AttaqueDistance(("lame_lumiere" + fin,), portee=PORTEE_EVENTAIL,
                                       vitesse=VITESSE_EVENTAIL, degats=DEGATS_TIRS["eventail"],
                                       agrandissement_hitbox=HITBOX_COUTEAU, impact="petit_impact" + fin,
                                       **sons_projectile("eventail", couper=False)),
            angle=ANGLE_EVENTAIL, nombre=NB_LAMES_EVENTAIL),
        # S + 4 : couronne de lames (tir multiple). Pendant les 2 tours, les lames
        # blessent au contact (un coup par tour, comme le tourbillon).
        "couronne": TirSpecial(
            lancer=lancer("lancer_couronne", DUREES_LANCER_COURONNE, "couronne",
                          coups=((9, 24, TOUR_COURONNE), (25, 40, TOUR_COURONNE)),
                          degats=DEGATS_CONTACT_COURONNE),
            image_depart=41,
            projectile=AttaqueDistance(("lame_lumiere" + fin,), portee=PORTEE_COURONNE,
                                       vitesse=VITESSE_COURONNE, degats=DEGATS_TIRS["couronne"],
                                       agrandissement_hitbox=HITBOX_COUTEAU, impact="petit_impact" + fin,
                                       **sons_projectile("couronne", couper=False)),
            angle=ANGLE_COURONNE, nombre=NB_LAMES_COURONNE),
    }


# Les tirs spéciaux de chaque armure : TIRS_SPECIAUX_PAR_ARMURE["doree"]["comete"]…
TIRS_SPECIAUX_PAR_ARMURE = {armure: tirs_speciaux(armure) for armure in ARMURES}
