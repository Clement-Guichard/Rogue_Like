"""Classes de base : Entite (une hitbox qui se dessine) et Personnage
(une entité qui a des PV, se déplace en respectant les collisions, et peut
avoir une attaque à distance). Et trois petits outils partagés par le
joueur, les monstres et les attaques : teinter, phase_coloree, dans_ellipse."""

import pygame

from jeu import sons
from config import (VITESSE_REFERENCE, DUREE_IMAGE_ANIMATION, AFFICHER_ZONES_CONTACT, COULEUR_ZONES_CONTACT,
                    DUREE_CLIGNOTEMENT, PERIODE_CLIGNOTEMENT)


def teinter(image, couleur):
    """Copie de `image` teintée de `couleur` (clignotement rouge d'un coup
    reçu, lueur violette d'un renfort).

    fill() avec BLEND_RGB_MAX garde, pour chaque pixel et chaque canal
    (rouge, vert, bleu), le plus grand des deux : le pixel ou `couleur`.
    Avec (255, 0, 0), le rouge de tous les pixels monte au maximum, le vert
    et le bleu ne changent pas : le dessin vire au rouge en gardant ses
    ombres et ses reflets. « RGB » et pas « RGBA » : la transparence n'est
    pas touchée, le fond autour du personnage reste invisible.
    copy() : on ne modifie pas l'image d'origine, partagée par toute
    l'animation."""
    copie = image.copy()
    copie.fill(couleur, special_flags=pygame.BLEND_RGB_MAX)
    return copie


def melanger(image, couleur, part):
    """Copie de `image` dont chaque pixel visible est mélangé avec `couleur` :
    part 0 = image d'origine, 1 = tout de la couleur (lueur verte ou bleue
    des potions).

    Deux fill() sur chaque canal (rouge, vert, bleu) :
      1) BLEND_RGB_MULT par (1 - part) × 255 : le pixel × (1 - part) ;
      2) BLEND_RGB_ADD de part × couleur : on ajoute la part de la couleur.
    Résultat : pixel × (1 - part) + couleur × part. « RGB » : la transparence
    n'est pas touchée, le fond autour du personnage reste invisible."""
    copie = image.copy()
    garde = round(255 * (1 - part))
    copie.fill((garde, garde, garde), special_flags=pygame.BLEND_RGB_MULT)
    copie.fill(tuple(round(c * part) for c in couleur), special_flags=pygame.BLEND_RGB_ADD)
    return copie


def phase_coloree(reste, duree, periode):
    """Vrai pendant les phases colorées d'un clignotement qui dure `duree`
    secondes, dont il reste `reste` secondes (0 : fini).

    Le temps déjà écoulé, divisé par la durée d'une phase (`periode`) et
    arrondi vers le bas (int), numérote les phases : 0, 1, 2, 3… Les phases
    paires (0, 2…) sont colorées, les impaires normales : % 2 donne le reste
    de la division par 2 (0 = pair). La couleur apparaît donc TOUT DE SUITE
    (phase 0). Sert au clignotement rouge (joueur et monstres) et à la lueur
    violette des monstres renforcés."""
    if reste == 0:
        return False
    return int((duree - reste) / periode) % 2 == 0


def dans_ellipse(dx, dy, rx, ry):
    """Vrai si le point décalé de (dx, dy) par rapport au centre d'une
    ellipse de demi-axes rx, ry est dedans : (dx / rx)² + (dy / ry)² ≤ 1
    (l'équation d'une ellipse, comme x² + y² ≤ 1 pour un disque). Sert aux
    colonnes, aux os du squelette, aux techniques du joueur et au sceau de
    soutien du mage."""
    return (dx / rx) ** 2 + (dy / ry) ** 2 <= 1


class Entite:
    # Vrai pour ce qui vole (le dragon) : la lave ne l'arrête pas (voir bouger).
    # Attribut de CLASSE : une espèce qui vole met VOLE = True dans sa classe.
    VOLE = False

    def __init__(self, centre, largeur, hauteur, vitesse=0):
        # FRect = rectangle à coordonnées décimales (spécifique à pygame-ce).
        # Avec un Rect classique (entiers), un déplacement de 2,7 px serait
        # arrondi à 2 px à chaque image et le joueur irait trop lentement.
        self.hitbox = pygame.FRect(0, 0, largeur, hauteur)
        self.hitbox.center = centre
        # Statistique de vitesse, relative au joueur (1). 0 = immobile.
        # En pixels par seconde : vitesse × VITESSE_REFERENCE.
        self.vitesse = vitesse

    def dessiner(self, surface):
        """Chaque sorte d'entité (Joueur, Monstre…) redéfinit cette méthode
        pour dessiner son image."""

    # --- Animation, pour les entités animées (celles qui ont les attributs
    # image_courante et temps_image : joueur, monstres, objets au sol) ---

    def image_suivante(self, dt, duree):
        """Fait avancer l'horloge de l'animation de `dt` secondes. Quand
        l'image courante a été montrée `duree` secondes, passe à la suivante
        et renvoie True ; sinon renvoie False.
        Ne revient PAS à la première image après la dernière : c'est à
        l'appelant de décider. Une animation en boucle (marche) fait
        image_courante %= nombre d'images ; une animation jouée une fois
        (coup d'épée, attaque d'un monstre) s'arrête quand image_courante
        atteint le nombre d'images.
        On retire `duree` au lieu de remettre le temps à 0 : le petit
        surplus est gardé, l'animation ne prend pas de retard."""
        self.temps_image += dt
        if self.temps_image < duree:
            return False
        self.temps_image -= duree
        self.image_courante += 1
        return True

    def premiere_image(self):
        """Revient au début de l'animation (à l'arrêt, ou pour en commencer
        une nouvelle)."""
        self.image_courante, self.temps_image = 0, 0.0


class Personnage(Entite):
    def __init__(self, centre, largeur, hauteur, vitesse, pv, defense=0):
        super().__init__(centre, largeur, hauteur, vitesse)
        self.pv_max = pv
        self.pv = pv
        self.defense = defense      # retirée de chaque coup reçu (le joueur : selon son armure, voir Joueur.gagner_xp)
        # Attaque à distance. Elle est ici, dans Personnage, et pas dans
        # Entite : les objets au sol et les projectiles sont aussi des
        # entités, et eux ne tirent pas.
        self.tirs = {}                  # ses attaques à distance : AttaqueDistance -> {variante: images}
                                        # à la bonne taille (voir equiper_tir) ; vide = aucune
        self.hauteur_tir = 0            # px : hauteur (au-dessus des pieds) d'où part le tir, pour l'image
        self.demi_corps = (0, 0)        # px : demi-largeur et demi-hauteur du dessin ; le projectile
                                        # reste invisible tant qu'il n'en est pas sorti
        self.vers_gauche = False        # côté où il regarde (attaques, tirs, dessin)
        # Attaque physique en cours (voir commencer_attaque) : la même mécanique
        # pour le joueur et pour les monstres.
        self.attaque_en_cours = None    # AttaqueContact jouée en ce moment, ou None
        self.coup_en_cours = None       # numéro du coup actif (plage d'images)
        self.touches = set()            # cibles déjà touchées par ce coup
        # s de clignotement rouge restantes après un coup reçu (le joueur et les
        # monstres le lancent et le décomptent chacun à sa façon ; voir en_rouge).
        self.clignotement = 0.0

    # --- Points de vie ---

    def recevoir_degats(self, degats, source=None):
        """Retire des PV : les dégâts moins la défense, mais toujours au
        moins 1 (même un monstre très résistant finit par tomber).
        Les PV ne descendent pas sous 0.
        source : l'entité qui frappe (sert au bouclier du joueur, qui ne
        protège que de face ; None si on ne sait pas d'où vient le coup)."""
        perte = max(1, degats - self.defense)
        self.pv = max(0, self.pv - perte)

    def soigner(self, pv):
        """Rend `pv` PV, sans dépasser le maximum."""
        self.pv = min(self.pv_max, self.pv + pv)

    def est_mort(self):
        return self.pv == 0

    def en_rouge(self):
        """Vrai pendant les phases rouges du clignotement (voir phase_coloree) :
        il devient rouge TOUT DE SUITE au moment du coup. La même règle pour le
        joueur et pour les monstres (une seule durée : DUREE_CLIGNOTEMENT)."""
        return phase_coloree(self.clignotement, DUREE_CLIGNOTEMENT, PERIODE_CLIGNOTEMENT)

    def devant(self):
        """Vecteur « droit devant » sur le côté où il regarde : (1, 0) ou (-1, 0)."""
        return pygame.Vector2(-1 if self.vers_gauche else 1, 0)

    # --- Attaques physiques : UN SEUL code pour le joueur et tous les monstres ---

    def commencer_attaque(self, attaque):
        """Commence l'AttaqueContact `attaque` (voir attaques.py) : son animation
        repart de la première image et son bruitage (s'il en a un) est joué. Elle
        avance ensuite avec avancer_attaque."""
        self.attaque_en_cours = attaque
        self.coup_en_cours = None
        self.touches = set()
        self.premiere_image()
        # (canal, nom) gardés pour pouvoir le couper (charge du fantôme 3 interrompue par sa mort).
        self.son_attaque = (sons.jouer(attaque.son, self.volume_son(attaque.volume)), attaque.son)

    def volume_son(self, volume):
        """Volume auquel jouer un de SES sons réglé à `volume`. Le joueur : tel
        quel. Un monstre redéfinit cette méthode : plus il est loin, plus c'est faible."""
        return volume

    def nombre_images(self, attaque):
        """Nombre d'images de l'animation de `attaque`. Le joueur et les monstres
        ne rangent pas leurs planches au même endroit : chacun redéfinit cette méthode."""
        return len(attaque.durees)

    def avancer_attaque(self, dt, etage, cibles, obstacles=()):
        """Une image de jeu de l'attaque en cours, dans cet ordre :
          1. déplacement (la ruée) : pendant ses images, il avance du côté où il
             regarde ; pendant l'image i, la part vitesses[i] / somme de la
             distance. bouger() l'arrête contre les murs et les obstacles ;
          2. l'animation avance (chaque image a sa durée) ; après la dernière,
             l'attaque est finie : renvoie True ;
          3. les coups : à chaque image de jeu où un coup est actif, les cibles
             qui touchent sa zone prennent les dégâts (voir frapper).
        cibles : ceux qu'elle peut blesser (les monstres pour le joueur, le
        joueur pour un monstre)."""
        attaque = self.attaque_en_cours
        duree = attaque.durees[self.image_courante] if attaque.durees else DUREE_IMAGE_ANIMATION
        mouvement = attaque.deplacement
        if mouvement and mouvement.images[0] <= self.image_courante <= mouvement.images[1]:
            part = mouvement.vitesses[self.image_courante - mouvement.images[0]] / sum(mouvement.vitesses)
            vitesse = mouvement.distance * part / duree
            self.bouger(self.devant() * vitesse * dt, etage, obstacles)
        if self.image_suivante(dt, duree) and self.image_courante >= self.nombre_images(attaque):
            self.attaque_en_cours = None
            self.premiere_image()
            return True
        self.frapper(attaque, cibles)
        return False

    def frapper(self, attaque, cibles):
        """Les cibles qui touchent la zone du coup actif prennent ses dégâts :
        ceux de l'attaque + ceux de l'attaquant (self.degats), puis la cible
        retire sa défense (recevoir_degats). La zone reste active pendant
        plusieurs images du jeu : on garde les cibles déjà touchées dans un
        ensemble (set), vidé à chaque nouveau coup. Un coup = au plus une fois
        des dégâts par cible. L'effet de l'attaque (s'il y en a un) est appelé
        pour chaque cible touchée ; s'il renvoie False (la cible a paré : dos
        tourné au regard, bouclier), elle n'est pas comptée : on réessaie à
        l'image suivante, tant que le coup dure. degats None : aucun dégât."""
        coup = attaque.coup(self.image_courante)
        if coup is None:
            return
        numero, zone = coup
        if numero != self.coup_en_cours:
            self.coup_en_cours = numero
            self.touches = set()
        for cible in cibles:
            if cible in self.touches or not zone.touche(self.hitbox, self.vers_gauche,
                                                        self.image_courante, cible.hitbox):
                continue
            if attaque.degats is not None:
                cible.recevoir_degats(attaque.degats + self.degats, self)
            if attaque.effet and attaque.effet(self, cible) is False:
                continue                # parée : pas comptée
            self.touches.add(cible)

    def dessiner_zone_attaque(self, surface):
        """Contour de la zone du coup actif (outil de réglage : AFFICHER_ZONES_CONTACT)."""
        if not (AFFICHER_ZONES_CONTACT and self.attaque_en_cours):
            return
        coup = self.attaque_en_cours.coup(self.image_courante)
        if coup:
            coup[1].dessiner(surface, self.hitbox, self.vers_gauche, self.image_courante,
                             COULEUR_ZONES_CONTACT)

    # --- Attaque à distance ---

    def equiper_tir(self, attaque, images):
        """Ajoute l'attaque à distance `attaque` (une AttaqueDistance) à
        celles du personnage et prépare ses images, une fois pour toutes.
        Un personnage peut en avoir plusieurs : self.tirs associe chaque
        attaque à ses images (une dataclass figée peut servir de clé)."""
        self.tirs[attaque] = attaque.preparer_images(images)

    def tirer(self, direction, etage, attaque=None, avec_son=True):
        """Lance un projectile de l'`attaque` dans `direction` ; il est
        ajouté à l'étage, qui le fait avancer à chaque image (voir Jeu).
        attaque : une des AttaqueDistance du personnage ; sans précision, la
        première qu'il a reçue. Ses dégâts : ceux de l'attaque + ceux du
        tireur (self.degats), comme pour les attaques physiques. Sans
        attaque à distance, rien ne se passe.
        avec_son=False : le son du départ n'est pas joué (tir multiple : un
        seul son pour toute la volée, voir Joueur.avancer_tir_special)."""
        # Import ici, et pas en haut du fichier : projectile.py importe déjà
        # ce fichier (Projectile hérite d'Entite). Deux fichiers qui
        # s'importent mutuellement dès leur chargement, c'est une
        # « importation circulaire » : Python ne sait pas lequel finir en
        # premier. Importé dans la méthode, il n'est chargé qu'au premier
        # tir, quand les deux fichiers sont déjà prêts.
        from jeu.entites.projectile import Projectile
        if not self.tirs:
            return
        if attaque is None:
            attaque = next(iter(self.tirs))     # la première clé du dictionnaire
        degats = attaque.degats + self.degats
        planches = self.tirs[attaque][attaque.variante(direction)]   # selon la direction
        projectile = Projectile(self, direction, attaque, planches, degats, self.hauteur_tir,
                                self.demi_corps, self.tirs[attaque].get("impact", ()))
        etage.projectiles.append(projectile)
        if avec_son:
            canal = sons.jouer(attaque.son, self.volume_son(attaque.volume))   # son du départ (s'il y en a un)
            if attaque.couper_son:
                # Le projectile garde le canal : il coupera ce son en s'arrêtant.
                projectile.son_vol = (canal, attaque.son)

    # --- Déplacement ---

    def deplacer(self, direction, dt, etage, obstacles=(), facteur=1.0):
        """Déplace le personnage dans `direction` pendant `dt` secondes, à sa
        vitesse multipliée par `facteur` (1 = vitesse normale ; 0,5 = moitié),
        en s'arrêtant contre les murs et les `obstacles` (hitbox des autres
        entités)."""
        if direction.length_squared() == 0:
            return
        # Normaliser = ramener la longueur du vecteur à 1. Sans ça, (1, 1)
        # mesure √2 ≈ 1,41 : on irait 41 % plus vite en diagonale.
        pixels_par_seconde = self.vitesse * facteur * VITESSE_REFERENCE
        self.bouger(direction.normalize() * pixels_par_seconde * dt, etage, obstacles)

    def bouger(self, deplacement, etage, obstacles=()):
        """Décale la hitbox de `deplacement` (en pixels), en s'arrêtant
        contre les murs et les `obstacles`.

        On bouge un axe à la fois : d'abord X, on corrige les collisions,
        puis Y, on corrige. Comme on sait sur quel axe on bougeait, on sait
        de quel côté repousser. Résultat : contre un mur, le personnage
        « glisse » le long au lieu de se bloquer complètement.

        On ignore les obstacles qu'on chevauche DÉJÀ avant de bouger (deux
        monstres apparus collés, par exemple) : sinon, la correction les
        téléporterait d'un côté à l'autre. separer_monstres les écarte.

        La lave bloque ceux qui marchent, pas ceux qui volent (VOLE) :
        murs_autour(..., lave=False) ne renvoie alors que la roche.
        """
        obstacles = [o for o in obstacles if not self.hitbox.colliderect(o)]

        self.hitbox.x += deplacement.x
        for bloc in etage.murs_autour(self.hitbox, lave=not self.VOLE) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.x > 0:
                    self.hitbox.right = bloc.left   # on allait à droite
                else:
                    self.hitbox.left = bloc.right   # on allait à gauche

        self.hitbox.y += deplacement.y
        for bloc in etage.murs_autour(self.hitbox, lave=not self.VOLE) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.y > 0:
                    self.hitbox.bottom = bloc.top   # on descendait
                else:
                    self.hitbox.top = bloc.bottom   # on montait
