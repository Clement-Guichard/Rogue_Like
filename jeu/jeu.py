"""Classe Jeu : la boucle principale (événements → mise à jour → dessin)."""

import random

import pygame

from config import LARGEUR_ECRAN, HAUTEUR_ECRAN, FPS, DT_MAX
from jeu.etage import Etage
from jeu.entites import Joueur


class Jeu:
    def __init__(self):
        pygame.init()
        self.ecran = pygame.display.set_mode((LARGEUR_ECRAN, HAUTEUR_ECRAN))
        self.horloge = pygame.time.Clock()
        self.en_cours = True
        self.nouvel_etage()

    def nouvel_etage(self):
        graine = random.randrange(1_000_000)
        pygame.display.set_caption(f"Rogue Like - graine {graine}")
        self.etage = Etage(numero=1, rng=random.Random(graine))
        self.joueur = Joueur(self.etage.centre_case(self.etage.depart))

    def gerer_evenements(self):
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.en_cours = False
            elif evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_ESCAPE:
                    self.en_cours = False
                elif evenement.key == pygame.K_r:   # outil de test
                    self.nouvel_etage()

    def mettre_a_jour(self, dt):
        self.joueur.mettre_a_jour(dt, self.etage)

    def dessiner(self):
        self.etage.dessiner(self.ecran)
        self.joueur.dessiner(self.ecran)
        pygame.display.flip()

    def lancer(self):
        while self.en_cours:
            # tick() attend ce qu'il faut pour tenir FPS images/seconde et
            # renvoie le temps écoulé depuis l'image précédente, en ms.
            # Le déplacement est multiplié par ce temps : la vitesse reste
            # la même même si le PC ralentit.
            # DT_MAX évite un énorme saut (à travers un mur) après un gel
            # de la fenêtre, par exemple quand on la déplace.
            dt = min(self.horloge.tick(FPS) / 1000, DT_MAX)
            self.gerer_evenements()
            self.mettre_a_jour(dt)
            self.dessiner()
        pygame.quit()
