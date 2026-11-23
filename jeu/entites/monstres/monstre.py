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

Attaques : au contact quand le joueur est tout près ; sinon, si l'espèce a
une attaque à distance (TIRS dans sa fiche), un projectile, quand le joueur
est dans l'axe (8 directions), assez loin et sans mur entre eux. Les deux
partagent la même recharge.
Pour donner à une espèce ses propres attaques, on redéfinit attaquer() dans sa
sous-classe : c'est du polymorphisme. Jeu appelle monstre.mettre_a_jour()
sans savoir de quel type est le monstre, et chaque type réagit à sa façon.
"""

import pygame

from config import (TAILLE_CASE, MARGE_ABANDON,
                    DUREE_IMAGE_ANIMATION, RECHARGE_MONSTRES, PORTEE_MONSTRES,
                    ECART_MIN_TIR)
from jeu.entites.entite import Personnage
from jeu.entites.projectile import trajectoire_touche
from jeu.niveau.grille import case_du_point, centre_case, prochaine_case

# Les 8 directions de tir, de 45° en 45°, rangées par angle (0° = vers la
# droite, 90° = vers le BAS car l'axe Y de l'écran descend).
# On part du vecteur (1, 0), qui pointe à droite, et on le fait tourner de
# 0°, 45°, 90°… avec rotate() (angle en degrés).
DIRECTIONS_TIR = [pygame.Vector2(1, 0).rotate(angle) for angle in range(0, 360, 45)]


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
    CLASSE = 0          # 1 à 4 : sert au tirage des apparitions
    STATS = {}          # type: (PV, défense, dégâts, vitesse) ; ses clés
                        # sont les types qui existent pour l'espèce
    HITBOX = (0, 0)     # (largeur, hauteur) en pixels DU PACK
    ECHELLES = {}       # échelle selon le type, ex. {1: 2, 2: 2.25}
    AGRO = 0            # px de chemin : en dessous, il détecte le joueur et le poursuit
    PORTEE = PORTEE_MONSTRES      # px : écart max avec le joueur pour l'attaquer
    RECHARGE = RECHARGE_MONSTRES  # s entre deux attaques (contact ou tir)
    TIRS = {}           # type: son AttaqueDistance (voir projectile.py) ;
                        # un type absent de la table n'a pas d'attaque à distance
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
        # Attaque à distance de SON type. get() renvoie None si le type
        # n'est pas dans la table : pas d'attaque à distance.
        self.equiper_tir(self.TIRS.get(puissance), images)

    def agrandir(self, image):
        """Image agrandie `echelle` fois (tailles arrondies au pixel).
        transform.scale (sans lissage) garde le pixel art net."""
        taille = (round(image.get_width() * self.echelle),
                  round(image.get_height() * self.echelle))
        return pygame.transform.scale(image, taille)

    # --- Attaques ---

    def attaquer(self, dt, joueur, etage):
        """Attaque par défaut. Une seule recharge pour les deux attaques :
        dès qu'elle est finie, le monstre frappe au contact si le joueur est
        tout près, sinon il tire si c'est possible. Chaque espèce peut
        remplacer ce comportement en redéfinissant cette méthode."""
        self.recharge = max(0.0, self.recharge - dt)
        if self.recharge > 0:
            return
        if self.joueur_a_portee(joueur):
            joueur.recevoir_degats(self.degats, self)
            self.recharge = self.RECHARGE
            return
        direction = self.direction_de_tir(joueur, etage)
        if direction is not None:
            self.tirer(direction, etage)
            self.recharge = self.RECHARGE
            # Certaines attaques le clouent sur place un moment (le gros
            # fantôme, pour ne pas avancer dans la traînée de son laser).
            self.immobile = self.attaque_distance.immobilisation
        # Sinon la recharge reste à 0 : il réessaiera à l'image suivante,
        # et tirera dès que le joueur passera dans un de ses axes.

    def joueur_a_portee(self, joueur):
        """Vrai si l'écart entre les deux hitbox est d'au plus PORTEE px :
        on agrandit la hitbox du monstre de PORTEE de chaque côté et on
        regarde si elle touche celle du joueur."""
        zone = self.hitbox.inflate(2 * self.PORTEE, 2 * self.PORTEE)
        return zone.colliderect(joueur.hitbox)

    def ecart_avec(self, joueur):
        """Écart en pixels entre les deux hitbox (0 si elles se touchent) :
        on prend le plus grand des écarts horizontal et vertical."""
        a, b = self.hitbox, joueur.hitbox
        ecart_x = max(0, b.left - a.right, a.left - b.right)
        ecart_y = max(0, b.top - a.bottom, a.top - b.bottom)
        return max(ecart_x, ecart_y)

    def direction_de_tir(self, joueur, etage):
        """Direction dans laquelle tirer sur le joueur, ou None si le tir est
        impossible : pas d'attaque à distance, joueur trop près (moins de
        ECART_MIN_TIR), hors de l'axe, hors de portée ou caché par un mur.

        On choisit, parmi les 8 directions, celle qui est la plus proche de
        la direction du joueur : c'est celle dont le produit scalaire avec
        lui est le plus grand (plus deux vecteurs sont alignés, plus leur
        produit scalaire est grand). Puis on vérifie qu'un tir dans cette
        direction le toucherait vraiment (trajectoire_touche).
        """
        attaque = self.attaque_distance
        if attaque is None or self.ecart_avec(joueur) < ECART_MIN_TIR:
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

        direction = pygame.Vector2(0, 0)
        # Juste après certains tirs, il reste sur place (mais peut toujours
        # frapper au contact) ; le compte à rebours descend jusqu'à 0.
        self.immobile = max(0.0, self.immobile - dt)
        if self.en_chasse and self.immobile == 0 and not self.joueur_a_portee(joueur):
            direction = self.direction_vers_joueur(carte, joueur, case)
        self.deplacer(direction, dt, etage, obstacles)

        # Regarde dans le sens où il va (on garde le sens précédent s'il se
        # déplace presque à la verticale, pour éviter qu'il clignote).
        if direction.x < -0.1:
            self.vers_gauche = True
        elif direction.x > 0.1:
            self.vers_gauche = False

        # Immobilisé après un tir, il continue de s'animer « sur place » :
        # sinon il aurait l'air figé, comme si le jeu s'était bloqué.
        self.animer(dt, en_mouvement=direction.length_squared() > 0 or self.immobile > 0)
        self.attaquer(dt, joueur, etage)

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
        bas de la hitbox."""
        images = self.images_gauche if self.vers_gauche else self.images
        image = images[self.image_courante]
        position = image.get_rect(midbottom=(self.hitbox.centerx,
                                             self.hitbox.bottom + self.decalage_pieds))
        surface.blit(image, position)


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
