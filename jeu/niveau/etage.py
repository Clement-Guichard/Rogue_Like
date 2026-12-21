"""Classe Etage : un étage complet (grille, décor, escalier, monstres).

Elle répond aux questions du reste du jeu : « quels murs touchent ce
rectangle ? », « le joueur touche-t-il l'escalier ? », et choisit quels
monstres apparaissent.

Elle gère aussi les passages d'un étage à l'autre (pas le Joueur) :
  - la disparition du joueur dans l'escalier (il rapetisse en descendant
    les marches) ;
  - à l'étage suivant, son apparition par une porte creusée dans le mur
    derrière lui : il en sort en marchant dans le sens où il a pris
    l'escalier.
Pendant ces animations, le joueur n'est pas dessiné et le jeu est figé
(voir Jeu.mettre_a_jour).
"""

import math
import random

import pygame

from config import (TAILLE_CASE, TAILLE_BLOC, MUR, COULEUR_SOL, TEINTE_SORTIE_FERMEE, NB_ETAGES,
                    CHANCES_SALLE_DRAGON, CONQUETE, ASCENSION, MARGE_MURS, ECHELLE_JOUEUR,
                    HITBOX_JOUEUR, DUREES_DISPARITION, DUREES_APPARITION, INTERVALLE_COLONNES, LAVE,
                    SOL, DUREE_IMAGE_LAVE, MARGE_HAUT_LAVE, ECHELLE, DUREE_EVAPORATION,
                    FONDU_CASE_LAVE, COULEUR_LAVE_REFROIDIE, PROBA_VAPEUR, DUREE_VAPEUR,
                    MONTEE_VAPEUR, RAYONS_VAPEUR, COULEUR_VAPEUR, OPACITE_VAPEUR,
                    SON_ENTREE_ESCALIER, SON_ARRIVEE_PORTE, SON_BOUILLONNEMENT_LAVE,
                    SON_EVAPORATION_LAVE, MUSIQUE_VICTOIRE, MUSIQUE_ETAGE)
from jeu import sons
from jeu.entites.monstres import Dragon
from jeu.entites.monstres.monstre import Monstre
from jeu.entites.zone import Colonne
from jeu.images import agrandir, cases_flaque
from jeu.niveau.arene import generer_arene, sans_lave
from jeu.niveau.apparitions import tirer_monstres
from jeu.niveau.generation import generer_etage
from jeu.niveau.grille import case_du_point, centre_case, entouree_de_sol
from jeu.niveau.sorties import (SENS_ENTREE, placement_porte, point_avant, rect_escalier,
                                zone_declenchement)

# Où poser la 1re image d'une animation d'escalier, par rapport à l'image 0
# de la marche du joueur dans le même sens (décalage de leurs coins
# haut-gauche, en px du sprite). Les planches sont plus grandes que la marche
# du côté où il avance : la disparition vers la droite a 40 colonnes de plus
# à droite (vers la gauche, son miroir, les a à gauche) ; l'apparition de face
# a 2 lignes de plus en haut, celle vers la droite 30 colonnes à gauche.
DECALAGES_ANIMATION = {
    "disparition_dos": (0, 0), "disparition_face": (0, 0),
    "disparition_droite": (0, 0), "disparition_gauche": (-40, 0),
    "apparition_dos": (0, 0), "apparition_face": (0, -2),
    "apparition_droite": (-30, 0), "apparition_gauche": (0, 0),
}


def rect_case(colonne, ligne):
    """Rectangle Pygame (en pixels) occupé par une case."""
    return pygame.Rect(colonne * TAILLE_CASE, ligne * TAILLE_CASE,
                       TAILLE_CASE, TAILLE_CASE)


class Etage:
    # Mode de jeu (voir config.MODES), le même pour tous les étages de la partie :
    # un attribut de la CLASSE, écrit par Jeu.nouvelle_partie.
    #   CONQUETE : Conquête du donjon : NB_ETAGES étages, le dernier est la salle
    #       du dragon, son escalier mène à la sortie (victoire).
    #   ASCENSION : Ascension illimitée : étages sans fin ; salle du dragon
    #       de plus en plus probable depuis la précédente (voir tirer_salle_dragon) ; les monstres
    #       deviennent plus forts à chaque étage (E, voir Monstre.__init__).
    mode = CONQUETE

    @staticmethod
    def tirer_salle_dragon(numero, rng, dernier_dragon):
        """L'étage `numero` sera-t-il la salle du dragon ? Jeu le demande
        AVANT de créer l'étage, car la salle n'a pas la même taille.
        Conquête : le dernier étage, toujours.
        Ascension : dernier_dragon = numéro du dernier étage où le dragon est
        apparu (0 : pas encore). La chance dépend du nombre d'étages depuis
        (config.CHANCES_SALLE_DRAGON : 0 au 1er, 1/30 au 2e… 1/2 au 5e) ;
        au-delà du 5e, min(…) garde la dernière valeur (1/2) jusqu'à ce qu'il
        apparaisse. Exemple : dragon à l'étage 8 -> étage 9 : place 0 (chance 0),
        étage 10 : place 1 (1/30)… étage 13 : place 4 (1/2), étage 14 : 1/2 aussi.
        rng.random() : un nombre entre 0 et 1.
        En Conquête, on ne tire rien : une même graine redonne les mêmes étages
        qu'avant l'ajout des modes."""
        if Etage.mode == CONQUETE:
            return numero >= NB_ETAGES
        place = min(numero - dernier_dragon - 1, len(CHANCES_SALLE_DRAGON) - 1)
        return rng.random() < CHANCES_SALLE_DRAGON[place]

    def __init__(self, numero, rng, images, largeur, hauteur, depart=None, arrivee=None,
                 salle_dragon=False):
        """arrivee : sens de marche du joueur quand il a pris l'escalier de
        l'étage du dessus ("dos", "face", "droite", "gauche"), ou None (1er
        étage, ou touche P de test sans animation) : il sortira d'une porte
        en marchant dans ce sens.
        salle_dragon : True = cet étage est la salle du dragon (voir
        tirer_salle_dragon)."""
        self.numero = numero
        self.salle_dragon = salle_dragon
        # E (mode Ascension) : le nombre d'étages déjà franchis, donc + 1 à chaque
        # étage. Toujours 0 en Conquête. Les monstres le lisent à leur création.
        self.e = numero - 1 if Etage.mode == ASCENSION else 0
        # Musique d'ambiance de l'étage (un Son de config.py). Jouée en boucle
        # par Jeu.etage_suivant (voir sons.py).
        self.musique = MUSIQUE_ETAGE
        self.largeur = largeur      # en cases (LARGEUR_ETAGE ; salle du dragon : LARGEUR_ARENE)
        self.hauteur = hauteur

        # La salle du dragon (arene.py) : grande, avec la lave au centre, et une
        # porte à gauche. Les autres étages sont tirés au hasard (generation.py).
        # Les deux renvoient le même dictionnaire.
        if self.salle_dragon:
            donnees = generer_arene(largeur, hauteur, rng, cases_flaque(images["lave"]))
        else:
            donnees = generer_etage(largeur, hauteur, rng, depart, arrivee)
        self.grille = donnees["grille"]
        self.depart = donnees["depart"]
        self.escalier = donnees["escalier"]

        # Escalier, collé à un mur, ouvert du côté `cote_escalier` (voir sorties.py).
        # pygame.Rect accepte un tuple (x, y, largeur, hauteur).
        self.cote_escalier = donnees["cote_escalier"]
        rect = rect_escalier(self.escalier, self.cote_escalier)
        self.zone_escalier = pygame.Rect(rect)
        # Partie de l'escalier au-delà du nez de la 1re marche : y poser le pied
        # déclenche la descente.
        self.zone_entree = pygame.Rect(zone_declenchement(rect, self.cote_escalier))
        self.image_escalier = images["escaliers"][self.cote_escalier]
        # Sortie fermée du dernier étage : la même image teintée de rouge.
        # BLEND_RGB_MULT multiplie chaque couleur (la transparence ne change pas).
        self.image_sortie_fermee = self.image_escalier.copy()
        self.image_sortie_fermee.fill(TEINTE_SORTIE_FERMEE, special_flags=pygame.BLEND_RGB_MULT)

        # Porte d'arrivée (aux étages suivants) : où la dessiner, où se tient
        # le joueur quand il en est sorti. Elle fait partie du fond.
        # Le sens de sortie peut différer du sens d'entrée (voir
        # sorties.choisir_sens_sortie) : on prend celui choisi par la génération.
        self.arrivee = donnees["sens_sortie"]
        self.porte = None
        if self.arrivee:
            self.porte = placement_porte(self.depart, self.arrivee, HITBOX_JOUEUR[1] / 2)
        # Animation en cours (disparition ou apparition), ou None. Voir commencer_animation.
        self.animation = None
        self.joueur_parti = False   # vrai quand il a fini de disparaître dans l'escalier
        self.animations_joueur = images["escalier_joueur"]

        # Cases praticables (pour marcher) et cases « vues » (pour viser) : voir
        # calculer_praticables.
        self.calculer_praticables()

        # Le décor ne change jamais pendant l'étage : on le dessine UNE fois
        # dans une image de la taille de l'étage, au lieu de redessiner les
        # milliers de cases à chaque image du jeu.
        self.fond = self.creer_fond(images, rng, donnees["cases_decors"])
        if self.porte:
            self.fond.blit(images["portes"][self.porte["cote"]], self.porte["coin"])

        self.monstres = self.creer_monstres(donnees["cases_monstres"], images, rng)
        self.items = []             # objets au sol (potions laissées par les monstres)
        self.projectiles = []       # attaques à distance en vol (et colonnes, voir atk_en_un_point)
        # Le joueur, donné par Jeu dès qu'il est sur l'étage : l'étage connaît
        # ainsi en temps réel la position de tout le monde (monstres et joueur).
        self.joueur = None
        self.depouilles = []        # animations de mort en cours (voir Depouille)
        # Lave de la salle du dragon (aucune aux autres étages) : voir preparer_lave.
        self.preparer_lave(images, donnees.get("cases_lave", ()), donnees.get("coin_lave"))

    def creer_monstres(self, cases, images, rng):
        """Un monstre par case. C'est l'étage qui décide de ce qui apparaît
        (voir apparitions.py) ; les classes de monstres ne tirent rien.
        Dans la salle du dragon, un seul monstre : le dragon, sur la première case
        tirée (déjà loin du départ, comme toutes les cases de monstres).
        Les monstres lisent E (Monstre.e) à leur création : on le leur donne avant."""
        Monstre.e = self.e
        if self.salle_dragon:
            return [Dragon(centre_case(cases[0]), images, 1)] if cases else []
        # zip associe chaque case à un monstre tiré. S'il y a moins de cases
        # que de monstres (étage trop encombré), les derniers ne sont pas posés.
        tirage = tirer_monstres(self.numero, rng)
        return [espece(centre_case(case), images, puissance)
                for case, (espece, puissance) in zip(cases, tirage)]

    # --- Attaques gérées par l'étage ---

    def atk_en_un_point(self, sprite, degats, moment, hitbox, repetitions=1, source=None,
                        son=None, quand_touche=None):
        """Attaque en forme de colonne, sous les pieds du joueur.

        sprite      : animation à faire apparaître sous lui (SpriteAuSol, voir zone.py) ;
        degats      : dégâts infligés s'il est touché ;
        moment      : secondes entre l'apparition et le coup (avant la fin de l'animation) ;
        hitbox      : (rx, ry) demi-axes en px de l'ellipse dangereuse, centrée sous lui ;
                      il est touché si le centre de SA hitbox y est encore au moment du coup ;
        repetitions : nombre total de colonnes (1 = une seule) ;
                      Elles sont lancées à INTERVALLE_COLONNES s (0,7) d'intervalle,
                      le même pour tous les monstres ; chacune se pose là où se
                      trouve alors le joueur (les animations se chevauchent) ;
        source      : le monstre qui attaque (facultatif) ;
        son         : Son joué à l'apparition de CHAQUE colonne (None : muette) ;
        quand_touche : fonction appelée si elle touche (brûlure du dragon ; None : rien).

        Le monstre appelle cette méthode avec ses propres réglages et délègue
        le reste : la Colonne est rangée avec les projectiles, Jeu la fait
        avancer et la dessine comme eux."""
        if self.joueur is None or repetitions < 1:
            return 0.0
        # Une Colonne par répétition, toutes créées maintenant : la k-ième
        # attend k × INTERVALLE_COLONNES secondes avant d'apparaître (k = 0, 1, 2…).
        for k in range(repetitions):
            self.projectiles.append(Colonne(self, source, sprite, degats, moment, hitbox,
                                            delai=k * INTERVALLE_COLONNES, son=son,
                                            quand_touche=quand_touche))
        # Durée de toute l'attaque, renvoyée au monstre (il reste bloqué jusque-là) :
        # la dernière colonne part (repetitions - 1) × l'intervalle après la
        # première, puis joue toute son animation.
        return (repetitions - 1) * INTERVALLE_COLONNES + sum(d for _, d in sprite.sequence)

    def monstres_proches(self, position, rayon, exclus=()):
        """Les monstres dont le centre de la hitbox est à moins de `rayon` px
        de `position`, du plus proche au plus éloigné. exclus : monstres à
        ne pas compter (ceux que le ricochet a déjà touchés)."""
        x, y = position

        def distance(monstre):
            mx, my = monstre.hitbox.center
            return math.hypot(mx - x, my - y)

        proches = [m for m in self.monstres if m not in exclus and distance(m) <= rayon]
        return sorted(proches, key=distance)

    def ligne_degagee(self, a, b, pas=4):
        """Vrai si aucun mur (roche) ne coupe le segment de a à b (points en
        px, au niveau du sol). On regarde un point tous les `pas` px : le long
        du segment, le point d'avancement t va de 0 (en a) à 1 (en b). La lave
        ne bloque pas (lave=False) : l'éclair passe au-dessus."""
        (ax, ay), (bx, by) = a, b
        n = max(1, int(math.hypot(bx - ax, by - ay) // pas))
        for i in range(n + 1):
            t = i / n
            if self.est_solide(*case_du_point(ax + (bx - ax) * t, ay + (by - ay) * t), lave=False):
                return False
        return True

    # --- Salle du dragon : la lave ---

    def calculer_praticables(self):
        """Cases « praticables » : celles dont les 8 voisines sont du sol. Un
        monstre centré sur l'une d'elles ne touche pas la roche ; la
        recherche de chemin ne passe que par elles (voir Jeu.calculer_carte).
        La lave compte comme du mur : on ne marche pas dessus (sans_lave).

        `vue` : la même chose, mais la lave compte comme du sol, car elle ne
        cache rien. Elle sert à savoir si un monstre VOIT le joueur (le dragon
        qui pose une colonne de feu de l'autre côté de la lave). Sans lave,
        vue et praticables sont identiques (on ne calcule alors qu'un ensemble).
        Recalculées quand la lave s'évapore."""
        def entourees(grille):
            return {(x, y) for y in range(self.hauteur) for x in range(self.largeur)
                    if entouree_de_sol(grille, (x, y), 1)}
        self.vue = entourees(self.grille)
        a_de_la_lave = any(LAVE in ligne for ligne in self.grille)
        # Grille « pour marcher » : la lave y est du mur.
        self.grille_marche = sans_lave(self.grille) if a_de_la_lave else self.grille
        self.praticables = entourees(self.grille_marche) if a_de_la_lave else self.vue
        # Cases de chaque taille de monstre (voir praticables_pour), recalculées à la demande.
        self.praticables_gabarits = {(1, 1): self.praticables}

    def praticables_pour(self, gabarit):
        """Cases où un monstre de ce `gabarit` (rx, ry) peut se tenir, centré,
        sans toucher la roche ni la lave : toutes les cases à rx cases à gauche
        et à droite, et à ry cases au-dessus et en dessous, sont du sol (voir
        Monstre.gabarit). (1, 1) = les praticables. Calculées la première fois
        qu'on les demande, puis gardées (une fois par taille et par étage)."""
        if gabarit not in self.praticables_gabarits:
            rx, ry = gabarit
            self.praticables_gabarits[gabarit] = {
                case for case in self.praticables
                if entouree_de_sol(self.grille_marche, case, rx, ry)}
        return self.praticables_gabarits[gabarit]

    def preparer_lave(self, images, cases_lave, coin_lave):
        """Images de la lave, préparées une fois (rien sans lave).

        La flaque est UNE image par étape de l'animation (LaveFlaque.png),
        dessinée en entier ; `coin_lave` est la case du coin haut-gauche de
        son rectangle (voir arene.py). Au-dessus de la flaque, l'image a une
        marge (MARGE_HAUT_LAVE) pour la fumée : on la dessine donc plus haut.
        On garde aussi le morceau de chaque case de lave et de ses voisines
        (le dessin déborde un peu des cases) : pendant l'évaporation, chaque
        case est dessinée à part (voir dessiner_lave)."""
        self.lave = set(cases_lave)     # cases encore en lave : le joueur s'y brûle, les monstres l'évitent
        self.temps_lave = 0.0
        self.evaporation = None         # s depuis le début de l'évaporation (None : pas commencée)
        self.vapeurs = []               # bouffées de vapeur en cours : {"x", "y", "age"}
        self.canal_lave = None          # canal qui joue le bouillonnement en boucle (voir regler_son_lave)
        if not self.lave:
            return
        # Un hasard à part, pour le seul décor : il ne change pas les étages
        # tirés avec la graine de la partie.
        self.hasard_lave = random.Random(self.numero)
        self.images_lave = images["lave"]
        marge = MARGE_HAUT_LAVE * ECHELLE
        x0, y0 = coin_lave
        self.coin_lave = (x0 * TAILLE_CASE, y0 * TAILLE_CASE - marge)   # coin de l'IMAGE, marge comprise
        # Cases dessinées : la lave et ses 8 voisines (le bord du dessin passe
        # parfois un peu au-delà des cases de lave).
        dessinees = {(x + dx, y + dy) for x, y in self.lave for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        self.morceaux_lave = []         # par image de l'animation : {case: son morceau}
        for image in self.images_lave:
            morceaux = {}
            for x, y in dessinees:
                rect = pygame.Rect((x - x0) * TAILLE_CASE, marge + (y - y0) * TAILLE_CASE,
                                   TAILLE_CASE, TAILLE_CASE)
                if image.get_rect().contains(rect):
                    morceaux[(x, y)] = image.subsurface(rect)
            self.morceaux_lave.append(morceaux)
        # Bouffées de vapeur : des disques gris de plus en plus grands, dessinés
        # petits puis agrandis × 2 (gros pixels, comme le reste du jeu).
        self.images_vapeur = []
        for rayon in range(RAYONS_VAPEUR[0], RAYONS_VAPEUR[1] + 1):
            disque = pygame.Surface((2 * rayon + 1, 2 * rayon + 1), pygame.SRCALPHA)
            pygame.draw.circle(disque, COULEUR_VAPEUR, (rayon, rayon), rayon)
            self.images_vapeur.append(agrandir(disque, 2))

    def couches_lave(self):
        """Numéro de « couche » de chaque case de lave : 0 au bord de la flaque
        (une de ses 4 voisines n'est pas de la lave), 1 juste à l'intérieur,
        et ainsi de suite : on épluche la flaque comme un oignon."""
        restantes = set(self.lave)
        couches = {}
        numero = 0
        while restantes:
            bord = {(x, y) for x, y in restantes
                    if any(v not in restantes for v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
            for case in bord:
                couches[case] = numero
            restantes -= bord
            numero += 1
        return couches

    def commencer_evaporation(self):
        """Chaque case commence à refroidir d'autant plus tard qu'elle est au
        centre : la dernière couche démarre à DUREE_EVAPORATION - FONDU_CASE_LAVE
        s, et finit donc pile à DUREE_EVAPORATION s."""
        couches = self.couches_lave()
        derniere = max(couches.values()) or 1      # « or 1 » : pas de division par 0
        etalement = DUREE_EVAPORATION - FONDU_CASE_LAVE
        self.debuts_fondu = {case: c / derniere * etalement for case, c in couches.items()}
        self.vapeur_lancee = set()                 # cases qui ont déjà tenté leur bouffée
        # Le bouillonnement s'éteint pendant toute l'évaporation ; la vapeur siffle.
        sons.arreter(self.canal_lave, SON_BOUILLONNEMENT_LAVE, int(DUREE_EVAPORATION * 1000))
        sons.jouer(SON_EVAPORATION_LAVE)
        self.evaporation = 0.0

    def mettre_a_jour_lave(self, dt):
        """Appelée par Jeu à chaque image. La lave s'anime ; quand le dragon
        est vaincu, elle s'évapore ; à la fin, ses cases deviennent du sol
        (l'escalier est libre) et les cases praticables sont recalculées."""
        self.temps_lave += dt
        for vapeur in self.vapeurs:
            vapeur["age"] += dt
        self.vapeurs = [v for v in self.vapeurs if v["age"] < DUREE_VAPEUR]
        if not self.lave:
            return
        if self.evaporation is None:
            self.regler_son_lave()
            if self.dragon_vaincu():
                self.commencer_evaporation()
            return
        self.evaporation += dt
        # La musique de l'étage baisse pendant l'évaporation (jusqu'au silence à la fin).
        # Pas si le joueur est mort entre-temps : c'est la musique de mort qui joue.
        vivant = self.joueur is not None and not self.joueur.est_mort()
        if vivant:
            sons.baisser_musique(1 - self.evaporation / DUREE_EVAPORATION)
        for case, debut in self.debuts_fondu.items():
            # Au quart de son refroidissement, la case lâche (parfois) une bouffée.
            if case not in self.vapeur_lancee and self.evaporation >= debut + FONDU_CASE_LAVE / 4:
                self.vapeur_lancee.add(case)
                if self.hasard_lave.random() < PROBA_VAPEUR:
                    self.vapeurs.append({"x": (case[0] + self.hasard_lave.random()) * TAILLE_CASE,
                                         "y": (case[1] + self.hasard_lave.random()) * TAILLE_CASE,
                                         "age": 0.0})
        if self.evaporation >= DUREE_EVAPORATION:
            for x, y in self.lave:
                self.grille[y][x] = SOL
            self.lave = set()
            self.calculer_praticables()
            # Lave évaporée : la musique de victoire remplace celle de l'étage (une fois).
            if vivant:
                sons.jouer_musique(MUSIQUE_VICTOIRE, boucle=False)

    def regler_son_lave(self):
        """Bouillonnement : lancé en boucle la première fois (volume du son =
        réglé dans SON_BOUILLONNEMENT_LAVE), puis, à chaque image, le volume du canal
        suit la distance du joueur à la case de lave la plus proche
        (sons.poids_distance, comme les monstres ; 0 s'il est dedans)."""
        if self.canal_lave is None:
            self.canal_lave = sons.jouer(SON_BOUILLONNEMENT_LAVE, boucle=True)
        if self.canal_lave is None or self.joueur is None:
            return
        x, y = self.joueur.hitbox.center
        demi = TAILLE_CASE / 2
        distance = min(math.hypot(cx * TAILLE_CASE + demi - x, cy * TAILLE_CASE + demi - y)
                       for cx, cy in self.lave)
        self.canal_lave.set_volume(sons.poids_distance(distance))

    def arreter_sons(self):
        """On quitte l'étage (étage suivant, nouvelle partie) : le
        bouillonnement s'arrête en 0,3 s (rien si la lave est déjà évaporée)."""
        sons.arreter(self.canal_lave, SON_BOUILLONNEMENT_LAVE, 300)

    def dessiner_lave(self, surface):
        """La flaque (une seule image), ou case par case pendant l'évaporation.
        L'image de l'animation dépend du temps : int(temps / durée) % nombre."""
        if not self.lave:
            return
        image = int(self.temps_lave / DUREE_IMAGE_LAVE) % len(self.images_lave)
        if self.evaporation is None:
            surface.blit(self.images_lave[image], self.coin_lave)
            return
        for case, morceau in self.morceaux_lave[image].items():
            # p : où en est la case, de 0 (pas commencé) à 1 (disparue).
            # .get(case, 0) : les voisines de la lave (bord du dessin) partent avec le bord.
            p = (self.evaporation - self.debuts_fondu.get(case, 0.0)) / FONDU_CASE_LAVE
            if p >= 1:
                continue
            position = (case[0] * TAILLE_CASE, case[1] * TAILLE_CASE)
            if p > 0:
                morceau = morceau.copy()
                # 1re moitié : elle refroidit. On multiplie ses couleurs par une
                # teinte qui passe du blanc (aucun changement) à la couleur
                # refroidie : 255 + (c - 255) × t, avec t de 0 à 1.
                t = min(1.0, 2 * p)
                teinte = tuple(round(255 + (c - 255) * t) for c in COULEUR_LAVE_REFROIDIE)
                morceau.fill(teinte, special_flags=pygame.BLEND_RGB_MULT)
                # 2e moitié : elle s'efface (opacité de 255 à 0).
                if p > 0.5:
                    morceau.set_alpha(round(255 * 2 * (1 - p)))
            surface.blit(morceau, position)

    def dessiner_vapeur(self, surface):
        """Les bouffées montent, grossissent et s'effacent. Appelée par Jeu
        après les personnages : la vapeur passe devant eux."""
        for vapeur in self.vapeurs:
            t = vapeur["age"] / DUREE_VAPEUR                   # de 0 à 1
            n = len(self.images_vapeur)
            image = self.images_vapeur[min(n - 1, int(t * n))].copy()
            image.set_alpha(round(OPACITE_VAPEUR * (1 - t)))
            surface.blit(image, image.get_rect(center=(round(vapeur["x"]),
                                                       round(vapeur["y"] - MONTEE_VAPEUR * t))))

    # --- Questions posées par le reste du jeu ---

    def dans_la_lave(self, rect):
        """Vrai si le milieu de `rect` (les pieds du joueur) est sur une case
        de lave (voir Joueur.avancer_lave)."""
        return case_du_point(*rect.center) in self.lave

    def est_solide(self, colonne, ligne, lave=True):
        """Vrai si la case bloque le passage. Hors de la grille = solide.
        lave=True : la lave bloque aussi (pour marcher) ; lave=False : seule
        la roche bloque (pour les tirs, qui volent au-dessus de la lave)."""
        if not (0 <= colonne < self.largeur and 0 <= ligne < self.hauteur):
            return True
        case = self.grille[ligne][colonne]
        return case == MUR or (lave and case == LAVE)

    def murs_autour(self, rect, lave=True):
        """Liste des rectangles de murs qui touchent `rect`.

        Chaque case de mur est agrandie de MARGE_MURS pixels de tous les
        côtés : une bande de collision invisible le long de la roche. Les
        dessins des personnages débordent de leur hitbox (qui n'est qu'à
        leurs pieds) : sans cette marge, ils mordaient sur les murs. La
        grille, elle, ne change pas : seule la collision est plus large.

        Plutôt que de tester toutes les cases de la grille, on ne regarde que
        celles que le rectangle (élargi de la marge) recouvre : quelques-unes
        seulement. C'est ce qu'utilisent les personnages pour leurs
        collisions, et les projectiles pour savoir s'ils touchent la roche
        (eux avec lave=False : ils passent au-dessus de la lave).
        """
        zone = rect.inflate(2 * MARGE_MURS, 2 * MARGE_MURS)
        col_min, lig_min = case_du_point(zone.left, zone.top)
        # Dernière case touchée : ceil(bord / taille) - 1. Un rectangle qui
        # s'arrête pile au bord d'une case (80.0) ne déborde pas sur la
        # suivante, mais un rectangle à 80.5 si.
        col_max = math.ceil(zone.right / TAILLE_CASE) - 1
        lig_max = math.ceil(zone.bottom / TAILLE_CASE) - 1
        murs = []
        for ligne in range(lig_min, lig_max + 1):
            for colonne in range(col_min, col_max + 1):
                if self.est_solide(colonne, ligne, lave):
                    # inflate agrandit autour du centre : + 2 × marge en tout.
                    mur = rect_case(colonne, ligne).inflate(2 * MARGE_MURS, 2 * MARGE_MURS)
                    if mur.colliderect(rect):
                        murs.append(mur)
        return murs

    def est_dernier(self):
        """Vrai si c'est le dernier étage : son escalier mène à la sortie.
        Jamais en Ascension illimitée : on monte sans fin."""
        return Etage.mode == CONQUETE and self.numero >= NB_ETAGES

    def dragon_vaincu(self):
        """Vrai quand le dragon est mort ET que son explosion est finie (sa
        dépouille n'est plus là)."""
        return (not any(isinstance(monstre, Dragon) for monstre in self.monstres)
                and not any(d.espece is Dragon for d in self.depouilles))

    def sortie_ouverte(self):
        """Peut-on prendre l'escalier ? Toujours, sauf dans la salle du dragon
        tant qu'il n'est pas vaincu et que la lave ne s'est pas évaporée."""
        if not self.salle_dragon:
            return True
        return self.dragon_vaincu() and not self.lave

    @property
    def sens_entree(self):
        """Sens de marche du joueur qui entre dans l'escalier (par les marches)."""
        return SENS_ENTREE[self.cote_escalier]

    def touche_escalier(self, rect):
        """Vrai si le pied du joueur (voir sorties.point_avant) passe le nez de
        la 1re marche ET que l'escalier est ouvert. L'escalier ne bloque pas :
        c'est une zone de déclenchement. Fermé, on peut marcher dessus sans
        rien déclencher. Rien non plus pendant une animation."""
        if self.animation or self.joueur_parti or not self.sortie_ouverte():
            return False
        x, y = point_avant(rect, self.sens_entree)
        return self.zone_entree.collidepoint(int(x), int(y))   # la hitbox a des coordonnées décimales

    # --- Passages d'un étage à l'autre ---

    def commencer_animation(self, joueur, genre, sens):
        """Lance l'animation `genre` ("disparition" ou "apparition") dans le
        sens `sens`, à la place du joueur et dans son armure. On retient où
        poser les images (coin haut-gauche), et le temps écoulé.
        Elle part de l'image 0 de sa marche dans ce sens, posée sur sa hitbox
        exactement comme dans Joueur.dessiner (Joueur.rect_image), décalée de
        DECALAGES_ANIMATION."""
        nom = f"{genre}_{sens}"
        dx, dy = DECALAGES_ANIMATION[nom]
        marche = joueur.rect_image(sens, joueur.planches[sens][0])
        coin = marche.move(dx * ECHELLE_JOUEUR, dy * ECHELLE_JOUEUR).topleft
        self.animation = {
            "genre": genre,
            "images": self.animations_joueur[joueur.armure_affichee][nom],
            "durees": DUREES_DISPARITION if genre == "disparition" else DUREES_APPARITION,
            "coin": coin,
            "temps": 0.0,
        }

    def commencer_disparition(self, joueur):
        """Le joueur a posé le pied sur la 1re marche : il disparaît dans
        l'escalier. L'animation dépend du côté d'ouverture de l'escalier
        (de dos pour un escalier ouvert en bas…), pas de là d'où il vient."""
        self.commencer_animation(joueur, "disparition", self.sens_entree)
        sons.jouer(SON_ENTREE_ESCALIER)    # des pas qui s'éloignent

    def commencer_apparition(self, joueur):
        """Le joueur arrive : on le place devant la porte, tourné dans le sens
        d'arrivée, puis on joue son apparition. Il ne bouge pas pendant
        l'animation : à la fin, il est exactement là où elle l'a laissé."""
        if not self.porte:
            return
        sens = self.arrivee
        joueur.hitbox.center = self.porte["centre"]
        joueur.sens = sens
        if sens in ("droite", "gauche"):
            joueur.vers_gauche = sens == "gauche"
        joueur.image_courante = 0
        joueur.attaque_en_cours = None
        joueur.en_lancer = joueur.protege = False
        self.commencer_animation(joueur, "apparition", sens)
        sons.jouer(SON_ARRIVEE_PORTE)      # des pas qui se rapprochent

    def avancer_animation(self, dt):
        """Fait avancer l'animation en cours. Renvoie son genre quand elle se
        termine ("disparition" ou "apparition"), sinon None."""
        if not self.animation:
            return None
        self.animation["temps"] += dt
        if self.animation["temps"] < sum(self.animation["durees"]):
            return None
        genre = self.animation["genre"]
        self.animation = None
        if genre == "disparition":
            self.joueur_parti = True
        return genre

    def image_animation(self):
        """Image de l'animation à montrer maintenant (on cumule les durées
        jusqu'à dépasser le temps écoulé)."""
        temps = self.animation["temps"]
        for image, duree in zip(self.animation["images"], self.animation["durees"]):
            if temps < duree:
                return image
            temps -= duree
        return self.animation["images"][-1]

    def joueur_visible(self):
        """Faut-il dessiner le joueur ? Pas pendant une animation (c'est elle
        qui le montre), ni après sa disparition dans l'escalier."""
        return self.animation is None and not self.joueur_parti

    def dessiner_animation(self, surface):
        if self.animation:
            surface.blit(self.image_animation(), self.animation["coin"])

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

        # L'escalier n'est PAS dans le fond : au dernier étage, son image
        # change pendant la partie (voir dessiner). La porte d'arrivée y est
        # ajoutée par __init__.
        return fond

    def dessiner(self, surface):
        """Dessine le décor. Les monstres et le joueur sont dessinés par Jeu,
        triés du haut vers le bas de l'écran."""
        surface.blit(self.fond, (0, 0))
        # Escalier : au dernier étage, c'est la sortie, teintée de rouge tant
        # que le dragon vit. Redessiné à chaque image (une seule image : ça
        # ne coûte rien).
        image = self.image_escalier if self.sortie_ouverte() else self.image_sortie_fermee
        surface.blit(image, self.zone_escalier)
        # La lave par-dessus : elle cache l'escalier tant qu'elle est là.
        self.dessiner_lave(surface)
