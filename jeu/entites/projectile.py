"""Attaques à distance (des monstres, et plus tard du joueur).

AttaqueDistance   la DESCRIPTION d'une attaque à distance : liste de sprites,
                  portée, taille, vitesse. Une seule par sorte d'attaque, partagée
                  par tous ceux qui l'utilisent (comme une fiche).
Projectile        un tir EN VOL : il naît d'une AttaqueDistance à chaque tir.

Un projectile part du centre de la hitbox de celui qui tire et file en
ligne droite dans une des 8 directions (horizontale, verticale, diagonale).
Il disparaît quand il :
  - touche une de ses cibles (il lui fait ses dégâts),
  - touche un mur,
  - a parcouru sa portée (il s'estompe à la fin de sa course).

Comme pour les personnages, sa hitbox est au niveau du SOL (le plan des
pieds) : c'est elle qui touche les murs et les hitbox des cibles. L'image,
elle, est dessinée plus haut (`hauteur`), à hauteur du corps de celui qui
tire : on a l'impression qu'il vole, alors qu'en réalité c'est son
« ombre » au sol qui sert aux collisions.

Rémanence : une attaque a une LISTE de sprites. Le premier est la « tête »
du projectile (la seule partie qui a une hitbox et fait des dégâts). À
chaque image du jeu, la tête avance, et l'endroit qu'elle quitte est
redessiné avec le sprite suivant de la liste ; une image plus tard, avec
le suivant encore, et ainsi de suite. Arrivée au bout de la liste, l'image
disparaît. On obtient une traînée derrière la tête. Avec un seul sprite
dans la liste, il n'y a pas de traînée.
L'attribut `espacement` de l'attaque permet de n'enregistrer la position
de la tête qu'une image sur N : les images de la traînée sont plus
écartées et restent N fois plus longtemps, la rémanence est plus longue.
"""

import math
from collections import deque
from dataclasses import dataclass
from typing import Callable

import pygame

from config import VITESSE_REFERENCE, VITESSE_TIR, HITBOX_PROJECTILE, DEBUT_ESTOMPE
from jeu.entites.entite import Entite
from jeu.images import agrandir, miroir

PAS_SIMULATION = 3          # px : pas de la simulation de trajectoire (voir trajectoire_touche)


def sprites(cle, nombre=1):
    """Clés de la liste de sprites d'une attaque : la tête, puis les images
    de rémanence. sprites("fantome3", 3) -> ("fantome3", "fantome3_2",
    "fantome3_3") ; sprites("slime1") -> ("slime1",).
    On renvoie un tuple (une liste qu'on ne peut plus modifier) : il doit
    l'être, puisque AttaqueDistance est figée."""
    return (cle,) + tuple(f"{cle}_{k}" for k in range(2, nombre + 1))


# @dataclass écrit pour nous le constructeur __init__ à partir de la liste
# des attributs ci-dessous : AttaqueDistance(sprites("feu"), portee=450, taille=5).
# Un attribut avec une valeur (taille = 1) est facultatif : c'est sa valeur
# par défaut. frozen=True interdit de modifier l'objet une fois créé : il
# est partagé par tous les monstres d'une espèce, aucun ne doit pouvoir le
# changer pour les autres par erreur.
@dataclass(frozen=True)
class AttaqueDistance:
    sprites: tuple                  # clés de ses animations dans images["projectiles"] :
                                    # la tête, puis les images de rémanence (voir sprites())
    portee: float                   # px parcourus avant de disparaître
    taille: float = 1               # 1 = taille naturelle ; 5 = image et hitbox 5 fois plus grandes
    vitesse: float = VITESSE_TIR    # relative au joueur
    espacement: int = 1             # rémanence : position enregistrée une image du jeu sur `espacement`
    immobilisation: float = 0       # s pendant lesquelles le tireur reste sur place après avoir tiré
    agrandissement_hitbox: float = 1  # multiplie la hitbox SEULE (pas l'image) : 2 = deux fois plus large et haute
    poids: float = 1                # chance relative d'être choisie parmi les tirs possibles (voir Monstre.attaquer)
    degats: int = 0                 # dégâts du tir (monstres : + leurs dégâts propres ; le joueur passe les siens)
    orientable: bool = True         # False : l'image ne pivote pas avec la direction (flammes toujours debout)
    # Sprites propres à certaines directions (vides : on garde `sprites`).
    # Dessinés pour aller vers la DROITE ; vers la gauche, le jeu les
    # retourne en miroir (voir orienter). Haut et bas ne sont jamais
    # retournés.
    sprites_diag_haut: tuple = ()   # diagonale montante « / »
    sprites_diag_bas: tuple = ()    # diagonale descendante « \ » ; vide = la montante
                                    # tournée de 90° (voir preparer_images)
    sprites_haut: tuple = ()        # tout droit vers le haut
    sprites_bas: tuple = ()         # tout droit vers le bas
    # Animation en boucle : si > 0, durée (s) de chaque image ; l'animation
    # tourne en boucle pendant tout le vol, et TOUTE la traînée montre la
    # même image au même instant (l'onde du minotaure : ses rides doivent
    # se raccorder d'un segment à l'autre). 0 : l'animation est jouée une
    # fois sur la course, chaque segment garde l'image de son passage.
    duree_boucle: float = 0
    # Animation jouée par le tireur avant que le projectile parte (une
    # AttaqueContact sans coup : les yeux du fantôme 3 qui se chargent), ou
    # None : il part tout de suite. visee : s après le début de cette animation
    # où il vise une dernière fois (None : la direction choisie au début).
    lancer: object = None
    visee: float | None = None
    impact: str | None = None       # sprite joué là où il touche (pas encore branché)
    effet: Callable | None = None   # fonction effet(tireur, cible) quand il touche (aucune pour l'instant)
    # Attaque tirée à la place quand le tir est vertical (None : aucune).
    # Le dragon : sa traînée n'a pas de version verticale, il lance alors
    # une boule de feu. (Entre guillemets : la classe n'est pas encore
    # finie d'écrire à cet endroit, Python lira le nom plus tard.)
    en_verticale: "AttaqueDistance | None" = None

    def hitbox(self):
        """(largeur, hauteur) de la hitbox du projectile, selon sa taille
        (qui agrandit aussi l'image) et son agrandissement_hitbox (qui
        n'agrandit qu'elle)."""
        return tuple(round(c * self.taille * self.agrandissement_hitbox)
                     for c in HITBOX_PROJECTILE)

    def hitbox_murs(self):
        """(largeur, hauteur) de la zone qui sert à savoir si le projectile
        touche un MUR : la hitbox normale, mais SANS agrandissement_hitbox.

        L'agrandissement sert à toucher plus facilement les monstres (le
        couteau du joueur : 24 × 24 au lieu de 12 × 12). Contre les murs, il
        était gênant : la zone était plus grande que la hitbox du joueur
        (20 × 12). En longeant un mur, le couteau touchait la marge du mur
        dès sa première image, avant même de sortir du dessin du chevalier :
        il disparaissait sans avoir jamais été visible."""
        return tuple(round(c * self.taille) for c in HITBOX_PROJECTILE)

    def variante(self, direction):
        """Quelles images pour un tir dans `direction` : "diag_haut",
        "diag_bas", "haut" ou "bas" si l'attaque a des sprites pour cette
        direction, sinon "droit" (les sprites normaux).
        On compare à 0,1 plutôt qu'à 0 : une direction calculée avec
        rotate() peut avoir un x ou un y minuscule (1e-16) au lieu de 0.
        Rappel : y < 0 = vers le HAUT de l'écran (l'axe Y descend)."""
        vers_haut = direction.y < 0
        if abs(direction.x) > 0.1 and abs(direction.y) > 0.1:          # diagonale
            if self.sprites_diag_haut:
                return "diag_haut" if vers_haut else "diag_bas"
        elif abs(direction.x) <= 0.1:                                    # verticale
            if vers_haut and self.sprites_haut:
                return "haut"
            if not vers_haut and self.sprites_bas:
                return "bas"
        return "droit"

    def preparer_images(self, images):
        """Les images de l'attaque, agrandies selon sa taille, pour chaque
        variante : {"droit": planches} et, si elle a des sprites de
        diagonale, "diag_haut" (le dessin tel quel, « / ») et "diag_bas" (le
        même tourné de 90° dans le sens des aiguilles d'une montre, « \\ » ;
        rotate(-90) : un angle négatif tourne dans ce sens-là, et un quart de
        tour est exact au pixel près). Une planche = une liste d'images.
        À faire une fois (à la création du tireur), pas à chaque tir."""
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
        return variantes


def orienter(images, direction, tourner=True):
    """Images du projectile tournées dans `direction`.
    Avec tourner=False (flammes du dragon), on ne fait que le miroir pour
    aller à gauche : une flamme doit rester debout, quel que soit l'axe.

    Les dessins du pack regardent vers la droite. Pour aller à gauche, on
    les retourne d'abord comme dans un miroir (sinon, tourné de 180°, le
    dessin aurait la tête en bas), puis on les fait pivoter de l'angle
    voulu. rotate() tourne dans le sens inverse des aiguilles d'une montre,
    et l'axe Y de l'écran va vers le BAS : d'où le signe moins devant dy.
    """
    vers_gauche = direction.x < -0.1    # pas 0 : un tir vertical n'est jamais retourné
    angle = math.degrees(math.atan2(-direction.y, abs(direction.x)))
    if vers_gauche:
        images = miroir(images)
        angle = -angle          # retourné, il faut tourner dans l'autre sens
    if not tourner:
        return images
    return [pygame.transform.rotate(image, angle) for image in images]


def trajectoire_touche(depart, direction, attaque, cible, etage):
    """Vrai si un projectile de l'`attaque` tiré de `depart` dans `direction`
    toucherait la hitbox de `cible` avant un mur et avant la fin de sa portée.

    On « rejoue » le vol à l'avance : on avance une hitbox de projectile
    de PAS_SIMULATION pixels à la fois, et on regarde ce qu'elle touche en
    premier. Ça répond à deux questions d'un coup : le joueur est-il bien
    dans l'axe ? Un mur est-il entre les deux ?
    """
    zone = pygame.FRect(0, 0, *attaque.hitbox())
    zone_murs = pygame.FRect(0, 0, *attaque.hitbox_murs())    # comme en vol (voir Projectile)
    pas = direction.normalize() * PAS_SIMULATION
    position = pygame.Vector2(depart)
    for _ in range(int(attaque.portee // PAS_SIMULATION) + 1):
        zone.center = zone_murs.center = position
        if zone.colliderect(cible.hitbox):
            return True
        if etage.murs_autour(zone_murs, lave=False):     # la lave ne l'arrête pas
            return False
        position += pas
    return False


def distance_au_bord(direction, demi_corps):
    """Distance entre le centre du tireur et le bord de son dessin, en
    suivant `direction` (vecteur de longueur 1).

    Le dessin est un rectangle de demi-côtés (dl, dh). En partant du centre,
    on atteint le bord gauche ou droit après dl / |dx|, le bord haut ou bas
    après dh / |dy| ; on sort par celui qu'on atteint en PREMIER (min).
    À l'horizontale, dy = 0 : on ne touchera jamais le haut ni le bas, d'où
    l'infini (math.inf) pour ne pas diviser par zéro.
    Ex. slime de 56 × 30 px : à droite 28 px, en haut 15 px, en diagonale 21 px.
    """
    dl, dh = demi_corps
    vers_cote = dl / abs(direction.x) if direction.x else math.inf
    vers_haut_bas = dh / abs(direction.y) if direction.y else math.inf
    return min(vers_cote, vers_haut_bas)


class Projectile(Entite):
    def __init__(self, source, direction, attaque, images, degats, hauteur, demi_corps=(0, 0)):
        """source : le personnage qui tire (sert au bouclier du joueur, qui
        ne protège que de face, et à savoir qui le projectile peut toucher).
        attaque : l'AttaqueDistance qui le décrit (portée, taille, vitesse).
        images : ses planches (tête puis rémanence), déjà à la bonne taille,
        tournées vers la droite.
        hauteur : de combien de pixels l'image est dessinée au-dessus de la hitbox.
        demi_corps : demi-largeur et demi-hauteur du dessin du tireur (voir distance_au_bord)."""
        super().__init__(source.hitbox.center, *attaque.hitbox(), attaque.vitesse)
        self.source = source
        self.direction = direction.normalize()
        self.planches = [orienter(planche, self.direction, attaque.orientable) for planche in images]
        self.degats = degats
        self.effet = attaque.effet
        self.portee = attaque.portee
        # Zone testée contre les murs : plus petite que la hitbox si
        # l'attaque a un agrandissement_hitbox (voir AttaqueDistance.hitbox_murs).
        self.zone_murs = pygame.FRect(0, 0, *attaque.hitbox_murs())
        self.hauteur = hauteur
        self.parcouru = 0.0         # distance déjà parcourue, en pixels
        self.cache = distance_au_bord(self.direction, demi_corps)   # px parcourus invisible
        self.en_vol = True          # False : la tête a touché quelque chose ou fini sa course
        # Traînée : ce qu'était la tête aux images précédentes, du plus récent
        # au plus ancien. traine[0] sera dessiné avec le 2e sprite de la liste,
        # traine[1] avec le 3e, etc. Une deque (« file à deux bouts ») avec
        # maxlen oublie toute seule l'élément le plus ancien quand elle est
        # pleine : c'est exactement « au bout de la liste, l'image disparaît ».
        self.traine = deque(maxlen=len(self.planches) - 1)
        self.espacement = attaque.espacement
        self.images_jouees = 0      # images du jeu depuis le tir (pour l'espacement)
        self.duree_boucle = attaque.duree_boucle
        self.age = 0.0              # secondes depuis le tir (pour l'animation en boucle)

    @property
    def fini(self):
        """Vrai quand il n'y a plus rien à dessiner : la tête n'est plus en
        vol et toute la traînée s'est effacée. Jeu le retire alors de l'étage."""
        return not self.en_vol and not any(self.traine)

    def progression(self):
        """Part de la portée déjà parcourue : de 0 (départ) à 1 (fin)."""
        return min(1.0, self.parcouru / self.portee)

    def visible(self):
        """La tête n'est dessinée qu'une fois sortie du corps du tireur."""
        return self.parcouru >= self.cache

    def etat_tete(self):
        """Ce qu'il faut pour dessiner la tête maintenant, et plus tard sa
        rémanence : (position de l'image, numéro dans l'animation, opacité).

        L'animation est jouée UNE fois sur toute la course : l'image dépend
        de la distance parcourue, pas du temps (l'acide se disperse, l'orbe
        s'assombrit à la fin). À partir de DEBUT_ESTOMPE de la portée,
        l'image devient de plus en plus transparente : elle « s'estompe »."""
        progression = self.progression()
        numero = self.image_animation()
        opacite = 255
        if progression > DEBUT_ESTOMPE:
            # Opacité de 255 (opaque) à 0 (invisible) entre DEBUT_ESTOMPE et 1.
            opacite = round(255 * (1 - progression) / (1 - DEBUT_ESTOMPE))
        position = (self.hitbox.centerx, self.hitbox.centery - self.hauteur)
        return position, numero, opacite

    def image_animation(self):
        """Numéro de l'image à montrer. En boucle (duree_boucle > 0) : selon
        le temps écoulé, et % (modulo) fait revenir à la première image après
        la dernière. Sinon : selon la distance parcourue, joué une seule fois."""
        nombre = len(self.planches[0])
        if self.duree_boucle:
            return int(self.age / self.duree_boucle) % nombre
        return min(int(self.progression() * nombre), nombre - 1)

    def mettre_a_jour(self, dt, etage, cibles):
        """La traînée vieillit d'un cran, puis la tête avance et vérifie si
        elle touche une cible ou un mur.
        cibles : les personnages qu'il peut blesser (le joueur pour un
        projectile de monstre, les monstres pour un projectile du joueur).
        Seule la tête a une hitbox : la rémanence ne blesse personne."""
        # La traînée n'avance qu'une image du jeu sur `espacement` : % (modulo)
        # vaut 0 à l'image 0, puis à `espacement`, 2 × `espacement`…
        enregistrer = self.images_jouees % self.espacement == 0
        self.images_jouees += 1
        self.age += dt
        if not self.en_vol:
            # Plus de tête : on pousse du vide, et la traînée s'efface cran
            # après cran (appendleft ajoute au début, le dernier tombe).
            if enregistrer:
                self.traine.appendleft(None)
            return
        if enregistrer:
            # Là où était la tête ; None si elle était encore cachée dans le
            # corps du tireur (rien à dessiner à cet endroit).
            self.traine.appendleft(self.etat_tete() if self.visible() else None)

        deplacement = self.direction * self.vitesse * VITESSE_REFERENCE * dt
        self.hitbox.center = pygame.Vector2(self.hitbox.center) + deplacement
        self.parcouru += deplacement.length()

        for cible in cibles:
            if self.hitbox.colliderect(cible.hitbox):
                # self (et pas self.source) : le bouclier regarde d'où arrive
                # le PROJECTILE. Un tir venant de face est bloqué.
                cible.recevoir_degats(self.degats, self)
                if self.effet:
                    self.effet(self.source, cible)
                self.en_vol = False
                return
        # La zone des murs suit le centre de la hitbox.
        self.zone_murs.center = self.hitbox.center
        # lave=False : il vole au-dessus de la lave (salle du dragon).
        if etage.murs_autour(self.zone_murs, lave=False) or self.parcouru >= self.portee:
            self.en_vol = False

    def dessiner(self, surface):
        """La traînée d'abord, du plus ancien au plus récent, puis la tête
        par-dessus. reversed() parcourt la deque à l'envers ; enumerate
        donne aussi le rang k de chaque élément : traine[k] utilise la
        planche k + 1 (la planche 0 est celle de la tête)."""
        for k, etat in reversed(list(enumerate(self.traine))):
            if etat is not None:
                if self.duree_boucle:
                    # Animation en boucle : l'image du moment pour tous les
                    # segments (on garde la position et l'opacité de leur passage).
                    position, _, opacite = etat
                    etat = (position, self.image_animation(), opacite)
                self.dessiner_image(surface, self.planches[k + 1], *etat)
        if self.en_vol and self.visible():
            self.dessiner_image(surface, self.planches[0], *self.etat_tete())

    @staticmethod
    def dessiner_image(surface, planche, position, numero, opacite):
        image = planche[numero]
        image.set_alpha(opacite)
        surface.blit(image, image.get_rect(center=position))
