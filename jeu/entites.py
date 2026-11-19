"""Entités du jeu : tout ce qui a une position et se dessine.

Entite
└── Personnage  (vitesse, déplacement avec collisions)
    └── Joueur  (piloté au clavier)
"""

import pygame

from config import TAILLE_HITBOX_JOUEUR, VITESSE_JOUEUR, COULEUR_JOUEUR


class Entite:
    def __init__(self, centre, taille, couleur):
        # FRect = rectangle à coordonnées décimales (spécifique à pygame-ce).
        # Avec un Rect classique (entiers), un déplacement de 2,7 px serait
        # arrondi à 2 px à chaque image et le joueur irait trop lentement.
        self.hitbox = pygame.FRect(0, 0, taille, taille)
        self.hitbox.center = centre
        self.couleur = couleur

    def dessiner(self, surface):
        pygame.draw.rect(surface, self.couleur, self.hitbox)


class Personnage(Entite):
    def __init__(self, centre, taille, couleur, vitesse):
        super().__init__(centre, taille, couleur)
        self.vitesse = vitesse          # en pixels par seconde

    def deplacer(self, direction, dt, etage):
        """Déplace le personnage dans `direction` pendant `dt` secondes,
        en s'arrêtant contre les murs.

        On bouge un axe à la fois : d'abord X, on corrige les collisions,
        puis Y, on corrige. Comme on sait sur quel axe on bougeait, on sait
        de quel côté repousser. Résultat : contre un mur, le personnage
        « glisse » le long au lieu de se bloquer complètement.
        """
        if direction.length_squared() == 0:
            return
        # Normaliser = ramener la longueur du vecteur à 1. Sans ça, (1, 1)
        # mesure √2 ≈ 1,41 : on irait 41 % plus vite en diagonale.
        deplacement = direction.normalize() * self.vitesse * dt

        self.hitbox.x += deplacement.x
        for mur in etage.murs_autour(self.hitbox):
            if self.hitbox.colliderect(mur):
                if deplacement.x > 0:
                    self.hitbox.right = mur.left    # on allait à droite
                else:
                    self.hitbox.left = mur.right    # on allait à gauche

        self.hitbox.y += deplacement.y
        for mur in etage.murs_autour(self.hitbox):
            if self.hitbox.colliderect(mur):
                if deplacement.y > 0:
                    self.hitbox.bottom = mur.top    # on descendait
                else:
                    self.hitbox.top = mur.bottom    # on montait


class Joueur(Personnage):
    def __init__(self, centre):
        super().__init__(centre, TAILLE_HITBOX_JOUEUR, COULEUR_JOUEUR,
                         VITESSE_JOUEUR)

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

    def mettre_a_jour(self, dt, etage):
        self.deplacer(self.lire_clavier(), dt, etage)
