"""Le joueur : un chevalier piloté au clavier.

Flèches = se déplacer ; A = coup d'épée vers le côté où il regarde ;
S = lancer un couteau (dans la direction des flèches, sinon devant lui) ;
E maintenue = protection derrière le bouclier (immobile, aucun dégât
venant d'en face ; les coups dans le dos passent).

Il a 6 planches d'images (voir images.py) : marche, attaque et protection,
chacune vers la droite et vers la gauche. À chaque image du jeu, on
choisit la planche selon ce qu'il fait et le côté où il regarde, puis
l'image courante dans cette planche.
"""

import pygame

from config import (HITBOX_JOUEUR, ECHELLE_JOUEUR, VITESSE_JOUEUR, PV_JOUEUR,
                    JOUEUR_INVINCIBLE, XP_MAX, DEGATS_BASE_JOUEUR, XP_PAR_DEGAT,
                    DUREE_IMAGE_ANIMATION, DUREE_IMAGE_ATTAQUE,
                    IMAGES_FRAPPE, PORTEE_EPEE, ZONE_EPEE_HAUT, ZONE_EPEE_BAS, DEGATS_EPEE,
                    AFFICHER_ZONE_EPEE, COULEUR_ZONE_EPEE,
                    COUTEAUX_DEPART, DEGATS_COUTEAU, PORTEE_COUTEAU, HITBOX_COUTEAU,
                    CADENCE_COUTEAU)
from jeu.entites.entite import Personnage
from jeu.entites.projectile import AttaqueDistance, sprites

# Le couteau lancé : une attaque à distance comme celles des monstres.
# Taille (1) et vitesse (VITESSE_TIR) par défaut, mais une hitbox doublée
# (HITBOX_COUTEAU) : l'image reste la même, il touche plus facilement.
ATTAQUE_COUTEAU = AttaqueDistance(sprites("couteau"), portee=PORTEE_COUTEAU,
                                  agrandissement_hitbox=HITBOX_COUTEAU)


def ancrage(image):
    """Décalage (dx, dy) à appliquer à l'image pour que ses pieds tombent
    au milieu du bas de la hitbox.

    dy : lignes vides sous le dessin (on descend l'image d'autant).
    dx : écart entre le centre de l'image et le centre des pieds. Dans les
         planches tournées vers la gauche, le corps n'est pas pile au centre
         de l'image : sans cette correction, le chevalier sauterait d'un ou
         deux pixels sur le côté en se retournant.
    get_bounding_rect() donne le plus petit rectangle qui contient les
    pixels visibles ; on l'applique d'abord à toute l'image, puis à une
    bande de quelques lignes tout en bas du dessin (les pieds).
    """
    dessin = image.get_bounding_rect(min_alpha=128)
    hauteur_pieds = 3 * ECHELLE_JOUEUR          # 3 pixels du sprite
    bande = image.subsurface((0, dessin.bottom - hauteur_pieds,
                              image.get_width(), hauteur_pieds))
    pieds = bande.get_bounding_rect(min_alpha=128)
    return image.get_width() / 2 - pieds.centerx, image.get_height() - dessin.bottom


class Joueur(Personnage):
    def __init__(self, centre, images):
        largeur, hauteur = (round(c * ECHELLE_JOUEUR) for c in HITBOX_JOUEUR)
        super().__init__(centre, largeur, hauteur, VITESSE_JOUEUR, PV_JOUEUR)
        self.planches = images["joueur"]    # {"droite": [...], "gauche": [...], …}
        # Décalage de chaque planche, calculé une fois sur sa première image
        # (dans une planche, les pieds sont au même endroit sur toutes).
        self.ancrages = {nom: ancrage(planche[0])
                         for nom, planche in self.planches.items()}
        # Exception : à genou, le tibia couché vers l'arrière élargit le bas
        # du dessin, et le calcul se tromperait d'un pixel. Ces poses sont
        # dessinées sur le même cadre que la marche : on prend son ancrage.
        self.ancrages["protection_droite"] = self.ancrages["droite"]
        self.ancrages["protection_gauche"] = self.ancrages["gauche"]
        self.xp = 0                         # points d'expérience (jusqu'à XP_MAX)
        self.vers_gauche = False            # côté où il regarde
        self.en_attaque = False             # un coup d'épée est-il en cours ?
        self.touches = set()                # monstres déjà touchés par ce coup
        self.protege = False                # derrière son bouclier (touche E) ?
        self.image_courante = 0
        self.temps_image = 0.0              # temps passé sur l'image courante

        # Couteaux : son attaque à distance (voir lancer_couteau).
        self.couteaux = COUTEAUX_DEPART     # nombre de couteaux en poche
        self.recharge_couteau = 0.0         # s avant de pouvoir relancer (S maintenue)
        self.equiper_tir(ATTAQUE_COUTEAU, images)
        # Le couteau part du milieu du corps et n'apparaît qu'en sortant du
        # dessin, comme les tirs des monstres (voir Monstre.__init__).
        dessin = self.planches["droite"][0].get_bounding_rect(min_alpha=128)
        self.hauteur_tir = dessin.height // 2
        self.demi_corps = (dessin.width / 2, dessin.height / 2)

    def recevoir_degats(self, degats, source=None):
        """Derrière son bouclier, il ne prend aucun dégât des coups qui
        viennent d'en face du bouclier. Sinon (pas protégé, ou coup venu de
        dans son dos), c'est la règle de tous les personnages
        (Personnage.recevoir_degats) : super() appelle la version de la
        classe mère."""
        if self.protege and self.vient_de_face(source):
            return
        super().recevoir_degats(degats, source)

    def vient_de_face(self, source):
        """Vrai si `source` est du côté où il regarde (le côté du bouclier).

        On compare les positions horizontales des centres : regardant à
        droite, la source doit être plus à droite que lui ; regardant à
        gauche, plus à gauche. `sens` vaut +1 ou -1, et le produit
        (écart × sens) est positif exactement quand la source est devant.
        Une source pile au-dessus ou au-dessous (écart nul) n'est pas devant.
        Sans source connue, on considère le coup comme venant de face.
        """
        if source is None:
            return True
        sens = -1 if self.vers_gauche else 1
        return (source.hitbox.centerx - self.hitbox.centerx) * sens > 0

    def est_mort(self):
        """Pendant le développement (JOUEUR_INVINCIBLE), le joueur ne meurt
        jamais : ses PV baissent jusqu'à 0, pour qu'on voie les dégâts, puis
        restent à 0. La mort sera gérée à l'étape 4."""
        return not JOUEUR_INVINCIBLE and super().est_mort()

    def gagner_xp(self, points):
        """Ajoute de l'XP, sans dépasser XP_MAX."""
        self.xp = min(XP_MAX, self.xp + points)

    @property
    def degats(self):
        """Statistique de dégâts du joueur : DEGATS_BASE_JOUEUR, + 1 tous les
        XP_PAR_DEGAT points d'XP (// = division entière : 149 // 50 = 2).

        @property transforme la méthode en attribut calculé : on écrit
        joueur.degats, sans parenthèses, et la valeur est recalculée à
        chaque lecture. Elle suit donc toujours l'XP, sans qu'on ait à la
        mettre à jour à chaque gain d'XP.
        """
        return DEGATS_BASE_JOUEUR + self.xp // XP_PAR_DEGAT

    # --- Commandes ---

    @staticmethod
    def lire_clavier():
        """Direction voulue d'après les flèches enfoncées.

        get_pressed() dit quelles touches sont enfoncées EN CE MOMENT
        (contrairement aux événements KEYDOWN, qui n'arrivent qu'une fois
        à l'appui). Un booléen vaut 1 ou 0 dans un calcul : droite - gauche
        donne 1, -1 ou 0 (les deux flèches opposées s'annulent).
        Haut + droite donne (1, -1) : une diagonale, sans code en plus.
        L'axe Y de l'écran pointe vers le bas, d'où bas - haut.
        """
        touches = pygame.key.get_pressed()
        dx = touches[pygame.K_RIGHT] - touches[pygame.K_LEFT]
        dy = touches[pygame.K_DOWN] - touches[pygame.K_UP]
        return pygame.Vector2(dx, dy)

    def attaquer(self):
        """Lance un coup d'épée (A enfoncée, voir lire_attaques).
        Sans effet si un coup est déjà en cours (on ne peut pas enchaîner
        plus vite que l'animation) ou s'il est derrière son bouclier."""
        if not self.en_attaque and not self.protege:
            self.en_attaque = True
            self.image_courante, self.temps_image = 0, 0.0
            self.touches = set()

    def lancer_couteau(self, etage):
        """Lance un couteau (S enfoncée, voir lire_attaques), au plus un toutes
        les CADENCE_COUTEAU secondes.

        Direction : celle des flèches enfoncées (8 directions possibles),
        ou, s'il est immobile, droit devant lui (le côté où il regarde).
        Sans couteau en poche, pendant un coup d'épée ou derrière son
        bouclier, rien ne se passe.
        Dégâts = dégâts du couteau + dégâts du joueur, comme pour l'épée.
        """
        if self.couteaux == 0 or self.en_attaque or self.protege or self.recharge_couteau > 0:
            return
        self.recharge_couteau = CADENCE_COUTEAU
        direction = self.lire_clavier()
        if direction.length_squared() == 0:
            direction = pygame.Vector2(-1 if self.vers_gauche else 1, 0)
        self.couteaux -= 1
        self.tirer(direction, etage, degats=DEGATS_COUTEAU + self.degats)

    # --- Mise à jour ---

    def lire_attaques(self, etage):
        """Attaques en continu : tant que A (épée) ou S (couteaux) est
        enfoncée, il attaque, à chaque fois que c'est possible.

        Avant, Jeu réagissait à l'événement KEYDOWN, qui n'arrive qu'UNE
        fois, à l'appui. Ici, on regarde à chaque image si la touche est
        enfoncée (get_pressed, comme pour les flèches). Pas besoin de
        compter le temps pour l'épée : attaquer() ne fait rien tant que le
        coup précédent n'est pas fini, donc un nouveau coup part dès la fin
        du précédent. Les couteaux, eux, ont une cadence (recharge_couteau)."""
        touches = pygame.key.get_pressed()
        if touches[pygame.K_a]:
            self.attaquer()
        if touches[pygame.K_s]:
            self.lancer_couteau(etage)     # sans effet pendant un coup d'épée

    def mettre_a_jour(self, dt, etage, obstacles=()):
        """`obstacles` : hitbox des monstres, que le joueur ne traverse pas.
        Pendant un coup d'épée, il reste sur place et garde son sens. Un
        coup commencé va jusqu'au bout : la protection ne commence qu'après."""
        self.recharge_couteau = max(0.0, self.recharge_couteau - dt)
        self.lire_attaques(etage)
        if self.en_attaque:
            self.avancer_attaque(dt)
            return
        # Protection : tant que E est enfoncée (get_pressed, comme les
        # flèches), il reste immobile derrière son bouclier, dans le sens où
        # il regardait. Dès qu'on la relâche, il se relève.
        self.protege = bool(pygame.key.get_pressed()[pygame.K_e])
        if self.protege:
            self.image_courante, self.temps_image = 0, 0.0
            return
        direction = self.lire_clavier()
        self.deplacer(direction, dt, etage, obstacles)
        # Il regarde du côté où il va. En se déplaçant tout droit vers le
        # haut ou le bas (direction.x == 0), il garde le sens précédent.
        if direction.x < 0:
            self.vers_gauche = True
        elif direction.x > 0:
            self.vers_gauche = False
        self.animer_marche(dt, en_mouvement=direction.length_squared() > 0)

    def animer_marche(self, dt, en_mouvement):
        """Fait défiler les images de marche quand il bouge ; à l'arrêt, il
        reste sur la première."""
        if not en_mouvement:
            self.image_courante, self.temps_image = 0, 0.0
            return
        self.temps_image += dt
        if self.temps_image >= DUREE_IMAGE_ANIMATION:
            self.temps_image -= DUREE_IMAGE_ANIMATION
            # % (modulo) : après la dernière image, on revient à la première.
            self.image_courante = (self.image_courante + 1) % len(self.planches["droite"])

    def avancer_attaque(self, dt):
        """Passe à l'image suivante du coup d'épée toutes les
        DUREE_IMAGE_ATTAQUE secondes. Après la dernière, le coup est fini
        (pas de modulo ici : le coup ne se répète pas)."""
        self.temps_image += dt
        if self.temps_image >= DUREE_IMAGE_ATTAQUE:
            self.temps_image -= DUREE_IMAGE_ATTAQUE
            self.image_courante += 1
            if self.image_courante == len(self.planches["attaque_droite"]):
                self.en_attaque = False
                self.image_courante, self.temps_image = 0, 0.0

    def zone_epee(self):
        """Rectangle (en pixels) où l'épée frappe, ou None si elle ne frappe
        pas en ce moment.

        L'épée ne frappe que pendant les IMAGES_FRAPPE (quand elle passe
        devant lui), pas pendant la préparation.
        La zone part de l'axe du joueur (pas du bord de sa hitbox : un monstre
        juste au-dessus de lui, un peu devant, est touché) et va PORTEE_EPEE
        pixels devant lui. En hauteur, elle va de ZONE_EPEE_HAUT pixels
        au-dessus de ses pieds à ZONE_EPEE_BAS pixels en dessous.
        """
        if not (self.en_attaque and self.image_courante in IMAGES_FRAPPE):
            return None
        pieds = self.hitbox.bottom
        zone = pygame.FRect(0, pieds - ZONE_EPEE_HAUT, PORTEE_EPEE,
                            ZONE_EPEE_HAUT + ZONE_EPEE_BAS)
        if self.vers_gauche:
            zone.right = self.hitbox.centerx
        else:
            zone.left = self.hitbox.centerx
        return zone

    def frapper(self, monstres):
        """Frappe les monstres dont la hitbox touche la zone de l'épée.
        Dégâts du coup = dégâts de l'épée + dégâts du joueur ;
        Personnage.recevoir_degats retire ensuite la défense du monstre.

        La zone reste active pendant plusieurs images du jeu : sans
        précaution, un monstre serait frappé à chacune. On garde donc les
        monstres déjà touchés dans un ensemble (set), vidé à chaque coup :
        un coup d'épée = au plus une fois des dégâts par monstre.
        """
        zone = self.zone_epee()
        if zone is None:
            return
        for monstre in monstres:
            if monstre not in self.touches and zone.colliderect(monstre.hitbox):
                monstre.recevoir_degats(DEGATS_EPEE + self.degats, self)
                self.touches.add(monstre)

    # --- Affichage ---

    def dessiner(self, surface):
        """Choisit la planche (marche, attaque ou protection ; droite ou
        gauche), puis pose l'image courante sur la hitbox grâce à son ancrage."""
        nom = "gauche" if self.vers_gauche else "droite"
        if self.en_attaque:
            nom = "attaque_" + nom
        elif self.protege:
            nom = "protection_" + nom
        image = self.planches[nom][self.image_courante]
        dx, dy = self.ancrages[nom]
        position = image.get_rect(midbottom=(self.hitbox.centerx + dx,
                                             self.hitbox.bottom + dy))
        surface.blit(image, position)

        zone = self.zone_epee()
        if AFFICHER_ZONE_EPEE and zone:
            pygame.draw.rect(surface, COULEUR_ZONE_EPEE, zone, 1)   # 1 = contour seul
