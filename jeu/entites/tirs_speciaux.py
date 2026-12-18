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
                    DEGATS_CONTACT_COURONNE, RAYONS_COURONNE, SONS_TIRS, VOLUMES_TIRS,
                    NB_LAMES_TIRS)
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
    nb_lames: int = 1               # coût en couteaux (NB_LAMES_TIRS) : sans assez de couteaux
                                    # en poche, le tir ne part pas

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


def projectile(nom, sprite, portee, vitesse, couper, **reglages):
    """L'AttaqueDistance du tir `nom` : ses dégâts (config.py), la hitbox
    agrandie du couteau normal (HITBOX_COUTEAU), et ses sons : le VOL (2e son
    du trio SONS_TIRS[nom]) et l'IMPACT (3e), au volume du tir. couper : True
    si le vol est coupé quand le projectile touche (tir simple), False s'il va
    au bout (tir multiple). Les autres réglages sont passés tels quels."""
    _, vol, impact = SONS_TIRS[nom]
    volume = VOLUMES_TIRS[nom]
    return AttaqueDistance((sprite,), portee=portee, vitesse=vitesse, degats=DEGATS_TIRS[nom],
                           agrandissement_hitbox=HITBOX_COUTEAU,
                           son=vol, volume=volume, couper_son=couper,
                           son_impact=impact, volume_impact=volume, **reglages)


# LancerMagique et LancerEventail : 8 images ; élan et charge (0-3), le couteau
# part à l'image 4, le cercle s'éteint (5-7). 0,75 s en tout.
DUREES_LANCER_MAGIQUE = (0.1,) * 4 + (0.05,) + (0.1,) * 3
# LancerCouronne : 44 images ; cercle (0-3, 0,1 s), les 6 lames se forment (4-8),
# elles tournent 2 tours (9-24, puis 25-40 : 16 images par tour), elles partent à
# l'image 41, le cercle s'éteint (42-43). 0,05 s à partir de l'image 4 : 2,4 s en tout.
DUREES_LANCER_COURONNE = (0.1,) * 4 + (0.05,) * 40
TOUR_COURONNE = Zone("ellipse", RAYONS_COURONNE)       # ellipse au sol, centrée sur ses pieds
PREMIERE_IMAGE_TOURS_COURONNE = 9
IMAGES_PAR_TOUR_COURONNE = 16
NB_TOURS_COURONNE = 2


def coups_couronne():
    """Un coup à chaque lame qui passe (et non un par tour) : chaque tour de
    16 images est découpé en NB_LAMES_COURONNE (6) fenêtres, une par lame.
    16 / 6 ne tombe pas juste : les limites sont arrondies (round), ce qui
    donne des fenêtres de 3, 2, 3, 3, 2 et 3 images (0,15 ou 0,10 s).
    Un monstre dans l'ellipse est touché au plus une fois par fenêtre :
    6 coups par tour, 12 en tout.
    Exemple, 1er tour : (9, 11), (12, 13), (14, 16), (17, 19), (20, 21), (22, 24)."""
    coups = []
    for tour in range(NB_TOURS_COURONNE):
        debut = PREMIERE_IMAGE_TOURS_COURONNE + tour * IMAGES_PAR_TOUR_COURONNE
        limites = [debut + round(k * IMAGES_PAR_TOUR_COURONNE / NB_LAMES_COURONNE)
                   for k in range(NB_LAMES_COURONNE + 1)]
        for premiere, suivante in zip(limites, limites[1:]):
            coups.append((premiere, suivante - 1, TOUR_COURONNE))
    return tuple(coups)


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
            nb_lames=NB_LAMES_TIRS["comete"],
            lancer=lancer("lancer_magique", DUREES_LANCER_MAGIQUE, "comete"),
            image_depart=4,
            projectile=projectile("comete", "couteau_comete" + fin, PORTEE_COMETE, VITESSE_COMETE,
                                  couper=True, impact="couteau_comete_impact" + fin,
                                  duree_impact=DUREE_IMAGE_EXPLOSION_COMETE, decalage=DECALAGE_COMETE)),
        # S + 2 : couteau-éclair.
        "eclair": TirSpecial(
            nb_lames=NB_LAMES_TIRS["eclair"],
            lancer=lancer("lancer_magique", DUREES_LANCER_MAGIQUE, "eclair"),
            image_depart=4,
            projectile=projectile("eclair", "couteau_eclair" + fin, PORTEE_COUTEAU_ECLAIR,
                                  VITESSE_COUTEAU_ECLAIR, couper=True, impact="couteau_eclair_impact" + fin,
                                  quand_touche=eclair_touche_armure)),
        # S + 3 : éventail de lames (tir multiple). Le lancer ne blesse pas.
        "eventail": TirSpecial(
            nb_lames=NB_LAMES_TIRS["eventail"],
            lancer=lancer("lancer_eventail", DUREES_LANCER_MAGIQUE, "eventail"),
            image_depart=4,
            projectile=projectile("eventail", "lame_lumiere" + fin, PORTEE_EVENTAIL, VITESSE_EVENTAIL,
                                  couper=False, impact="petit_impact" + fin),
            angle=ANGLE_EVENTAIL, nombre=NB_LAMES_EVENTAIL),
        # S + 4 : couronne de lames (tir multiple). Pendant les 2 tours, les lames
        # blessent au contact : un coup à chaque lame qui passe (voir coups_couronne).
        "couronne": TirSpecial(
            nb_lames=NB_LAMES_TIRS["couronne"],
            lancer=lancer("lancer_couronne", DUREES_LANCER_COURONNE, "couronne",
                          coups=coups_couronne(),
                          degats=DEGATS_CONTACT_COURONNE),
            image_depart=41,
            projectile=projectile("couronne", "lame_lumiere" + fin, PORTEE_COURONNE, VITESSE_COURONNE,
                                  couper=False, impact="petit_impact" + fin),
            angle=ANGLE_COURONNE, nombre=NB_LAMES_COURONNE),
    }


# Les tirs spéciaux de chaque armure : TIRS_SPECIAUX_PAR_ARMURE["doree"]["comete"]…
TIRS_SPECIAUX_PAR_ARMURE = {armure: tirs_speciaux(armure) for armure in ARMURES}
