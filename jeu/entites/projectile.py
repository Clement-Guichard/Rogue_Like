"""Attaques à distance du joueur et des monstres.

AttaqueDistance   la fiche d'un tir : sprites, portée, vitesse, sons…
Projectile        un tir en vol, créé à partir d'une fiche.

Un projectile file en ligne droite et s'arrête quand il touche une cible, un mur,
ou qu'il a parcouru sa portée. Sa hitbox est au niveau du sol, comme celle des
personnages ; son image est dessinée plus haut, à hauteur du corps du tireur.

Rémanence : une fiche a une liste de sprites. Le premier est la tête, seule partie
qui touche. Les suivants forment sa traînée : chaque position quittée par la tête
est redessinée avec le 2e sprite, puis le 3e, et ainsi de suite jusqu'à disparaître.
"""

import math
from collections import deque
from dataclasses import dataclass
from typing import Callable

import pygame

from config import VITESSE_REFERENCE, VITESSE_TIR, HITBOX_PROJECTILE, DEBUT_ESTOMPE, FONDU_SON_VOL, Son
import sons
from entites.entite import Entite
from images import agrandir, miroir

PAS_SIMULATION = 3          # px, voir trajectoire_touche


def sprites(cle, nombre=1):
    """Clés des sprites d'une attaque, la tête puis la traînée :
    sprites("fantome3", 3) -> ("fantome3", "fantome3_2", "fantome3_3")."""
    return (cle,) + tuple(f"{cle}_{k}" for k in range(2, nombre + 1))


@dataclass(frozen=True)
class AttaqueDistance:
    sprites: tuple                  # clés dans images["projectiles"], voir sprites()
    portee: float                   # px parcourus avant de disparaître
    taille: float = 1               # agrandit l'image et la hitbox
    vitesse: float = VITESSE_TIR    # relative au joueur
    espacement: int = 1             # une position de traînée toutes les `espacement` images
    immobilisation: float = 0       # s pendant lesquelles le tireur reste sur place après le tir
    agrandissement_hitbox: float = 1  # agrandit la hitbox seule, pas l'image
    poids: float = 1                # monstres : probabilité relative d'être choisie
    degats: int = 0                 # ajoutés à ceux du tireur
    orientable: bool = True         # False : l'image ne pivote pas (flammes toujours debout)

    # Sprites propres à certaines directions, dessinés vers la droite.
    # Vides : on fait pivoter `sprites`.
    sprites_diag_haut: tuple = ()
    sprites_diag_bas: tuple = ()    # vide : sprites_diag_haut tournés de 90°
    sprites_haut: tuple = ()
    sprites_bas: tuple = ()

    # 0 : l'animation est jouée une fois sur la course. Sinon, durée (s) d'une image
    # d'une animation en boucle, où toute la traînée montre la même image.
    duree_boucle: float = 0

    # Animation du tireur avant le départ (AttaqueContact sans coup), ou None.
    # visee : s après son début où il vise une dernière fois.
    lancer: object = None
    visee: float | None = None

    # Animation jouée sur la cible touchée
    impact: str | None = None
    duree_impact: float = 0.05      # s par image

    # Distance (px du dessin) entre l'avant de l'image et le centre de la hitbox :
    # une image longue est ainsi reculée derrière sa pointe. None : image centrée.
    decalage: float | None = None

    # Sons. couper_son : le son du vol est coupé, en fondu_son ms, quand le
    # projectile touche une cible ou un mur.
    son: Son | None = None
    couper_son: bool = False
    fondu_son: int = FONDU_SON_VOL
    son_impact: Son | None = None

    # quand_touche(projectile, cible, étage) : effet supplémentaire sur la cible
    quand_touche: Callable | None = None

    # Attaque lancée à la place quand le tir est vertical (AttaqueDistance ou AttaqueZone), ou None
    en_verticale: object = None

    def hitbox(self):
        """(largeur, hauteur) de la hitbox du projectile."""
        return tuple(round(c * self.taille * self.agrandissement_hitbox)
                     for c in HITBOX_PROJECTILE)

    def hitbox_murs(self):
        """(largeur, hauteur) testée contre les murs : sans agrandissement_hitbox,
        qui ne sert qu'à toucher plus facilement. Sinon, un couteau lancé le long
        d'un mur s'arrêterait dès sa première image."""
        return tuple(round(c * self.taille) for c in HITBOX_PROJECTILE)

    def variante(self, direction):
        """Clé des images à utiliser pour un tir dans `direction` : celles de cette
        direction si l'attaque en a, sinon "droit".
        On compare à 0,1 et non à 0, car rotate() laisse des arrondis."""
        vers_haut = direction.y < 0
        if abs(direction.x) > 0.1 and abs(direction.y) > 0.1:
            if self.sprites_diag_haut:
                return "diag_haut" if vers_haut else "diag_bas"
        elif abs(direction.x) <= 0.1:
            if vers_haut and self.sprites_haut:
                return "haut"
            if not vers_haut and self.sprites_bas:
                return "bas"
        return "droit"

    def preparer_images(self, images):
        """Les images de l'attaque agrandies selon sa taille : {variante: planches},
        où une planche est une liste d'images. Appelée une seule fois, à la
        création du tireur."""
        def planches(cles):
            return [[agrandir(image, self.taille) for image in images["projectiles"][cle]]
                    for cle in cles]
        variantes = {"droit": planches(self.sprites)}
        for nom, cles in (("diag_haut", self.sprites_diag_haut), ("diag_bas", self.sprites_diag_bas),
                          ("haut", self.sprites_haut), ("bas", self.sprites_bas)):
            if cles:
                variantes[nom] = planches(cles)
        if "diag_haut" in variantes and "diag_bas" not in variantes:
            variantes["diag_bas"] = [[pygame.transform.rotate(image, -90) for image in planche]
                                     for planche in variantes["diag_haut"]]
        if self.impact:
            # L'impact n'est jamais tourné : il est vu de face.
            variantes["impact"] = [agrandir(image, self.taille)
                                   for image in images["projectiles"][self.impact]]
        return variantes


def orienter(images, direction, tourner=True):
    """Images du projectile tournées dans `direction`. Les dessins regardent vers
    la droite : pour aller à gauche, on les retourne en miroir avant de les faire
    pivoter, sinon ils auraient la tête en bas. tourner=False : miroir seulement."""
    vers_gauche = direction.x < -0.1    # pas 0 : un tir vertical n'est jamais retourné
    angle = math.degrees(math.atan2(-direction.y, abs(direction.x)))
    if vers_gauche:
        images = miroir(images)
        angle = -angle          # le miroir inverse le sens de rotation
    if not tourner:
        return images
    return [pygame.transform.rotate(image, angle) for image in images]


def trajectoire_touche(depart, direction, attaque, cible, etage):
    """Vrai si un projectile de l'`attaque`, tiré de `depart` dans `direction`,
    toucherait la hitbox de `cible` avant un mur et avant la fin de sa portée.

    On simule le vol en avançant sa hitbox de PAS_SIMULATION px à la fois."""
    zone = pygame.FRect(0, 0, *attaque.hitbox())
    zone_murs = pygame.FRect(0, 0, *attaque.hitbox_murs())
    pas = direction.normalize() * PAS_SIMULATION
    position = pygame.Vector2(depart)
    for _ in range(int(attaque.portee // PAS_SIMULATION) + 1):
        zone.center = zone_murs.center = position
        if zone.colliderect(cible.hitbox):
            return True
        if etage.murs_autour(zone_murs, lave=False):
            return False
        position += pas
    return False


def distance_au_bord(direction, demi_corps):
    """Distance entre le centre du tireur et le bord de son dessin, en suivant
    `direction` (vecteur de longueur 1). Le dessin est un rectangle de demi-côtés
    (dl, dh) : on en sort par le premier bord atteint."""
    dl, dh = demi_corps
    vers_cote = dl / abs(direction.x) if direction.x else math.inf
    vers_haut_bas = dh / abs(direction.y) if direction.y else math.inf
    return min(vers_cote, vers_haut_bas)


class Projectile(Entite):
    def __init__(self, source, direction, attaque, images, degats, hauteur, demi_corps=(0, 0),
                 impact=()):
        """source : le personnage qui tire.
        images : ses planches (tête puis traînée), à la bonne taille, vers la droite.
        hauteur : px entre la hitbox et l'image, dessinée au-dessus.
        demi_corps : demi-dimensions du dessin du tireur (voir distance_au_bord).
        impact : images de l'animation d'impact."""
        super().__init__(source.hitbox.center, *attaque.hitbox(), attaque.vitesse)
        self.source = source
        self.direction = direction.normalize()
        self.planches = [orienter(planche, self.direction, attaque.orientable) for planche in images]
        self.degats = degats
        self.quand_touche = attaque.quand_touche
        self.impact = impact
        self.duree_impact = attaque.duree_impact
        self.point_impact = None    # où il a touché, voir toucher
        self.son_impact = attaque.son_impact
        self.son_vol = None         # (canal, son) à couper quand il s'arrête, donné par Personnage.tirer
        self.fondu_son = attaque.fondu_son
        self.temps_impact = 0.0     # s depuis qu'il a touché
        self.portee = attaque.portee
        self.zone_murs = pygame.FRect(0, 0, *attaque.hitbox_murs())
        self.hauteur = hauteur
        self.parcouru = 0.0         # px
        self.cache = distance_au_bord(self.direction, demi_corps)   # px parcourus sans être visible
        self.en_vol = True          # False : la tête a touché quelque chose ou fini sa course
        # Traînée : états passés de la tête, du plus récent au plus ancien.
        # Quand la deque est pleine, le plus ancien disparaît.
        self.traine = deque(maxlen=len(self.planches) - 1)
        self.espacement = attaque.espacement
        self.images_jouees = 0      # images du jeu depuis le tir
        self.duree_boucle = attaque.duree_boucle
        # Recul de l'image derrière la hitbox (voir AttaqueDistance.decalage)
        largeur = images[0][0].get_width() if images and images[0] else 0
        self.recul = (0.0 if attaque.decalage is None
                      else largeur / 2 - attaque.decalage * attaque.taille)
        self.age = 0.0              # s depuis le tir

    @property
    def fini(self):
        """Vrai quand il n'y a plus rien à dessiner : ni tête, ni traînée, ni impact."""
        return not self.en_vol and not any(self.traine) and not self.impact_en_cours()

    @property
    def ordre_dessin(self):
        """Clé de tri du dessin : le bas de la hitbox, sauf pendant l'impact,
        dessiné par-dessus tout le monde."""
        return float("inf") if self.impact_en_cours() else self.hitbox.bottom

    def impact_en_cours(self):
        """Vrai tant que l'animation d'impact se joue."""
        return (self.point_impact is not None
                and self.temps_impact < len(self.impact) * self.duree_impact)

    def progression(self):
        """Part de la portée déjà parcourue, de 0 à 1."""
        return min(1.0, self.parcouru / self.portee)

    def visible(self):
        """La tête n'est dessinée qu'une fois sortie du corps du tireur."""
        return self.parcouru >= self.cache

    def etat_tete(self):
        """(position de l'image, numéro dans l'animation, opacité) de la tête, pour
        la dessiner maintenant puis dans la traînée. Elle devient transparente à
        partir de DEBUT_ESTOMPE de la portée."""
        progression = self.progression()
        numero = self.image_animation()
        opacite = 255
        if progression > DEBUT_ESTOMPE:
            opacite = round(255 * (1 - progression) / (1 - DEBUT_ESTOMPE))
        position = (self.hitbox.centerx - self.direction.x * self.recul,
                    self.hitbox.centery - self.hauteur - self.direction.y * self.recul)
        return position, numero, opacite

    def image_animation(self):
        """Numéro de l'image à montrer : selon le temps pour une animation en
        boucle, sinon selon la distance parcourue."""
        nombre = len(self.planches[0])
        if self.duree_boucle:
            return int(self.age / self.duree_boucle) % nombre
        return min(int(self.progression() * nombre), nombre - 1)

    def mettre_a_jour(self, dt, etage, cibles):
        """La traînée vieillit, puis la tête avance et vérifie si elle touche une
        des `cibles` ou un mur."""
        enregistrer = self.images_jouees % self.espacement == 0
        self.images_jouees += 1
        self.age += dt
        if not self.en_vol:
            self.temps_impact += dt
            # Plus de tête : la traînée s'efface cran après cran.
            if enregistrer:
                self.traine.appendleft(None)
            return
        if enregistrer:
            # None : la tête était encore cachée dans le corps du tireur.
            self.traine.appendleft(self.etat_tete() if self.visible() else None)

        deplacement = self.direction * self.vitesse * VITESSE_REFERENCE * dt
        self.hitbox.center = pygame.Vector2(self.hitbox.center) + deplacement
        self.parcouru += deplacement.length()

        for cible in cibles:
            if self.hitbox.colliderect(cible.hitbox):
                # La source est le projectile : le bouclier regarde d'où il arrive.
                cible.recevoir_degats(self.degats, self)
                self.toucher(cible, etage)
                return
        self.zone_murs.center = self.hitbox.center
        if etage.murs_autour(self.zone_murs, lave=False):
            self.en_vol = False
            self.couper_son_vol()
            sons.jouer(self.son_impact, self.source.poids_son())
        elif self.parcouru >= self.portee:
            self.en_vol = False

    def couper_son_vol(self):
        """Coupe en fondu le son du vol, s'il doit l'être."""
        if self.son_vol:
            sons.arreter(*self.son_vol, self.fondu_son)
            self.son_vol = None

    def toucher(self, cible, etage):
        """La tête a touché `cible`, qui a déjà pris les dégâts : elle s'arrête et
        l'animation d'impact commence."""
        self.en_vol = False
        # Le point touché par la hitbox, et non le centre de l'image, qui peut être reculé.
        self.point_impact = (self.hitbox.centerx, self.hitbox.centery - self.hauteur)
        self.couper_son_vol()
        sons.jouer(self.son_impact)
        if self.quand_touche:
            self.quand_touche(self, cible, etage)

    def dessiner(self, surface):
        """La traînée d'abord, du plus ancien au plus récent, puis la tête et l'impact."""
        for k, etat in reversed(list(enumerate(self.traine))):
            if etat is not None:
                if self.duree_boucle:
                    # En boucle : tous les segments montrent l'image du moment.
                    position, _, opacite = etat
                    etat = (position, self.image_animation(), opacite)
                self.dessiner_image(surface, self.planches[k + 1], *etat)
        if self.en_vol and self.visible():
            self.dessiner_image(surface, self.planches[0], *self.etat_tete())
        if self.impact_en_cours():
            image = self.impact[int(self.temps_impact / self.duree_impact)]
            surface.blit(image, image.get_rect(center=self.point_impact))

    @staticmethod
    def dessiner_image(surface, planche, position, numero, opacite):
        image = planche[numero]
        image.set_alpha(opacite)
        surface.blit(image, image.get_rect(center=position))
