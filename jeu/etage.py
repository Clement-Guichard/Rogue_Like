"""Classe Etage : contient la grille d'un étage et répond aux questions
« cette case est-elle un mur ? », « le joueur touche-t-il l'escalier ? »."""

import math

import pygame

from config import (TAILLE_CASE, TAILLE_BLOC, MUR, COULEUR_SOL,
                    COULEUR_ESCALIER, COULEUR_SORTIE, TAILLE_ESCALIER,
                    PROBA_VEINE_OR, NB_ETAGES)
from jeu.generation import generer_etage


class Etage:
    def __init__(self, numero, rng, images, largeur, hauteur, depart=None):
        self.numero = numero
        self.largeur = largeur      # en cases (dépend de l'écran du joueur)
        self.hauteur = hauteur

        donnees = generer_etage(self.largeur, self.hauteur, rng, depart)
        self.grille = donnees["grille"]
        self.depart = donnees["depart"]
        self.escalier = donnees["escalier"]
        # Provisoire : de simples cases. À l'étape 3, ce sera une liste
        # d'instances de Monstre créées à partir de ces cases.
        self.cases_monstres = donnees["cases_monstres"]
        self.cases_decors = donnees["cases_decors"]

        # Slimes immobiles : on n'utilise que la 1re image de l'animation.
        self.image_slime = images["slime"][0]
        # Le décor ne change jamais pendant l'étage : on le dessine UNE fois
        # dans une image de la taille de l'écran, au lieu de redessiner les
        # milliers de cases à chaque image du jeu.
        self.fond = self.creer_fond(images, rng)

    # --- Conversions entre cases et pixels ---

    @staticmethod
    def rect_case(colonne, ligne):
        """Rectangle Pygame (en pixels) occupé par une case."""
        return pygame.Rect(colonne * TAILLE_CASE, ligne * TAILLE_CASE,
                           TAILLE_CASE, TAILLE_CASE)

    @staticmethod
    def case_du_point(x, y):
        """Case qui contient le point (x, y) en pixels."""
        return int(x // TAILLE_CASE), int(y // TAILLE_CASE)

    def centre_case(self, case):
        """Centre d'une case, en pixels (pratique pour placer une entité)."""
        return self.rect_case(*case).center

    # --- Questions sur le décor ---

    def est_solide(self, colonne, ligne):
        """Vrai si la case bloque le passage. Hors de la grille = solide."""
        if not (0 <= colonne < self.largeur and 0 <= ligne < self.hauteur):
            return True
        return self.grille[ligne][colonne] == MUR

    def murs_autour(self, rect):
        """Liste des rectangles de murs qui touchent la zone de `rect`.

        Plutôt que de tester toutes les cases de la grille, on ne regarde que
        celles que le rectangle recouvre : quelques-unes seulement. C'est ce
        que le joueur utilise pour ses collisions.
        """
        col_min, lig_min = self.case_du_point(rect.left, rect.top)
        # Dernière case touchée : ceil(bord / taille) - 1. Un rectangle qui
        # s'arrête pile au bord d'une case (80.0) ne déborde pas sur la
        # suivante, mais un rectangle à 80.5 si.
        col_max = math.ceil(rect.right / TAILLE_CASE) - 1
        lig_max = math.ceil(rect.bottom / TAILLE_CASE) - 1
        murs = []
        for ligne in range(lig_min, lig_max + 1):
            for colonne in range(col_min, col_max + 1):
                if self.est_solide(colonne, ligne):
                    murs.append(self.rect_case(colonne, ligne))
        return murs

    def est_dernier(self):
        """Vrai si c'est le dernier étage : son escalier mène à la sortie."""
        return self.numero >= NB_ETAGES

    def rect_escalier(self):
        """Carré de l'escalier, en pixels, centré sur sa case. Sa taille
        (TAILLE_ESCALIER) ne dépend pas de celle des cases."""
        rect = pygame.Rect(0, 0, TAILLE_ESCALIER, TAILLE_ESCALIER)
        rect.center = self.centre_case(self.escalier)
        return rect

    def touche_escalier(self, rect):
        """Vrai si `rect` (la hitbox du joueur) chevauche l'escalier.
        L'escalier ne bloque pas : c'est une zone de déclenchement."""
        return rect.colliderect(self.rect_escalier())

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

    def creer_fond(self, images, rng):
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
                    rect = self.rect_case(colonne, ligne)
                    fond.blit(texture, rect, area=rect)

        # Petits décors : posés sur le bas de leur case, avec un léger
        # décalage horizontal au hasard pour ne pas paraître alignés.
        # Ils font partie du fond : joueur et monstres passent par-dessus.
        for case in self.cases_decors:
            image = rng.choice(images["decors"])
            position = image.get_rect(midbottom=self.rect_case(*case).midbottom)
            position.x += rng.randint(-8, 8)
            fond.blit(image, position)

        # Escalier provisoire : le sprite du pack est une grande plateforme
        # de 320 px, inutilisable ici. Carré jaune, rouge au dernier étage.
        if self.est_dernier():
            couleur = COULEUR_SORTIE
        else:
            couleur = COULEUR_ESCALIER
        pygame.draw.rect(fond, couleur, self.rect_escalier())
        return fond

    def dessiner(self, surface):
        surface.blit(self.fond, (0, 0))

        # La slime est bien plus large qu'une case : on la pose « debout »
        # sur le bas de sa case, centrée en largeur.
        for case in self.cases_monstres:
            position = self.image_slime.get_rect(
                midbottom=self.rect_case(*case).midbottom)
            surface.blit(self.image_slime, position)
