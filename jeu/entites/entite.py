"""Classes de base : Entite (une hitbox qui se dessine) et Personnage
(une entité qui a des PV, se déplace en respectant les collisions, et peut
avoir une attaque à distance)."""

import pygame

from config import VITESSE_REFERENCE


class Entite:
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

    # --- Attaque à distance ---

    def equiper_tir(self, attaque, images):
        """Ajoute l'attaque à distance `attaque` (une AttaqueDistance) à
        celles du personnage et prépare ses images, une fois pour toutes.
        Un personnage peut en avoir plusieurs : self.tirs associe chaque
        attaque à ses images (une dataclass figée peut servir de clé)."""
        self.tirs[attaque] = attaque.preparer_images(images)

    def tirer(self, direction, etage, attaque=None, degats=None):
        """Lance un projectile de l'`attaque` dans `direction` ; il est
        ajouté à l'étage, qui le fait avancer à chaque image (voir Jeu).
        attaque : une des AttaqueDistance du personnage ; sans précision, la
        première qu'il a reçue (le joueur n'en a qu'une : le couteau).
        Ses dégâts sont `degats` si on les donne (le joueur : dégâts du
        couteau + les siens), sinon ceux du personnage : chaque sous-classe
        doit donc avoir un attribut (ou une propriété) `degats`. Sans
        attaque à distance, rien ne se passe."""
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
        if degats is None:
            degats = self.degats
        planches = self.tirs[attaque][attaque.variante(direction)]   # selon la direction
        etage.projectiles.append(Projectile(self, direction, attaque,
                                            planches, degats, self.hauteur_tir,
                                            self.demi_corps))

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
        """
        obstacles = [o for o in obstacles if not self.hitbox.colliderect(o)]

        self.hitbox.x += deplacement.x
        for bloc in etage.murs_autour(self.hitbox) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.x > 0:
                    self.hitbox.right = bloc.left   # on allait à droite
                else:
                    self.hitbox.left = bloc.right   # on allait à gauche

        self.hitbox.y += deplacement.y
        for bloc in etage.murs_autour(self.hitbox) + obstacles:
            if self.hitbox.colliderect(bloc):
                if deplacement.y > 0:
                    self.hitbox.bottom = bloc.top   # on descendait
                else:
                    self.hitbox.top = bloc.bottom   # on montait
