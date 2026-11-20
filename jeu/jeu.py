"""Classe Jeu : la boucle principale (événements → mise à jour → dessin)."""

import random

import pygame

from config import PART_ECRAN, TAILLE_CASE, FPS, DT_MAX
from jeu.etage import Etage
from jeu.entites import Joueur
from jeu.images import charger_images


class Jeu:
    def __init__(self):
        pygame.init()
        # Taille de la fenêtre : PART_ECRAN de l'écran du joueur, arrondie à
        # un nombre entier de cases. display.Info(), appelé AVANT set_mode,
        # donne la résolution du bureau.
        info = pygame.display.Info()
        self.largeur_grille = int(info.current_w * PART_ECRAN) // TAILLE_CASE
        self.hauteur_grille = int(info.current_h * PART_ECRAN) // TAILLE_CASE
        self.ecran = pygame.display.set_mode(
            (self.largeur_grille * TAILLE_CASE, self.hauteur_grille * TAILLE_CASE))
        self.horloge = pygame.time.Clock()
        self.images = charger_images()   # une seule fois, après set_mode
        self.en_cours = True
        self.nouvelle_partie()

    def nouvelle_partie(self):
        # Une seule graine pour toute la partie : chaque étage tire ses
        # nombres à la suite dans le même générateur. Rejouer la graine
        # redonne donc la même suite d'étages.
        self.graine = random.randrange(1_000_000)
        self.rng = random.Random(self.graine)
        self.etage = None
        self.etage_suivant()

    def etage_suivant(self):
        """Crée l'étage suivant. Le joueur y arrive à l'endroit exact de
        l'escalier qu'il vient de prendre : les étages sont « empilés ».
        Après le dernier étage, la partie se termine."""
        if self.etage is None:              # tout premier étage
            numero, depart = 1, None        # None = départ au centre
        elif self.etage.est_dernier():      # escalier rouge : fin de partie
            print("Vous êtes sorti du donjon !")
            self.en_cours = False           # la boucle s'arrête, la fenêtre se ferme
            return
        else:
            numero = self.etage.numero + 1
            depart = self.etage.escalier

        self.etage = Etage(numero, self.rng, self.images,
                           self.largeur_grille, self.hauteur_grille, depart)
        self.joueur = Joueur(self.etage.centre_case(self.etage.depart))
        pygame.display.set_caption(
            f"Rogue Like - graine {self.graine} - étage {numero}")

    def gerer_evenements(self):
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.en_cours = False
            elif evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_ESCAPE:
                    self.en_cours = False
                elif evenement.key == pygame.K_r:   # outil de test : descendre sans marcher
                    self.etage_suivant()

    def mettre_a_jour(self, dt):
        self.joueur.mettre_a_jour(dt, self.etage)
        # Le joueur a atteint l'escalier : on descend.
        if self.etage.touche_escalier(self.joueur.hitbox):
            self.etage_suivant()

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
