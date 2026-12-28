"""Classe Etage : un étage complet (grille, décor, escalier, monstres, objets, projectiles).

Elle répond aux questions du reste du jeu (« quels murs touchent ce rectangle ? », « le
joueur touche-t-il l'escalier ? »), choisit les monstres qui apparaissent, et gère la lave
de la salle du dragon.

Elle joue aussi les passages d'un étage à l'autre : le joueur disparaît dans l'escalier,
puis sort d'une porte à l'étage suivant. Le jeu est figé pendant ces animations.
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
import sons
from entites.monstres import Dragon
from entites.monstres.monstre import Monstre
from entites.zone import Colonne
from images import agrandir, cases_flaque
from niveau.arene import generer_arene, sans_lave
from niveau.apparitions import tirer_monstres
from niveau.generation import generer_etage
from niveau.grille import case_du_point, centre_case, entouree_de_sol
from niveau.sorties import (SENS_ENTREE, placement_porte, point_avant, rect_escalier,
                            zone_declenchement)

# Décalage (px du sprite) entre le coin d'une animation de passage et celui de l'image de
# marche dans le même sens : certaines planches sont plus grandes que la marche.
DECALAGES_ANIMATION = {
    "disparition_dos": (0, 0), "disparition_face": (0, 0),
    "disparition_droite": (0, 0), "disparition_gauche": (-40, 0),
    "apparition_dos": (0, 0), "apparition_face": (0, -2),
    "apparition_droite": (-30, 0), "apparition_gauche": (0, 0),
}


def rect_case(colonne, ligne):
    """Rectangle (en pixels) occupé par une case."""
    return pygame.Rect(colonne * TAILLE_CASE, ligne * TAILLE_CASE,
                       TAILLE_CASE, TAILLE_CASE)


class Etage:
    # Mode de jeu, écrit par Jeu.nouvelle_partie. CONQUETE : NB_ETAGES étages, le dernier
    # étant la salle du dragon. ASCENSION : étages sans fin, monstres de plus en plus forts.
    mode = CONQUETE

    @staticmethod
    def tirer_salle_dragon(numero, rng, dernier_dragon):
        """L'étage `numero` sera-t-il la salle du dragon ? En Conquête, c'est le dernier. En
        Ascension, la probabilité augmente avec le nombre d'étages depuis le dernier
        dragon (voir CHANCES_SALLE_DRAGON). Une méthode statique, car Jeu doit le savoir
        avant de créer l'étage, dont la taille en dépend."""
        if Etage.mode == CONQUETE:
            return numero >= NB_ETAGES
        place = min(numero - dernier_dragon - 1, len(CHANCES_SALLE_DRAGON) - 1)
        return rng.random() < CHANCES_SALLE_DRAGON[place]

    def __init__(self, numero, rng, images, largeur, hauteur, depart=None, arrivee=None,
                 salle_dragon=False):
        """largeur, hauteur : en cases.
        depart : case où arrive le joueur, None au 1er étage.
        arrivee : son sens de marche quand il a pris l'escalier précédent, ou None."""
        self.numero = numero
        self.salle_dragon = salle_dragon
        # Mode Ascension : nombre d'étages déjà franchis, qui renforce les monstres
        self.e = numero - 1 if Etage.mode == ASCENSION else 0
        self.musique = MUSIQUE_ETAGE
        self.largeur = largeur
        self.hauteur = hauteur

        # Les deux fonctions renvoient le même genre de dictionnaire.
        if self.salle_dragon:
            donnees = generer_arene(largeur, hauteur, rng, cases_flaque(images["lave"]))
        else:
            donnees = generer_etage(largeur, hauteur, rng, depart, arrivee)
        self.grille = donnees["grille"]
        self.depart = donnees["depart"]
        self.escalier = donnees["escalier"]

        # Escalier (voir sorties.py)
        self.cote_escalier = donnees["cote_escalier"]
        rect = rect_escalier(self.escalier, self.cote_escalier)
        self.zone_escalier = pygame.Rect(rect)
        self.zone_entree = pygame.Rect(zone_declenchement(rect, self.cote_escalier))
        self.image_escalier = images["escaliers"][self.cote_escalier]
        self.image_sortie_fermee = self.image_escalier.copy()
        self.image_sortie_fermee.fill(TEINTE_SORTIE_FERMEE, special_flags=pygame.BLEND_RGB_MULT)

        # Porte d'arrivée, aux étages suivants
        self.arrivee = donnees["sens_sortie"]
        self.porte = None
        if self.arrivee:
            self.porte = placement_porte(self.depart, self.arrivee, HITBOX_JOUEUR[1] / 2)
        self.animation = None       # passage en cours, voir commencer_animation
        self.joueur_parti = False   # vrai quand il a disparu dans l'escalier
        self.animations_joueur = images["escalier_joueur"]

        self.calculer_praticables()

        # Le décor ne change pas : on le dessine une seule fois.
        self.fond = self.creer_fond(images, rng, donnees["cases_decors"])
        if self.porte:
            self.fond.blit(images["portes"][self.porte["cote"]], self.porte["coin"])

        self.monstres = self.creer_monstres(donnees["cases_monstres"], images, rng)
        self.items = []             # objets au sol
        self.projectiles = []       # projectiles, colonnes et ricochets en cours
        self.joueur = None          # donné par Jeu
        self.depouilles = []        # animations de mort en cours
        self.preparer_lave(images, donnees.get("cases_lave", ()), donnees.get("coin_lave"))

    def creer_monstres(self, cases, images, rng):
        """Un monstre par case : le dragon seul dans sa salle, sinon des monstres tirés au
        hasard (voir apparitions.py)."""
        Monstre.e = self.e
        if self.salle_dragon:
            return [Dragon(centre_case(cases[0]), images, 1)] if cases else []
        # S'il y a moins de cases que de monstres, les derniers ne sont pas posés.
        tirage = tirer_monstres(self.numero, rng)
        return [espece(centre_case(case), images, puissance)
                for case, (espece, puissance) in zip(cases, tirage)]

    # --- Attaques gérées par l'étage ---

    def atk_en_un_point(self, sprite, degats, moment, hitbox, repetitions=1, source=None,
                        son=None, quand_touche=None):
        """Attaque en colonnes sous les pieds du joueur (voir zone.py). Renvoie sa durée
        totale, pendant laquelle le monstre reste sur place.

        sprite       : SpriteAuSol à faire apparaître
        degats       : dégâts de chaque colonne
        moment       : s entre l'apparition d'une colonne et son coup
        hitbox       : demi-axes (rx, ry) de l'ellipse dangereuse, en px
        repetitions  : nombre de colonnes, espacées de INTERVALLE_COLONNES s
        source       : le monstre qui attaque
        son          : joué à chaque colonne
        quand_touche : quand_touche(colonne, cible, étage), appelé si elle touche"""
        if self.joueur is None or repetitions < 1:
            return 0.0
        for k in range(repetitions):
            self.projectiles.append(Colonne(self, source, sprite, degats, moment, hitbox,
                                            delai=k * INTERVALLE_COLONNES, son=son,
                                            quand_touche=quand_touche))
        # La dernière colonne joue encore toute son animation.
        return (repetitions - 1) * INTERVALLE_COLONNES + sum(d for _, d in sprite.sequence)

    def monstres_proches(self, position, rayon, exclus=()):
        """Les monstres à moins de `rayon` px de `position`, du plus proche au plus éloigné,
        sans ceux de `exclus`."""
        x, y = position

        def distance(monstre):
            mx, my = monstre.hitbox.center
            return math.hypot(mx - x, my - y)

        proches = [m for m in self.monstres if m not in exclus and distance(m) <= rayon]
        return sorted(proches, key=distance)

    def ligne_degagee(self, a, b, pas=4):
        """Vrai si aucun mur ne coupe le segment de a à b (en px), testé tous les `pas` px.
        La lave ne bloque pas."""
        (ax, ay), (bx, by) = a, b
        n = max(1, int(math.hypot(bx - ax, by - ay) // pas))
        for i in range(n + 1):
            t = i / n
            if self.est_solide(*case_du_point(ax + (bx - ax) * t, ay + (by - ay) * t), lave=False):
                return False
        return True

    # --- Cases où l'on peut marcher ---

    def calculer_praticables(self):
        """Calcule les cases dont les 8 voisines sont du sol. Recommencé quand la lave
        s'évapore.
          praticables : la lave compte comme du mur ; sert à la recherche de chemin ;
          vue         : la lave compte comme du sol ; sert à ceux qui volent et à savoir si
                        un monstre voit le joueur."""
        def entourees(grille):
            return {(x, y) for y in range(self.hauteur) for x in range(self.largeur)
                    if entouree_de_sol(grille, (x, y), 1)}
        self.vue = entourees(self.grille)
        a_de_la_lave = any(LAVE in ligne for ligne in self.grille)
        self.grille_marche = sans_lave(self.grille) if a_de_la_lave else self.grille
        self.praticables = entourees(self.grille_marche) if a_de_la_lave else self.vue
        # Par taille de monstre, voir praticables_pour
        self.praticables_gabarits = {(1, 1): self.praticables}

    def praticables_pour(self, gabarit):
        """Cases où un monstre de ce `gabarit` (rx, ry) tient sans toucher la roche ni la
        lave (voir Monstre.gabarit). Calculées à la première demande, puis gardées."""
        if gabarit not in self.praticables_gabarits:
            rx, ry = gabarit
            self.praticables_gabarits[gabarit] = {
                case for case in self.praticables
                if entouree_de_sol(self.grille_marche, case, rx, ry)}
        return self.praticables_gabarits[gabarit]

    # --- Lave de la salle du dragon ---

    def preparer_lave(self, images, cases_lave, coin_lave):
        """Prépare la flaque, dessinée en une seule image. Pendant l'évaporation, chaque
        case est dessinée à part : on découpe donc aussi le morceau de chaque case.
        coin_lave : case du coin haut-gauche de la flaque."""
        self.lave = set(cases_lave)     # cases encore en lave
        self.temps_lave = 0.0
        self.evaporation = None         # s depuis son début, None si elle n'a pas commencé
        self.vapeurs = []               # bouffées en cours : {"x", "y", "age"}
        self.canal_lave = None          # canal du bouillonnement
        if not self.lave:
            return
        # Un générateur à part : la vapeur ne change pas les étages tirés avec la graine.
        self.hasard_lave = random.Random(self.numero)
        self.images_lave = images["lave"]
        marge = MARGE_HAUT_LAVE * ECHELLE
        x0, y0 = coin_lave
        # L'image a une marge au-dessus de la flaque, pour la fumée.
        self.coin_lave = (x0 * TAILLE_CASE, y0 * TAILLE_CASE - marge)
        # Le dessin déborde un peu des cases de lave : on prend aussi leurs voisines.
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
        # Bouffées de vapeur : des disques de plus en plus grands, en gros pixels
        self.images_vapeur = []
        for rayon in range(RAYONS_VAPEUR[0], RAYONS_VAPEUR[1] + 1):
            disque = pygame.Surface((2 * rayon + 1, 2 * rayon + 1), pygame.SRCALPHA)
            pygame.draw.circle(disque, COULEUR_VAPEUR, (rayon, rayon), rayon)
            self.images_vapeur.append(agrandir(disque, 2))

    def couches_lave(self):
        """Numéro de couche de chaque case de lave : 0 au bord de la flaque, 1 juste à
        l'intérieur, et ainsi de suite jusqu'au centre."""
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
        """Prévoit le moment où chaque case commence à refroidir : le bord d'abord, le
        centre en dernier, pour finir à DUREE_EVAPORATION."""
        couches = self.couches_lave()
        derniere = max(couches.values()) or 1      # évite une division par 0
        etalement = DUREE_EVAPORATION - FONDU_CASE_LAVE
        self.debuts_fondu = {case: c / derniere * etalement for case, c in couches.items()}
        self.vapeur_lancee = set()                 # cases qui ont déjà tenté leur bouffée
        sons.arreter(self.canal_lave, SON_BOUILLONNEMENT_LAVE, int(DUREE_EVAPORATION * 1000))
        sons.jouer(SON_EVAPORATION_LAVE)
        self.evaporation = 0.0

    def mettre_a_jour_lave(self, dt):
        """Anime la lave, et la fait s'évaporer quand le dragon est vaincu. À la fin, ses
        cases deviennent du sol et l'escalier est libre."""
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
        # La musique de l'étage s'éteint peu à peu, sauf si celle de la mort joue déjà.
        vivant = self.joueur is not None and not self.joueur.est_mort()
        if vivant:
            sons.baisser_musique(1 - self.evaporation / DUREE_EVAPORATION)
        for case, debut in self.debuts_fondu.items():
            # Au quart de son refroidissement, la case lâche parfois une bouffée.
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
            if vivant:
                sons.jouer_musique(MUSIQUE_VICTOIRE, boucle=False)

    def regler_son_lave(self):
        """Lance le bouillonnement en boucle, puis règle son volume selon la distance du
        joueur à la case de lave la plus proche."""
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
        """Coupe le bouillonnement quand on quitte l'étage."""
        sons.arreter(self.canal_lave, SON_BOUILLONNEMENT_LAVE, 300)

    def dessiner_lave(self, surface):
        """La flaque entière, ou case par case pendant l'évaporation."""
        if not self.lave:
            return
        image = int(self.temps_lave / DUREE_IMAGE_LAVE) % len(self.images_lave)
        if self.evaporation is None:
            surface.blit(self.images_lave[image], self.coin_lave)
            return
        for case, morceau in self.morceaux_lave[image].items():
            # p : avancement de la case, de 0 à 1. Les cases du bord du dessin, absentes de
            # debuts_fondu, partent en premier.
            p = (self.evaporation - self.debuts_fondu.get(case, 0.0)) / FONDU_CASE_LAVE
            if p >= 1:
                continue
            position = (case[0] * TAILLE_CASE, case[1] * TAILLE_CASE)
            if p > 0:
                morceau = morceau.copy()
                # 1re moitié : elle refroidit. La teinte passe du blanc, qui ne change rien,
                # à la couleur refroidie.
                t = min(1.0, 2 * p)
                teinte = tuple(round(255 + (c - 255) * t) for c in COULEUR_LAVE_REFROIDIE)
                morceau.fill(teinte, special_flags=pygame.BLEND_RGB_MULT)
                # 2e moitié : elle s'efface.
                if p > 0.5:
                    morceau.set_alpha(round(255 * 2 * (1 - p)))
            surface.blit(morceau, position)

    def dessiner_vapeur(self, surface):
        """Les bouffées montent, grossissent et s'effacent, devant les personnages."""
        for vapeur in self.vapeurs:
            t = vapeur["age"] / DUREE_VAPEUR
            n = len(self.images_vapeur)
            image = self.images_vapeur[min(n - 1, int(t * n))].copy()
            image.set_alpha(round(OPACITE_VAPEUR * (1 - t)))
            surface.blit(image, image.get_rect(center=(round(vapeur["x"]),
                                                       round(vapeur["y"] - MONTEE_VAPEUR * t))))

    # --- Questions posées par le reste du jeu ---

    def dans_la_lave(self, rect):
        """Vrai si le milieu de `rect` est sur une case de lave."""
        return case_du_point(*rect.center) in self.lave

    def est_solide(self, colonne, ligne, lave=True):
        """Vrai si la case bloque le passage, ou si elle est hors de la grille.
        lave=False : la lave ne bloque pas (pour les tirs et ceux qui volent)."""
        if not (0 <= colonne < self.largeur and 0 <= ligne < self.hauteur):
            return True
        case = self.grille[ligne][colonne]
        return case == MUR or (lave and case == LAVE)

    def murs_autour(self, rect, lave=True):
        """Les rectangles de murs qui touchent `rect`.

        Chaque case de mur est agrandie de MARGE_MURS px : les dessins des personnages
        débordent de leur hitbox, et mordraient sinon sur la roche. On ne teste que les
        cases recouvertes par `rect` élargi de cette marge."""
        zone = rect.inflate(2 * MARGE_MURS, 2 * MARGE_MURS)
        col_min, lig_min = case_du_point(zone.left, zone.top)
        # ceil(…) - 1 : un rectangle qui s'arrête pile au bord d'une case ne touche pas la suivante.
        col_max = math.ceil(zone.right / TAILLE_CASE) - 1
        lig_max = math.ceil(zone.bottom / TAILLE_CASE) - 1
        murs = []
        for ligne in range(lig_min, lig_max + 1):
            for colonne in range(col_min, col_max + 1):
                if self.est_solide(colonne, ligne, lave):
                    mur = rect_case(colonne, ligne).inflate(2 * MARGE_MURS, 2 * MARGE_MURS)
                    if mur.colliderect(rect):
                        murs.append(mur)
        return murs

    def est_dernier(self):
        """Vrai si son escalier mène à la sortie du donjon. Jamais en mode Ascension."""
        return Etage.mode == CONQUETE and self.numero >= NB_ETAGES

    def dragon_vaincu(self):
        """Vrai quand le dragon est mort et que son explosion est finie."""
        return (not any(isinstance(monstre, Dragon) for monstre in self.monstres)
                and not any(d.espece is Dragon for d in self.depouilles))

    def sortie_ouverte(self):
        """L'escalier peut-il être pris ? Dans la salle du dragon, il faut attendre que la
        lave se soit évaporée."""
        if not self.salle_dragon:
            return True
        return self.dragon_vaincu() and not self.lave

    @property
    def sens_entree(self):
        """Sens de marche du joueur qui entre dans l'escalier."""
        return SENS_ENTREE[self.cote_escalier]

    def touche_escalier(self, rect):
        """Vrai si le joueur pose le pied sur la 1re marche d'un escalier ouvert."""
        if self.animation or self.joueur_parti or not self.sortie_ouverte():
            return False
        x, y = point_avant(rect, self.sens_entree)
        return self.zone_entree.collidepoint(int(x), int(y))

    # --- Passages d'un étage à l'autre ---

    def commencer_animation(self, joueur, genre, sens):
        """Lance l'animation `genre` ("disparition" ou "apparition") dans le sens `sens`,
        placée comme le serait l'image de marche du joueur (voir Joueur.rect_image)."""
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
        """Le joueur a posé le pied sur la 1re marche : il disparaît dans l'escalier."""
        self.commencer_animation(joueur, "disparition", self.sens_entree)
        sons.jouer(SON_ENTREE_ESCALIER)

    def commencer_apparition(self, joueur):
        """Place le joueur devant la porte, puis joue son apparition. Rien au 1er étage."""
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
        sons.jouer(SON_ARRIVEE_PORTE)

    def avancer_animation(self, dt):
        """Fait avancer le passage en cours. Renvoie son genre quand il se termine."""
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
        """Image de l'animation à montrer maintenant."""
        temps = self.animation["temps"]
        for image, duree in zip(self.animation["images"], self.animation["durees"]):
            if temps < duree:
                return image
            temps -= duree
        return self.animation["images"][-1]

    def joueur_visible(self):
        """Le joueur n'est pas dessiné pendant un passage : c'est l'animation qui le montre."""
        return self.animation is None and not self.joueur_parti

    def dessiner_animation(self, surface):
        if self.animation:
            surface.blit(self.image_animation(), self.animation["coin"])

    # --- Affichage ---

    def creer_texture_roche(self, images, rng):
        """Grande image de roche continue, de la taille de l'étage, où chaque case de mur
        découpe son morceau (voir creer_fond) : les blocs de roche n'ont pas la taille des
        cases.

        Un bloc contient quelques rochers séparés par du vide. Une première couche décalée
        d'un demi-bloc bouche ces trous."""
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
        """Dessine tout le décor fixe dans une Surface. L'escalier n'en fait pas partie, car
        son image peut changer (voir dessiner)."""
        texture = self.creer_texture_roche(images, rng)
        fond = pygame.Surface(texture.get_size())
        fond.fill(COULEUR_SOL)

        for ligne in range(self.hauteur):
            for colonne in range(self.largeur):
                if self.grille[ligne][colonne] == MUR:
                    rect = rect_case(colonne, ligne)
                    fond.blit(texture, rect, area=rect)

        # Petits décors, posés sur le bas de leur case avec un léger décalage au hasard
        for case in cases_decors:
            image = rng.choice(images["decors"])
            position = image.get_rect(midbottom=rect_case(*case).midbottom)
            position.x += rng.randint(-8, 8)
            fond.blit(image, position)

        return fond

    def dessiner(self, surface):
        """Dessine le décor. Les entités sont dessinées par Jeu."""
        surface.blit(self.fond, (0, 0))
        image = self.image_escalier if self.sortie_ouverte() else self.image_sortie_fermee
        surface.blit(image, self.zone_escalier)
        # La lave cache l'escalier tant qu'elle est là.
        self.dessiner_lave(surface)
