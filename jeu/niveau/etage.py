"""Classe Etage : un étage complet (grille, décor, escalier, monstres).

Elle répond aux questions du reste du jeu : « quels murs touchent ce
rectangle ? », « le joueur touche-t-il l'escalier ? », et choisit quels
monstres apparaissent.

Elle gère aussi les passages d'un étage à l'autre (pas le Joueur) :
  - la disparition du joueur dans l'escalier (il rapetisse en descendant
    les marches) ;
  - à l'étage suivant, son apparition par une porte creusée dans le mur
    derrière lui : il en sort en marchant dans le sens où il a pris
    l'escalier.
Pendant ces animations, le joueur n'est pas dessiné et le jeu est figé
(voir Jeu.mettre_a_jour).
"""

import math

import pygame

from config import (TAILLE_CASE, TAILLE_BLOC, MUR, COULEUR_SOL, TEINTE_SORTIE_FERMEE,
                    PROBA_VEINE_OR, NB_ETAGES, MARGE_MURS, ECHELLE_JOUEUR, HITBOX_JOUEUR,
                    DUREES_DISPARITION, DUREES_APPARITION)
from jeu.entites.monstres import Dragon
from jeu.entites.zone import Colonne
from jeu.niveau.apparitions import tirer_monstre
from jeu.niveau.generation import generer_etage
from jeu.niveau.grille import case_du_point, centre_case, entouree_de_sol
from jeu.niveau.sorties import (SENS_ENTREE, placement_porte, point_avant, rect_escalier,
                                zone_declenchement)

# Où poser la 1re image d'une animation d'escalier, par rapport à l'image 0
# de la marche du joueur dans le même sens (décalage de leurs coins
# haut-gauche, en px du sprite). Les planches sont plus grandes que la marche
# du côté où il avance : la disparition vers la droite a 40 colonnes de plus
# à droite (vers la gauche, son miroir, les a à gauche) ; l'apparition de face
# a 2 lignes de plus en haut, celle vers la droite 30 colonnes à gauche.
DECALAGES_ANIMATION = {
    "disparition_dos": (0, 0), "disparition_face": (0, 0),
    "disparition_droite": (0, 0), "disparition_gauche": (-40, 0),
    "apparition_dos": (0, 0), "apparition_face": (0, -2),
    "apparition_droite": (-30, 0), "apparition_gauche": (0, 0),
}


def rect_case(colonne, ligne):
    """Rectangle Pygame (en pixels) occupé par une case."""
    return pygame.Rect(colonne * TAILLE_CASE, ligne * TAILLE_CASE,
                       TAILLE_CASE, TAILLE_CASE)


class Etage:
    def __init__(self, numero, rng, images, largeur, hauteur, depart=None, arrivee=None):
        """arrivee : sens de marche du joueur quand il a pris l'escalier de
        l'étage du dessus ("dos", "face", "droite", "gauche"), ou None (1er
        étage, ou touche R de test sans animation) : il sortira d'une porte
        en marchant dans ce sens."""
        self.numero = numero
        self.largeur = largeur      # en cases (dépend de l'écran du joueur)
        self.hauteur = hauteur

        donnees = generer_etage(largeur, hauteur, rng, depart, arrivee)
        self.grille = donnees["grille"]
        self.depart = donnees["depart"]
        self.escalier = donnees["escalier"]

        # Escalier, collé à un mur, ouvert du côté `cote_escalier` (voir sorties.py).
        # pygame.Rect accepte un tuple (x, y, largeur, hauteur).
        self.cote_escalier = donnees["cote_escalier"]
        rect = rect_escalier(self.escalier, self.cote_escalier)
        self.zone_escalier = pygame.Rect(rect)
        # Partie de l'escalier au-delà du nez de la 1re marche : y poser le pied
        # déclenche la descente.
        self.zone_entree = pygame.Rect(zone_declenchement(rect, self.cote_escalier))
        self.image_escalier = images["escaliers"][self.cote_escalier]
        # Sortie fermée du dernier étage : la même image teintée de rouge.
        # BLEND_RGB_MULT multiplie chaque couleur (la transparence ne change pas).
        self.image_sortie_fermee = self.image_escalier.copy()
        self.image_sortie_fermee.fill(TEINTE_SORTIE_FERMEE, special_flags=pygame.BLEND_RGB_MULT)

        # Porte d'arrivée (aux étages suivants) : où la dessiner, où se tient
        # le joueur quand il en est sorti. Elle fait partie du fond.
        # Le sens de sortie peut différer du sens d'entrée (voir
        # sorties.choisir_sens_sortie) : on prend celui choisi par la génération.
        self.arrivee = donnees["sens_sortie"]
        self.porte = None
        if self.arrivee:
            self.porte = placement_porte(self.depart, self.arrivee, HITBOX_JOUEUR[1] / 2)
        # Animation en cours (disparition ou apparition), ou None. Voir commencer_animation.
        self.animation = None
        self.joueur_parti = False   # vrai quand il a fini de disparaître dans l'escalier
        self.animations_joueur = images["escalier_joueur"]

        # Cases « praticables » : celles dont les 8 voisines sont du sol. Un
        # monstre centré sur l'une d'elles ne touche pas la roche ; la
        # recherche de chemin ne passe que par elles (voir Jeu.calculer_carte).
        self.praticables = {(x, y) for y in range(hauteur) for x in range(largeur)
                            if entouree_de_sol(self.grille, (x, y), 1)}

        # Le décor ne change jamais pendant l'étage : on le dessine UNE fois
        # dans une image de la taille de l'écran, au lieu de redessiner les
        # milliers de cases à chaque image du jeu.
        self.fond = self.creer_fond(images, rng, donnees["cases_decors"])
        if self.porte:
            self.fond.blit(images["portes"][self.porte["cote"]], self.porte["coin"])

        self.monstres = self.creer_monstres(donnees["cases_monstres"], images, rng)
        self.items = []             # objets au sol (potions laissées par les monstres)
        self.projectiles = []       # attaques à distance en vol (et colonnes, voir atk_en_un_point)
        # Le joueur, donné par Jeu dès qu'il est sur l'étage : l'étage connaît
        # ainsi en temps réel la position de tout le monde (monstres et joueur).
        self.joueur = None
        self.depouilles = []        # animations de mort en cours (voir Depouille)

    def creer_monstres(self, cases, images, rng):
        """Un monstre par case. C'est l'étage qui décide de ce qui apparaît
        (voir apparitions.py) ; les classes de monstres ne tirent rien.
        Au dernier étage, un seul monstre : le dragon, sur la première case
        tirée (déjà loin du départ, comme toutes les cases de monstres)."""
        if self.est_dernier():
            return [Dragon(centre_case(cases[0]), images, 1)] if cases else []
        monstres = []
        for case in cases:
            espece, puissance = tirer_monstre(self.numero, rng)
            monstres.append(espece(centre_case(case), images, puissance))
        return monstres

    # --- Attaques gérées par l'étage ---

    def atk_en_un_point(self, sprite, degats, moment, hitbox, repetitions=1, pause=0.0,
                        source=None):
        """Attaque en forme de colonne, sous les pieds du joueur.

        sprite      : animation à faire apparaître sous lui (SpriteAuSol, voir zone.py) ;
        degats      : dégâts infligés s'il est touché ;
        moment      : secondes entre l'apparition et le coup (avant la fin de l'animation) ;
        hitbox      : (rx, ry) demi-axes en px de l'ellipse dangereuse, centrée sous lui ;
                      il est touché si le centre de SA hitbox y est encore au moment du coup ;
        repetitions : nombre total de colonnes (1 = une seule) ;
        pause       : secondes entre la fin d'une colonne et l'apparition de la suivante,
                      qui se pose là où se trouve alors le joueur ;
        source      : le monstre qui attaque (facultatif).

        Le monstre appelle cette méthode avec ses propres réglages et délègue
        le reste : la Colonne est rangée avec les projectiles, Jeu la fait
        avancer et la dessine comme eux."""
        if self.joueur is None or repetitions < 1:
            return
        self.projectiles.append(Colonne(self, source, sprite, degats, moment, hitbox,
                                        repetitions, pause))

    def buff_de_zone(self, zone, soin, degats_bonus):
        """Sort de soutien : renforce les monstres qui sont dans la zone.

        zone         : (centre, (rx, ry)), une ellipse au sol, en px de l'écran ;
                       un monstre est dedans si le centre de sa hitbox y est ;
        soin         : part de ses PV max rendue à chacun (0.5 = la moitié),
                       sans dépasser le maximum (voir Personnage.soigner) ;
        degats_bonus : ajouté à ses dégâts propres, pour le reste de sa vie
                       (ils s'ajoutent aux dégâts de chacune de ses attaques).

        L'animation est jouée par le monstre qui lance le sort (le mage) ;
        l'étage applique l'effet, car c'est lui qui a la liste des monstres.
        Renvoie la liste des monstres renforcés."""
        (cx, cy), (rx, ry) = zone
        touches = []
        for monstre in self.monstres:
            dx = (monstre.hitbox.centerx - cx) / rx
            dy = (monstre.hitbox.centery - cy) / ry
            if dx * dx + dy * dy <= 1:          # dans l'ellipse (comme Colonne.contient)
                monstre.soigner(round(monstre.pv_max * soin))
                monstre.degats += degats_bonus
                touches.append(monstre)
                monstre.briller_renfort()       # lueur violette : on voit qui est renforcé
        return touches

    # --- Questions posées par le reste du jeu ---

    def est_solide(self, colonne, ligne):
        """Vrai si la case bloque le passage. Hors de la grille = solide."""
        if not (0 <= colonne < self.largeur and 0 <= ligne < self.hauteur):
            return True
        return self.grille[ligne][colonne] == MUR

    def murs_autour(self, rect):
        """Liste des rectangles de murs qui touchent `rect`.

        Chaque case de mur est agrandie de MARGE_MURS pixels de tous les
        côtés : une bande de collision invisible le long de la roche. Les
        dessins des personnages débordent de leur hitbox (qui n'est qu'à
        leurs pieds) : sans cette marge, ils mordaient sur les murs. La
        grille, elle, ne change pas : seule la collision est plus large.

        Plutôt que de tester toutes les cases de la grille, on ne regarde que
        celles que le rectangle (élargi de la marge) recouvre : quelques-unes
        seulement. C'est ce qu'utilisent les personnages pour leurs
        collisions, et les projectiles pour savoir s'ils touchent la roche.
        """
        zone = rect.inflate(2 * MARGE_MURS, 2 * MARGE_MURS)
        col_min, lig_min = case_du_point(zone.left, zone.top)
        # Dernière case touchée : ceil(bord / taille) - 1. Un rectangle qui
        # s'arrête pile au bord d'une case (80.0) ne déborde pas sur la
        # suivante, mais un rectangle à 80.5 si.
        col_max = math.ceil(zone.right / TAILLE_CASE) - 1
        lig_max = math.ceil(zone.bottom / TAILLE_CASE) - 1
        murs = []
        for ligne in range(lig_min, lig_max + 1):
            for colonne in range(col_min, col_max + 1):
                if self.est_solide(colonne, ligne):
                    # inflate agrandit autour du centre : + 2 × marge en tout.
                    mur = rect_case(colonne, ligne).inflate(2 * MARGE_MURS, 2 * MARGE_MURS)
                    if mur.colliderect(rect):
                        murs.append(mur)
        return murs

    def est_dernier(self):
        """Vrai si c'est le dernier étage : son escalier mène à la sortie."""
        return self.numero >= NB_ETAGES

    def sortie_ouverte(self):
        """Peut-on prendre l'escalier ? Toujours, sauf au dernier étage tant
        que le dragon est en vie, ET tant que son explosion n'est pas finie
        (sa dépouille est encore là). any() vaut True si au moins un élément
        est vrai : ici, s'il reste un Dragon parmi les monstres. isinstance()
        demande « ce monstre est-il un Dragon ? »."""
        if not self.est_dernier():
            return True
        return (not any(isinstance(monstre, Dragon) for monstre in self.monstres)
                and not any(d.espece is Dragon for d in self.depouilles))

    @property
    def sens_entree(self):
        """Sens de marche du joueur qui entre dans l'escalier (par les marches)."""
        return SENS_ENTREE[self.cote_escalier]

    def touche_escalier(self, rect):
        """Vrai si le pied du joueur (voir sorties.point_avant) passe le nez de
        la 1re marche ET que l'escalier est ouvert. L'escalier ne bloque pas :
        c'est une zone de déclenchement. Fermé, on peut marcher dessus sans
        rien déclencher. Rien non plus pendant une animation."""
        if self.animation or self.joueur_parti or not self.sortie_ouverte():
            return False
        x, y = point_avant(rect, self.sens_entree)
        return self.zone_entree.collidepoint(int(x), int(y))   # la hitbox a des coordonnées décimales

    # --- Passages d'un étage à l'autre ---

    @staticmethod
    def rect_marche(joueur, sens):
        """Rectangle de l'image 0 de la marche du joueur dans ce sens, posée
        sur sa hitbox exactement comme dans Joueur.dessiner (avec l'ancrage
        de la planche). Les animations d'escalier partent de là."""
        image = joueur.planches[sens][0]
        dx, dy = joueur.ancrages[joueur.armure_affichee][sens]
        return image.get_rect(midbottom=(joueur.hitbox.centerx + dx, joueur.hitbox.bottom + dy))

    def commencer_animation(self, joueur, genre, sens):
        """Lance l'animation `genre` ("disparition" ou "apparition") dans le
        sens `sens`, à la place du joueur et dans son armure. On retient où
        poser les images (coin haut-gauche), et le temps écoulé."""
        nom = f"{genre}_{sens}"
        dx, dy = DECALAGES_ANIMATION[nom]
        coin = self.rect_marche(joueur, sens).move(dx * ECHELLE_JOUEUR, dy * ECHELLE_JOUEUR).topleft
        self.animation = {
            "genre": genre,
            "images": self.animations_joueur[joueur.armure_affichee][nom],
            "durees": DUREES_DISPARITION if genre == "disparition" else DUREES_APPARITION,
            "coin": coin,
            "temps": 0.0,
        }

    def commencer_disparition(self, joueur):
        """Le joueur a posé le pied sur la 1re marche : il disparaît dans
        l'escalier. L'animation dépend du côté d'ouverture de l'escalier
        (de dos pour un escalier ouvert en bas…), pas de là d'où il vient."""
        self.commencer_animation(joueur, "disparition", self.sens_entree)

    def commencer_apparition(self, joueur):
        """Le joueur arrive : on le place devant la porte, tourné dans le sens
        d'arrivée, puis on joue son apparition. Il ne bouge pas pendant
        l'animation : à la fin, il est exactement là où elle l'a laissé."""
        if not self.porte:
            return
        sens = self.arrivee
        joueur.hitbox.center = self.porte["centre"]
        joueur.sens = sens
        if sens in ("droite", "gauche"):
            joueur.vers_gauche = sens == "gauche"
        joueur.image_courante = 0
        joueur.en_attaque = joueur.en_lancer = joueur.protege = False
        self.commencer_animation(joueur, "apparition", sens)

    def avancer_animation(self, dt):
        """Fait avancer l'animation en cours. Renvoie son genre quand elle se
        termine ("disparition" ou "apparition"), sinon None."""
        if not self.animation:
            return None
        self.animation["temps"] += dt
        if self.animation["temps"] < sum(self.animation["durees"]):
            return None
        genre = self.animation["genre"]
        self.animation = None
        if genre == "disparition":
            self.joueur_parti = True
        return genre

    def image_animation(self):
        """Image de l'animation à montrer maintenant (on cumule les durées
        jusqu'à dépasser le temps écoulé)."""
        temps = self.animation["temps"]
        for image, duree in zip(self.animation["images"], self.animation["durees"]):
            if temps < duree:
                return image
            temps -= duree
        return self.animation["images"][-1]

    def joueur_visible(self):
        """Faut-il dessiner le joueur ? Pas pendant une animation (c'est elle
        qui le montre), ni après sa disparition dans l'escalier."""
        return self.animation is None and not self.joueur_parti

    def dessiner_animation(self, surface):
        if self.animation:
            surface.blit(self.image_animation(), self.animation["coin"])

    # --- Affichage ---

    def creer_texture_roche(self, images, rng):
        """Grande image de roche continue, de la taille de l'étage.

        Les blocs de roche (40 px à l'écran) n'ont pas la taille des cases
        (15 px) : on ne peut pas mettre « un bloc par case ». On pave donc
        tout l'étage de blocs, indépendamment de la grille, puis chaque case
        de mur découpera son morceau dans cette image (voir creer_fond).

        Chaque bloc contient 3-4 petits rochers séparés par du vide. On pose
        d'abord une couche décalée d'un demi-bloc, dont les rochers tombent
        dans les trous de la couche du dessus : la roche paraît continue.
        """
        largeur_px = self.largeur * TAILLE_CASE
        hauteur_px = self.hauteur * TAILLE_CASE
        texture = pygame.Surface((largeur_px, hauteur_px))
        texture.fill(COULEUR_SOL)
        demi = TAILLE_BLOC // 2

        for decalage in (-demi, 0):          # couche du dessous, puis du dessus
            for y in range(decalage, hauteur_px, TAILLE_BLOC):
                for x in range(decalage, largeur_px, TAILLE_BLOC):
                    texture.blit(rng.choice(images["mur"]), (x, y))
                    if decalage == 0 and rng.random() < PROBA_VEINE_OR:
                        texture.blit(rng.choice(images["or"]), (x, y))
        return texture

    def creer_fond(self, images, rng, cases_decors):
        """Dessine tout le décor dans une Surface, une fois pour toutes.

        Sol uni ; chaque case de mur recopie le morceau de la texture de
        roche qui se trouve à sa position (paramètre `area` de blit).
        Les variantes sont tirées avec le même `rng` que l'étage : une même
        graine redonne donc exactement le même décor.
        """
        texture = self.creer_texture_roche(images, rng)
        fond = pygame.Surface(texture.get_size())
        fond.fill(COULEUR_SOL)

        for ligne in range(self.hauteur):
            for colonne in range(self.largeur):
                if self.grille[ligne][colonne] == MUR:
                    rect = rect_case(colonne, ligne)
                    fond.blit(texture, rect, area=rect)

        # Petits décors : posés sur le bas de leur case, avec un léger
        # décalage horizontal au hasard pour ne pas paraître alignés.
        # Ils font partie du fond : joueur et monstres passent par-dessus.
        for case in cases_decors:
            image = rng.choice(images["decors"])
            position = image.get_rect(midbottom=rect_case(*case).midbottom)
            position.x += rng.randint(-8, 8)
            fond.blit(image, position)

        # L'escalier n'est PAS dans le fond : au dernier étage, son image
        # change pendant la partie (voir dessiner). La porte d'arrivée y est
        # ajoutée par __init__.
        return fond

    def dessiner(self, surface):
        """Dessine le décor. Les monstres et le joueur sont dessinés par Jeu,
        triés du haut vers le bas de l'écran."""
        surface.blit(self.fond, (0, 0))
        # Escalier : au dernier étage, c'est la sortie, teintée de rouge tant
        # que le dragon vit. Redessiné à chaque image (une seule image : ça
        # ne coûte rien).
        image = self.image_escalier if self.sortie_ouverte() else self.image_sortie_fermee
        surface.blit(image, self.zone_escalier)
