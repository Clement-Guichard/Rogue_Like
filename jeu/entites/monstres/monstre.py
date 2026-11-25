"""Classe de base de tous les monstres, et separer_monstres.

Chaque espèce de monstre (slime.py, fantome.py…) est une sous-classe de
Monstre qui remplit sa « fiche » : des attributs de CLASSE (NOM, CLASSE,
STATS…), communs à tous les monstres de l'espèce et lisibles sans créer de
monstre (Slime.STATS). Monstre.__init__ lit cette fiche : les sous-classes
n'ont pas besoin d'écrire de constructeur.

Vocabulaire (celui du document de statistiques) :
  classe    : rang de l'espèce, de 1 (slime, basilic) à 4 (dragon)
  type      : niveau d'un monstre dans son espèce (1 à 4), appelé
              « puissance » dans le code (« type » est déjà un mot de Python)

Attaques : chaque type d'une espèce a une LISTE d'attaques (ATTAQUES dans
sa fiche), faite d'AttaqueContact (attaques.py) et d'AttaqueDistance
(projectile.py), une ou plusieurs de chaque sorte, ou d'une seule sorte.
Quand sa recharge est finie :
  - joueur tout près : une de ses attaques de contact, au hasard ; il joue
    son animation sur place et le coup porte à une image précise ;
  - sinon : une de ses attaques à distance, au hasard parmi celles qui
    peuvent toucher (joueur dans l'axe, assez loin, sans mur entre eux).
Toutes partagent la même recharge.

Deux IA de déplacement (deux façons de bouger) :
  - IA « contact » (ia_contact) : il poursuit le joueur jusqu'à le toucher.
    Pour les monstres qui ont au moins une attaque de contact.
  - IA « à distance » (ia_distance) : il se tient à DISTANCE_TIR_MONSTRES
    du joueur, dans un des 8 axes de tir, et ne vient jamais au contact.
    Pour les monstres qui n'ont QUE des attaques à distance.
Le choix est fait tout seul à partir de la liste d'attaques (a_distance).
Pour un comportement vraiment différent, une espèce peut redéfinir
attaquer() dans sa sous-classe : c'est du polymorphisme. Jeu appelle
monstre.mettre_a_jour() sans savoir de quel type est le monstre, et chaque
type réagit à sa façon.
"""

import random

import pygame

from config import (TAILLE_CASE, MARGE_ABANDON,
                    DUREE_IMAGE_ANIMATION, RECHARGE_MONSTRES, PORTEE_MONSTRES,
                    ECART_MIN_TIR, DISTANCE_TIR_MONSTRES, TOLERANCE_PLACEMENT,
                    DISTANCES_TIR_REPLI, FACTEUR_VITESSE_RECUL, IMMOBILISATION_TOUCHE,
                    APPROCHE_FACE, POIDS_ALIGNEMENT, DUREE_IMAGE_MORT)
from jeu.entites.attaques import AttaqueContact, CONTACT_CLASSIQUE
from jeu.entites.depouille import Depouille
from jeu.entites.entite import Personnage
from jeu.entites.projectile import AttaqueDistance, trajectoire_touche
from jeu.niveau.grille import VOISINES_8, case_du_point, centre_case, prochaine_case

# Les 8 directions de tir, de 45° en 45°, rangées par angle (0° = vers la
# droite, 90° = vers le BAS car l'axe Y de l'écran descend).
# On part du vecteur (1, 0), qui pointe à droite, et on le fait tourner de
# 0°, 45°, 90°… avec rotate() (angle en degrés).
DIRECTIONS_TIR = [pygame.Vector2(1, 0).rotate(angle) for angle in range(0, 360, 45)]


def assembler_attaques(contacts, tirs):
    """Table ATTAQUES d'une espèce : {type: (attaques…)} avec, pour chaque
    type présent dans `contacts` ({type: AttaqueContact}) OU dans `tirs`
    ({type: AttaqueDistance}), son attaque de contact s'il en a une, puis
    son attaque à distance s'il en a une.
      assembler_attaques(contacts, {})  -> contact seulement
      assembler_attaques({}, tirs)      -> distance seulement (basilic, fantôme)
    contacts | tirs : l'union des clés des deux dictionnaires (tous les
    types qui ont au moins une attaque). (x,) est un tuple d'un seul
    élément (c'est la virgule qui fait le tuple) ; + met deux tuples bout
    à bout ; sorted range les types dans l'ordre.

    Pourquoi une fonction ? Dans le corps d'une classe, une compréhension
    ne voit pas les autres attributs de la classe (TIRS…) : Python l'exécute
    comme une petite fonction à part. On lui passe donc TIRS en argument."""
    return {t: ((contacts[t],) if t in contacts else ())
               + ((tirs[t],) if t in tirs else ())
            for t in sorted(contacts.keys() | tirs.keys())}


def attaques_par_defaut(stats, tirs):
    """Table ATTAQUES d'une espèce sans animation d'attaque : le contact
    classique (son animation de marche) pour chaque type de `stats`, puis
    son tir s'il en a un."""
    return assembler_attaques({t: CONTACT_CLASSIQUE for t in stats}, tirs)


class Monstre(Personnage):
    """Base commune à tous les monstres.

    puissance : type du monstre dans son espèce (1, 2…). Ses statistiques,
    son apparence et sa taille en dépendent (fiche STATS, ECHELLES, images).
    La hitbox ne couvre que la base du corps (les « pieds ») : c'est elle
    qui touche les murs et le joueur. L'image, plus grande, est dessinée
    autour (voir dessiner).
    """

    # --- Fiche de l'espèce, à remplir par chaque sous-classe (depuis config.py) ---
    NOM = ""            # clé de ses images dans images.py, ex. "slime"
    DUREES_MORT = None  # durée de chaque image de sa mort (None = DUREE_IMAGE_MORT pour toutes)
    CLASSE = 0          # 1 à 4 : sert au tirage des apparitions
    STATS = {}          # type: (PV, défense, dégâts, vitesse) ; ses clés
                        # sont les types qui existent pour l'espèce
    HITBOX = (0, 0)     # (largeur, hauteur) en pixels DU PACK
    ECHELLES = {}       # échelle selon le type, ex. {1: 2, 2: 2.25}
    AGRO = 0            # px de chemin : en dessous, il détecte le joueur et le poursuit
    PORTEE = PORTEE_MONSTRES      # px : écart avec le joueur sous lequel il cesse d'avancer
    RECHARGE = RECHARGE_MONSTRES  # s entre deux attaques (contact ou tir)
    TIRS = {}           # type: son AttaqueDistance (voir projectile.py) ;
                        # un type absent de la table n'a pas d'attaque à distance
    ATTAQUES = {}       # type: (attaques…), AttaqueContact et AttaqueDistance mêlées ;
                        # souvent attaques_par_defaut(STATS, TIRS)
    def __init__(self, centre, images, puissance):
        # On refuse un type qui n'existe pas (par exemple un fantôme de
        # type 3) : mieux vaut une erreur claire tout de suite qu'un plantage
        # plus loin. self.STATS est la fiche de la classe réelle du monstre
        # (Slime, Fantome…), et ses clés sont les types possibles.
        if puissance not in self.STATS:
            raise ValueError(f"{type(self).__name__} : type {puissance} "
                             f"impossible, choisir parmi {tuple(self.STATS)}")
        self.puissance = puissance
        # On « déballe » le tuple de statistiques en quatre variables.
        pv, defense, self.degats, vitesse = self.STATS[puissance]
        self.echelle = self.ECHELLES[puissance]
        # La hitbox grandit avec l'échelle. round() arrondit à l'entier le
        # plus proche : une hitbox se mesure en pixels entiers.
        largeur = round(self.HITBOX[0] * self.echelle)
        hauteur = round(self.HITBOX[1] * self.echelle)
        super().__init__(centre, largeur, hauteur, vitesse, pv, defense)
        self.recharge = 0.0             # secondes avant de pouvoir refrapper
        self.immobile = 0.0             # secondes pendant lesquelles il reste sur place (après un tir)
        self.en_chasse = False          # poursuit-il le joueur ?
        self.attaque_en_cours = None    # AttaqueContact dont il joue l'animation, ou None

        # Images de l'animation, tournées à droite, agrandies selon l'échelle,
        # et les mêmes retournées pour quand il va à gauche. On le fait une
        # fois ici, à la création du monstre, et pas à chaque image.
        self.images = [self.agrandir(image)
                       for image in images[self.NOM][puissance - 1]]
        self.images_gauche = [pygame.transform.flip(image, True, False)
                              for image in self.images]
        self.vers_gauche = False
        self.image_courante = 0
        self.temps_image = 0.0          # temps passé sur l'image courante

        # Dans le pack, il reste quelques lignes vides sous le dessin (plus ou
        # moins selon la créature). get_bounding_rect() donne le plus petit
        # rectangle contenant les pixels visibles (opacité ≥ 128) : on en
        # déduit de combien descendre l'image pour poser les pieds sur la hitbox.
        dessin = self.images[0].get_bounding_rect(min_alpha=128)
        self.decalage_pieds = self.images[0].get_height() - dessin.bottom
        # Le tir part du milieu du corps : moitié de la hauteur du dessin.
        self.hauteur_tir = dessin.height // 2
        self.demi_corps = (dessin.width / 2, dessin.height / 2)
        # Les attaques de SON type, triées par sorte avec isinstance (« cet
        # objet est-il de cette classe ? »). get() renvoie () si le type
        # n'est pas dans la table : aucune attaque.
        attaques = self.ATTAQUES.get(puissance, ())
        self.attaques_contact = [a for a in attaques if isinstance(a, AttaqueContact)]
        self.attaques_distance = [a for a in attaques if isinstance(a, AttaqueDistance)]
        for attaque in self.attaques_distance:
            self.equiper_tir(attaque, images)   # prépare les images du projectile
        # Quelle IA ? Voir est_a_distance.
        self.a_distance = self.est_a_distance(puissance)
        # Animation de chaque attaque de contact : (vers la droite, vers la
        # gauche), agrandie une fois ici. Sans animation propre, c'est son
        # animation classique.
        self.planches_contact = {}
        for attaque in self.attaques_contact:
            if attaque.animation is None:
                self.planches_contact[attaque] = (self.images, self.images_gauche)
            else:
                droite = [self.agrandir(image) for image in images["contacts"][attaque.animation]]
                gauche = [pygame.transform.flip(image, True, False) for image in droite]
                self.planches_contact[attaque] = (droite, gauche)

    @classmethod
    def est_a_distance(cls, puissance):
        """Vrai si un monstre de ce type n'a QUE des attaques à distance (au
        moins un tir, aucune attaque de contact) : il utilise alors l'IA « à
        distance ». On le déduit de la liste d'attaques plutôt que de
        l'écrire à la main : on ne peut pas se tromper.

        @classmethod : la méthode reçoit la CLASSE (cls = Basilic, Slime…)
        au lieu d'un monstre (self). On peut donc l'appeler sans créer de
        monstre : Basilic.est_a_distance(2). C'est ce que fait le tirage des
        apparitions, qui doit savoir à l'avance quels monstres sont à distance.
        any(...) : vrai si au moins un élément est vrai."""
        attaques = cls.ATTAQUES.get(puissance, ())
        return (any(isinstance(a, AttaqueDistance) for a in attaques)
                and not any(isinstance(a, AttaqueContact) for a in attaques))

    def recevoir_degats(self, degats, source=None):
        """Comme pour tout Personnage (super() appelle la version de
        Personnage), puis le monstre est cloué sur place IMMOBILISATION_TOUCHE
        secondes : il ne se déplace plus mais continue de s'animer (et peut
        toujours attaquer). max() : si une immobilisation plus longue est
        déjà en cours (après le laser du gros fantôme), on la garde."""
        super().recevoir_degats(degats, source)
        self.immobile = max(self.immobile, IMMOBILISATION_TOUCHE)

    def mourir(self, images):
        """Sa dépouille : l'animation de mort de son type ("slime2"…), agrandie
        à son échelle, retournée s'il regardait à gauche, posée là où il est.
        Si le fichier de mort manque, la liste d'images est vide : la
        dépouille est finie tout de suite (le monstre disparaît comme avant)."""
        planche = images["morts"].get(f"{self.NOM}{self.puissance}", [])
        animation = [self.agrandir(image) for image in planche]
        if self.vers_gauche:
            animation = [pygame.transform.flip(image, True, False) for image in animation]
        durees = self.DUREES_MORT or [DUREE_IMAGE_MORT] * len(animation)
        return Depouille(self.hitbox, animation, durees, self.decalage_pieds, type(self))

    def agrandir(self, image):
        """Image agrandie `echelle` fois (tailles arrondies au pixel).
        transform.scale (sans lissage) garde le pixel art net."""
        taille = (round(image.get_width() * self.echelle),
                  round(image.get_height() * self.echelle))
        return pygame.transform.scale(image, taille)

    # --- Attaques ---

    def attaquer(self, joueur, etage):
        """Choisit et lance une attaque, si la recharge est finie et qu'il
        n'est pas déjà en train de frapper. Une seule recharge pour toutes.

        1. Contact : parmi ses attaques de contact dont le joueur est à
           portée, une au hasard (random.choice). Il commence son animation ;
           le coup portera plus tard (voir avancer_contact).
        2. Sinon, à distance : parmi ses attaques à distance qui peuvent
           toucher le joueur, une au hasard, selon leur poids (le dragon :
           boule de feu 0,7, traînée 0,3). random.choices tire un élément
           avec une chance proportionnelle à son poids ; il renvoie une liste
           (d'un seul élément ici), d'où le [0]. Si une seule attaque peut
           toucher, c'est elle, quel que soit son poids.
        """
        if self.recharge > 0 or self.attaque_en_cours:
            return
        contacts = [a for a in self.attaques_contact if self.joueur_a_portee(joueur, a.portee)]
        if contacts:
            self.commencer_contact(random.choice(contacts), joueur)
            self.recharge = self.RECHARGE
            return
        tirs = []                       # (attaque, direction) des tirs possibles
        for attaque in self.attaques_distance:
            direction = self.direction_de_tir(joueur, etage, attaque)
            if direction is not None:
                tirs.append((attaque, direction))
        if tirs:
            poids = [attaque.poids for attaque, _ in tirs]
            attaque, direction = random.choices(tirs, weights=poids)[0]
            self.tirer(direction, etage, attaque=attaque)
            self.recharge = self.RECHARGE
            # Certaines attaques le clouent sur place un moment (le gros
            # fantôme, pour ne pas avancer dans la traînée de son laser).
            self.immobile = attaque.immobilisation
        # Sinon la recharge reste à 0 : il réessaiera à l'image suivante,
        # et tirera dès que le joueur passera dans un de ses axes.

    def commencer_contact(self, attaque, joueur):
        """Début d'une attaque de contact : il se tourne vers le joueur et
        repart de la première image de l'animation de l'attaque."""
        self.attaque_en_cours = attaque
        self.vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        self.image_courante, self.temps_image = 0, 0.0
        self.porter_coup(joueur)        # au cas où le coup porte dès l'image 0

    def avancer_contact(self, dt, joueur):
        """Fait avancer l'animation de l'attaque en cours, une image toutes
        les DUREE_IMAGE_ANIMATION secondes. Après la dernière, l'attaque est
        finie (pas de modulo : elle ne se répète pas)."""
        self.temps_image += dt
        if self.temps_image < DUREE_IMAGE_ANIMATION:
            return
        self.temps_image -= DUREE_IMAGE_ANIMATION
        self.image_courante += 1
        if self.image_courante == len(self.planches_contact[self.attaque_en_cours][0]):
            self.attaque_en_cours = None
            self.image_courante = 0
            return
        self.porter_coup(joueur)

    def porter_coup(self, joueur):
        """À l'image du coup, le joueur prend les dégâts s'il est encore à
        portée : en s'écartant pendant l'animation, il peut l'esquiver.
        image_coup peut être négatif (-1 = dernière image) : le modulo par le
        nombre d'images le ramène à un numéro normal (-1 % 4 = 3)."""
        attaque = self.attaque_en_cours
        nombre = len(self.planches_contact[attaque][0])
        if (self.image_courante == attaque.image_coup % nombre
                and self.joueur_a_portee(joueur, attaque.portee)):
            joueur.recevoir_degats(self.degats, self)

    def joueur_a_portee(self, joueur, portee=None):
        """Vrai si l'écart entre les deux hitbox est d'au plus `portee` px
        (PORTEE si on ne précise rien) : on agrandit la hitbox du monstre de
        `portee` de chaque côté et on regarde si elle touche celle du joueur."""
        if portee is None:
            portee = self.PORTEE
        zone = self.hitbox.inflate(2 * portee, 2 * portee)
        return zone.colliderect(joueur.hitbox)

    def ecart_avec(self, joueur):
        """Écart en pixels entre les deux hitbox (0 si elles se touchent) :
        on prend le plus grand des écarts horizontal et vertical."""
        a, b = self.hitbox, joueur.hitbox
        ecart_x = max(0, b.left - a.right, a.left - b.right)
        ecart_y = max(0, b.top - a.bottom, a.top - b.bottom)
        return max(ecart_x, ecart_y)

    def direction_de_tir(self, joueur, etage, attaque):
        """Direction dans laquelle tirer sur le joueur avec l'`attaque` (une
        AttaqueDistance), ou None si le tir est impossible : joueur trop près (moins de
        ECART_MIN_TIR), hors de l'axe, hors de portée ou caché par un mur.

        On choisit, parmi les 8 directions, celle qui est la plus proche de
        la direction du joueur : c'est celle dont le produit scalaire avec
        lui est le plus grand (plus deux vecteurs sont alignés, plus leur
        produit scalaire est grand). Puis on vérifie qu'un tir dans cette
        direction le toucherait vraiment (trajectoire_touche).
        """
        if self.ecart_avec(joueur) < ECART_MIN_TIR:
            return None
        vers_joueur = pygame.Vector2(joueur.hitbox.center) - pygame.Vector2(self.hitbox.center)
        if vers_joueur.length() > attaque.portee + joueur.hitbox.width:
            return None             # bien trop loin : inutile de simuler le tir
        direction = max(DIRECTIONS_TIR, key=vers_joueur.dot)
        if trajectoire_touche(self.hitbox.center, direction, attaque, joueur, etage):
            return direction
        return None

    # --- Comportement commun ---

    def mettre_a_jour(self, dt, etage, carte, joueur, obstacles=()):
        """Une image de jeu pour ce monstre : décider s'il poursuit le joueur,
        se déplacer, s'animer, attaquer. `obstacles` : hitbox du joueur et
        des autres monstres, qu'il ne traverse pas."""
        case = self.case_sur_carte(carte)
        distance = carte.get(case)      # en pas ; None = trop loin

        # Détection avec deux seuils différents (on appelle ça une
        # « hystérésis ») : il commence la poursuite à son AGRO et ne
        # l'abandonne qu'au-delà de AGRO + MARGE_ABANDON. Avec un seul seuil,
        # un joueur pile à la limite le ferait hésiter sans arrêt.
        if distance is None:
            self.en_chasse = False
        elif distance * TAILLE_CASE <= self.AGRO:
            self.en_chasse = True
        elif distance * TAILLE_CASE > self.AGRO + MARGE_ABANDON:
            self.en_chasse = False

        # Les comptes à rebours descendent jusqu'à 0 : recharge des attaques,
        # et temps sur place après certains tirs (il peut toujours frapper
        # au contact pendant ce temps).
        self.recharge = max(0.0, self.recharge - dt)
        self.immobile = max(0.0, self.immobile - dt)

        # Pendant une attaque de contact, il reste sur place et joue
        # l'animation de l'attaque jusqu'au bout.
        if self.attaque_en_cours:
            self.avancer_contact(dt, joueur)
            return

        # Où aller ? Chaque IA renvoie une direction (vecteur nul = rester
        # sur place). C'est ici, et seulement ici, que les deux IA diffèrent.
        direction = pygame.Vector2(0, 0)
        facteur = 1.0
        if self.en_chasse and self.immobile == 0:
            if self.a_distance:
                direction = self.ia_distance(carte, joueur, case, etage)
                # Il s'éloigne du joueur si sa direction et la direction du
                # joueur font plus de 90° : leur produit scalaire est alors
                # négatif. Il recule moins vite, pour qu'on puisse le rattraper.
                vers_joueur = pygame.Vector2(joueur.hitbox.center) - pygame.Vector2(self.hitbox.center)
                if direction.dot(vers_joueur) < 0:
                    facteur = FACTEUR_VITESSE_RECUL
            else:
                direction = self.ia_contact(carte, joueur, case, etage)
        self.deplacer(direction, dt, etage, obstacles, facteur)

        # Regarde dans le sens où il va (on garde le sens précédent s'il se
        # déplace presque à la verticale, pour éviter qu'il clignote).
        # Un monstre à distance arrêté, lui, regarde le joueur qu'il vise.
        if direction.length_squared() == 0 and self.a_distance and self.en_chasse:
            direction = pygame.Vector2(joueur.hitbox.centerx - self.hitbox.centerx, 0)
        if direction.x < -0.1:
            self.vers_gauche = True
        elif direction.x > 0.1:
            self.vers_gauche = False

        # Il s'anime dès qu'il poursuit le joueur, même s'il ne bouge pas
        # (collé au joueur, bloqué par un autre monstre, immobilisé après un
        # tir) : sinon il aurait l'air figé, comme si le jeu s'était bloqué.
        self.animer(dt, en_mouvement=self.en_chasse or self.immobile > 0)
        self.attaquer(joueur, etage)

    # --- Les deux IA de déplacement ---

    def ia_contact(self, carte, joueur, case, etage):
        """IA « contact » : il suit le chemin vers le joueur. Une fois assez
        près (APPROCHE_FACE), il vient se placer « de face » : à gauche ou à
        droite du joueur, sur la même ligne, plutôt qu'en biais au-dessus ou
        en dessous. Là, le couteau du joueur (lancé droit devant) le touche.
        Si ce n'est pas possible (mur à côté du joueur), il fait comme avant :
        il va droit sur lui et s'arrête dès qu'il est à portée."""
        centre = pygame.Vector2(self.hitbox.center)
        if centre.distance_to(joueur.hitbox.center) <= APPROCHE_FACE:
            point = self.point_de_face(joueur, etage)
            if point is not None:
                # « Entonnoir » : tant qu'il n'est pas à la hauteur du joueur,
                # il vise un point plus loin sur le côté, d'autant plus loin
                # que l'écart vertical est grand. Il ne peut donc pas arriver
                # à portée en biais : il s'aligne d'abord, puis s'approche.
                ecart_vertical = abs(centre.y - joueur.hitbox.centery)
                sens = 1 if point.x >= joueur.hitbox.centerx else -1
                point.x += sens * ecart_vertical
                if ecart_vertical <= TOLERANCE_PLACEMENT and self.joueur_a_portee(joueur):
                    return pygame.Vector2(0, 0)     # en place : aligné et à portée
                vers_point = point - centre
                # On grossit l'écart vertical : il se met sur la ligne du
                # joueur AVANT d'arriver contre lui, au lieu d'y arriver en biais.
                vers_point.y *= POIDS_ALIGNEMENT
                return vers_point
        if self.joueur_a_portee(joueur):
            return pygame.Vector2(0, 0)
        return self.direction_vers_joueur(carte, joueur, case)

    def point_de_face(self, joueur, etage):
        """Point où se placer pour frapper le joueur de face : même hauteur
        que lui, à côté, juste assez près pour être à portée (les deux
        demi-largeurs + la moitié de PORTEE). On essaie d'abord le côté où
        se trouve déjà le monstre, puis l'autre. None si aucun ne convient
        (dans la roche, ou mur sur le chemin)."""
        ecart = (self.hitbox.width + joueur.hitbox.width) / 2 + self.PORTEE / 2
        cote = 1 if self.hitbox.centerx >= joueur.hitbox.centerx else -1
        for sens in (cote, -cote):
            point = pygame.Vector2(joueur.hitbox.centerx + sens * ecart, joueur.hitbox.centery)
            if (case_du_point(*point) in etage.praticables
                    and ligne_libre(self.hitbox.center, point, etage.praticables)):
                return point
        return None

    def ia_distance(self, carte, joueur, case, etage):
        """IA « à distance » : il va se placer sur un « point de tir », à
        DISTANCE_TIR_MONSTRES du joueur, dans un des 8 axes de tir, et
        attend là que sa recharge finisse (attaquer() tire tout seul).

        Pourquoi un axe ? Il ne tire que dans 8 directions (DIRECTIONS_TIR) :
        à 200 px mais 20° à côté d'un axe, son tir passerait à côté. Le point
        de tir, c'est donc : centre du joueur + axe × 200 px.

        On essaie les 8 axes, du plus proche de lui au plus éloigné (il
        prend le point de tir de SON côté du joueur, pas celui d'en face).
        On garde le premier qui convient (voir point_de_tir_valable).
        Si aucun point à 200 px ne convient (couloir trop court, par
        exemple), on recommence plus près : DISTANCES_TIR_REPLI.
        Si rien ne convient du tout (joueur collé à un mur…) :
          - trop près du joueur : il recule ;
          - sinon : il se rapproche par le chemin, comme l'IA contact, mais
            sans venir le toucher : en contournant les murs, il finira par
            trouver un point de tir.
        """
        centre = pygame.Vector2(self.hitbox.center)
        centre_joueur = pygame.Vector2(joueur.hitbox.center)
        vers_moi = centre - centre_joueur       # du joueur vers le monstre
        # sorted(..., key=…, reverse=True) : du plus grand produit scalaire
        # (axe le mieux aligné avec lui) au plus petit.
        axes = sorted(DIRECTIONS_TIR, key=vers_moi.dot, reverse=True)
        # (200, 160, 120, 80) : le tuple de la distance idéale, suivi des
        # distances de repli (l'étoile * « déballe » le tuple de repli).
        for distance in (DISTANCE_TIR_MONSTRES, *DISTANCES_TIR_REPLI):
            for axe in axes:
                point = centre_joueur + axe * distance
                if self.point_de_tir_valable(point, axe, joueur, etage):
                    vers_point = point - centre
                    if vers_point.length() <= TOLERANCE_PLACEMENT:
                        return pygame.Vector2(0, 0)     # il y est : il ne bouge plus
                    return vers_point
        if vers_moi.length() < DISTANCE_TIR_MONSTRES:
            return self.direction_de_fuite(carte, centre_joueur, case)
        return self.direction_vers_joueur(carte, joueur, case)

    def point_de_tir_valable(self, point, axe, joueur, etage):
        """Vrai si le monstre peut aller au `point` et tirer de là :
          1. le point est sur une case praticable (pas dans la roche) ;
          2. le chemin en ligne droite jusqu'au point est libre ;
          3. de là, un tir dans l'axe toucherait le joueur (même test que
             pour un vrai tir : trajectoire_touche, avec sa 1re attaque).
        Le test 3 est le plus coûteux : on ne le fait qu'en dernier, si
        les deux autres sont bons (and s'arrête au premier Faux)."""
        return (case_du_point(*point) in etage.praticables
                and ligne_libre(self.hitbox.center, point, etage.praticables)
                and trajectoire_touche(point, -axe, self.attaques_distance[0],
                                       joueur, etage))

    def direction_de_fuite(self, carte, centre_joueur, case):
        """Direction pour s'éloigner du joueur : vers la case voisine (de la
        carte, donc praticable) la plus loin de lui à vol d'oiseau. S'il est
        acculé (aucune voisine plus loin que sa case), il reste sur place :
        il tirera quand même s'il le peut."""
        if case is None:
            return pygame.Vector2(0, 0)
        x, y = case
        voisines = [(x + dx, y + dy) for dx, dy in VOISINES_8 if (x + dx, y + dy) in carte]

        def eloignement(c):
            return pygame.Vector2(centre_case(c)).distance_to(centre_joueur)

        meilleure = max(voisines, key=eloignement, default=None)
        if meilleure is None or eloignement(meilleure) <= eloignement(case):
            return pygame.Vector2(0, 0)
        return pygame.Vector2(centre_case(meilleure)) - pygame.Vector2(self.hitbox.center)

    def case_sur_carte(self, carte):
        """Case de la carte des distances qui correspond au monstre.

        En général, c'est celle sous son centre. Mais en glissant le long
        d'un mur, il peut se retrouver sur une case trop proche de la roche,
        absente de la carte : on prend alors la case de la carte la plus
        proche du joueur parmi celles qui l'entourent (rayon de 2 cases).
        Renvoie None si aucune n'est sur la carte.
        """
        x, y = case_du_point(*self.hitbox.center)
        if (x, y) in carte:
            return (x, y)
        autour = [(x + dx, y + dy) for dy in range(-2, 3) for dx in range(-2, 3)
                  if (x + dx, y + dy) in carte]
        return min(autour, key=carte.get) if autour else None

    def direction_vers_joueur(self, carte, joueur, case):
        """Direction à suivre : vers la case voisine la plus proche du joueur
        sur la carte des distances. Tout près du joueur, droit sur lui."""
        centre = pygame.Vector2(self.hitbox.center)
        if case != case_du_point(*centre):
            # On s'était écarté de la carte (voir case_sur_carte) : on y revient.
            return pygame.Vector2(centre_case(case)) - centre
        if carte[case] <= 1:
            return pygame.Vector2(joueur.hitbox.center) - centre
        suivante = prochaine_case(carte, case)
        if suivante is None:
            return pygame.Vector2(0, 0)
        return pygame.Vector2(centre_case(suivante)) - centre

    def animer(self, dt, en_mouvement):
        """Fait défiler les images quand le monstre bouge ; à l'arrêt, il
        reste sur la première."""
        if not en_mouvement:
            self.image_courante, self.temps_image = 0, 0.0
            return
        self.temps_image += dt
        if self.temps_image >= DUREE_IMAGE_ANIMATION:
            self.temps_image -= DUREE_IMAGE_ANIMATION
            # % (modulo) : après la dernière image, on revient à la première.
            self.image_courante = (self.image_courante + 1) % len(self.images)

    def dessiner(self, surface):
        """L'image est posée sur la hitbox, centrée, le bas du dessin sur le
        bas de la hitbox. Pendant une attaque de contact, on prend les images
        de l'attaque au lieu de l'animation classique."""
        if self.attaque_en_cours:
            droite, gauche = self.planches_contact[self.attaque_en_cours]
        else:
            droite, gauche = self.images, self.images_gauche
        images = gauche if self.vers_gauche else droite
        image = images[self.image_courante]
        position = image.get_rect(midbottom=(self.hitbox.centerx,
                                             self.hitbox.bottom + self.decalage_pieds))
        surface.blit(image, position)


def ajouter_attaque(attaques, attaque):
    """Copie de la table ATTAQUES {type: (attaques…)} avec `attaque` ajoutée
    à la fin de la liste de chaque type (le dragon : sa traînée de flammes).
    C'est une fonction, et pas une compréhension écrite directement dans la
    classe Dragon, à cause du piège Python : dans le corps d'une classe, une
    compréhension ne voit pas les autres attributs de la classe (NameError)."""
    return {t: liste + (attaque,) for t, liste in attaques.items()}


def ligne_libre(depart, arrivee, libres, pas=TAILLE_CASE / 3):
    """Vrai si tous les points du segment depart → arrivee tombent sur une
    case de `libres` (les cases praticables). On ne teste pas le point de
    départ : en glissant le long d'un mur, le monstre est parfois sur une
    case non praticable, et il doit quand même pouvoir s'en aller. On avance de `pas` pixels à
    la fois (un tiers de case : on ne peut pas sauter une case entière)."""
    depart, arrivee = pygame.Vector2(depart), pygame.Vector2(arrivee)
    nombre = max(1, int(depart.distance_to(arrivee) // pas))
    # lerp (« interpolation linéaire ») : depart.lerp(arrivee, 0.5) est le
    # milieu du segment, 0 le départ, 1 l'arrivée.
    return all(case_du_point(*depart.lerp(arrivee, i / nombre)) in libres
               for i in range(1, nombre + 1))


def separer_monstres(monstres, etage):
    """Filet de sécurité : les collisions empêchent déjà les monstres de
    se traverser, mais deux monstres peuvent se retrouver superposés
    (apparus collés, par exemple). On écarte alors les deux hitbox,
    chacune de la moitié du chevauchement, sur l'axe où il est le plus
    petit (le moins de chemin à faire)."""
    for i, a in enumerate(monstres):
        for b in monstres[i + 1:]:      # chaque paire une seule fois
            ha, hb = a.hitbox, b.hitbox
            if not ha.colliderect(hb):
                continue
            chevauchement_x = min(ha.right, hb.right) - max(ha.left, hb.left)
            chevauchement_y = min(ha.bottom, hb.bottom) - max(ha.top, hb.top)
            if chevauchement_x < chevauchement_y:
                sens = 1 if ha.centerx < hb.centerx else -1
                poussee = pygame.Vector2(chevauchement_x / 2 * sens, 0)
            else:
                sens = 1 if ha.centery < hb.centery else -1
                poussee = pygame.Vector2(0, chevauchement_y / 2 * sens)
            # bouger() respecte les murs : on ne pousse personne dans la roche.
            a.bouger(-poussee, etage)
            b.bouger(poussee, etage)
