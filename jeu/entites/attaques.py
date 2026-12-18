"""Fiches d'attaques (dataclasses figées), partagées par tous ceux qui les utilisent.

AttaqueContact   TOUTES les attaques physiques, du joueur comme des monstres :
                 une animation déjà stockée, des dégâts, et des coups calés sur
                 l'animation (chaque coup : une plage d'images et sa zone).
                 C'est aussi la fiche d'une animation sans coup (coups vide) :
                 le mage qui lance un sceau, la transition du dragon…
                 Une seule façon de la jouer : Personnage.commencer_attaque et
                 Personnage.avancer_attaque (entite.py).
Zone             la forme et la taille de la zone d'un coup.
Variantes        une attaque dessinée dans plusieurs directions (regard du basilic) :
                 le monstre joue celle qui vise le joueur.
AttaqueZone      une colonne qui sort du sol sous le joueur (sceaux, colonne du dragon).
Les attaques à distance sont donc de deux sortes seulement : les projectiles
(AttaqueDistance, projectile.py) et les colonnes (AttaqueZone).

Figée (frozen=True), une fiche ne peut pas être modifiée par erreur par un des
monstres qui la partagent, et elle peut servir de clé de dictionnaire (voir
Monstre.planches_contact).
"""

from dataclasses import dataclass
from typing import Callable

import math

import pygame

from config import PORTEE_MONSTRES
from jeu.entites.entite import dans_ellipse


def zone_devant(hitbox, vers_gauche, portee, haut, bas):
    """Rectangle devant l'attaquant : de son axe jusqu'à `portee` px du côté où
    il regarde, de `haut` px au-dessus de ses pieds à `bas` px en dessous. Il
    part de l'axe (pas du bord de sa hitbox) : une cible juste au-dessus de lui,
    un peu devant, est touchée. Les hitbox sont aux pieds : la zone monte donc
    bien au-dessus des pieds, là où passe la lame."""
    zone = pygame.FRect(0, hitbox.bottom - haut, portee, haut + bas)
    if vers_gauche:
        zone.right = hitbox.centerx
    else:
        zone.left = hitbox.centerx
    return zone


@dataclass(frozen=True)
class Zone:
    """Zone d'un coup, placée par rapport à l'attaquant (ses pieds, le côté où
    il regarde). Quatre formes :
      "devant"  : taille = (portée, haut, bas), voir zone_devant (épée, lame, ruée) ;
      "autour"  : taille = (portée,) : sa hitbox agrandie de `portée` px de
                  chaque côté, mesurée depuis ses BORDS (attaques des monstres) ;
      "ellipse" : taille = (rx, ry), ellipse au sol centrée `hauteur` px
                  au-dessus de ses pieds (tourbillon, éclairs, os du squelette) ;
      "cone"    : taille = (longueur, demi-angle en degrés), sommet au centre de
                  sa hitbox, dans la direction `angle` (degrés, 0 = droit devant,
                  45 = en diagonale vers le haut) : le regard du basilic. Une
                  cible est dedans si le centre de sa hitbox y est.
    tailles_par_image : ((image, taille), …) pour une zone qui change pendant le
    coup (l'anneau d'os qui grandit) ; les autres images gardent `taille`.
    devant_seulement : seulement les cibles du côté où il regarde (arcs d'os)."""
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
        """Jusqu'où elle va, au plus : sert de distance de lancement aux monstres."""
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
        """Vrai si la hitbox `cible` touche la zone.
        Ellipse : on prend le point de la cible le plus proche du centre (on
        « borne » le centre dans le rectangle, axe par axe) et on regarde s'il
        est dans l'ellipse (dans_ellipse)."""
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
            return False                # derrière lui
        x = min(max(centre.x, cible.left), cible.right)
        y = min(max(centre.y, cible.top), cible.bottom)
        return dans_ellipse(x - centre.x, y - centre.y, rx, ry)

    def cone(self, hitbox, vers_gauche, image):
        """(sommet, axe (vecteur de longueur 1), longueur, demi-angle) du cône.
        L'axe Y de l'écran descend : -sin pour viser vers le haut ; regardant à
        gauche, le cône est le miroir (x opposé)."""
        longueur, demi_angle = self.dimensions(image)
        a = math.radians(self.angle)
        axe = pygame.Vector2(-math.cos(a) if vers_gauche else math.cos(a), -math.sin(a))
        return pygame.Vector2(hitbox.center), axe, longueur, demi_angle

    def dessiner(self, surface, hitbox, vers_gauche, image, couleur):
        """Contour de la zone (outil de réglage : AFFICHER_ZONES_CONTACT)."""
        if self.forme == "cone":
            sommet, axe, longueur, demi_angle = self.cone(hitbox, vers_gauche, image)
            for signe in (-1, 1):
                pygame.draw.line(surface, couleur, sommet, sommet + axe.rotate(signe * demi_angle) * longueur)
            return
        zone = self.placer(hitbox, vers_gauche, image)
        if not isinstance(zone, tuple):
            pygame.draw.rect(surface, couleur, zone, 1)
            return
        centre, (rx, ry) = zone
        pygame.draw.ellipse(surface, couleur, pygame.FRect(centre.x - rx, centre.y - ry, 2 * rx, 2 * ry), 1)


def coups_autour(images, portee=PORTEE_MONSTRES):
    """Coups d'un monstre : un coup à chaque image de `images`, dans la zone
    « autour » de portée `portee`. coups_autour((2,), 30) -> un seul coup, à l'image 2."""
    zone = Zone("autour", (portee,))
    return tuple((image, image, zone) for image in images)


@dataclass(frozen=True)
class Deplacement:
    """L'attaquant avance pendant l'attaque (la ruée) : pendant les images
    `images` (première, dernière), il parcourt `distance` px du côté où il
    regarde ; à l'image i de la plage, la part vitesses[i] / somme (vite au
    début, puis il freine). Il s'arrête contre les murs et les obstacles."""
    images: tuple
    distance: float
    vitesses: tuple


@dataclass(frozen=True)
class AttaqueContact:
    """Une attaque physique, une attaque sans projectile (regard, soutien) ou
    une animation sans coup. Les six premiers champs décrivent l'attaque ; les
    suivants servent au choix de l'attaque (poids, portee, cout_pm, a_distance),
    à ses cibles, ou au dessin (decalage_bas)."""
    animation: str | None = None    # clé de son animation (monstres : images["contacts"] ; joueur :
                                    # nom de ses planches "<animation>_droite") ; None = la marche
    durees: tuple = ()              # durée (s) de chaque image ; vide = DUREE_IMAGE_ANIMATION pour toutes
    degats: int | None = 0          # dégâts de CHAQUE coup ; l'attaquant y ajoute ses propres dégâts ;
                                    # None : aucun dégât (regard, soutien : seulement l'effet)
    coups: tuple = ()               # ((première image, dernière image, Zone), …) : une instance de
                                    # dégâts chacun ; une cible est touchée au plus une fois par coup.
                                    # Vide : animation seule, sans coup.
    deplacement: Deplacement | None = None   # il avance pendant l'attaque (la ruée)
    effet: Callable | None = None   # fonction effet(attaquant, cible), appelée à chaque cible touchée
                                    # (pétrifier, renforcer…) ; si elle renvoie False (la cible a paré),
                                    # la cible n'est pas comptée comme touchée : on réessaie
    poids: float = 1                # chance relative d'être choisie (monstres, voir Monstre.choisir_contact)
    portee: float | None = None     # monstres : distance (px, depuis les bords des hitbox) où il la
                                    # lance ; None = la portée de ses zones
    cout_pm: int = 0                # PM dépensés à chaque lancement (techniques du joueur)
    decalage_bas: float = 0         # px du dessin sous les pieds de la marche : l'image est descendue
                                    # d'autant (onde du mage, os du squelette)
    cibles: str = "ennemis"         # "ennemis" ou "allies" (le soutien du mage vise les monstres)
    a_distance: bool = False        # monstres : tirée au sort avec les attaques de loin (regard, soutien)
    son: str | None = None          # bruitage joué au lancement : nom du fichier .wav, rangé à côté de
                                    # ses sprites (cherché dans Sprites/, voir jeu/sons.py) ; None = muette
    volume: float = 1.0             # volume de ce bruitage : 0 = muet, 1 = niveau du fichier

    def coup(self, image):
        """(numéro du coup, sa Zone) si un coup est actif à cette image, sinon None."""
        for numero, (premiere, derniere, zone) in enumerate(self.coups):
            if premiere <= image <= derniere:
                return numero, zone
        return None

    @property
    def distance_lancement(self):
        """Distance où un monstre la lance : `portee`, ou la portée de ses zones."""
        if self.portee is not None:
            return self.portee
        return max((zone.portee for _, _, zone in self.coups), default=0)


@dataclass(frozen=True)
class AttaqueZone:
    """Attaque à distance « au sol » : une colonne apparaît sous le joueur et le
    blesse un peu plus tard s'il n'en est pas sorti (sceaux des mages, colonne
    du dragon). Le monstre la lance avec Etage.atk_en_un_point (voir zone.py)."""
    animation: str                  # clé de sa planche dans images["zones"]
    sequence: tuple                 # ((image de la planche, durée en s), …) : ordre de lecture
    moment: float                   # s entre l'apparition et le coup (une seule fois par colonne)
    images_dessus: tuple            # images dessinées devant tout le monde (le pilier)
    rayons: tuple                   # demi-axes (px à l'écran) de l'ellipse dangereuse
    centre: tuple                   # centre du cercle dans une image de la planche (px du dessin)
    portee: float                   # distance max (centre à centre) au joueur pour la poser
    poids: float = 1                # chance relative parmi ses attaques de loin (voir Monstre.choisir_loin)
    degats: int = 0                 # dégâts de la colonne ; le monstre y ajoute ses dégâts propres
    immobilisation: float = 0       # s sur place après l'avoir posée
    repetitions: int = 1            # nombre de colonnes à la suite (lancées à INTERVALLE_COLONNES s
                                    # d'intervalle, réglé dans l'étage : voir Etage.atk_en_un_point)
    lancer: AttaqueContact | None = None   # animation jouée par le monstre en la lançant (sans coup)
    son: str | None = None          # bruitage joué quand CHAQUE colonne apparaît (voir Colonne.apparaitre) ; None = muette
    volume: float = 1.0             # son volume : la colonne est sous le joueur, pas de baisse avec la distance
    quand_touche: Callable | None = None   # fonction (colonne, cible, étage) appelée si elle touche (comme un projectile)


@dataclass(frozen=True)
class Variantes:
    """Une attaque dessinée dans plusieurs directions (le regard du basilic :
    droit devant, en diagonale vers le haut, vers le bas). Elle est tirée au
    sort comme UNE attaque (son poids) ; au lancement, le monstre joue la
    variante dont la zone contient le joueur."""
    attaques: tuple                 # les AttaqueContact, une par direction
    poids: float = 1
