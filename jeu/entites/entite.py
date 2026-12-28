"""Classes de base : Entite (une hitbox qui se dessine) et Personnage (une entité
qui a des PV, se déplace en respectant les collisions et attaque), avec quelques
outils partagés par le joueur, les monstres et les attaques."""

import pygame

import sons
from config import VITESSE_REFERENCE, DUREE_IMAGE_ANIMATION, DUREE_CLIGNOTEMENT, PERIODE_CLIGNOTEMENT


def teinter(image, couleur):
    """Copie de `image` teintée de `couleur` (clignotement d'un coup reçu…).

    BLEND_RGB_MAX garde, pour chaque canal, la plus grande valeur entre le pixel
    et `couleur` : le dessin conserve ses ombres et sa transparence."""
    copie = image.copy()
    copie.fill(couleur, special_flags=pygame.BLEND_RGB_MAX)
    return copie


def melanger(image, couleur, part):
    """Copie de `image` dont les pixels sont mélangés avec `couleur` : part 0 =
    image d'origine, 1 = tout de la couleur.

    pixel × (1 - part) + couleur × part, en deux fill() : une multiplication
    puis une addition, sans toucher à la transparence."""
    copie = image.copy()
    garde = round(255 * (1 - part))
    copie.fill((garde, garde, garde), special_flags=pygame.BLEND_RGB_MULT)
    copie.fill(tuple(round(c * part) for c in couleur), special_flags=pygame.BLEND_RGB_ADD)
    return copie


def phase_coloree(reste, duree, periode):
    """Vrai pendant les phases colorées d'un clignotement de `duree` secondes,
    dont il reste `reste` secondes. Les phases de `periode` secondes alternent,
    en commençant par la couleur : l'effet est visible tout de suite."""
    if reste == 0:
        return False
    return int((duree - reste) / periode) % 2 == 0


def dans_ellipse(dx, dy, rx, ry):
    """Vrai si le point décalé de (dx, dy) par rapport au centre d'une ellipse de
    demi-axes rx, ry est dedans."""
    return (dx / rx) ** 2 + (dy / ry) ** 2 <= 1


class Entite:
    VOLE = False                # vrai pour le dragon : la lave ne l'arrête pas
    MARCHE_DANS_LAVE = False    # vrai pour le joueur : il peut y entrer, mais s'y brûle

    def __init__(self, centre, largeur, hauteur, vitesse=0):
        # FRect : rectangle à coordonnées décimales. Avec un Rect entier, les
        # déplacements seraient arrondis à chaque image et la vitesse faussée.
        self.hitbox = pygame.FRect(0, 0, largeur, hauteur)
        self.hitbox.center = centre
        self.vitesse = vitesse      # relative au joueur (1), voir VITESSE_REFERENCE

    def dessiner(self, surface):
        """Redéfinie par chaque sorte d'entité."""

    # --- Animation (entités qui ont les attributs image_courante et temps_image) ---

    def image_suivante(self, dt, duree):
        """Fait avancer l'animation de `dt` secondes. Renvoie True si l'image
        courante, montrée `duree` secondes, vient de laisser place à la suivante.

        L'appelant décide que faire après la dernière image : recommencer
        (marche) ou s'arrêter (attaque). On retire `duree` au lieu de remettre le
        temps à 0, pour que l'animation ne prenne pas de retard."""
        self.temps_image += dt
        if self.temps_image < duree:
            return False
        self.temps_image -= duree
        self.image_courante += 1
        return True

    def premiere_image(self):
        """Revient au début de l'animation."""
        self.image_courante, self.temps_image = 0, 0.0


class Personnage(Entite):
    def __init__(self, centre, largeur, hauteur, vitesse, pv, defense=0):
        super().__init__(centre, largeur, hauteur, vitesse)
        self.pv_max = pv
        self.pv = pv
        self.defense = defense          # retirée de chaque coup reçu

        # Attaques à distance (voir equiper_tir)
        self.tirs = {}                  # AttaqueDistance -> {variante: images à la bonne taille}
        self.hauteur_tir = 0            # px au-dessus des pieds d'où part l'image du tir
        self.demi_corps = (0, 0)        # demi-dimensions du dessin : le tir est invisible à l'intérieur
        self.vers_gauche = False        # côté où il regarde

        # Attaque physique en cours (voir commencer_attaque)
        self.attaque_en_cours = None    # AttaqueContact, ou None
        self.coup_en_cours = None       # numéro du coup actif
        self.touches = set()            # cibles déjà touchées par ce coup

        self.clignotement = 0.0         # s de clignotement rouge restantes après un coup reçu

    # --- Points de vie ---

    def recevoir_degats(self, degats, source=None):
        """Retire des PV : les dégâts moins la défense, mais toujours au moins 1.
        source : l'entité qui frappe (le bouclier du joueur ne protège que de face)."""
        perte = max(1, degats - self.defense)
        self.pv = max(0, self.pv - perte)

    def soigner(self, pv):
        """Rend `pv` PV, sans dépasser le maximum."""
        self.pv = min(self.pv_max, self.pv + pv)

    def est_mort(self):
        return self.pv == 0

    def en_rouge(self):
        """Vrai pendant les phases rouges du clignotement."""
        return phase_coloree(self.clignotement, DUREE_CLIGNOTEMENT, PERIODE_CLIGNOTEMENT)

    def devant(self):
        """Vecteur « droit devant » sur le côté où il regarde : (1, 0) ou (-1, 0)."""
        return pygame.Vector2(-1 if self.vers_gauche else 1, 0)

    # --- Attaques physiques, communes au joueur et aux monstres ---

    def commencer_attaque(self, attaque):
        """Lance l'animation et le bruitage de l'AttaqueContact `attaque`, qui
        avance ensuite avec avancer_attaque."""
        self.attaque_en_cours = attaque
        self.coup_en_cours = None
        self.touches = set()
        self.premiere_image()
        # Le canal est gardé pour pouvoir couper le son si l'attaque est interrompue.
        self.son_attaque = (sons.jouer(attaque.son, self.poids_son()), attaque.son)

    def poids_son(self):
        """Multiplicateur du volume de ses sons. Un monstre redéfinit cette
        méthode : plus il est loin du joueur, plus c'est faible."""
        return 1.0

    def nombre_images(self, attaque):
        """Nombre d'images de l'animation de `attaque`. Redéfinie par le joueur et
        les monstres, qui ne rangent pas leurs planches au même endroit."""
        return len(attaque.durees)

    def avancer_attaque(self, dt, etage, cibles, obstacles=()):
        """Une image de jeu de l'attaque en cours. Renvoie True quand elle est finie.

        1. S'il y a un déplacement (la ruée), il avance du côté où il regarde :
           l'image i parcourt la part vitesses[i] / somme de la distance.
        2. L'animation avance.
        3. Si un coup est actif, les `cibles` présentes dans sa zone sont touchées."""
        attaque = self.attaque_en_cours
        duree = attaque.durees[self.image_courante] if attaque.durees else DUREE_IMAGE_ANIMATION
        mouvement = attaque.deplacement
        if mouvement and mouvement.images[0] <= self.image_courante <= mouvement.images[1]:
            part = mouvement.vitesses[self.image_courante - mouvement.images[0]] / sum(mouvement.vitesses)
            vitesse = mouvement.distance * part / duree
            self.bouger(self.devant() * vitesse * dt, etage, obstacles)
        if self.image_suivante(dt, duree) and self.image_courante >= self.nombre_images(attaque):
            self.attaque_en_cours = None
            self.premiere_image()
            return True
        self.frapper(attaque, cibles)
        return False

    def frapper(self, attaque, cibles):
        """Les cibles présentes dans la zone du coup actif prennent ses dégâts :
        ceux de l'attaque + ceux de l'attaquant.

        Un coup reste actif pendant plusieurs images : l'ensemble self.touches
        évite de blesser deux fois la même cible. Si l'effet de l'attaque renvoie
        False (la cible a paré), elle n'y est pas ajoutée : on réessaie à l'image
        suivante, tant que le coup dure."""
        coup = attaque.coup(self.image_courante)
        if coup is None:
            return
        numero, zone = coup
        if numero != self.coup_en_cours:
            self.coup_en_cours = numero
            self.touches = set()
        for cible in cibles:
            if cible in self.touches or not zone.touche(self.hitbox, self.vers_gauche,
                                                        self.image_courante, cible.hitbox):
                continue
            if attaque.degats is not None:
                cible.recevoir_degats(attaque.degats + self.degats, self)
            if attaque.effet and attaque.effet(self, cible) is False:
                continue
            self.touches.add(cible)

    # --- Attaque à distance ---

    def equiper_tir(self, attaque, images):
        """Ajoute l'AttaqueDistance `attaque` au personnage et prépare ses images."""
        self.tirs[attaque] = attaque.preparer_images(images)

    def tirer(self, direction, etage, attaque=None, avec_son=True):
        """Lance un projectile dans `direction` et l'ajoute à l'étage.
        attaque : une de ses AttaqueDistance (par défaut, la première équipée).
        avec_son=False : pour un tir multiple, qui ne joue qu'un son par volée."""
        # Import local : projectile.py importe déjà ce fichier (import circulaire sinon).
        from entites.projectile import Projectile
        if not self.tirs:
            return
        if attaque is None:
            attaque = next(iter(self.tirs))
        degats = attaque.degats + self.degats
        planches = self.tirs[attaque][attaque.variante(direction)]
        projectile = Projectile(self, direction, attaque, planches, degats, self.hauteur_tir,
                                self.demi_corps, self.tirs[attaque].get("impact", ()))
        etage.projectiles.append(projectile)
        if avec_son:
            canal = sons.jouer(attaque.son, self.poids_son())
            if attaque.couper_son:
                # Le projectile coupera ce son en s'arrêtant.
                projectile.son_vol = (canal, attaque.son)

    # --- Déplacement ---

    def deplacer(self, direction, dt, etage, obstacles=(), facteur=1.0):
        """Déplace le personnage dans `direction` pendant `dt` secondes, à sa
        vitesse multipliée par `facteur`, en s'arrêtant contre les murs et les
        `obstacles` (hitbox des autres entités)."""
        if direction.length_squared() == 0:
            return
        # Sans normalisation, on irait √2 fois plus vite en diagonale.
        pixels_par_seconde = self.vitesse * facteur * VITESSE_REFERENCE
        self.bouger(direction.normalize() * pixels_par_seconde * dt, etage, obstacles)

    def bouger(self, deplacement, etage, obstacles=()):
        """Décale la hitbox de `deplacement` (px), en s'arrêtant contre les murs et
        les `obstacles`.

        On bouge un axe à la fois, X puis Y, en corrigeant les collisions après
        chacun : on sait ainsi de quel côté repousser, et le personnage glisse le
        long d'un mur au lieu de s'y bloquer.

        Les obstacles déjà chevauchés avant de bouger sont ignorés, sinon la
        correction téléporterait le personnage de l'autre côté (separer_monstres
        les écarte)."""
        obstacles = [o for o in obstacles if not self.hitbox.colliderect(o)]
        lave = not (self.VOLE or self.MARCHE_DANS_LAVE)

        self.hitbox.x += deplacement.x
        for bloc in etage.murs_autour(self.hitbox, lave=lave) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.x > 0:
                    self.hitbox.right = bloc.left
                else:
                    self.hitbox.left = bloc.right

        self.hitbox.y += deplacement.y
        for bloc in etage.murs_autour(self.hitbox, lave=lave) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.y > 0:
                    self.hitbox.bottom = bloc.top
                else:
                    self.hitbox.top = bloc.bottom
