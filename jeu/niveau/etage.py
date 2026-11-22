"""Classe Etage : un étage complet (grille, décor, escalier, monstres).

Elle répond aux questions du reste du jeu : « quels murs touchent ce
rectangle ? », « le joueur touche-t-il l'escalier ? », et choisit quels
monstres apparaissent.
"""

import math

import pygame

from config import (TAILLE_CASE, TAILLE_BLOC, MUR, COULEUR_SOL,
                    COULEUR_ESCALIER, COULEUR_SORTIE, TAILLE_ESCALIER,
                    PROBA_VEINE_OR, NB_ETAGES)
from jeu.entites.monstres import Dragon
from jeu.niveau.apparitions import tirer_monstre
from jeu.niveau.generation import generer_etage
from jeu.niveau.grille import case_du_point, centre_case, entouree_de_sol


def rect_case(colonne, ligne):
    """Rectangle Pygame (en pixels) occupé par une case."""
    return pygame.Rect(colonne * TAILLE_CASE, ligne * TAILLE_CASE,
                       TAILLE_CASE, TAILLE_CASE)


class Etage:
    def __init__(self, numero, rng, images, largeur, hauteur, depart=None):
        self.numero = numero
        self.largeur = largeur      # en cases (dépend de l'écran du joueur)
        self.hauteur = hauteur

        donnees = generer_etage(largeur, hauteur, rng, depart)
        self.grille = donnees["grille"]
        self.depart = donnees["depart"]
        self.escalier = donnees["escalier"]

        # Zone de l'escalier, en pixels : un carré de TAILLE_ESCALIER centré
        # sur sa case. Calculée une fois ici (elle ne bouge pas).
        self.zone_escalier = pygame.Rect(0, 0, TAILLE_ESCALIER, TAILLE_ESCALIER)
        self.zone_escalier.center = centre_case(self.escalier)

        # Cases « praticables » : celles dont les 8 voisines sont du sol. Un
        # monstre centré sur l'une d'elles ne touche pas la roche ; la
        # recherche de chemin ne passe que par elles (voir Jeu.calculer_carte).
        self.praticables = {(x, y) for y in range(hauteur) for x in range(largeur)
                            if entouree_de_sol(self.grille, (x, y), 1)}

        # Le décor ne change jamais pendant l'étage : on le dessine UNE fois
        # dans une image de la taille de l'écran, au lieu de redessiner les
        # milliers de cases à chaque image du jeu.
        self.fond = self.creer_fond(images, rng, donnees["cases_decors"])

        self.monstres = self.creer_monstres(donnees["cases_monstres"], images, rng)
        self.items = []             # objets au sol (potions laissées par les monstres)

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

    # --- Questions posées par le reste du jeu ---

    def est_solide(self, colonne, ligne):
        """Vrai si la case bloque le passage. Hors de la grille = solide."""
        if not (0 <= colonne < self.largeur and 0 <= ligne < self.hauteur):
            return True
        return self.grille[ligne][colonne] == MUR

    def murs_autour(self, rect):
        """Liste des rectangles de murs qui touchent la zone de `rect`.

        Plutôt que de tester toutes les cases de la grille, on ne regarde que
        celles que le rectangle recouvre : quelques-unes seulement. C'est ce
        qu'utilisent les personnages pour leurs collisions.
        """
        col_min, lig_min = case_du_point(rect.left, rect.top)
        # Dernière case touchée : ceil(bord / taille) - 1. Un rectangle qui
        # s'arrête pile au bord d'une case (80.0) ne déborde pas sur la
        # suivante, mais un rectangle à 80.5 si.
        col_max = math.ceil(rect.right / TAILLE_CASE) - 1
        lig_max = math.ceil(rect.bottom / TAILLE_CASE) - 1
        return [rect_case(colonne, ligne)
                for ligne in range(lig_min, lig_max + 1)
                for colonne in range(col_min, col_max + 1)
                if self.est_solide(colonne, ligne)]

    def est_dernier(self):
        """Vrai si c'est le dernier étage : son escalier mène à la sortie."""
        return self.numero >= NB_ETAGES

    def touche_escalier(self, rect):
        """Vrai si `rect` (la hitbox du joueur) chevauche l'escalier.
        L'escalier ne bloque pas : c'est une zone de déclenchement."""
        return rect.colliderect(self.zone_escalier)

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

        # Escalier provisoire : le sprite du pack est une grande plateforme
        # de 320 px, inutilisable ici. Carré jaune, rouge au dernier étage.
        couleur = COULEUR_SORTIE if self.est_dernier() else COULEUR_ESCALIER
        pygame.draw.rect(fond, couleur, self.zone_escalier)
        return fond

    def dessiner(self, surface):
        """Dessine le décor. Les monstres et le joueur sont dessinés par Jeu,
        triés du haut vers le bas de l'écran."""
        surface.blit(self.fond, (0, 0))
