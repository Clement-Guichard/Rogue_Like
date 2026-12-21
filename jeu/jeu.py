"""Classe Jeu : la fenêtre et la boucle principale
(événements → mise à jour → dessin), 60 fois par seconde.

Organisation du dossier jeu/ :
  jeu.py         cette boucle
  images.py      chargement des images du pack
  sons.py        bruitages et musique
  interface.py   bande du haut (barres, potions, symboles) et écrans de fin
  niveau/        grille, génération aléatoire, classe Etage
  entites/       Entite, Personnage, Joueur, items (potions, loot),
                 et monstres/ (un fichier par espèce)
"""

import math
import random

import pygame

from config import (SON_GEMISSEMENT_MORT, MUSIQUE_MORT_JOUEUR, IMAGE_MUSIQUE_MORT,
                    DUREE_IMAGE_MORT_JOUEUR, ATTENUATION_MONSTRES_MORT, PART_ECRAN_LARGEUR,
                    PART_ECRAN_HAUTEUR, PLEIN_ECRAN, HAUTEUR_BANDEAU, TAILLE_CASE, FPS, DT_MAX,
                    DELAI_CARTE_CHEMINS, MARGE_ABANDON, LARGEUR_ETAGE, HAUTEUR_ETAGE, LARGEUR_ARENE,
                    HAUTEUR_ARENE, DIFFICULTES, MODES, CONQUETE, ASCENSION)
from jeu import commandes, sons
from jeu.entites.items import loot
from jeu.entites.joueur import Joueur
from jeu.entites.monstres import separer_monstres
from jeu.entites.monstres.monstre import Monstre, attribuer_places
from jeu.images import charger_images
from jeu.interface import (dessiner_interface, dessiner_mort, dessiner_victoire,
                           fabriquer_icone_pause, dessiner_bouton_pause, rect_bouton_pause)
from jeu.menu import (boutons_menu, boutons_difficulte, bouton_retour, boutons_pause,
                      dessiner_menu, dessiner_difficulte, dessiner_regles, dessiner_pause)
from jeu.niveau.etage import Etage
from jeu.niveau.grille import (VOISINES_8, case_du_point, cases_proches, centre_case,
                               parcours_en_largeur)


# Actions pour boire une potion de la réserve (un appui = une potion) ;
# leurs touches dépendent de la configuration (voir commandes.py).
POTIONS = ("vie", "mana")
# États de la fenêtre de lancement (avant la partie) : choix du mode, de la
# difficulté, page des règles. On y choisit à la souris.
ETATS_MENU = ("menu", "difficulte", "regles")
# États de la pause (partie figée) : la fenêtre de pause, et les règles
# ouvertes depuis elle (« Retour » y ramène à la pause, pas au menu).
ETATS_PAUSE = ("pause", "regles_pause")


def nom_choix(choix, valeur):
    """Nom du mode ou de la difficulté `valeur`, dans `choix` (config.MODES ou
    config.DIFFICULTES, des couples (nom, valeur)). next() prend le 1er nom
    de la liste dont la valeur est la bonne."""
    return next(nom for nom, v in choix if v == valeur)


class Jeu:
    def __init__(self, avec_menu=False):
        """avec_menu : True (main.py) = le jeu s'ouvre sur la fenêtre de
        lancement : on y choisit le mode, puis la difficulté, et la partie commence.
        False (les tests) = une partie Conquête du donjon, en difficulté
        Normale, commence tout de suite."""
        pygame.init()
        # display.Info(), appelé AVANT set_mode, donne la résolution du bureau
        # (après, il donnerait celle de la fenêtre) : on la garde pour la suite.
        info = pygame.display.Info()
        self.taille_bureau = (info.current_w, info.current_h)
        self.plein_ecran = PLEIN_ECRAN
        self.creer_fenetre()
        self.horloge = pygame.time.Clock()
        self.images = charger_images()   # une seule fois, après set_mode
        self.police = pygame.font.Font(None, 24)   # None = police par défaut de Pygame
        self.polices_fin = {"titre": pygame.font.Font(None, 110),
                            "texte": pygame.font.Font(None, 44),
                            "petit": pygame.font.Font(None, 32),
                            "detail": pygame.font.Font(None, 26)}   # menu : petites lignes
        # Images du bouton pause, fabriquées une fois : (reprendre, survol) -> image.
        self.icones_pause = {(reprendre, survol): fabriquer_icone_pause(reprendre, survol)
                             for reprendre in (False, True) for survol in (False, True)}
        self.en_cours = True
        self.difficulte = 0                 # D (voir config.DIFFICULTES) : Normal
        self.mode = CONQUETE                # mode de jeu (voir config.MODES et Etage.mode)
        if avec_menu:
            # État "menu" (fenêtre de lancement : choix du mode), "difficulte"
            # (choix de la difficulté) ou "regles" (page des règles) : pas encore
            # de partie, donc ni étage ni joueur.
            self.etat = "menu"
            pygame.display.set_caption("Rogue Like")
        else:
            self.nouvelle_partie()

    def creer_fenetre(self):
        """Ouvre la fenêtre (ou passe en plein écran), et calcule la taille de
        la vue. Appelée au lancement, puis à chaque appui sur F11.

        En fenêtre : PART_ECRAN_LARGEUR × PART_ECRAN_HAUTEUR de l'écran,
        arrondi à un nombre entier de cases. En plein écran : set_mode((0, 0),
        FULLSCREEN) prend tout l'écran, à sa résolution ; on lit ensuite la
        taille obtenue avec get_size().
        Dans les deux cas : la bande de l'interface (HAUTEUR_BANDEAU px) en
        haut, la vue en dessous. min(…) : sur un très grand écran, la vue ne
        dépasse pas la taille d'un étage (l'étage est alors centré, avec du
        noir autour).
        largeur_vue / hauteur_vue : la vue en CASES entières.
        RESIZABLE : la fenêtre est redimensionnable ; sans ce drapeau, Windows
        grise le bouton « Agrandir ». Quand sa taille change (bouton Agrandir,
        bord tiré à la souris), voir adapter_vue.
        F11 (voir gerer_evenements) : la partie continue, seule la vue change de
        taille (on voit plus ou moins loin). Un étage (ou la salle du dragon)
        plus petit que la vue est centré avec du noir autour ; plus grand, la
        vue suit le joueur."""
        if self.plein_ecran:
            self.ecran = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            largeur_bureau, hauteur_bureau = self.taille_bureau
            largeur = int(largeur_bureau * PART_ECRAN_LARGEUR) // TAILLE_CASE * TAILLE_CASE
            hauteur = ((int(hauteur_bureau * PART_ECRAN_HAUTEUR) - HAUTEUR_BANDEAU)
                       // TAILLE_CASE * TAILLE_CASE)
            self.ecran = pygame.display.set_mode((largeur, hauteur + HAUTEUR_BANDEAU), pygame.RESIZABLE)
        self.adapter_vue()

    def adapter_vue(self):
        """Taille de la vue d'après celle de la fenêtre. Appelée par
        creer_fenetre, et quand le joueur redimensionne la fenêtre
        (VIDEORESIZE) : pygame a déjà agrandi l'image de l'écran, on la
        relit avec display.get_surface()."""
        self.ecran = pygame.display.get_surface()
        largeur, hauteur = self.ecran.get_size()
        hauteur = max(hauteur, HAUTEUR_BANDEAU + TAILLE_CASE)    # fenêtre écrasée : au moins une case de jeu
        self.taille_vue = (min(largeur, LARGEUR_ETAGE), min(hauteur - HAUTEUR_BANDEAU, HAUTEUR_ETAGE))
        self.largeur_vue = self.taille_vue[0] // TAILLE_CASE
        self.hauteur_vue = self.taille_vue[1] // TAILLE_CASE

    # --- Partie et étages ---

    def nouvelle_partie(self, difficulte=None, mode=None):
        """difficulte : D choisi dans la fenêtre de lancement ; mode : CONQUETE
        ou ASCENSION (voir config.MODES). None = garder ceux
        de la partie d'avant (Entrée sur un écran de fin)."""
        if difficulte is not None:
            self.difficulte = difficulte
        if mode is not None:
            self.mode = mode
        # Les monstres lisent la difficulté à leur création, et les étages le
        # mode : on les leur donne AVANT de créer le premier étage (et ses monstres).
        Monstre.difficulte = self.difficulte
        Monstre.attenuation = 1.0           # sons des monstres au volume normal (baissés à la mort du joueur)
        Etage.mode = self.mode
        # Une seule graine pour toute la partie : chaque étage tire ses
        # nombres à la suite dans le même générateur. Rejouer la graine
        # redonne donc la même suite d'étages.
        self.graine = random.randrange(1_000_000)
        self.rng = random.Random(self.graine)
        # Un second générateur pour le loot : si le loot tirait ses nombres
        # dans self.rng, tuer un monstre de plus changerait les étages
        # suivants, et une même graine ne redonnerait plus les mêmes étages.
        self.rng_loot = random.Random(self.graine + 1)
        self.joueur = None                  # créé avec le premier étage
        if getattr(self, "etage", None):    # partie d'avant : on coupe ses sons qui tournent en boucle
            self.etage.arreter_sons()
        self.etage = None
        # État de la partie : "jeu" (on joue), "mourant" (son animation de mort
        # se joue), puis "mort" ; ou "victoire". "mort" et "victoire" : écrans de fin.
        # Selon l'état, la boucle ne fait pas la même chose (voir lancer).
        self.etat = "jeu"
        self.depouille_joueur = None        # sa dépouille, quand il meurt (voir jouer_mort)
        self.musique_mort_lancee = False    # la musique de mort a-t-elle commencé ?
        self.temps = 0.0                    # durée de la partie, en secondes
        self.dernier_dragon = 0             # Ascension : étage du dernier dragon (0 : pas encore)
        self.etage_suivant()

    def etage_suivant(self, arrivee=None):
        """Crée l'étage suivant. Le joueur y arrive à l'endroit exact de
        l'escalier qu'il vient de prendre : les étages sont « empilés ».
        arrivee : son sens de marche quand il a pris l'escalier ; il sort
        alors d'une porte en marchant dans ce sens (l'étage s'en occupe).
        Après le dernier étage, la partie se termine (jamais en Ascension illimitée)."""
        if self.etage is None:              # tout premier étage
            numero, depart, arrivee = 1, None, None   # None = départ au centre, sans porte
        elif self.etage.est_dernier():      # sortie verte : victoire
            self.etat = "victoire"          # le jeu se fige, l'écran de fin s'affiche
            return
        else:
            numero = self.etage.numero + 1
            depart = self.etage.escalier

        # Est-ce la salle du dragon ? (Conquête : le dernier étage ; Ascension :
        # de plus en plus probable depuis le dernier dragon, voir Etage.tirer_salle_dragon.) Sa taille en dépend :
        # LARGEUR_ARENE × HAUTEUR_ARENE (plus grande que la fenêtre, plus petite
        # qu'un étage) ; les autres étages, LARGEUR_ETAGE × HAUTEUR_ETAGE (en cases).
        salle_dragon = Etage.tirer_salle_dragon(numero, self.rng, self.dernier_dragon)
        if salle_dragon:
            self.dernier_dragon = numero
            largeur, hauteur = LARGEUR_ARENE // TAILLE_CASE, HAUTEUR_ARENE // TAILLE_CASE
        else:
            largeur, hauteur = LARGEUR_ETAGE // TAILLE_CASE, HAUTEUR_ETAGE // TAILLE_CASE
        if self.etage:
            self.etage.arreter_sons()       # bouillonnement de la lave de l'étage qu'on quitte
        self.etage = Etage(numero, self.rng, self.images,
                           largeur, hauteur, depart, arrivee, salle_dragon)
        sons.jouer_musique(self.etage.musique)     # la musique de l'étage, en boucle
        # Le « monde » : une image de la taille de l'étage entier, où l'on
        # dessine tout (décor, monstres, joueur, projectiles) avec les vraies
        # coordonnées de l'étage. On en recopie ensuite à l'écran la seule
        # partie visible (voir dessiner). convert() : même format de pixels
        # que l'écran, la copie est plus rapide.
        self.monde = pygame.Surface((largeur * TAILLE_CASE, hauteur * TAILLE_CASE)).convert()
        # Le joueur est créé une seule fois par partie : il garde ses PV et
        # son XP d'un étage à l'autre. Aux étages suivants, on le déplace.
        # En Ascension illimitée, son XP n'a pas de maximum.
        if self.joueur is None:
            self.joueur = Joueur(centre_case(self.etage.depart), self.images,
                                 xp_illimitee=self.mode == ASCENSION)
        else:
            self.joueur.hitbox.center = centre_case(self.etage.depart)
            self.etage.commencer_apparition(self.joueur)   # rien au 1er étage (pas de porte)
        self.etage.joueur = self.joueur     # l'étage connaît le joueur (voir Etage.atk_en_un_point)
        self.cartes = {}                    # cartes des distances au joueur, une par gabarit
        self.carte_vol = {}                 # la même pour ceux qui volent (voir calculer_carte)
        self.minuterie_carte = 0.0          # 0 : à calculer dès la 1re image
        self.afficher_titre()

    def afficher_titre(self):
        """Titre de la fenêtre pendant la partie : mode, difficulté, graine,
        étage, et commandes utilisées (changées par la touche L)."""
        pygame.display.set_caption(
            f"Rogue Like - {nom_choix(MODES, self.mode)} - {nom_choix(DIFFICULTES, self.difficulte)}"
            f" - graine {self.graine} - étage {self.etage.numero}"
            f" - commandes : {commandes.configuration()['nom']}")

    # --- Les trois temps de chaque image ---

    def gerer_evenements(self):
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.en_cours = False
            elif evenement.type == pygame.VIDEORESIZE:
                self.adapter_vue()              # fenêtre agrandie, réduite ou tirée à la souris
            elif evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
                self.cliquer(evenement.pos)     # clic gauche (menu, règles ; en jeu : voir commandes.py)
            elif evenement.type == pygame.MOUSEWHEEL and evenement.y and self.molette_active():
                # Config 2 : la molette choisit l'attaque spéciale.
                # evenement.y : nombre de crans, > 0 vers le haut, < 0 vers le bas.
                self.joueur.tourner_molette(1 if evenement.y > 0 else -1)
            elif (evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 2
                  and self.molette_active()):
                self.joueur.changer_categorie()     # clic sur la molette : contact <-> distance
            elif evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_ESCAPE:
                    if self.etat in ("regles", "difficulte"):
                        self.etat = "menu"      # sur les règles et le choix de difficulté, Échap = retour
                    elif self.etat == "pause":
                        self.reprendre()
                    elif self.etat == "regles_pause":
                        self.etat = "pause"
                    else:
                        self.en_cours = False
                elif evenement.key == pygame.K_F11:
                    # Plein écran <-> fenêtre, à tout moment, même sur les écrans de fin.
                    self.plein_ecran = not self.plein_ecran
                    self.creer_fenetre()
                elif evenement.key == pygame.K_l:
                    # Change de configuration de touches, à tout moment (outil de
                    # Clément : les règles ne décrivent que la config 2).
                    commandes.changer()
                    if self.etat not in ETATS_MENU:
                        self.afficher_titre()
                elif self.etat in ETATS_MENU or self.etat in ETATS_PAUSE:
                    pass                    # on y choisit à la souris
                elif self.etat in ("victoire", "mort"):
                    # Sur les écrans de fin, seules Échap (au-dessus) et Entrée comptent.
                    # Entrée relance une partie, avec une nouvelle graine.
                    # K_KP_ENTER : la touche Entrée du pavé numérique.
                    # Même mode et même difficulté que la partie d'avant.
                    if evenement.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.nouvelle_partie()
                elif self.etat == "mourant":
                    pass                    # pendant sa mort, les touches ne font rien
                elif evenement.key == pygame.K_m:
                    # Outil de test : immortel jusqu'à la fin de la partie, quel que
                    # soit l'étage (le joueur, et donc son attribut, passe d'un étage à l'autre).
                    self.joueur.immortel = True
                elif commandes.action_de_la_touche(evenement.key, POTIONS):
                    # KEYDOWN (et non get_pressed) : garder la touche enfoncée
                    # ne vide pas la réserve d'un coup, il faut un appui par potion.
                    self.joueur.boire_reserve(commandes.action_de_la_touche(evenement.key, POTIONS))
                elif evenement.key == pygame.K_p and not self.etage.animation:
                    # Outil de test : descendre sans marcher ni disparaître. Il sort
                    # quand même d'une porte, dans le sens où il regarde.
                    self.etage_suivant(self.joueur.sens)
                elif evenement.key == pygame.K_g:
                    # Outil de test : armure dorée (XP maximale) et 50 couteaux.
                    self.joueur.test_dragon()

    def molette_active(self):
        """True si la molette choisit l'attaque spéciale : en partie, en config 2."""
        return self.etat == "jeu" and commandes.configuration()["molette"]

    def cliquer(self, position):
        """Clic gauche en `position` (x, y) : sur le menu, choisit le mode (on
        passe au choix de la difficulté) ou ouvre les règles ; sur le choix de
        la difficulté, lance la partie dans le mode choisi ; « Retour » ramène
        au menu. Ailleurs (pendant la partie), le clic ne fait rien."""
        if self.etat in ("jeu", "pause") and rect_bouton_pause(self.ecran).collidepoint(position):
            if self.etat == "jeu":
                self.mettre_en_pause()
            else:
                self.reprendre()
            return
        if self.etat == "menu":
            boutons = boutons_menu(self.ecran)
        elif self.etat == "difficulte":
            boutons = boutons_difficulte(self.ecran)
        elif self.etat in ("regles", "regles_pause"):
            boutons = [bouton_retour(self.ecran)]
        elif self.etat == "pause":
            boutons = boutons_pause(self.ecran)
        else:
            return
        for bouton in boutons:
            if bouton["rect"].collidepoint(position):
                if bouton["action"] == "mode":
                    self.mode = bouton["valeur"]    # retenu jusqu'au choix de la difficulté
                    self.etat = "difficulte"
                elif bouton["action"] == "partie":
                    self.nouvelle_partie(bouton["valeur"], self.mode)
                    # Le clic gauche est encore enfoncé : ce n'est pas un lancer de couteau.
                    self.joueur.ignorer_appuis_en_cours()
                elif bouton["action"] == "regles":
                    # Depuis la pause, les règles ramènent à la pause.
                    self.etat = "regles_pause" if self.etat == "pause" else "regles"
                elif bouton["action"] == "accueil":
                    self.retour_accueil()
                else:                           # "retour"
                    self.etat = "pause" if self.etat == "regles_pause" else "menu"
                return                          # un clic = un seul bouton

    def mettre_en_pause(self):
        """Fige la partie : dans l'état "pause", mettre_a_jour ne fait plus
        rien (ni monstres, ni projectiles, ni chronomètre). mixer.pause()
        met en pause les bruitages en cours (ils reprendront où ils en
        étaient) ; la musique continue."""
        self.etat = "pause"
        pygame.mixer.pause()

    def reprendre(self):
        """Fin de la pause. Le clic sur le bouton est encore enfoncé : en
        config 2, ce n'est pas un coup d'épée."""
        self.etat = "jeu"
        pygame.mixer.unpause()
        self.joueur.ignorer_appuis_en_cours()

    def retour_accueil(self):
        """« Accueil » dans la pause : la partie est abandonnée, on revient à
        la fenêtre de lancement (choix du mode). Tous les sons s'arrêtent :
        bruitages (mixer.stop), boucle de la lave, musique."""
        pygame.mixer.unpause()
        pygame.mixer.stop()
        self.etage.arreter_sons()
        sons.jouer_musique(None)
        self.etat = "menu"
        pygame.display.set_caption("Rogue Like")

    def mettre_a_jour(self, dt):
        if self.etat in ("mourant", "mort"):
            self.jouer_mort(dt)             # derrière l'écran de fin aussi, les monstres bougent
            return
        if self.etat != "jeu":
            return                          # écran de fin : plus rien ne bouge
        self.temps += dt
        # Pendant la disparition dans l'escalier ou l'apparition par la porte,
        # seule l'animation avance : monstres, projectiles et objets sont figés,
        # le joueur ne peut ni bouger ni être touché. Quand il a fini de
        # disparaître, on passe à l'étage suivant.
        if self.etage.animation:
            if self.etage.avancer_animation(dt) == "disparition":
                self.etage_suivant(self.etage.sens_entree)
            return
        # Le joueur ne traverse pas les monstres… Ses coups (épée, techniques)
        # frappent pendant sa mise à jour.
        self.joueur.mettre_a_jour(dt, self.etage, [m.hitbox for m in self.etage.monstres])
        self.retirer_monstres_morts()
        self.animer_decor(dt)
        self.ramasser_items(dt)

        self.deplacer_monstres(dt)
        self.deplacer_projectiles(dt)

        # Plus de PV (et pas immortel) : il meurt. Il laisse sa dépouille, qui
        # joue l'animation de mort, et gémit (voir jouer_mort pour la suite).
        if self.joueur.est_mort():
            self.etat = "mourant"
            self.depouille_joueur = self.joueur.mourir()
            self.etage.depouilles.append(self.depouille_joueur)
            sons.jouer(SON_GEMISSEMENT_MORT)
            Monstre.attenuation = ATTENUATION_MONSTRES_MORT     # les monstres ne couvrent plus le gémissement ni la musique
            return

        # Le joueur pose le pied sur la 1re marche : il disparaît dans
        # l'escalier (l'étage joue l'animation, puis on change d'étage, plus haut).
        if self.etage.touche_escalier(self.joueur.hitbox):
            self.etage.commencer_disparition(self.joueur)

    def retirer_monstres_morts(self):
        """Les monstres tombés à 0 PV laissent leur loot (tout de suite, sous
        leur corps) et leur dépouille, qui joue leur animation de mort, puis
        ils quittent la liste des monstres. On reconstruit la liste avec les
        seuls vivants (retirer des éléments d'une liste pendant qu'on la
        parcourt cause des oublis)."""
        for monstre in self.etage.monstres:
            if monstre.est_mort():
                xp, objets = loot(monstre, self.images, self.rng_loot, self.etage)
                self.joueur.gagner_xp(xp)
                self.etage.items.extend(objets)
                self.etage.depouilles.append(monstre.mourir(self.images))
        self.etage.monstres = [m for m in self.etage.monstres if not m.est_mort()]

    def deplacer_monstres(self, dt, attaques=True):
        """Chaque monstre se déplace (et attaque, sauf attaques=False), sans
        traverser le joueur ni les autres monstres. Ceux qui volent (le dragon)
        suivent la carte où la lave est du sol.
        La carte des distances n'est recalculée que toutes les
        DELAI_CARTE_CHEMINS secondes : les monstres suivent une carte
        vieille d'un dixième de seconde au plus, personne ne le remarque,
        et le calcul ne ralentit pas le jeu."""
        self.minuterie_carte -= dt
        if self.minuterie_carte <= 0:
            self.calculer_carte()
            self.minuterie_carte = DELAI_CARTE_CHEMINS
        monstres = self.etage.monstres
        attribuer_places(monstres, self.joueur, self.etage)
        for monstre in monstres:
            obstacles = [self.joueur.hitbox] + [m.hitbox for m in monstres if m is not monstre]
            carte = self.carte_vol if monstre.VOLE else self.cartes.get(monstre.gabarit, {})
            monstre.mettre_a_jour(dt, self.etage, carte, self.joueur, obstacles, attaques)
        separer_monstres(monstres, self.etage)

    def jouer_mort(self, dt):
        """Pendant la mort du joueur, et derrière l'écran « Vous êtes mort » :
        les monstres continuent de bouger mais ne commencent plus d'attaque
        (celles en cours vont jusqu'au bout) ; les projectiles et colonnes déjà
        lancés finissent leur course sans toucher personne. Les dépouilles et
        la lave continuent de s'animer.
        Musique : celle de l'étage baisse jusqu'au silence pendant les premières
        images, puis la musique de mort part quand il commence à s'évaporer
        (image IMAGE_MUSIQUE_MORT). L'écran « Vous êtes mort » n'apparaît que
        quand la poussière s'est envolée ET que la musique de mort est finie."""
        self.deplacer_monstres(dt, attaques=False)
        self.deplacer_projectiles(dt, avec_cibles=False)
        self.animer_decor(dt)
        if self.etat != "mourant":
            return
        depouille = self.depouille_joueur
        if not self.musique_mort_lancee:
            if depouille.fini or depouille.image_courante >= IMAGE_MUSIQUE_MORT:
                sons.jouer_musique(MUSIQUE_MORT_JOUEUR, boucle=False)
                self.musique_mort_lancee = True
            else:
                # Avancée vers l'image IMAGE_MUSIQUE_MORT (de 0 à 1) : la musique de l'étage baisse d'autant.
                avancee = (depouille.image_courante + depouille.temps_image / DUREE_IMAGE_MORT_JOUEUR) / IMAGE_MUSIQUE_MORT
                sons.baisser_musique(1 - avancee)
        elif depouille.fini and sons.musique_finie():
            self.etat = "mort"

    def animer_decor(self, dt):
        """Ce qui s'anime tout seul, même pendant la mort du joueur : les
        dépouilles (retirées quand leur animation est finie) et, dans la
        salle du dragon, la lave (qui s'évapore une fois le dragon vaincu)."""
        for depouille in self.etage.depouilles:
            depouille.mettre_a_jour(dt)
        self.etage.depouilles = [d for d in self.etage.depouilles if not d.fini]
        self.etage.mettre_a_jour_lave(dt)

    def ramasser_items(self, dt):
        """Anime les objets au sol ; ceux que le joueur touche font leur
        effet. Un objet dont appliquer() renvoie True est ramassé (il
        disparaît) ; sinon il reste (potion alors que la jauge est pleine et
        la réserve pleine, ou petite potion que le joueur vient d'échanger).
        Un objet resté trop longtemps au sol disparaît aussi."""
        restants = []
        for item in self.etage.items:
            item.mettre_a_jour(dt)
            if item.est_expire():
                continue                    # trop vieux : on ne le garde pas
            if item.hitbox.colliderect(self.joueur.hitbox) and item.appliquer(self.joueur):
                continue                    # ramassé : on ne le garde pas
            restants.append(item)
        self.etage.items = restants

    def deplacer_projectiles(self, dt, avec_cibles=True):
        """Fait avancer les projectiles. Ceux des monstres ne touchent que le
        joueur ; ceux du joueur (couteaux) ne touchent que les monstres.
        Les projectiles finis (cible touchée, mur, portée atteinte) sont
        retirés, comme les objets ramassés.
        avec_cibles=False (joueur mort) : ils finissent leur course sans
        toucher personne."""
        # Les attaques liées à leur lanceur (colonnes : sceaux des mages, colonne
        # du dragon ; lie_a_la_source) disparaissent avec lui : un mage tué
        # n'attaque plus. Les projectiles déjà lancés
        # (boules, flèches…) continuent leur route. Les monstres morts ont été
        # retirés juste avant (voir mettre_a_jour) : « source pas dans la liste
        # des monstres » veut dire « lanceur mort ».
        # Leur son (sceau du mage) est coupé en fondu.
        gardes = []
        for p in self.etage.projectiles:
            if (getattr(p, "lie_a_la_source", False) and p.source is not None
                    and p.source not in self.etage.monstres):
                p.couper_son()
            else:
                gardes.append(p)
        self.etage.projectiles = gardes
        # list(...) : on parcourt une COPIE de la liste. Un projectile qui en
        # crée un autre en touchant (le couteau-éclair lance son ricochet) l'ajoute
        # à la vraie liste : le nouveau ne commencera à avancer qu'à l'image suivante.
        for projectile in list(self.etage.projectiles):
            if not avec_cibles:
                cibles = []
            elif projectile.source is self.joueur:
                cibles = self.etage.monstres
            else:
                cibles = [self.joueur]
            projectile.mettre_a_jour(dt, self.etage, cibles)
        self.etage.projectiles = [p for p in self.etage.projectiles if not p.fini]

    def calculer_carte(self):
        """Carte des distances au joueur (aussi appelée carte de Dijkstra
        ou champ de flux).

        Au lieu de calculer un chemin pour chaque monstre, on fait UN SEUL
        parcours en largeur en partant du joueur. On obtient, pour chaque
        case praticable, le nombre de pas qui la sépare du joueur. Un
        monstre n'a plus qu'à aller vers sa case voisine la plus proche :
        il descend la « pente » jusqu'au joueur, en contournant les murs.
        Le coût ne dépend donc pas du nombre de monstres.
        On s'arrête à la distance où les monstres abandonnent la poursuite
        (celle de l'espèce qui détecte de plus loin) : inutile d'aller plus loin.

        Une carte par GABARIT (taille de monstre, voir Monstre.gabarit) : un
        gros monstre ne passe que par les cases où son corps tient. Avec une
        seule carte pour tous (cases à 1 case du mur), les gros monstres
        visaient des cases trop près de la roche et restaient coincés contre
        les coins. Les gabarits sont peu nombreux (2 ou 3 par étage) : on ne
        calcule que ceux des monstres présents.
        Elle part des cases proches du joueur où ce gabarit tient
        (cases_proches) : collé à un mur, le joueur est sur une case où un
        gros monstre ne tient pas.
        """
        case_joueur = case_du_point(*self.joueur.hitbox.center)
        # Distance d'abandon des monstres PRÉSENTS sur l'étage (default=0 : plus
        # aucun monstre) : pas celle du dragon à tous les étages.
        agro = max((monstre.AGRO for monstre in self.etage.monstres), default=0)
        abandon = agro + MARGE_ABANDON
        pas_max = math.ceil(abandon / TAILLE_CASE)
        self.cartes = {}
        for monstre in self.etage.monstres:
            if monstre.VOLE or monstre.gabarit in self.cartes:
                continue
            libres = self.etage.praticables_pour(monstre.gabarit)
            departs = cases_proches(case_joueur, libres, monstre.gabarit)
            self.cartes[monstre.gabarit] = parcours_en_largeur(departs, libres, VOISINES_8, pas_max)
        # Carte de ceux qui volent (le dragon) : la lave y compte comme du sol
        # (etage.vue). Seulement s'il y en a un sur l'étage.
        if any(monstre.VOLE for monstre in self.etage.monstres):
            self.carte_vol = parcours_en_largeur(case_joueur, self.etage.vue,
                                                 VOISINES_8, pas_max)

    def vue(self):
        """La partie de l'étage affichée à l'écran : un rectangle de la taille
        de la fenêtre, centré sur le joueur. clamp_ip le fait rentrer dans
        l'étage : près d'un bord, la vue s'arrête au bord (on ne voit jamais
        hors de l'étage) et le joueur n'est plus au centre.
        Si l'étage est plus petit que la vue (très grand écran), clamp_ip CENTRE la vue
        sur l'étage : elle dépasse alors de l'étage des deux côtés."""
        x, y = self.joueur.hitbox.center
        # La vue n'a pas la taille de la fenêtre : la bande du haut n'en fait pas partie.
        vue = pygame.Rect((0, 0), self.taille_vue)
        vue.center = (round(x), round(y))
        vue.clamp_ip(self.monde.get_rect())
        return vue

    def dessiner(self):
        if self.etat in ETATS_MENU:
            # Pas encore de partie : seulement l'écran du menu, de la difficulté
            # ou des règles.
            # mouse.get_pos() : où est la souris (pour éclairer le bouton survolé).
            souris = pygame.mouse.get_pos()
            if self.etat == "menu":
                dessiner_menu(self.ecran, self.polices_fin, souris)
            elif self.etat == "difficulte":
                dessiner_difficulte(self.ecran, self.polices_fin, souris, nom_choix(MODES, self.mode))
            else:
                dessiner_regles(self.ecran, self.polices_fin, souris)
            pygame.display.flip()
            return
        if self.etat == "regles_pause":
            dessiner_regles(self.ecran, self.polices_fin, pygame.mouse.get_pos())
            pygame.display.flip()
            return
        vue = self.vue()
        self.dessiner_monde(vue)
        self.afficher_vue(vue)
        # L'interface est dessinée dans la bande du haut : elle ne bouge pas
        # avec la vue et ne cache rien du jeu.
        dessiner_interface(self.ecran, self.police, self.joueur, self.images,
                           self.polices_fin["petit"], self.etage.numero)
        souris = pygame.mouse.get_pos()
        if self.etat == "pause":
            dessiner_pause(self.ecran, self.polices_fin, souris)
        if self.etat in ("jeu", "pause"):
            dessiner_bouton_pause(self.ecran, self.icones_pause, self.etat == "pause", souris)
        if self.etat == "victoire":
            dessiner_victoire(self.ecran, self.polices_fin, self.joueur, self.temps)
        elif self.etat == "mort":
            dessiner_mort(self.ecran, self.polices_fin, self.joueur, self.temps,
                          self.etage.numero)
        pygame.display.flip()

    def dessiner_monde(self, vue):
        """Tout est dessiné dans le monde (l'étage entier), aux vraies
        coordonnées : aucune entité n'a besoin de savoir où est la vue.
        set_clip limite le dessin à la vue : ce qui tombe en dehors n'est
        pas dessiné, et ne coûte (presque) rien."""
        monde = self.monde
        monde.set_clip(vue)
        self.etage.dessiner(monde)
        # Les objets sont au sol : dessinés avant (donc sous) les personnages.
        for item in self.etage.items:
            item.dessiner(monde)
        # Monstres et joueur triés selon le bas de leur hitbox : celui qui est
        # plus bas à l'écran est dessiné en dernier, donc devant. Ça donne
        # l'impression de profondeur quand un slime passe devant le joueur.
        # Les projectiles sont triés avec eux : leur hitbox est aussi au sol.
        # Pendant une animation d'escalier, ce n'est pas le joueur qu'on dessine
        # mais l'animation (par-dessus tout, plus bas).
        # Mort (ou en train de mourir) : c'est sa dépouille qu'on dessine, avec les autres.
        joueur = ([self.joueur] if self.etage.joueur_visible() and self.etat in ("jeu", "pause", "victoire")
                  else [])
        entites = (self.etage.depouilles + self.etage.monstres + joueur
                   + self.etage.projectiles)
        # Une entité peut imposer sa place avec ordre_dessin (une colonne : au
        # sol sous tout le monde, puis son pilier devant tout le monde) ;
        # sinon, c'est le bas de sa hitbox.
        for entite in sorted(entites, key=lambda e: getattr(e, "ordre_dessin", e.hitbox.bottom)):
            entite.dessiner(monde)
        self.etage.dessiner_vapeur(monde)       # vapeur de la lave, devant tout le monde
        self.etage.dessiner_animation(monde)
        monde.set_clip(None)

    def afficher_vue(self, vue):
        """Recopie la vue à l'écran, sous la bande de l'interface, centrée dans
        la place qui reste (elle la remplit toute, sauf si l'étage est plus
        petit que l'écran). Le 3e argument de blit est la partie de l'image
        source à copier : la partie de la vue qui est DANS l'étage (clip =
        intersection des deux rectangles). Autour : du noir."""
        monde = self.monde
        largeur, hauteur = self.ecran.get_size()
        x0 = (largeur - vue.width) // 2                                     # coin de la vue à l'écran
        y0 = HAUTEUR_BANDEAU + (hauteur - HAUTEUR_BANDEAU - vue.height) // 2
        dedans = vue.clip(monde.get_rect())
        self.ecran.fill((0, 0, 0))
        self.ecran.blit(monde, (x0 + dedans.x - vue.x, y0 + dedans.y - vue.y), dedans)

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
