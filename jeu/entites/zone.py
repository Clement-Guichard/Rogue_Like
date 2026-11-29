"""Attaques « en un point » : une colonne (sceau, pilier…) qui sort du sol
sous le joueur. Exemples : le sceau écarlate du basilic 3, les sceaux des mages.

C'est l'étage qui les crée (Etage.atk_en_un_point) : le monstre lui donne
seulement ses réglages, l'étage s'occupe du reste, car c'est lui qui connaît
la position du joueur à chaque instant.

Déroulement d'une colonne :
  1. son animation (SpriteAuSol) apparaît sous les pieds du joueur ;
  2. `moment` secondes plus tard, si le centre de la hitbox du joueur est
     encore dans l'ellipse dangereuse (`rayons`), il prend les dégâts ;
     sinon il l'a évitée. Un seul essai par colonne ;
  3. l'animation se termine.
Plusieurs colonnes à la suite : chacune est un objet Colonne à part. La
k-ième apparaît k × INTERVALLE_COLONNES secondes après la première (compté
d'un LANCEMENT au suivant), là où se trouve le joueur à ce moment-là : s'il
fuit, de nouvelles colonnes sortent derrière lui pendant que les
précédentes jouent encore leur animation.

Une colonne ne suit pas le joueur : elle reste là où elle est apparue.

Jeu la traite comme un projectile (elle est rangée dans etage.projectiles) :
elle a les mêmes attributs et méthodes (source, fini, mettre_a_jour,
dessiner). C'est le « duck typing » de Python : Jeu n'a pas besoin de savoir
de quelle classe est l'objet, il lui suffit qu'il sache faire ces choses.
"""

import math
from dataclasses import dataclass

import pygame

from config import ECHELLE_PROJECTILES
from jeu.entites.entite import Entite


@dataclass(frozen=True)
class SpriteAuSol:
    """Ce qu'il faut pour dessiner une colonne : le paramètre « sprite »
    d'Etage.atk_en_un_point."""
    images: tuple                   # images de la planche, déjà agrandies
    sequence: tuple                 # ((image de la planche, durée en s), …) : ordre de lecture
    ancre: tuple                    # px de l'image (agrandie) qui tombe sur le centre du cercle
    images_dessus: tuple = ()       # images dessinées devant tout le monde (le pilier)


class Colonne(Entite):
    # Le bouclier du joueur ne protège pas d'un pilier qui sort du sol
    # (voir Joueur.recevoir_degats).
    imparable = True
    lie_a_la_source = True     # disparaît si son lanceur meurt (voir Jeu.deplacer_projectiles)

    def __init__(self, etage, source, sprite, degats, moment, rayons, delai=0.0):
        """UNE colonne. etage : l'étage (pour retrouver le joueur au moment où
        elle apparaît). source : le monstre qui l'a lancée. delai : secondes
        d'attente, invisible, avant d'apparaître ; elle se pose alors sous le
        joueur, là où il est à ce moment-là. Les autres paramètres : voir
        Etage.atk_en_un_point. La hitbox est le rectangle autour de l'ellipse."""
        rx, ry = rayons
        super().__init__(etage.joueur.hitbox.center, 2 * rx, 2 * ry)
        self.etage = etage
        self.source = source
        self.sprite = sprite
        self.degats = degats
        self.moment = moment
        self.rayons = rayons
        self.attente = delai        # s avant d'apparaître (0 : tout de suite)
        self.etape = 0              # rang dans sprite.sequence
        self.temps_etape = 0.0      # temps passé sur l'étape en cours
        self.temps = 0.0            # temps depuis l'apparition de la colonne
        self.coup_tente = False     # les dégâts ne sont tentés qu'une fois
        if delai <= 0:
            self.apparaitre()

    def apparaitre(self):
        """Elle se pose sous le joueur tel qu'il est maintenant."""
        self.attente = 0.0
        self.hitbox.center = self.etage.joueur.hitbox.center

    @property
    def visible(self):
        """Apparue et pas encore finie."""
        return self.attente == 0 and not self.fini

    @property
    def fini(self):
        """Vrai quand son animation est finie : Jeu la retire de l'étage."""
        return self.etape >= len(self.sprite.sequence)

    @property
    def image(self):
        """Numéro, dans la planche, de l'image à montrer maintenant."""
        return self.sprite.sequence[self.etape][0]

    def mettre_a_jour(self, dt, etage, cibles):
        """Fait avancer l'attente ou l'animation ; au bon moment, tente le coup."""
        if self.fini:
            return
        if self.attente > 0:
            self.attente -= dt
            if self.attente > 0:
                return
            # Le temps qui dépasse l'attente compte déjà pour l'animation :
            # -self.attente est ce dépassement (l'attente est passée sous 0).
            dt = -self.attente
            self.apparaitre()
        self.temps += dt
        self.temps_etape += dt
        # « while » et pas « if » : si une image du jeu dure plus longtemps
        # qu'une étape (ordinateur lent), on saute plusieurs étapes d'un coup.
        while not self.fini and self.temps_etape >= self.sprite.sequence[self.etape][1]:
            self.temps_etape -= self.sprite.sequence[self.etape][1]
            self.etape += 1
        if not self.coup_tente and self.temps >= self.moment:
            self.coup_tente = True
            for cible in cibles:
                if self.contient(cible.hitbox.center):
                    cible.recevoir_degats(self.degats, self)

    def contient(self, point):
        """Vrai si `point` est dans l'ellipse : (dx / rx)² + (dy / ry)² ≤ 1
        (l'équation d'une ellipse, comme x² + y² ≤ 1 pour un disque)."""
        rx, ry = self.rayons
        dx = (point[0] - self.hitbox.centerx) / rx
        dy = (point[1] - self.hitbox.centery) / ry
        return dx * dx + dy * dy <= 1

    @property
    def ordre_dessin(self):
        """Clé de tri pour l'ordre de dessin (voir Jeu.dessiner) : le cercle
        est au sol, sous tout le monde (-inf, « moins l'infini », passe avant
        tout le reste) ; le pilier passe devant tout le monde (+inf)."""
        if self.visible and self.image in self.sprite.images_dessus:
            return float("inf")
        return float("-inf")

    def dessiner(self, surface):
        if not self.visible:
            return
        image = self.sprite.images[self.image]
        surface.blit(image, (self.hitbox.centerx - self.sprite.ancre[0],
                             self.hitbox.centery - self.sprite.ancre[1]))


class EffetSol(Entite):
    """Effet au sol autour d'un monstre (les os du squelette), en deux couches :
    « derriere » (dessinée sous tout le monde) et « devant » (devant tout le
    monde) : deux objets, un par couche. Seule la couche « derriere » blesse,
    pour ne compter le coup qu'une fois. Il reste là où il a été posé."""
    imparable = True
    lie_a_la_source = True     # disparaît si son lanceur meurt (voir Jeu.deplacer_projectiles)

    def __init__(self, source, pieds, effet, images, degats, vers_gauche, couche):
        """pieds : point posé sous le centre du dessin. images : la planche de
        cette couche, déjà agrandie (et retournée s'il regarde à gauche)."""
        super().__init__(pieds, 1, 1)
        self.source = source
        self.effet = effet
        self.images = images
        self.degats = degats
        self.sens = -1 if vers_gauche else 1
        self.couche = couche
        self.temps = 0.0
        self.a_touche = couche != "derriere"
        self.echelle = ECHELLE_PROJECTILES   # les planches sont agrandies comme les projectiles
        largeur = images[0].get_width() if images else 0
        cx, cy = effet.centre[0] * self.echelle, effet.centre[1] * self.echelle
        self.ancre = (largeur - cx if vers_gauche else cx, cy)

    @property
    def image(self):
        return int(self.temps / self.effet.duree_image)

    @property
    def fini(self):
        return self.image >= len(self.images)

    def mettre_a_jour(self, dt, etage, cibles):
        self.temps += dt
        if self.fini or self.a_touche:
            return
        rayon = dict(self.effet.rayons).get(self.image)
        if rayon is None:
            return
        rx, ry = rayon * self.echelle, rayon * self.echelle / 2
        for cible in cibles:
            dx = cible.hitbox.centerx - self.hitbox.centerx
            dy = cible.hitbox.centery - self.hitbox.centery
            if self.effet.devant_seulement and dx * self.sens < 0:
                continue                # derrière lui : les arcs ne vont que devant
            if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1:
                cible.recevoir_degats(self.degats, self)
                self.a_touche = True

    @property
    def ordre_dessin(self):
        return float("-inf") if self.couche == "derriere" else float("inf")

    def dessiner(self, surface):
        if self.fini:
            return
        surface.blit(self.images[self.image], (self.hitbox.centerx - self.ancre[0],
                                               self.hitbox.centery - self.ancre[1]))


class Regard(Entite):
    """Cône de lumière du regard pétrifiant (basilic 3).

    Il part de l'œil du monstre, tourné vers le joueur au moment du lancer,
    et garde cette direction (le monstre ne bouge pas pendant l'attaque).
    Il est dessiné devant tout le monde : c'est une lumière translucide qui
    éclaire le joueur. Pendant les images de coup, la cible dont le centre de
    hitbox est dans le cône est pétrifiée, une seule fois ; tant qu'elle pare
    (dos tourné ou bouclier), on réessaie à chaque image de coup.

    Comme pour les tirs (hitbox au sol, image à hauteur du corps), le cône
    « qui compte » part du centre de la hitbox du monstre, au sol ; le cône
    dessiné part de son œil, juste au-dessus."""
    ordre_dessin = float("inf")
    lie_a_la_source = True     # disparaît si son lanceur meurt (voir Jeu.deplacer_projectiles)

    def __init__(self, source, attaque, images, oeil, angle):
        """images : planche du cône déjà agrandie, vers la droite, sommet au
        CENTRE de chaque image. oeil : point de l'écran où poser le sommet.
        angle : en degrés, 0 = vers la droite, 90 = vers le haut (comme
        pygame.transform.rotate, qui tourne dans le sens inverse des aiguilles
        d'une montre)."""
        super().__init__(source.hitbox.center, 1, 1)
        self.source = source
        self.attaque = attaque
        self.oeil = oeil
        self.angle = angle
        self.temps = 0.0
        self.a_touche = False
        # rotate() renvoie une image plus grande, tournée autour de son
        # centre. Le sommet du cône étant au centre, il suffit de recentrer
        # l'image tournée sur l'œil (voir dessiner). Fait une fois, ici.
        self.images = [pygame.transform.rotate(image, angle) for image in images]

    @property
    def image(self):
        return int(self.temps / self.attaque.duree_image)

    @property
    def fini(self):
        return self.image >= len(self.images)

    def mettre_a_jour(self, dt, etage, cibles):
        self.temps += dt
        if self.fini or self.a_touche or self.image not in self.attaque.images_coup:
            return
        for cible in cibles:
            if self.dans_le_cone(cible.hitbox.center) and cible.petrifier(self.attaque.petrification,
                                                                          self.source):
                self.a_touche = True

    def dans_le_cone(self, point):
        """Vrai si `point` est à moins de `longueur` du sommet (au sol) et à
        moins de `demi_angle` de l'axe du cône.
        L'axe est le vecteur (cos a, -sin a) : moins devant le sinus, car l'axe
        Y de l'écran va vers le BAS. Le produit scalaire (point - sommet) · axe,
        divisé par la distance, donne le cosinus de l'angle entre les deux :
        plus il est grand, plus le point est près de l'axe."""
        dx = point[0] - self.hitbox.centerx
        dy = point[1] - self.hitbox.centery
        distance = math.hypot(dx, dy)
        if distance == 0:
            return True
        if distance > self.attaque.longueur:
            return False
        a = math.radians(self.angle)
        cosinus = (dx * math.cos(a) - dy * math.sin(a)) / distance
        return cosinus >= math.cos(math.radians(self.attaque.demi_angle))

    def dessiner(self, surface):
        if self.fini:
            return
        image = self.images[self.image]
        surface.blit(image, image.get_rect(center=self.oeil))
