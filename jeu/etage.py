"""Classe Etage : contient la grille d'un étage et répond aux questions
« cette case est-elle un mur ? », « le joueur touche-t-il l'escalier ? »."""

import math

import pygame

from config import (TAILLE_CASE, LARGEUR_GRILLE, HAUTEUR_GRILLE, MUR, SOL,
                    ESCALIER, COULEUR_MUR, COULEUR_SOL, COULEUR_ESCALIER,
                    COULEUR_MONSTRE)
from jeu.generation import generer_etage

COULEURS_CASES = {MUR: COULEUR_MUR, SOL: COULEUR_SOL, ESCALIER: COULEUR_ESCALIER}


class Etage:
    def __init__(self, numero, rng):
        self.numero = numero
        self.largeur = LARGEUR_GRILLE
        self.hauteur = HAUTEUR_GRILLE

        donnees = generer_etage(self.largeur, self.hauteur, rng)
        self.grille = donnees["grille"]
        self.depart = donnees["depart"]
        self.escalier = donnees["escalier"]
        # Provisoire : de simples cases. À l'étape 3, ce sera une liste
        # d'instances de Monstre créées à partir de ces cases.
        self.cases_monstres = donnees["cases_monstres"]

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

        Plutôt que de tester les 1000 cases de la grille, on ne regarde que
        celles que le rectangle recouvre : quelques-unes seulement. C'est ce
        que le joueur utilisera pour ses collisions.
        """
        col_min, lig_min = self.case_du_point(rect.left, rect.top)
        # Dernière case touchée : ceil(bord / taille) - 1. Un rectangle qui
        # s'arrête pile au bord d'une case (64.0) ne déborde pas sur la
        # suivante, mais un rectangle à 64.5 si.
        col_max = math.ceil(rect.right / TAILLE_CASE) - 1
        lig_max = math.ceil(rect.bottom / TAILLE_CASE) - 1
        murs = []
        for ligne in range(lig_min, lig_max + 1):
            for colonne in range(col_min, col_max + 1):
                if self.est_solide(colonne, ligne):
                    murs.append(self.rect_case(colonne, ligne))
        return murs

    def touche_escalier(self, rect):
        """Vrai si `rect` (la hitbox du joueur) chevauche l'escalier.
        L'escalier ne bloque pas : c'est une zone de déclenchement."""
        return rect.colliderect(self.rect_case(*self.escalier))

    # --- Affichage ---

    def dessiner(self, surface):
        for ligne in range(self.hauteur):
            for colonne in range(self.largeur):
                couleur = COULEURS_CASES[self.grille[ligne][colonne]]
                pygame.draw.rect(surface, couleur, self.rect_case(colonne, ligne))

        # Monstres provisoires : carrés noirs un peu plus petits qu'une case.
        for case in self.cases_monstres:
            carre = self.rect_case(*case).inflate(-8, -8)
            pygame.draw.rect(surface, COULEUR_MONSTRE, carre)
