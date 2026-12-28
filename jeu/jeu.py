"""Classe Jeu : la fenêtre et la boucle principale (événements → mise à jour → dessin).

Organisation du dossier jeu/ :
  main.py        point d'entrée
  config.py      tous les réglages
  jeu.py         cette boucle
  commandes.py   touches de chaque action
  images.py      chargement des images
  sons.py        bruitages et musiques
  mixeur_web.py  les sons dans la version navigateur
  interface.py   bande du haut, bouton pause et écrans de fin
  menu.py        fenêtre de lancement, difficulté, pause et règles
  niveau/        grille, génération aléatoire, classe Etage
  entites/       joueur, monstres, objets au sol, projectiles
"""

import asyncio
import math
import random

import pygame

from config import (SON_GEMISSEMENT_MORT, MUSIQUE_MORT_JOUEUR, IMAGE_MUSIQUE_MORT,
                    DUREE_IMAGE_MORT_JOUEUR, ATTENUATION_MONSTRES_MORT, PART_ECRAN_LARGEUR,
                    PART_ECRAN_HAUTEUR, PLEIN_ECRAN, NAVIGATEUR, TAILLE_NAVIGATEUR,
                    HAUTEUR_BANDEAU, TAILLE_CASE, FPS, DT_MAX,
                    DELAI_CARTE_CHEMINS, MARGE_ABANDON, LARGEUR_ETAGE, HAUTEUR_ETAGE, LARGEUR_ARENE,
                    HAUTEUR_ARENE, DIFFICULTES, MODES, CONQUETE, ASCENSION)
import commandes
import sons
from entites.items import loot
from entites.joueur import Joueur
from entites.monstres.monstre import Monstre, attribuer_places, separer_monstres
from images import charger_images
from interface import (dessiner_interface, dessiner_mort, dessiner_victoire,
                       fabriquer_icone_pause, dessiner_bouton_pause, rect_bouton_pause)
from menu import (boutons_menu, boutons_difficulte, bouton_retour, boutons_pause,
                  dessiner_menu, dessiner_difficulte, dessiner_regles, dessiner_pause)
from niveau.etage import Etage
from niveau.grille import (VOISINES_8, case_du_point, cases_proches, centre_case,
                           parcours_en_largeur)


# Actions qui boivent une potion de la réserve (voir commandes.py)
POTIONS = ("vie", "mana")
# États où l'on choisit à la souris : avant la partie, puis pendant la pause. Les règles
# ouvertes depuis la pause ont leur propre état, pour y revenir ensuite.
ETATS_MENU = ("menu", "difficulte", "regles")
ETATS_PAUSE = ("pause", "regles_pause")


def nom_choix(choix, valeur):
    """Nom du mode ou de la difficulté `valeur` dans `choix` (config.MODES ou DIFFICULTES)."""
    return next(nom for nom, v in choix if v == valeur)


class Jeu:
    def __init__(self, avec_menu=False):
        """avec_menu : True pour s'ouvrir sur la fenêtre de lancement ; False (pour les
        tests) pour commencer tout de suite une Conquête en difficulté Normale."""
        pygame.init()
        # Avant set_mode, Info() donne la résolution du bureau ; après, celle de la fenêtre.
        info = pygame.display.Info()
        self.taille_bureau = (info.current_w, info.current_h)
        self.plein_ecran = PLEIN_ECRAN
        self.creer_fenetre()
        self.horloge = pygame.time.Clock()
        self.images = charger_images()
        self.police = pygame.font.Font(None, 24)
        self.polices_fin = {"titre": pygame.font.Font(None, 110),
                            "texte": pygame.font.Font(None, 44),
                            "petit": pygame.font.Font(None, 32),
                            "detail": pygame.font.Font(None, 26)}
        # (reprendre, survol) -> image
        self.icones_pause = {(reprendre, survol): fabriquer_icone_pause(reprendre, survol)
                             for reprendre in (False, True) for survol in (False, True)}
        self.en_cours = True
        self.difficulte = 0
        self.mode = CONQUETE
        if avec_menu:
            # Pas encore de partie : ni étage, ni joueur
            self.etat = "menu"
            pygame.display.set_caption("Rogue Like")
        else:
            self.nouvelle_partie()

    def creer_fenetre(self):
        """Ouvre la fenêtre, ou passe en plein écran. Appelée au lancement puis à chaque
        appui sur F11. En fenêtre, la vue a une taille arrondie à des cases entières."""
        if NAVIGATEUR:
            self.ecran = pygame.display.set_mode(TAILLE_NAVIGATEUR)
        elif self.plein_ecran:
            self.ecran = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            largeur_bureau, hauteur_bureau = self.taille_bureau
            largeur = int(largeur_bureau * PART_ECRAN_LARGEUR) // TAILLE_CASE * TAILLE_CASE
            hauteur = ((int(hauteur_bureau * PART_ECRAN_HAUTEUR) - HAUTEUR_BANDEAU)
                       // TAILLE_CASE * TAILLE_CASE)
            self.ecran = pygame.display.set_mode((largeur, hauteur + HAUTEUR_BANDEAU), pygame.RESIZABLE)
        self.adapter_vue()

    def adapter_vue(self):
        """Calcule la taille de la vue, sous la bande de l'interface, d'après celle de la
        fenêtre. Elle ne dépasse jamais la taille d'un étage."""
        self.ecran = pygame.display.get_surface()
        largeur, hauteur = self.ecran.get_size()
        hauteur = max(hauteur, HAUTEUR_BANDEAU + TAILLE_CASE)    # au moins une case de jeu
        self.taille_vue = (min(largeur, LARGEUR_ETAGE), min(hauteur - HAUTEUR_BANDEAU, HAUTEUR_ETAGE))

    # --- Partie et étages ---

    def nouvelle_partie(self, difficulte=None, mode=None):
        """Commence une partie. Sans argument, garde la difficulté et le mode de la
        précédente."""
        if difficulte is not None:
            self.difficulte = difficulte
        if mode is not None:
            self.mode = mode
        # À faire avant de créer le premier étage, qui les lit ainsi que ses monstres
        Monstre.difficulte = self.difficulte
        Monstre.attenuation = 1.0
        Etage.mode = self.mode
        # Une seule graine pour toute la partie, affichée dans le titre de la fenêtre. Pour revoir
        # les mêmes étages (recherche d'un bug), écrire ici son numéro à la place du tirage.
        # Le loot a son propre générateur, sinon tuer un monstre de plus changerait les
        # étages suivants.
        self.graine = random.randrange(1_000_000)
        self.rng = random.Random(self.graine)
        self.rng_loot = random.Random(self.graine + 1)
        self.joueur = None                  # créé avec le premier étage
        if getattr(self, "etage", None):    # partie précédente
            self.etage.arreter_sons()
        self.etage = None
        # "jeu", "pause", "mourant" (animation de mort), "mort" ou "victoire" (écrans de fin)
        self.etat = "jeu"
        self.depouille_joueur = None        # voir jouer_mort
        self.musique_mort_lancee = False
        self.temps = 0.0                    # durée de la partie, en s
        self.dernier_dragon = 0             # mode Ascension : étage du dernier dragon
        self.etage_suivant()

    def etage_suivant(self, arrivee=None):
        """Crée l'étage suivant, ou termine la partie après le dernier. Le joueur arrive à
        l'endroit de l'escalier qu'il vient de prendre.
        arrivee : son sens de marche à ce moment-là ; il sort d'une porte dans ce sens."""
        if self.etage is None:
            numero, depart, arrivee = 1, None, None
        elif self.etage.est_dernier():
            self.etat = "victoire"
            return
        else:
            numero = self.etage.numero + 1
            depart = self.etage.escalier

        # À savoir avant de créer l'étage : la salle du dragon n'a pas la même taille.
        salle_dragon = Etage.tirer_salle_dragon(numero, self.rng, self.dernier_dragon)
        if salle_dragon:
            self.dernier_dragon = numero
            largeur, hauteur = LARGEUR_ARENE // TAILLE_CASE, HAUTEUR_ARENE // TAILLE_CASE
        else:
            largeur, hauteur = LARGEUR_ETAGE // TAILLE_CASE, HAUTEUR_ETAGE // TAILLE_CASE
        if self.etage:
            self.etage.arreter_sons()
        self.etage = Etage(numero, self.rng, self.images,
                           largeur, hauteur, depart, arrivee, salle_dragon)
        sons.jouer_musique(self.etage.musique)
        # Tout est dessiné dans le « monde », une image de l'étage entier dont on recopie
        # ensuite la partie visible à l'écran (voir dessiner).
        self.monde = pygame.Surface((largeur * TAILLE_CASE, hauteur * TAILLE_CASE)).convert()
        # Le joueur est créé une seule fois : il garde ses PV et son XP d'un étage à l'autre.
        if self.joueur is None:
            self.joueur = Joueur(centre_case(self.etage.depart), self.images,
                                 xp_illimitee=self.mode == ASCENSION)
        else:
            self.joueur.hitbox.center = centre_case(self.etage.depart)
            self.etage.commencer_apparition(self.joueur)
        self.etage.joueur = self.joueur
        self.cartes = {}                    # cartes des distances au joueur, voir calculer_carte
        self.carte_vol = {}
        self.minuterie_carte = 0.0          # 0 : à calculer dès la 1re image
        self.afficher_titre()

    def afficher_titre(self):
        """Titre de la fenêtre pendant la partie."""
        pygame.display.set_caption(
            f"Rogue Like - {nom_choix(MODES, self.mode)} - {nom_choix(DIFFICULTES, self.difficulte)}"
            f" - graine {self.graine} - étage {self.etage.numero}")

    # --- Les trois temps de chaque image ---

    def gerer_evenements(self):
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.en_cours = False
            elif evenement.type == pygame.VIDEORESIZE:
                self.adapter_vue()
            elif evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
                self.cliquer(evenement.pos)
            elif evenement.type == pygame.MOUSEWHEEL and evenement.y and self.etat == "jeu":
                # evenement.y : nombre de crans, positif vers le haut
                self.joueur.tourner_molette(1 if evenement.y > 0 else -1)
            elif (evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 2
                  and self.etat == "jeu"):
                self.joueur.changer_categorie()
            elif evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_ESCAPE:
                    if self.etat in ("regles", "difficulte"):
                        self.etat = "menu"
                    elif self.etat == "pause":
                        self.reprendre()
                    elif self.etat == "regles_pause":
                        self.etat = "pause"
                    elif not NAVIGATEUR:
                        self.en_cours = False
                    # Dans un navigateur, il n'y a pas de fenêtre à fermer.
                    elif self.etat == "jeu":
                        self.mettre_en_pause()
                    elif self.etat in ("victoire", "mort"):
                        self.retour_accueil()
                elif evenement.key == pygame.K_F11 and not NAVIGATEUR:
                    self.plein_ecran = not self.plein_ecran
                    self.creer_fenetre()
                elif self.etat in ETATS_MENU or self.etat in ETATS_PAUSE:
                    pass                    # tout s'y choisit à la souris
                elif self.etat in ("victoire", "mort"):
                    # Nouvelle partie, avec le même mode et la même difficulté
                    if evenement.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.nouvelle_partie()
                elif self.etat == "mourant":
                    pass
                elif potion := commandes.action_de_la_touche(evenement.key, POTIONS):
                    # KEYDOWN et non get_pressed : un appui ne boit qu'une potion.
                    self.joueur.boire_reserve(potion)

    def cliquer(self, position):
        """Clic gauche en `position` : bouton pause, ou boutons de la page affichée. Pendant
        la partie, le clic qui sert à attaquer est lu par le joueur."""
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
                    self.mode = bouton["valeur"]
                    self.etat = "difficulte"
                elif bouton["action"] == "partie":
                    self.nouvelle_partie(bouton["valeur"], self.mode)
                    # Ce clic, encore enfoncé, ne doit pas donner un coup d'épée.
                    self.joueur.ignorer_appuis_en_cours()
                elif bouton["action"] == "regles":
                    self.etat = "regles_pause" if self.etat == "pause" else "regles"
                elif bouton["action"] == "accueil":
                    self.retour_accueil()
                else:                       # "retour"
                    self.etat = "pause" if self.etat == "regles_pause" else "menu"
                return

    def mettre_en_pause(self):
        """Fige la partie et ses bruitages ; la musique continue."""
        self.etat = "pause"
        sons.mixer.pause()

    def reprendre(self):
        """Fin de la pause. Le clic sur le bouton ne doit pas donner un coup d'épée."""
        self.etat = "jeu"
        sons.mixer.unpause()
        self.joueur.ignorer_appuis_en_cours()

    def retour_accueil(self):
        """Abandonne la partie et revient à la fenêtre de lancement, sans aucun son."""
        sons.mixer.unpause()
        sons.mixer.stop()
        self.etage.arreter_sons()
        sons.jouer_musique(None)
        self.etat = "menu"
        pygame.display.set_caption("Rogue Like")

    def mettre_a_jour(self, dt):
        if self.etat in ("mourant", "mort"):
            self.jouer_mort(dt)
            return
        if self.etat != "jeu":
            return
        self.temps += dt
        # Pendant une animation d'escalier ou de porte, tout le reste est figé.
        if self.etage.animation:
            if self.etage.avancer_animation(dt) == "disparition":
                self.etage_suivant(self.etage.sens_entree)
            return
        # Ses coups frappent pendant sa mise à jour.
        self.joueur.mettre_a_jour(dt, self.etage, [m.hitbox for m in self.etage.monstres])
        self.retirer_monstres_morts()
        self.animer_decor(dt)
        self.ramasser_items(dt)

        self.deplacer_monstres(dt)
        self.deplacer_projectiles(dt)

        # Mort du joueur (voir jouer_mort pour la suite)
        if self.joueur.est_mort():
            self.etat = "mourant"
            self.depouille_joueur = self.joueur.mourir()
            self.etage.depouilles.append(self.depouille_joueur)
            sons.jouer(SON_GEMISSEMENT_MORT)
            Monstre.attenuation = ATTENUATION_MONSTRES_MORT
            return

        if self.etage.touche_escalier(self.joueur.hitbox):
            self.etage.commencer_disparition(self.joueur)

    def retirer_monstres_morts(self):
        """Les monstres à 0 PV laissent leur loot et leur dépouille, et donnent leur XP."""
        for monstre in self.etage.monstres:
            if monstre.est_mort():
                xp, objets = loot(monstre, self.images, self.rng_loot, self.etage)
                self.joueur.gagner_xp(xp)
                self.etage.items.extend(objets)
                self.etage.depouilles.append(monstre.mourir(self.images))
        self.etage.monstres = [m for m in self.etage.monstres if not m.est_mort()]

    def deplacer_monstres(self, dt, attaques=True):
        """Chaque monstre se déplace, et attaque sauf si attaques=False. La carte des
        distances n'est recalculée que toutes les DELAI_CARTE_CHEMINS s : l'écart est
        invisible, et le jeu reste fluide."""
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
        """Pendant la mort du joueur, puis derrière l'écran « Vous êtes mort » : les monstres
        bougent sans lancer de nouvelle attaque, et les projectiles finissent leur course
        sans toucher personne.

        La musique de l'étage baisse jusqu'à l'image IMAGE_MUSIQUE_MORT, où part celle de la
        mort. L'écran de fin attend la fin de l'animation et de cette musique."""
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
                # Part du chemin parcouru vers l'image IMAGE_MUSIQUE_MORT
                avancee = ((depouille.image_courante + depouille.temps_image / DUREE_IMAGE_MORT_JOUEUR)
                           / IMAGE_MUSIQUE_MORT)
                sons.baisser_musique(1 - avancee)
        elif depouille.fini and sons.musique_finie():
            self.etat = "mort"

    def animer_decor(self, dt):
        """Ce qui s'anime même pendant la mort du joueur : les dépouilles et la lave."""
        for depouille in self.etage.depouilles:
            depouille.mettre_a_jour(dt)
        self.etage.depouilles = [d for d in self.etage.depouilles if not d.fini]
        self.etage.mettre_a_jour_lave(dt)

    def ramasser_items(self, dt):
        """Anime les objets au sol, et retire ceux qui sont ramassés ou trop vieux."""
        restants = []
        for item in self.etage.items:
            item.mettre_a_jour(dt)
            if item.est_expire():
                continue
            if item.hitbox.colliderect(self.joueur.hitbox) and item.appliquer(self.joueur):
                continue
            restants.append(item)
        self.etage.items = restants

    def deplacer_projectiles(self, dt, avec_cibles=True):
        """Fait avancer les projectiles et retire ceux qui sont finis. Ceux des monstres ne
        touchent que le joueur, et inversement.
        avec_cibles=False : ils ne touchent personne."""
        # Les attaques liées à leur lanceur (colonnes) disparaissent s'il est mort, donc
        # absent de la liste des monstres. Les vrais projectiles continuent leur route.
        gardes = []
        for p in self.etage.projectiles:
            if (getattr(p, "lie_a_la_source", False) and p.source is not None
                    and p.source not in self.etage.monstres):
                p.couper_son()
            else:
                gardes.append(p)
        self.etage.projectiles = gardes
        # On parcourt une copie : un projectile peut en ajouter un autre en touchant
        # (le ricochet du couteau-éclair).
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
        """Cartes des distances au joueur, qui guident les monstres.

        Au lieu de chercher un chemin pour chaque monstre, on fait un seul parcours en
        largeur à partir du joueur : chaque case reçoit le nombre de pas qui l'en sépare. Un
        monstre n'a plus qu'à aller vers la case voisine la plus proche du joueur, ce qui
        lui fait contourner les murs.

        Il y a une carte par gabarit (voir Monstre.gabarit), car un gros monstre ne passe
        que là où son corps tient, et une pour ceux qui volent, où la lave compte comme du
        sol. On s'arrête à la distance où les monstres abandonnent la poursuite."""
        case_joueur = case_du_point(*self.joueur.hitbox.center)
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
        if any(monstre.VOLE for monstre in self.etage.monstres):
            self.carte_vol = parcours_en_largeur(case_joueur, self.etage.vue,
                                                 VOISINES_8, pas_max)

    def vue(self):
        """La partie de l'étage affichée à l'écran : un rectangle centré sur le joueur, que
        clamp_ip garde dans l'étage. Si l'étage est plus petit que la vue, il y est centré."""
        x, y = self.joueur.hitbox.center
        vue = pygame.Rect((0, 0), self.taille_vue)
        vue.center = (round(x), round(y))
        vue.clamp_ip(self.monde.get_rect())
        return vue

    def dessiner(self):
        souris = pygame.mouse.get_pos()
        if self.etat in ETATS_MENU or self.etat == "regles_pause":
            # Une page entière, sans le jeu derrière
            if self.etat == "menu":
                dessiner_menu(self.ecran, self.polices_fin, souris)
            elif self.etat == "difficulte":
                dessiner_difficulte(self.ecran, self.polices_fin, souris, nom_choix(MODES, self.mode))
            else:
                dessiner_regles(self.ecran, self.polices_fin, souris)
            pygame.display.flip()
            return
        vue = self.vue()
        self.dessiner_monde(vue)
        self.afficher_vue(vue)
        dessiner_interface(self.ecran, self.police, self.joueur, self.images,
                           self.polices_fin["petit"], self.etage.numero)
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
        """Dessine l'étage et ses entités aux coordonnées de l'étage. set_clip évite de
        dessiner ce qui est hors de la vue."""
        monde = self.monde
        monde.set_clip(vue)
        self.etage.dessiner(monde)
        for item in self.etage.items:
            item.dessiner(monde)
        # Triées selon le bas de leur hitbox : la plus basse à l'écran est dessinée en
        # dernier, donc devant, ce qui donne l'impression de profondeur. Le joueur est
        # remplacé par l'animation d'escalier ou par sa dépouille s'il y en a une.
        joueur = ([self.joueur] if self.etage.joueur_visible() and self.etat in ("jeu", "pause", "victoire")
                  else [])
        entites = (self.etage.depouilles + self.etage.monstres + joueur
                   + self.etage.projectiles)
        # Une entité peut imposer sa place avec ordre_dessin (voir Colonne).
        for entite in sorted(entites, key=lambda e: getattr(e, "ordre_dessin", e.hitbox.bottom)):
            entite.dessiner(monde)
        self.etage.dessiner_vapeur(monde)
        self.etage.dessiner_animation(monde)
        monde.set_clip(None)

    def afficher_vue(self, vue):
        """Recopie la vue à l'écran, sous la bande de l'interface. Si l'étage est plus petit
        que la vue, il est centré, avec du noir autour."""
        monde = self.monde
        largeur, hauteur = self.ecran.get_size()
        x0 = (largeur - vue.width) // 2         # coin de la vue à l'écran
        y0 = HAUTEUR_BANDEAU + (hauteur - HAUTEUR_BANDEAU - vue.height) // 2
        dedans = vue.clip(monde.get_rect())
        self.ecran.fill((0, 0, 0))
        self.ecran.blit(monde, (x0 + dedans.x - vue.x, y0 + dedans.y - vue.y), dedans)

    async def lancer(self):
        """La boucle principale. async et asyncio.sleep(0) servent à la version navigateur :
        à chaque image, le jeu rend la main à la page, qui sinon serait figée."""
        while self.en_cours:
            # dt : temps écoulé depuis l'image précédente (s). Les déplacements en dépendent,
            # donc la vitesse reste la même si le jeu ralentit. DT_MAX évite un saut à
            # travers un mur après un gel de la fenêtre.
            dt = min(self.horloge.tick(FPS) / 1000, DT_MAX)
            self.gerer_evenements()
            self.mettre_a_jour(dt)
            self.dessiner()
            await asyncio.sleep(0)
        pygame.quit()
