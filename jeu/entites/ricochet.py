"""Ricochet électrique du couteau-éclair.

Quand le couteau touche un premier monstre (voir eclair_touche, tirs_speciaux.py),
un éclair saute de ce monstre au plus proche pas encore touché, puis au suivant :
un saut toutes les INTERVALLE_RICOCHET s, à RAYON_RICOCHET px au plus et sans mur
entre les deux, REBONDS_RICOCHET fois au maximum. Chaque monstre atteint subit les
dégâts et la paralysie.

L'arc est dessiné par le code et non avec un sprite, car sa longueur et sa direction
changent à chaque saut. Son zigzag est retiré au hasard à chaque image : il crépite.

Un Ricochet est rangé avec les projectiles de l'étage, dont il a les attributs et les
méthodes utiles à Jeu (source, hitbox, fini, mettre_a_jour, dessiner).
"""

import math
import random

import pygame

import sons
from config import (RAYON_RICOCHET, REBONDS_RICOCHET, INTERVALLE_RICOCHET, FORCES_ARC,
                    DUREE_IMAGE_ARC, DUREE_IMAGE_IMPACT_ECLAIR)

# Couleurs de l'arc selon l'armure du joueur : (trait épais, trait fin par-dessus)
COULEURS_ARC = {
    "normale": ((80, 160, 255), (240, 252, 255)),
    "anthracite": ((225, 45, 48), (255, 228, 218)),
    "doree": ((236, 180, 46), (255, 248, 225)),
}


def points_zigzag(a, b, graine):
    """Les points de la ligne brisée qui va de a à b : le segment est coupé en n
    morceaux, et chaque point intermédiaire est écarté au hasard, perpendiculairement
    au segment. Une même graine donne le même zigzag."""
    rng = random.Random(graine)
    dx, dy = b[0] - a[0], b[1] - a[1]
    longueur = math.hypot(dx, dy) or 1
    # (nx, ny) : vecteur de longueur 1, perpendiculaire au segment
    nx, ny = -dy / longueur, dx / longueur
    ecart = min(9, 2 + longueur / 14)
    n = max(4, int(longueur / 12))
    points = [a]
    for i in range(1, n):
        t = i / n
        e = rng.uniform(-ecart, ecart)
        points.append((a[0] + dx * t + nx * e, a[1] + dy * t + ny * e))
    points.append(b)
    return points


def dessiner_arc(surface, a, b, graine, force, couleurs=COULEURS_ARC["normale"]):
    """Dessine l'arc de a à b. force : son opacité, de 0 à 1.

    pygame.draw ne gère pas la transparence : on dessine sur un calque transparent
    de la taille de l'arc, puis on colle ce calque sur `surface`."""
    points = points_zigzag(a, b, graine)
    marge = 12
    gauche = min(x for x, _ in points) - marge
    haut = min(y for _, y in points) - marge
    largeur = max(x for x, _ in points) - gauche + marge
    hauteur = max(y for _, y in points) - haut + marge
    calque = pygame.Surface((int(largeur) + 1, int(hauteur) + 1), pygame.SRCALPHA)
    locaux = [(x - gauche, y - haut) for x, y in points]
    epais, fin = couleurs
    pygame.draw.lines(calque, epais + (round(160 * force),), False, locaux, 3)
    pygame.draw.lines(calque, fin + (round(255 * force),), False, locaux, 1)
    surface.blit(calque, (round(gauche), round(haut)))


def centre_du_corps(monstre):
    """Point visé par l'arc : le milieu du dessin du monstre (sa hitbox est aux pieds)."""
    x, y = monstre.hitbox.center
    return (x, y - monstre.hauteur_tir)


class Ricochet:
    ordre_dessin = float("inf")     # dessiné par-dessus tout le monde
    lie_a_la_source = False         # si le joueur meurt, il ne saute plus mais finit de s'afficher

    def __init__(self, etage, premier, source, degats, impact, depart=None, effet=None,
                 son=None, couleurs=COULEURS_ARC["normale"]):
        """premier : le monstre que le couteau vient de toucher.
        source : le joueur.
        impact : images de la décharge jouée sur chaque monstre atteint.
        depart : point de départ du premier arc (par défaut, le milieu de `premier`).
        effet : effet(monstre), appelé à chaque saut.
        son : joué à chaque saut."""
        self.etage = etage
        self.source = source
        self.degats = degats
        self.impact = impact
        self.hitbox = pygame.FRect(premier.hitbox)
        self.touches = [premier]            # monstres déjà touchés, dans l'ordre
        self.temps = 0.0                    # s depuis le début du ricochet
        self.prochain = INTERVALLE_RICOCHET # moment du prochain saut
        self.termine = False                # True : plus de saut à faire
        # À dessiner : (moment, point A, point B, graine) pour les arcs, (moment, point) pour
        # les décharges. Les points sont fixes : l'arc ne suit pas les monstres.
        self.arcs = []
        self.decharges = []
        self.depart = depart
        self.effet = effet
        self.son = son
        self.couleurs = couleurs

    def mettre_a_jour(self, dt, etage, cibles):
        """Fait avancer le temps, saute si c'est le moment, et oublie les arcs et les
        décharges qui ont fini de se dessiner."""
        self.temps += dt
        while not self.termine and self.temps >= self.prochain:
            self.rebondir(cibles)
            self.prochain += INTERVALLE_RICOCHET
        duree_arc = len(FORCES_ARC) * DUREE_IMAGE_ARC
        duree_decharge = len(self.impact) * DUREE_IMAGE_IMPACT_ECLAIR
        self.arcs = [arc for arc in self.arcs if self.temps - arc[0] < duree_arc]
        self.decharges = [d for d in self.decharges if self.temps - d[0] < duree_decharge]

    def rebondir(self, cibles):
        """Un saut vers le monstre le plus proche du dernier touché, parmi `cibles`."""
        dernier = self.touches[-1]
        proches = self.etage.monstres_proches(dernier.hitbox.center, RAYON_RICOCHET,
                                              exclus=self.touches)
        proches = [m for m in proches if m in cibles
                   and self.etage.ligne_degagee(dernier.hitbox.center, m.hitbox.center)]
        if not proches:
            self.termine = True
            return
        suivant = proches[0]        # la liste est triée par distance
        suivant.recevoir_degats(self.degats, self.source)
        if self.effet:
            self.effet(suivant)
        a, b = centre_du_corps(dernier), centre_du_corps(suivant)
        if len(self.touches) == 1 and self.depart is not None:
            a = self.depart
        self.arcs.append((self.prochain, a, b, random.randrange(10 ** 6)))
        self.decharges.append((self.prochain, b))
        sons.jouer(self.son)
        self.touches.append(suivant)
        if len(self.touches) > REBONDS_RICOCHET:
            self.termine = True

    @property
    def fini(self):
        """Plus de saut à faire et plus rien à dessiner."""
        return self.termine and not self.arcs and not self.decharges

    def dessiner(self, surface):
        for moment, a, b, graine in self.arcs:
            numero = int((self.temps - moment) / DUREE_IMAGE_ARC)
            if 0 <= numero < len(FORCES_ARC):
                dessiner_arc(surface, a, b, graine + numero, FORCES_ARC[numero], self.couleurs)
        for moment, point in self.decharges:
            numero = int((self.temps - moment) / DUREE_IMAGE_IMPACT_ECLAIR)
            if 0 <= numero < len(self.impact):
                image = self.impact[numero]
                surface.blit(image, image.get_rect(center=point))

