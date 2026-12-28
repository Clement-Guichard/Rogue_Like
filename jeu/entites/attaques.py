"""Fiches d'attaques, partagées par tous ceux qui les utilisent.

AttaqueContact   une animation et ses coups : chaque coup est une plage d'images
                 et une zone. Sert à toutes les attaques physiques, du joueur comme
                 des monstres, et aux animations sans coup (transition du dragon…).
                 Elle est jouée par Personnage.commencer_attaque et avancer_attaque.
Zone             la forme et la taille de la zone d'un coup.
Variantes        une attaque dessinée dans plusieurs directions.
AttaqueZone      une colonne qui sort du sol sous le joueur.
Les projectiles ont leur propre fiche, AttaqueDistance (projectile.py).

Ces dataclasses sont figées (frozen=True) : un monstre ne peut pas modifier par
erreur une fiche partagée, et elles peuvent servir de clés de dictionnaire.
"""

from dataclasses import dataclass
from typing import Callable

import math

import pygame

from config import PORTEE_MONSTRES, Son
from entites.entite import dans_ellipse


def zone_devant(hitbox, vers_gauche, portee, haut, bas):
    """Rectangle devant l'attaquant : `portee` px du côté où il regarde, de `haut`
    px au-dessus de ses pieds à `bas` px en dessous. Il part de son axe, et non du
    bord de sa hitbox, pour toucher aussi une cible placée juste au-dessus de lui."""
    zone = pygame.FRect(0, hitbox.bottom - haut, portee, haut + bas)
    if vers_gauche:
        zone.right = hitbox.centerx
    else:
        zone.left = hitbox.centerx
    return zone


@dataclass(frozen=True)
class Zone:
    """Zone d'un coup, placée par rapport à l'attaquant. Quatre formes :
      "devant"  : taille = (portée, haut, bas), voir zone_devant ;
      "autour"  : taille = (portée,) : sa hitbox agrandie de chaque côté ;
      "ellipse" : taille = (rx, ry), au sol, centrée `hauteur` px au-dessus de ses pieds ;
      "cone"    : taille = (longueur, demi-angle en degrés), depuis le centre de sa
                  hitbox, dans la direction `angle` (0 = droit devant, 45 = en
                  diagonale vers le haut).
    tailles_par_image : ((image, taille), …) pour une zone qui change pendant le coup.
    devant_seulement : ne touche que les cibles du côté où il regarde."""
    forme: str
    taille: tuple
    hauteur: float = 0
    tailles_par_image: tuple = ()
    devant_seulement: bool = False
    angle: float = 0

    def dimensions(self, image):
        return dict(self.tailles_par_image).get(image, self.taille)

    @property
    def portee(self):
        """Portée maximale, qui sert de distance de lancement aux monstres."""
        tailles = [self.taille] + [t for _, t in self.tailles_par_image]
        return max(t[0] for t in tailles)

    def placer(self, hitbox, vers_gauche, image):
        """La zone à l'écran : un FRect, ou (centre, (rx, ry)) pour une ellipse."""
        taille = self.dimensions(image)
        if self.forme == "devant":
            return zone_devant(hitbox, vers_gauche, *taille)
        if self.forme == "autour":
            return hitbox.inflate(2 * taille[0], 2 * taille[0])
        return pygame.Vector2(hitbox.centerx, hitbox.bottom - self.hauteur), taille

    def touche(self, hitbox, vers_gauche, image, cible):
        """Vrai si la hitbox `cible` touche la zone. Cône : le centre de la cible
        doit y être. Ellipse : on teste le point de la cible le plus proche du centre."""
        if self.forme == "cone":
            sommet, axe, longueur, demi_angle = self.cone(hitbox, vers_gauche, image)
            vers = pygame.Vector2(cible.center) - sommet
            if vers.length() == 0:
                return True
            return vers.length() <= longueur and vers.normalize().dot(axe) >= math.cos(math.radians(demi_angle))
        zone = self.placer(hitbox, vers_gauche, image)
        if not isinstance(zone, tuple):
            return zone.colliderect(cible)
        centre, (rx, ry) = zone
        if self.devant_seulement and (cible.centerx - centre.x) * (-1 if vers_gauche else 1) < 0:
            return False
        x = min(max(centre.x, cible.left), cible.right)
        y = min(max(centre.y, cible.top), cible.bottom)
        return dans_ellipse(x - centre.x, y - centre.y, rx, ry)

    def cone(self, hitbox, vers_gauche, image):
        """(sommet, axe de longueur 1, longueur, demi-angle) du cône. L'axe Y de
        l'écran descend, d'où -sin pour viser vers le haut."""
        longueur, demi_angle = self.dimensions(image)
        a = math.radians(self.angle)
        axe = pygame.Vector2(-math.cos(a) if vers_gauche else math.cos(a), -math.sin(a))
        return pygame.Vector2(hitbox.center), axe, longueur, demi_angle


def coups_autour(images, portee=PORTEE_MONSTRES):
    """Coups d'un monstre : un coup à chaque image de `images`, tout autour de lui."""
    zone = Zone("autour", (portee,))
    return tuple((image, image, zone) for image in images)


@dataclass(frozen=True)
class Deplacement:
    """Mouvement pendant une attaque : `distance` px parcourus du côté où
    l'attaquant regarde, pendant les images `images` (première, dernière).
    vitesses : vitesse relative à chacune de ces images."""
    images: tuple
    distance: float
    vitesses: tuple


@dataclass(frozen=True)
class AttaqueContact:
    """Une attaque physique, une attaque sans projectile (regard, soutien) ou une
    animation sans coup."""
    animation: str | None = None    # clé de sa planche ; None = la marche
    durees: tuple = ()              # s par image ; vide = DUREE_IMAGE_ANIMATION pour toutes
    degats: int | None = 0          # par coup, ajoutés à ceux de l'attaquant ; None = aucun dégât
    coups: tuple = ()               # ((première image, dernière image, Zone), …) ; une cible est
                                    # touchée au plus une fois par coup
    deplacement: Deplacement | None = None
    effet: Callable | None = None   # effet(attaquant, cible), appelé à chaque cible touchée ;
                                    # renvoie False si la cible a paré (voir Personnage.frapper)
    poids: float = 1                # monstres : probabilité relative d'être choisie
    portee: float | None = None     # monstres : distance de lancement en px, depuis les bords des
                                    # hitbox ; None = la portée de ses zones
    cout_pm: int = 0                # techniques du joueur
    decalage_bas: float = 0         # px du dessin situés sous les pieds de la marche
    cibles: str = "ennemis"         # "allies" : le soutien du mage vise les monstres
    a_distance: bool = False        # monstres : choisie parmi les attaques de loin
    son: Son | None = None          # joué au lancement

    def coup(self, image):
        """(numéro, Zone) du coup actif à cette image, ou None."""
        for numero, (premiere, derniere, zone) in enumerate(self.coups):
            if premiere <= image <= derniere:
                return numero, zone
        return None

    @property
    def distance_lancement(self):
        """Distance à laquelle un monstre la lance."""
        if self.portee is not None:
            return self.portee
        return max((zone.portee for _, _, zone in self.coups), default=0)


@dataclass(frozen=True)
class AttaqueZone:
    """Une colonne apparaît sous le joueur et le blesse un peu plus tard s'il n'en
    est pas sorti (sceaux des mages, colonnes du dragon). Voir zone.py."""
    animation: str                  # clé de sa planche dans images["zones"]
    sequence: tuple                 # ((image de la planche, durée en s), …)
    moment: float                   # s entre l'apparition et le coup
    images_dessus: tuple            # images dessinées devant tout le monde
    rayons: tuple                   # demi-axes de l'ellipse dangereuse, en px
    centre: tuple                   # centre du cercle dans une image, en px du dessin
    portee: float                   # distance maximale du joueur, de centre à centre
    poids: float = 1                # probabilité relative parmi ses attaques de loin
    degats: int = 0                 # ajoutés à ceux du monstre
    immobilisation: float = 0       # s sur place après l'avoir lancée
    repetitions: int = 1            # nombre de colonnes, espacées de INTERVALLE_COLONNES s
    lancer: AttaqueContact | None = None   # animation du monstre qui la lance
    son: Son | None = None          # joué à chaque colonne, sans baisse avec la distance
    quand_touche: Callable | None = None   # quand_touche(colonne, cible, étage)


@dataclass(frozen=True)
class Variantes:
    """Une attaque dessinée dans plusieurs directions (le regard du basilic). Elle
    compte pour une seule attaque dans le tirage ; le monstre joue ensuite la
    variante dont la zone contient le joueur."""
    attaques: tuple                 # une AttaqueContact par direction
    poids: float = 1
