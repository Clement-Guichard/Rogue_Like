"""Ricochet électrique du couteau-éclair (tir spécial, touche 6 puis S gardée).

Le couteau-éclair est un tir normal (AttaqueDistance) dont la fonction
quand_touche est `eclair_touche` (voir tirs_speciaux.py) : quand il touche un
premier monstre, il joue son impact (Eclair_Impact) et lance un Ricochet,
rangé avec les projectiles de l'étage : un éclair saute de ce monstre au plus
proche qui n'a pas encore été touché, puis de celui-là au suivant, etc.

Déroulement :
  - au départ : rien de plus (l'impact sur le premier monstre est celui du couteau) ;
  - toutes les INTERVALLE_RICOCHET secondes, un rebond : on demande à
    l'étage le monstre le plus proche du dernier touché, dans un rayon de
    RAYON_RICOCHET px, parmi ceux pas encore touchés et SANS MUR entre les
    deux (Etage.ligne_degagee). S'il y en a un : il prend les dégâts, subit
    l'effet (la paralysie), un arc électrique relie les deux monstres et la
    décharge joue sur lui. Sinon, la chaîne s'arrête ;
  - au plus REBONDS_RICOCHET rebonds.

EXCEPTION à la règle « tout est sprite » (décision de Clément, 02/12) :
l'ARC électrique est dessiné par le code (deux lignes brisées : une épaisse
couleur de magie, une presque blanche fine par-dessus ; couleurs de
l'armure du joueur, COULEURS_ARC), parce que sa longueur et sa
direction changent à chaque fois. Le zigzag est retiré au hasard à chaque
image : l'arc crépite. Il pâlit en DUREES_ARC (4 images). La décharge sur
chaque monstre, elle, reste un sprite (Eclair_Impact).

Comme les colonnes des mages (zone.py), le Ricochet est rangé avec les
projectiles de l'étage : Jeu le fait avancer et le dessine comme eux. Il
lui suffit d'avoir les mêmes attributs et méthodes (source, hitbox, fini,
mettre_a_jour, dessiner).
"""

import math
import random

import pygame

from jeu import sons
from config import (RAYON_RICOCHET, REBONDS_RICOCHET, INTERVALLE_RICOCHET, FORCES_ARC,
                    DUREE_IMAGE_ARC, DUREE_IMAGE_IMPACT_ECLAIR)

# Couleurs de l'arc : celles de la magie de l'armure (règle des attaques
# spéciales ; mêmes couleurs que ses sprites). Pour chaque armure :
# (trait épais, autour ; trait fin, au milieu) = (couleur « moyenne », coeur).
COULEURS_ARC = {
    "normale": ((80, 160, 255), (240, 252, 255)),       # bleu
    "anthracite": ((225, 45, 48), (255, 228, 218)),     # rouge
    "doree": ((236, 180, 46), (255, 248, 225)),         # or
}


def points_zigzag(a, b, graine):
    """Les points de la ligne brisée qui va de a à b.

    On coupe le segment [a, b] en n morceaux égaux, et on écarte chaque
    point intermédiaire d'une distance au hasard, perpendiculairement au
    segment (vers la gauche ou la droite). Plus l'arc est long, plus il a
    de points et plus il peut s'écarter (au plus 9 px).
    graine : même graine = même zigzag. On en change à chaque image pour
    que l'arc crépite."""
    rng = random.Random(graine)
    dx, dy = b[0] - a[0], b[1] - a[1]
    longueur = math.hypot(dx, dy) or 1
    # (nx, ny) : vecteur de longueur 1, perpendiculaire au segment.
    nx, ny = -dy / longueur, dx / longueur
    ecart = min(9, 2 + longueur / 14)
    n = max(4, int(longueur / 12))
    points = [a]
    for i in range(1, n):
        t = i / n                       # de 0 (en a) à 1 (en b)
        e = rng.uniform(-ecart, ecart)
        points.append((a[0] + dx * t + nx * e, a[1] + dy * t + ny * e))
    points.append(b)
    return points


def dessiner_arc(surface, a, b, graine, force, couleurs=COULEURS_ARC["normale"]):
    """Dessine l'arc de a à b sur `surface`. force de 0 à 1 : son opacité.
    couleurs : (trait épais, trait fin), voir COULEURS_ARC.

    pygame.draw ne mélange pas les couleurs transparentes avec le fond :
    on dessine donc sur une petite image transparente (SRCALPHA) de la
    taille de l'arc, puis on la colle (blit) sur la surface, et c'est le
    collage qui fait le mélange."""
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
    """Point visé par l'arc : au milieu du dessin du monstre, au-dessus de
    sa hitbox (qui est au sol, au niveau des pieds)."""
    x, y = monstre.hitbox.center
    return (x, y - monstre.hauteur_tir)


class Ricochet:
    # Dessiné par-dessus tout le monde (voir Jeu.dessiner, ordre_dessin) :
    # un éclair n'est caché par personne.
    ordre_dessin = float("inf")
    lie_a_la_source = False     # continue même si le joueur meurt entre-temps

    def __init__(self, etage, premier, source, degats, impact, depart=None, effet=None,
                 son=(None, 1.0), couleurs=COULEURS_ARC["normale"]):
        """premier : le monstre que le couteau vient de toucher (il a déjà
        pris les dégâts du couteau).
        source : le joueur (pour savoir qui a fait les dégâts).
        degats : dégâts de chaque rebond.
        impact : images de la décharge (Eclair_Impact), déjà à la bonne taille.
        depart : d'où part le premier arc (là où le couteau a touché) ;
        None : du milieu du corps du premier monstre.
        effet : fonction effet(monstre) appelée sur chaque monstre où il
        saute (la paralysie du couteau-éclair), ou None.
        son : (nom du fichier, volume) joué à chaque saut, avec la décharge
        (le son d'impact du couteau-éclair) ; (None, 1.0) : silence.
        couleurs : celles de l'arc (COULEURS_ARC[armure du joueur])."""
        self.etage = etage
        self.source = source
        self.degats = degats
        self.impact = impact
        self.hitbox = pygame.FRect(premier.hitbox)     # sert seulement au tri de Jeu.dessiner
        self.touches = [premier]                       # monstres déjà touchés, dans l'ordre
        self.temps = 0.0                               # s depuis le début du ricochet
        self.prochain = INTERVALLE_RICOCHET            # moment du prochain rebond
        self.termine = False                           # True : plus de rebond à faire
        # Ce qu'il reste à dessiner : (moment, point A, point B, graine) pour
        # les arcs, (moment, point) pour les décharges. Les points sont
        # notés au moment du rebond : l'arc ne suit pas les monstres.
        self.arcs = []
        self.decharges = []     # celle du premier monstre : l'impact du couteau lui-même
        self.depart = depart    # point de départ du PREMIER arc (ensuite : le monstre touché)
        self.effet = effet
        self.son = son
        self.couleurs = couleurs

    def mettre_a_jour(self, dt, etage, cibles):
        """Le temps avance ; à chaque INTERVALLE_RICOCHET, un rebond.
        cibles : ceux qu'il peut toucher (les monstres ; liste vide si le
        joueur est mort : la chaîne s'arrête)."""
        self.temps += dt
        while not self.termine and self.temps >= self.prochain:
            self.rebondir(cibles)
            self.prochain += INTERVALLE_RICOCHET
        # On oublie ce qui a fini de se dessiner.
        duree_arc = len(FORCES_ARC) * DUREE_IMAGE_ARC
        duree_decharge = len(self.impact) * DUREE_IMAGE_IMPACT_ECLAIR
        self.arcs = [arc for arc in self.arcs if self.temps - arc[0] < duree_arc]
        self.decharges = [d for d in self.decharges if self.temps - d[0] < duree_decharge]

    def rebondir(self, cibles):
        """Un saut vers le monstre le plus proche du dernier touché."""
        dernier = self.touches[-1]
        proches = self.etage.monstres_proches(dernier.hitbox.center, RAYON_RICOCHET,
                                              exclus=self.touches)
        # Seulement ceux qu'il peut toucher, et sans mur entre les deux (centres des hitbox, au sol).
        proches = [m for m in proches if m in cibles
                   and self.etage.ligne_degagee(dernier.hitbox.center, m.hitbox.center)]
        if not proches:                                 # personne à portée : la chaîne s'arrête
            self.termine = True
            return
        suivant = proches[0]                            # la liste est triée : le plus proche d'abord
        suivant.recevoir_degats(self.degats, self.source)
        if self.effet:
            self.effet(suivant)
        a, b = centre_du_corps(dernier), centre_du_corps(suivant)
        if len(self.touches) == 1 and self.depart is not None:
            a = self.depart                             # le premier arc part du point d'impact du couteau
        self.arcs.append((self.prochain, a, b, random.randrange(10 ** 6)))
        self.decharges.append((self.prochain, b))
        sons.jouer(*self.son)                           # le son d'impact, à chaque saut
        self.touches.append(suivant)
        if len(self.touches) > REBONDS_RICOCHET:        # premier + 3 rebonds : c'est fini
            self.termine = True

    @property
    def fini(self):
        """Plus de rebond à faire et plus rien à dessiner : Jeu le retire."""
        return self.termine and not self.arcs and not self.decharges

    def dessiner(self, surface):
        for moment, a, b, graine in self.arcs:
            numero = int((self.temps - moment) / DUREE_IMAGE_ARC)
            if 0 <= numero < len(FORCES_ARC):
                # graine + numero : un autre zigzag à chaque image (il crépite)
                dessiner_arc(surface, a, b, graine + numero, FORCES_ARC[numero], self.couleurs)
        for moment, point in self.decharges:
            numero = int((self.temps - moment) / DUREE_IMAGE_IMPACT_ECLAIR)
            if 0 <= numero < len(self.impact):
                image = self.impact[numero]
                surface.blit(image, image.get_rect(center=point))

