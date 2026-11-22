"""Classes de base : Entite (une hitbox qui se dessine) et Personnage
(une entité qui a des PV et se déplace en respectant les collisions)."""

import pygame

from config import VITESSE_REFERENCE


class Entite:
    def __init__(self, centre, largeur, hauteur, vitesse=0):
        # FRect = rectangle à coordonnées décimales (spécifique à pygame-ce).
        # Avec un Rect classique (entiers), un déplacement de 2,7 px serait
        # arrondi à 2 px à chaque image et le joueur irait trop lentement.
        self.hitbox = pygame.FRect(0, 0, largeur, hauteur)
        self.hitbox.center = centre
        # Statistique de vitesse, relative au joueur (1). 0 = immobile.
        # En pixels par seconde : vitesse × VITESSE_REFERENCE.
        self.vitesse = vitesse

    def dessiner(self, surface):
        """Chaque sorte d'entité (Joueur, Monstre…) redéfinit cette méthode
        pour dessiner son image."""


class Personnage(Entite):
    def __init__(self, centre, largeur, hauteur, vitesse, pv, defense=0):
        super().__init__(centre, largeur, hauteur, vitesse)
        self.pv_max = pv
        self.pv = pv
        self.defense = defense      # retirée de chaque coup reçu (le joueur n'en a pas)

    # --- Points de vie ---

    def recevoir_degats(self, degats, source=None):
        """Retire des PV : les dégâts moins la défense, mais toujours au
        moins 1 (même un monstre très résistant finit par tomber).
        Les PV ne descendent pas sous 0.
        source : l'entité qui frappe (sert au bouclier du joueur, qui ne
        protège que de face ; None si on ne sait pas d'où vient le coup)."""
        perte = max(1, degats - self.defense)
        self.pv = max(0, self.pv - perte)

    def soigner(self, pv):
        """Rend `pv` PV, sans dépasser le maximum."""
        self.pv = min(self.pv_max, self.pv + pv)

    def est_mort(self):
        return self.pv == 0

    # --- Déplacement ---

    def deplacer(self, direction, dt, etage, obstacles=()):
        """Déplace le personnage dans `direction` pendant `dt` secondes, à sa
        vitesse, en s'arrêtant contre les murs et les `obstacles` (hitbox
        des autres entités)."""
        if direction.length_squared() == 0:
            return
        # Normaliser = ramener la longueur du vecteur à 1. Sans ça, (1, 1)
        # mesure √2 ≈ 1,41 : on irait 41 % plus vite en diagonale.
        pixels_par_seconde = self.vitesse * VITESSE_REFERENCE
        self.bouger(direction.normalize() * pixels_par_seconde * dt, etage, obstacles)

    def bouger(self, deplacement, etage, obstacles=()):
        """Décale la hitbox de `deplacement` (en pixels), en s'arrêtant
        contre les murs et les `obstacles`.

        On bouge un axe à la fois : d'abord X, on corrige les collisions,
        puis Y, on corrige. Comme on sait sur quel axe on bougeait, on sait
        de quel côté repousser. Résultat : contre un mur, le personnage
        « glisse » le long au lieu de se bloquer complètement.

        On ignore les obstacles qu'on chevauche DÉJÀ avant de bouger (deux
        monstres apparus collés, par exemple) : sinon, la correction les
        téléporterait d'un côté à l'autre. separer_monstres les écarte.
        """
        obstacles = [o for o in obstacles if not self.hitbox.colliderect(o)]

        self.hitbox.x += deplacement.x
        for bloc in etage.murs_autour(self.hitbox) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.x > 0:
                    self.hitbox.right = bloc.left   # on allait à droite
                else:
                    self.hitbox.left = bloc.right   # on allait à gauche

        self.hitbox.y += deplacement.y
        for bloc in etage.murs_autour(self.hitbox) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.y > 0:
                    self.hitbox.bottom = bloc.top   # on descendait
                else:
                    self.hitbox.top = bloc.bottom   # on montait
