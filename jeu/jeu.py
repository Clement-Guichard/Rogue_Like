"""Classe Jeu : la fenêtre et la boucle principale
(événements → mise à jour → dessin), 60 fois par seconde.

Organisation du dossier jeu/ :
  jeu.py         cette boucle
  images.py      chargement des images du pack
  interface.py   barres de PV et d'XP (puis menus)
  niveau/        grille, génération aléatoire, classe Etage
  entites/       Entite, Personnage, Joueur, items (potions, loot),
                 et monstres/ (un fichier par espèce)
"""

import math
import random

import pygame

from config import (PART_ECRAN, TAILLE_CASE, FPS, DT_MAX, DELAI_CARTE_CHEMINS,
                    MARGE_ABANDON, LARGEUR_ETAGE, HAUTEUR_ETAGE, NB_ETAGES)
from jeu import sons
from jeu.entites.items import loot
from jeu.entites.joueur import Joueur
from jeu.entites.monstres import separer_monstres
from jeu.images import charger_images
from jeu.interface import dessiner_interface, dessiner_mort, dessiner_victoire
from jeu.niveau.etage import Etage
from jeu.niveau.grille import (VOISINES_8, case_du_point, centre_case,
                               parcours_en_largeur)


# Touches pour boire une potion de la réserve (un appui = une potion).
TOUCHES_POTIONS = {pygame.K_d: "vie", pygame.K_f: "mana"}


class Jeu:
    def __init__(self):
        pygame.init()
        # Taille de la fenêtre (la « vue ») : PART_ECRAN de l'écran du joueur,
        # arrondie à un nombre entier de cases. display.Info(), appelé AVANT
        # set_mode, donne la résolution du bureau. min(…) : sur un très grand
        # écran, la vue ne dépasse pas la taille d'un étage.
        info = pygame.display.Info()
        self.largeur_vue = min(int(info.current_w * PART_ECRAN), LARGEUR_ETAGE) // TAILLE_CASE
        self.hauteur_vue = min(int(info.current_h * PART_ECRAN), HAUTEUR_ETAGE) // TAILLE_CASE
        self.ecran = pygame.display.set_mode(
            (self.largeur_vue * TAILLE_CASE, self.hauteur_vue * TAILLE_CASE))
        self.horloge = pygame.time.Clock()
        self.images = charger_images()   # une seule fois, après set_mode
        self.police = pygame.font.Font(None, 24)   # None = police par défaut de Pygame
        self.polices_fin = {"titre": pygame.font.Font(None, 110),
                            "texte": pygame.font.Font(None, 44),
                            "petit": pygame.font.Font(None, 32)}
        self.en_cours = True
        self.nouvelle_partie()

    # --- Partie et étages ---

    def nouvelle_partie(self):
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
        self.etage = None
        # État de la partie : "jeu" (on joue), "mourant" (son animation de mort
        # se joue), puis "mort" ; ou "victoire". "mort" et "victoire" : écrans de fin.
        # Selon l'état, la boucle ne fait pas la même chose (voir lancer).
        self.etat = "jeu"
        self.depouille_joueur = None        # sa dépouille, quand il meurt (voir jouer_mort)
        self.temps = 0.0                    # durée de la partie, en secondes
        self.etage_suivant()

    def etage_suivant(self, arrivee=None):
        """Crée l'étage suivant. Le joueur y arrive à l'endroit exact de
        l'escalier qu'il vient de prendre : les étages sont « empilés ».
        arrivee : son sens de marche quand il a pris l'escalier ; il sort
        alors d'une porte en marchant dans ce sens (l'étage s'en occupe).
        Après le dernier étage, la partie se termine."""
        if self.etage is None:              # tout premier étage
            numero, depart, arrivee = 1, None, None   # None = départ au centre, sans porte
        elif self.etage.est_dernier():      # sortie verte : victoire
            self.etat = "victoire"          # le jeu se fige, l'écran de fin s'affiche
            return
        else:
            numero = self.etage.numero + 1
            depart = self.etage.escalier

        # Taille de l'étage, en cases. La salle du dragon a la taille de la
        # fenêtre (elle s'affiche en entier) ; les autres, LARGEUR_ETAGE ×
        # HAUTEUR_ETAGE, bien plus grands que la fenêtre.
        if numero >= NB_ETAGES:
            largeur, hauteur = self.largeur_vue, self.hauteur_vue
        else:
            largeur, hauteur = LARGEUR_ETAGE // TAILLE_CASE, HAUTEUR_ETAGE // TAILLE_CASE
        self.etage = Etage(numero, self.rng, self.images,
                           largeur, hauteur, depart, arrivee)
        sons.jouer_musique(self.etage.musique)     # la musique de l'étage, en boucle
        # Le « monde » : une image de la taille de l'étage entier, où l'on
        # dessine tout (décor, monstres, joueur, projectiles) avec les vraies
        # coordonnées de l'étage. On en recopie ensuite à l'écran la seule
        # partie visible (voir dessiner). convert() : même format de pixels
        # que l'écran, la copie est plus rapide.
        self.monde = pygame.Surface((largeur * TAILLE_CASE, hauteur * TAILLE_CASE)).convert()
        # Le joueur est créé une seule fois par partie : il garde ses PV et
        # son XP d'un étage à l'autre. Aux étages suivants, on le déplace.
        if self.joueur is None:
            self.joueur = Joueur(centre_case(self.etage.depart), self.images)
        else:
            self.joueur.hitbox.center = centre_case(self.etage.depart)
            self.etage.commencer_apparition(self.joueur)   # rien au 1er étage (pas de porte)
        self.etage.joueur = self.joueur     # l'étage connaît le joueur (voir Etage.atk_en_un_point)
        self.carte = {}                     # carte des distances au joueur
        self.carte_vol = {}                 # la même pour ceux qui volent (voir calculer_carte)
        self.minuterie_carte = 0.0          # 0 : à calculer dès la 1re image
        pygame.display.set_caption(
            f"Rogue Like - graine {self.graine} - étage {numero}")

    # --- Les trois temps de chaque image ---

    def gerer_evenements(self):
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.en_cours = False
            elif evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_ESCAPE:
                    self.en_cours = False
                elif self.etat in ("victoire", "mort"):
                    # Sur les écrans de fin, seules Échap (au-dessus) et Entrée comptent.
                    # Entrée relance une partie, avec une nouvelle graine.
                    # K_KP_ENTER : la touche Entrée du pavé numérique.
                    if evenement.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.nouvelle_partie()
                elif self.etat == "mourant":
                    pass                    # pendant sa mort, les touches ne font rien
                elif evenement.key == pygame.K_m:
                    # Outil de test : immortel jusqu'à la fin de la partie, quel que
                    # soit l'étage (le joueur, et donc son attribut, passe d'un étage à l'autre).
                    self.joueur.immortel = True
                elif evenement.key in TOUCHES_POTIONS:
                    # KEYDOWN (et non get_pressed) : garder la touche enfoncée
                    # ne vide pas la réserve d'un coup, il faut un appui par potion.
                    self.joueur.boire_reserve(TOUCHES_POTIONS[evenement.key])
                # A (épée) et S (couteaux) ne sont plus lus ici : on peut les
                # garder enfoncées pour attaquer en continu (Joueur.lire_attaques).
                elif evenement.key == pygame.K_r and not self.etage.animation:
                    # Outil de test : descendre sans marcher ni disparaître. Il sort
                    # quand même d'une porte, dans le sens où il regarde.
                    self.etage_suivant(self.joueur.sens)

    def mettre_a_jour(self, dt):
        if self.etat in ("mourant", "mort"):
            self.jouer_mort(dt)             # derrière l'écran de fin aussi, les attaques finissent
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
        # Les monstres tombés à 0 PV laissent leur loot
        # (tout de suite, sous leur corps) et leur dépouille, qui joue leur
        # animation de mort, puis ils quittent la liste des monstres. On
        # reconstruit la liste avec seulement les vivants (retirer des
        # éléments d'une liste pendant qu'on la parcourt cause des oublis).
        for monstre in self.etage.monstres:
            if monstre.est_mort():
                xp, objets = loot(monstre, self.images, self.rng_loot, self.etage)
                self.joueur.gagner_xp(xp)
                self.etage.items.extend(objets)
                self.etage.depouilles.append(monstre.mourir(self.images))
        self.etage.monstres = [m for m in self.etage.monstres if not m.est_mort()]
        self.animer_decor(dt)
        monstres = self.etage.monstres

        self.ramasser_items(dt)

        # La carte des distances n'est recalculée que toutes les
        # DELAI_CARTE_CHEMINS secondes : les monstres suivent une carte
        # vieille d'un dixième de seconde au plus, personne ne le remarque,
        # et le calcul ne ralentit pas le jeu.
        self.minuterie_carte -= dt
        if self.minuterie_carte <= 0:
            self.calculer_carte()
            self.minuterie_carte = DELAI_CARTE_CHEMINS

        # … et chaque monstre ne traverse ni le joueur ni les autres monstres.
        # Ceux qui volent (le dragon) suivent la carte où la lave est du sol.
        for monstre in monstres:
            obstacles = [self.joueur.hitbox] + [m.hitbox for m in monstres if m is not monstre]
            carte = self.carte_vol if monstre.VOLE else self.carte
            monstre.mettre_a_jour(dt, self.etage, carte, self.joueur, obstacles)
        separer_monstres(monstres, self.etage)

        self.deplacer_projectiles(dt)

        # Plus de PV (et pas immortel) : il meurt. Il laisse sa dépouille, qui
        # joue l'animation de mort ; le reste du jeu se fige (voir jouer_mort).
        if self.joueur.est_mort():
            self.etat = "mourant"
            self.depouille_joueur = self.joueur.mourir()
            self.etage.depouilles.append(self.depouille_joueur)
            return

        # Le joueur pose le pied sur la 1re marche : il disparaît dans
        # l'escalier (l'étage joue l'animation, puis on change d'étage, plus haut).
        if self.etage.touche_escalier(self.joueur.hitbox):
            self.etage.commencer_disparition(self.joueur)

    def jouer_mort(self, dt):
        """Pendant la mort du joueur, et derrière l'écran « Vous êtes mort » :
        les monstres ne bougent plus et ne commencent plus rien, mais leurs
        attaques en cours vont jusqu'au bout (Monstre.finir_attaque), et les
        projectiles et colonnes déjà lancés finissent leur course sans toucher
        personne. Les dépouilles et la lave continuent de s'animer.
        Quand la dépouille du joueur a fini (la poussière s'est envolée), on
        passe à l'écran « Vous êtes mort »."""
        for monstre in self.etage.monstres:
            monstre.finir_attaque(dt, self.joueur, self.etage)
        self.deplacer_projectiles(dt, avec_cibles=False)
        self.animer_decor(dt)
        if self.etat == "mourant" and self.depouille_joueur.fini:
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
        # Les attaques liées à leur lanceur (colonnes et sceaux des mages, os des
        # squelettes, regard du basilic : lie_a_la_source) disparaissent avec
        # lui : un mage tué n'attaque plus. Les projectiles déjà lancés
        # (boules, flèches…) continuent leur route. Les monstres morts ont été
        # retirés juste avant (voir mettre_a_jour) : « source pas dans la liste
        # des monstres » veut dire « lanceur mort ».
        self.etage.projectiles = [p for p in self.etage.projectiles
                                  if not (getattr(p, "lie_a_la_source", False)
                                          and p.source is not None
                                          and p.source not in self.etage.monstres)]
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
        """
        case_joueur = case_du_point(*self.joueur.hitbox.center)
        # Distance d'abandon des monstres PRÉSENTS sur l'étage (default=0 : plus
        # aucun monstre). Avant, on prenait celle du dragon (1000 px) à tous les
        # étages : sur les grands étages, le parcours couvrait presque tout
        # l'étage toutes les 0,15 s, pour rien.
        agro = max((monstre.AGRO for monstre in self.etage.monstres), default=0)
        abandon = agro + MARGE_ABANDON
        pas_max = math.ceil(abandon / TAILLE_CASE)
        self.carte = parcours_en_largeur(case_joueur, self.etage.praticables,
                                         VOISINES_8, pas_max)
        # Carte de ceux qui volent (le dragon) : la lave y compte comme du sol
        # (etage.vue). Sans lave, c'est la même carte : pas de second calcul.
        if self.etage.lave:
            self.carte_vol = parcours_en_largeur(case_joueur, self.etage.vue,
                                                 VOISINES_8, pas_max)
        else:
            self.carte_vol = self.carte

    def vue(self):
        """La partie de l'étage affichée à l'écran : un rectangle de la taille
        de la fenêtre, centré sur le joueur. clamp_ip le fait rentrer dans
        l'étage : près d'un bord, la vue s'arrête au bord (on ne voit jamais
        hors de l'étage) et le joueur n'est plus au centre. Dans la salle du
        dragon, la vue a la taille de l'étage : elle ne bouge pas."""
        x, y = self.joueur.hitbox.center
        vue = self.ecran.get_rect(center=(round(x), round(y)))
        vue.clamp_ip(self.monde.get_rect())
        return vue

    def dessiner(self):
        # Tout est dessiné dans le monde (l'étage entier), aux vraies
        # coordonnées : aucune entité n'a besoin de savoir où est la vue.
        # set_clip limite le dessin à la vue : ce qui tombe en dehors n'est
        # pas dessiné, et ne coûte (presque) rien.
        vue = self.vue()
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
        joueur = ([self.joueur] if self.etage.joueur_visible() and self.etat in ("jeu", "victoire")
                  else [])
        entites = (self.etage.depouilles + self.etage.monstres + joueur
                   + self.etage.projectiles)
        # Une entité peut imposer sa place avec ordre_dessin (le sceau du
        # basilic : au sol sous tout le monde, puis son pilier devant tout le
        # monde). getattr(e, "ordre_dessin", défaut) lit cet attribut s'il
        # existe, sinon prend le bas de la hitbox comme avant.
        for entite in sorted(entites, key=lambda e: getattr(e, "ordre_dessin", e.hitbox.bottom)):
            entite.dessiner(monde)
        self.etage.dessiner_vapeur(monde)       # vapeur de la lave, devant tout le monde
        self.etage.dessiner_animation(monde)
        monde.set_clip(None)
        # On recopie la vue à l'écran : le 3e argument de blit est la partie
        # de l'image source à copier. Son coin haut-gauche arrive en (0, 0).
        self.ecran.blit(monde, (0, 0), vue)
        # L'interface (barres, écrans de fin) est dessinée sur l'écran, par-dessus :
        # elle ne bouge pas avec la vue.
        dessiner_interface(self.ecran, self.police, self.joueur, self.images)
        if self.etat == "victoire":
            dessiner_victoire(self.ecran, self.polices_fin, self.joueur, self.temps, self.graine)
        elif self.etat == "mort":
            dessiner_mort(self.ecran, self.polices_fin, self.joueur, self.temps, self.graine,
                          self.etage.numero)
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
