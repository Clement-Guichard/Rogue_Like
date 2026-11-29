"""Le joueur : un chevalier piloté au clavier.

Flèches = se déplacer ; A = coup d'épée vers le côté où il regarde ;
S = lancer un couteau (dans la direction des flèches, sinon devant lui) ;
E maintenue = protection derrière le bouclier (immobile, aucun dégât
venant d'en face ; les coups dans le dos passent).
Deux appuis rapides sur une flèche = esquive (en combat : pas chassé dans
les 4 directions sans se retourner ; hors combat : rien).
Hors combat, après DELAI_COURSE s de marche sans s'arrêter, il court
(vitesse × FACTEUR_COURSE).

Ses planches d'images (voir images.py) : marche dans 4 sens (droite,
gauche, face, dos) ; attaque, lancer et protection vers la droite et vers
la gauche. À chaque image du jeu, on choisit la planche selon ce qu'il fait
et le sens où il regarde, puis l'image courante dans cette planche.
"""

import pygame

from config import (HITBOX_JOUEUR, ECHELLE_JOUEUR, VITESSE_JOUEUR, PV_JOUEUR,
                    JOUEUR_INVINCIBLE, XP_MAX, XP_ARMURE_ANTHRACITE, XP_ARMURE_DOREE, DEGATS_BASE_JOUEUR, XP_PAR_DEGAT,
                    DEFENSE_PAR_ARMURE,
                    HAUTEUR_CASQUE, DUREE_IMAGE_ANIMATION, DUREE_IMAGE_ATTAQUE,
                    IMAGES_FRAPPE, PORTEE_EPEE, ZONE_EPEE_HAUT, ZONE_EPEE_BAS, DEGATS_EPEE,
                    AFFICHER_ZONE_EPEE, COULEUR_ZONE_EPEE,
                    COUTEAUX_DEPART, DEGATS_COUTEAU, PORTEE_COUTEAU, HITBOX_COUTEAU,
                    DUREE_IMAGE_LANCER, DUREE_IMAGE_TRANSITION, IMAGE_CHANGEMENT_ARMURE,
                    TEINTE_PIERRE,
                    DELAI_DOUBLE_APPUI, DUREE_IMAGE_ESQUIVE, DISTANCE_ESQUIVE,
                    VITESSES_ESQUIVE, RECHARGE_ESQUIVE, ESQUIVE_INVINCIBLE, DELAI_COURSE, FACTEUR_COURSE,
                    MEMOIRE_DOUBLE_APPUI)
from jeu.entites.entite import Personnage
from jeu.entites.projectile import AttaqueDistance, sprites

# Le couteau lancé : une attaque à distance comme celles des monstres.
# Taille (1) et vitesse (VITESSE_TIR) par défaut, mais une hitbox doublée
# (HITBOX_COUTEAU) : l'image reste la même, il touche plus facilement.
ATTAQUE_COUTEAU = AttaqueDistance(sprites("couteau"), portee=PORTEE_COUTEAU,
                                  agrandissement_hitbox=HITBOX_COUTEAU)
# Le même couteau aux couleurs des autres armures : seules les images changent.
ATTAQUE_COUTEAU_ANTHRACITE = AttaqueDistance(sprites("couteau_anthracite"), portee=PORTEE_COUTEAU,
                                             agrandissement_hitbox=HITBOX_COUTEAU)
ATTAQUE_COUTEAU_DORE = AttaqueDistance(sprites("couteau_doree"), portee=PORTEE_COUTEAU,
                                       agrandissement_hitbox=HITBOX_COUTEAU)
COUTEAU_PAR_ARMURE = {"normale": ATTAQUE_COUTEAU, "anthracite": ATTAQUE_COUTEAU_ANTHRACITE,
                      "doree": ATTAQUE_COUTEAU_DORE}
# Les armures dans l'ordre où il les gagne : la place dans ce tuple (0, 1, 2)
# est le nombre de changements d'armure (voir rang_armure).
ORDRE_ARMURES = ("normale", "anthracite", "doree")
# Flèche -> direction (x, y) ; l'axe y de l'écran pointe vers le bas.
FLECHES = {pygame.K_RIGHT: (1, 0), pygame.K_LEFT: (-1, 0), pygame.K_DOWN: (0, 1), pygame.K_UP: (0, -1)}
# Sens du regard -> direction « droit devant ».
REGARD = {"droite": (1, 0), "gauche": (-1, 0), "face": (0, 1), "dos": (0, -1)}


def ancrage(planche):
    """Décalage (dx, dy) à appliquer aux images d'une planche pour poser le
    chevalier sur sa hitbox.

    dx : on cale le CASQUE au-dessus du milieu de la hitbox. D'une planche
         à l'autre, le corps n'est pas au même endroit dans la case (l'épée
         de l'attaque prend de la place à droite, la cape à gauche…) ; les
         pieds bougent beaucoup (grand pas, fente), le casque presque pas.
         Caler toutes les planches sur lui évite que le chevalier saute de
         côté quand il passe de la marche à l'attaque.
         On mesure le casque sur les HAUTEUR_CASQUE premières lignes du
         dessin de la 1re image (8 lignes : assez bas pour ne pas toucher
         le haut du bouclier, à genou).
    dy : lignes vides sous le dessin le plus bas de la planche (on descend
         l'image d'autant). On prend le plus bas de TOUTES les images : une
         image où le pied est levé ne doit pas faire sauter le personnage.

    get_bounding_rect() donne le plus petit rectangle qui contient les
    pixels visibles (min_alpha=128 : on ignore les pixels presque
    transparents). subsurface() découpe un morceau sans le copier.
    """
    image = planche[0]
    dessin = image.get_bounding_rect(min_alpha=128)
    hauteur = round(HAUTEUR_CASQUE * ECHELLE_JOUEUR)
    haut = image.subsurface((0, dessin.top, image.get_width(), hauteur))
    casque = haut.get_bounding_rect(min_alpha=128)
    bas = max(im.get_bounding_rect(min_alpha=128).bottom for im in planche)
    return image.get_width() / 2 - casque.centerx, image.get_height() - bas


def ancrage_esquive(nom, planche, planches):
    """Décalage des planches d'esquive. On ne peut pas les mesurer avec
    ancrage() : les fantômes, la poussière et les traits de vitesse dépassent
    du chevalier (au-dessus de son casque, sous ses pieds…).
    Mais chaque image d'esquive est l'image de marche posée au MILIEU d'une
    case élargie : de la même marge à gauche et à droite, et (esquives
    verticales) de la même marge en haut et en bas. On reprend donc
    l'ancrage de la marche de la même vue, et on descend l'image de la marge
    du bas. Vue de gauche : l'image est le miroir de celle de droite, son
    décalage horizontal change de signe."""
    vue = nom.split("_")[1]                          # "esquive_gauche_avant" -> "gauche"
    marche = planches["droite" if vue in ("droite", "gauche") else vue]
    dx, dy = ancrage(marche)
    marge_bas = (planche[0].get_height() - marche[0].get_height()) // 2
    return (-dx if vue == "gauche" else dx), dy + marge_bas


class Joueur(Personnage):
    def __init__(self, centre, images):
        largeur, hauteur = HITBOX_JOUEUR    # px à l'écran, indépendante des images
        super().__init__(centre, largeur, hauteur, VITESSE_JOUEUR, PV_JOUEUR)
        # Planches de chaque armure : {"normale": {"droite": [...], …}, "doree": {...}}.
        # Celles qu'on utilise sont données par self.planches (propriété, plus bas).
        self.armures = images["joueur"]
        # Décalage de chaque planche de chaque armure, calculé une fois pour toutes.
        self.ancrages = {armure: {nom: (ancrage_esquive(nom, planche, planches) if nom.startswith("esquive")
                                        else ancrage(planche))
                                  for nom, planche in planches.items()}
                         for armure, planches in self.armures.items()}
        self.xp = 0                         # points d'expérience (jusqu'à XP_MAX)
        # Changement d'armure (voir avancer_transition) :
        # - armure_affichee : celle qu'on DESSINE. Elle suit self.armure (calculée
        #   d'après l'XP), mais avec un temps de retard : le temps de l'explosion ;
        # - transition : None, ou l'armure vers laquelle on est en train de passer ;
        # - temps_transition : temps écoulé depuis le début de l'explosion.
        self.explosions = images["explosions_armure"]
        self.armure_affichee = self.armure
        self.transition = None
        self.temps_transition = 0.0
        # Deux informations différentes sur le sens où il regarde :
        # - sens : "droite", "gauche", "face" ou "dos", pour la marche ;
        # - vers_gauche : le CÔTÉ (gauche ou droite), pour tout ce qui n'a
        #   que deux versions (attaque, lancer, protection, côté du bouclier).
        #   De face ou de dos, il garde le côté qu'il avait avant.
        self.sens = "droite"
        self.vers_gauche = False
        self.en_attaque = False             # un coup d'épée est-il en cours ?
        self.en_lancer = False              # une animation de lancer est-elle en cours ?
        self.touches = set()                # monstres déjà touchés par ce coup
        self.protege = False                # derrière son bouclier (touche E) ?
        self.petrifie = 0.0                 # s de pétrification restantes (regard du basilic)
        self.images_pierre = {}             # versions « pierre » des images déjà utilisées
        self.image_courante = 0
        self.temps_image = 0.0              # temps passé sur l'image courante
        # Esquive (deux appuis rapides sur une flèche, voir lire_double_appui) :
        # - esquive : None, ou (nom de la planche, direction, distance) pendant une esquive ;
        # - recharge : s restantes avant de pouvoir esquiver à nouveau ;
        # - horloge : temps écoulé depuis le début (pour mesurer l'écart entre deux appuis) ;
        # - fleches_avant : flèches enfoncées à l'image précédente ;
        # - premiers_appuis : flèche -> (moment du 1er appui, côté et sens du regard À CE MOMENT).
        self.esquive = None
        # Course : temps de marche continue hors combat (voir mettre_a_jour).
        self.temps_marche = 0.0
        self.recharge = 0.0
        self.horloge = 0.0
        self.fleches_avant = set()
        self.premiers_appuis = {}
        self.appui_en_attente = None        # (double appui, moment) pas encore utilisé

        # Couteaux : son attaque à distance (voir lancer_couteau).
        self.couteaux = COUTEAUX_DEPART     # nombre de couteaux en poche
        for attaque in COUTEAU_PAR_ARMURE.values():     # normal et doré
            self.equiper_tir(attaque, images)
        # Le couteau part du milieu du corps et n'apparaît qu'en sortant du
        # dessin, comme les tirs des monstres (voir Monstre.__init__).
        dessin = self.planches["droite"][0].get_bounding_rect(min_alpha=128)
        self.hauteur_tir = dessin.height // 2
        self.demi_corps = (dessin.width / 2, dessin.height / 2)

    def recevoir_degats(self, degats, source=None):
        """Derrière son bouclier, il ne prend aucun dégât des coups qui
        viennent d'en face du bouclier. Sinon (pas protégé, ou coup venu de
        dans son dos), c'est la règle de tous les personnages
        (Personnage.recevoir_degats) : super() appelle la version de la
        classe mère.
        Certaines attaques passent le bouclier (imparable : le pilier du
        sceau, qui sort du sol) : getattr lit l'attribut s'il existe, sinon False."""
        if self.protege and not getattr(source, "imparable", False) and self.vient_de_face(source):
            return
        if ESQUIVE_INVINCIBLE and self.esquive:
            return
        super().recevoir_degats(degats, source)

    def petrifier(self, duree, source):
        """Regard pétrifiant : il est figé `duree` secondes, sauf s'il pare.
        Deux parades (choix de Clément) :
          - il tourne le dos au basilic : il ne croise pas son regard ;
          - il le regarde, mais abrité derrière son bouclier.
        Renvoie True s'il est pétrifié (le cône arrête alors d'essayer).
        max() : une pétrification déjà en cours n'est pas raccourcie."""
        if not self.regarde_vers(source):
            return False
        if self.protege:
            return False
        self.petrifie = max(self.petrifie, duree)
        return True

    def regarde_vers(self, source):
        """Vrai si `source` est du côté où il regarde, dans les 4 sens
        (droite, gauche, face = vers le bas, dos = vers le haut) : le produit
        scalaire entre son regard et le vecteur vers la source est positif
        quand ils font moins de 90°."""
        vers = pygame.Vector2(source.hitbox.center) - pygame.Vector2(self.hitbox.center)
        regard = {"droite": (1, 0), "gauche": (-1, 0), "face": (0, 1), "dos": (0, -1)}[self.sens]
        return vers.dot(regard) > 0

    def en_pierre(self, image):
        """Version « pierre » d'une image : en niveaux de gris, puis teintée de
        gris bleuté (BLEND_RGB_MULT multiplie chaque canal : 255 = inchangé).
        Faite une fois par image, puis gardée dans un dictionnaire (clé :
        id(image), le numéro unique de l'objet image)."""
        pierre = self.images_pierre.get(id(image))
        if pierre is None:
            # copy() d'abord : les images du chevalier (échelle 1) sont des morceaux
            # découpés dans la planche entière (subsurface). grayscale() lit mal ces
            # morceaux (il saute d'une ligne à l'autre avec la largeur de toute la
            # planche) : le joueur devenait des rayures grises. Une copie est une
            # image indépendante, à la bonne largeur.
            pierre = pygame.transform.grayscale(image.copy())
            pierre.fill(TEINTE_PIERRE, special_flags=pygame.BLEND_RGB_MULT)
            self.images_pierre[id(image)] = pierre
        return pierre

    def vient_de_face(self, source):
        """Vrai si `source` est du côté où il regarde (le côté du bouclier).

        On compare les positions horizontales des centres : regardant à
        droite, la source doit être plus à droite que lui ; regardant à
        gauche, plus à gauche. `sens` vaut +1 ou -1, et le produit
        (écart × sens) est positif exactement quand la source est devant.
        Une source pile au-dessus ou au-dessous (écart nul) n'est pas devant.
        Sans source connue, on considère le coup comme venant de face.
        """
        if source is None:
            return True
        sens = -1 if self.vers_gauche else 1
        return (source.hitbox.centerx - self.hitbox.centerx) * sens > 0

    def est_mort(self):
        """Pendant le développement (JOUEUR_INVINCIBLE), le joueur ne meurt
        jamais : ses PV baissent jusqu'à 0, pour qu'on voie les dégâts, puis
        restent à 0. La mort sera gérée à l'étape 4."""
        return not JOUEUR_INVINCIBLE and super().est_mort()

    @property
    def armure(self):
        """Armure portée selon l'XP : "normale", puis "anthracite" à
        XP_ARMURE_ANTHRACITE, puis "doree" à XP_ARMURE_DOREE.
        On teste le seuil le plus haut d'abord : à 250 XP, la 1re condition
        est vraie et on s'arrête là (sinon il resterait en anthracite).
        Recalculée à chaque lecture (comme degats) : dès que l'XP atteint un
        seuil, il change d'armure, sans autre code. L'XP ne baisse jamais :
        il ne redescend jamais d'armure."""
        if self.xp >= XP_ARMURE_DOREE:
            return "doree"
        if self.xp >= XP_ARMURE_ANTHRACITE:
            return "anthracite"
        return "normale"

    @property
    def planches(self):
        """Les planches de l'armure AFFICHÉE (voir avancer_transition). Tout le
        reste du code écrit self.planches["droite"], etc. : grâce à cette
        propriété, il n'a pas besoin de savoir qu'il y a plusieurs armures."""
        return self.armures[self.armure_affichee]

    def avancer_transition(self, dt):
        """Joue l'explosion de lumière quand il change d'armure.

        self.armure change dès que l'XP passe un seuil ; armure_affichee le
        rattrape en passant par une transition :
        1. dès qu'elles diffèrent, la transition commence (on retient vers
           quelle armure on va) ;
        2. l'explosion avance d'une image toutes les DUREE_IMAGE_TRANSITION s ;
        3. à l'image IMAGE_CHANGEMENT_ARMURE (la 3e, la plus grande), l'armure
           affichée change : l'explosion cache le moment du changement ;
        4. après la dernière image, la transition est finie.
        Si l'XP passe les deux seuils d'un coup (normale -> 250 XP), il passe
        directement à l'or, avec une seule explosion (dorée) : la transition
        va vers self.armure, l'armure portée MAINTENANT.
        Purement visuel : il continue de bouger et de se battre pendant ce temps."""
        if self.transition is None:
            if self.armure == self.armure_affichee:
                return
            self.transition = self.armure
            self.temps_transition = 0.0
        self.temps_transition += dt
        image = int(self.temps_transition / DUREE_IMAGE_TRANSITION)
        if image >= IMAGE_CHANGEMENT_ARMURE:
            self.armure_affichee = self.transition
        if image >= len(self.explosions[self.transition]):
            self.transition = None

    def image_explosion(self):
        """Image de l'explosion à montrer maintenant, ou None hors transition."""
        if self.transition is None:
            return None
        planche = self.explosions[self.transition]
        image = int(self.temps_transition / DUREE_IMAGE_TRANSITION)
        return planche[min(image, len(planche) - 1)]

    def gagner_xp(self, points):
        """Ajoute de l'XP, sans dépasser XP_MAX. Sa défense suit son armure :
        DEFENSE_PAR_ARMURE par changement d'armure (0, puis 2, puis 4).
        Pourquoi pas une propriété comme degats ? Personnage.__init__ écrit
        déjà self.defense = 0 : une propriété sans « setter » refuserait cette
        écriture. On la met donc à jour ici, au seul endroit où l'XP change
        (elle ne baisse jamais)."""
        self.xp = min(XP_MAX, self.xp + points)
        self.defense = DEFENSE_PAR_ARMURE * self.rang_armure

    @property
    def rang_armure(self):
        """Nombre de changements d'armure déjà faits : 0 (normale), 1
        (anthracite, 100 XP) ou 2 (dorée, 200 XP). index() donne la place
        de l'armure dans ORDRE_ARMURES."""
        return ORDRE_ARMURES.index(self.armure)

    @property
    def degats(self):
        """Statistique de dégâts du joueur : DEGATS_BASE_JOUEUR, + 1 tous les
        XP_PAR_DEGAT points d'XP (// = division entière : 149 // 50 = 2).

        @property transforme la méthode en attribut calculé : on écrit
        joueur.degats, sans parenthèses, et la valeur est recalculée à
        chaque lecture. Elle suit donc toujours l'XP, sans qu'on ait à la
        mettre à jour à chaque gain d'XP.
        """
        return DEGATS_BASE_JOUEUR + self.xp // XP_PAR_DEGAT

    # --- Commandes ---

    @staticmethod
    def lire_clavier():
        """Direction voulue d'après les flèches enfoncées.

        get_pressed() dit quelles touches sont enfoncées EN CE MOMENT
        (contrairement aux événements KEYDOWN, qui n'arrivent qu'une fois
        à l'appui). Un booléen vaut 1 ou 0 dans un calcul : droite - gauche
        donne 1, -1 ou 0 (les deux flèches opposées s'annulent).
        Haut + droite donne (1, -1) : une diagonale, sans code en plus.
        L'axe Y de l'écran pointe vers le bas, d'où bas - haut.
        """
        touches = pygame.key.get_pressed()
        dx = touches[pygame.K_RIGHT] - touches[pygame.K_LEFT]
        dy = touches[pygame.K_DOWN] - touches[pygame.K_UP]
        return pygame.Vector2(dx, dy)

    def regarder_de_cote(self):
        """Se met de profil, du côté vers_gauche. Attaque, lancer et
        protection n'ont pas d'images de face ni de dos : s'il regardait
        vers le haut ou le bas, il se tourne sur le côté (et le reste
        ensuite, au lieu de revenir de face d'un coup)."""
        self.sens = "gauche" if self.vers_gauche else "droite"

    def suivre_fleches_de_cote(self):
        """Pendant un lancer, les flèches servent à viser : il se tourne du
        côté visé (vers_gauche), sans bouger."""
        dx = self.lire_clavier().x
        if dx:
            self.vers_gauche = dx < 0
            self.regarder_de_cote()

    def attaquer(self):
        """Lance un coup d'épée (A enfoncée, voir lire_attaques).
        Sans effet si un coup ou un lancer est déjà en cours (on ne peut pas
        enchaîner plus vite que l'animation) ou s'il est derrière son
        bouclier."""
        if not (self.en_attaque or self.en_lancer or self.protege):
            self.en_attaque = True
            self.regarder_de_cote()
            self.premiere_image()
            self.touches = set()

    def commencer_lancer(self):
        """S enfoncée : commence l'animation de lancer (voir avancer_lancer).
        Le couteau ne part qu'à la FIN de l'animation.

        Impossible sans couteau en poche, pendant un coup d'épée ou un autre
        lancer, ou derrière le bouclier. Si on garde S enfoncée, l'animation
        recommence dès la fin de la précédente : il lance en continu, au
        rythme de l'animation (2 × DUREE_IMAGE_LANCER)."""
        if self.couteaux == 0 or self.en_attaque or self.en_lancer or self.protege:
            return
        self.en_lancer = True
        self.suivre_fleches_de_cote()
        self.regarder_de_cote()
        self.premiere_image()

    def lancer_couteau(self, etage):
        """Lâche le couteau (appelé à la dernière image du lancer).

        Direction : celle des flèches enfoncées À CE MOMENT (8 directions
        possibles) ; sans flèche, droit devant lui (le côté où il regarde).
        Dégâts = dégâts du couteau + dégâts du joueur, comme pour l'épée.
        """
        direction = self.lire_clavier()
        if direction.length_squared() == 0:
            direction = pygame.Vector2(-1 if self.vers_gauche else 1, 0)
        self.couteaux -= 1
        self.tirer(direction, etage, attaque=COUTEAU_PAR_ARMURE[self.armure_affichee],
                   degats=DEGATS_COUTEAU + self.degats)

    # --- Esquive ---

    def lire_double_appui(self):
        """Repère un double appui sur une flèche. Renvoie (direction, côté,
        sens) : la direction de la flèche, et le côté (vers_gauche) et le sens
        du regard qu'il avait au PREMIER appui ; ou None.

        get_pressed() dit seulement si une touche est enfoncée. Un appui, c'est
        une touche enfoncée maintenant qui ne l'était pas à l'image précédente
        (comme un front montant sur une entrée d'un microcontrôleur). On garde
        donc les flèches de l'image précédente dans fleches_avant.
        Au 1er appui, on note l'heure et le regard ; au 2e appui sur la même
        flèche, moins de DELAI_DOUBLE_APPUI s plus tard, c'est un double appui.
        Pourquoi garder le regard du 1er appui ? Le 1er appui le fait marcher,
        donc se tourner vers la flèche. Pour un pas chassé en arrière, il faut
        retrouver le côté où il regardait AVANT."""
        touches = pygame.key.get_pressed()
        enfoncees = {touche for touche in FLECHES if touches[touche]}
        resultat = None
        for touche in enfoncees - self.fleches_avant:          # les flèches qu'on vient d'enfoncer
            premier = self.premiers_appuis.get(touche)
            if premier and self.horloge - premier[0] <= DELAI_DOUBLE_APPUI:
                resultat = (pygame.Vector2(FLECHES[touche]), premier[1], premier[2])
                del self.premiers_appuis[touche]               # un 3e appui recommence à zéro
            else:
                self.premiers_appuis[touche] = (self.horloge, self.vers_gauche, self.sens)
        self.fleches_avant = enfoncees
        return resultat

    def commencer_esquive(self, appui, en_combat):
        """Choisit l'esquive d'après le double appui (voir lire_double_appui).

        En combat : pas chassé dans la direction de la flèche, sans se
        retourner. Il reprend le côté qu'il avait au 1er appui (de face ou de
        dos, il se met de profil de ce côté) ; vers ce côté = « avant », à
        l'opposé = « arriere », sinon « haut » ou « bas ».
        Hors combat : rien (le double appui est ignoré, il marche ou court)."""
        if not en_combat:
            return
        direction, cote_gauche, _ = appui
        self.vers_gauche = cote_gauche
        self.regarder_de_cote()
        if direction.y:
            mouvement = "haut" if direction.y < 0 else "bas"
        else:
            mouvement = "avant" if (direction.x < 0) == self.vers_gauche else "arriere"
        self.esquive = (f"esquive_{self.sens}_{mouvement}", direction, DISTANCE_ESQUIVE)
        self.premiere_image()

    def avancer_esquive(self, dt, etage, obstacles):
        """Fait avancer l'esquive en cours : une image toutes les
        DUREE_IMAGE_ESQUIVE s. Pendant l'image i, il parcourt la part
        VITESSES_ESQUIVE[i] / somme de la distance : vite au début, puis il freine.
        bouger() respecte les murs et les monstres, comme la marche.
        Après la dernière image, l'esquive est finie et la recharge commence
        (RECHARGE_ESQUIVE ; 0 : esquives à volonté)."""
        nom, direction, distance = self.esquive
        part = VITESSES_ESQUIVE[self.image_courante] / sum(VITESSES_ESQUIVE)
        vitesse = distance * part / DUREE_IMAGE_ESQUIVE           # px/s pendant cette image
        self.bouger(direction * vitesse * dt, etage, obstacles)
        if (self.image_suivante(dt, DUREE_IMAGE_ESQUIVE)
                and self.image_courante == len(VITESSES_ESQUIVE)):
            self.esquive = None
            self.recharge = RECHARGE_ESQUIVE
            self.premiere_image()

    # --- Mise à jour ---

    def lire_attaques(self):
        """Attaques en continu : tant que A (épée) ou S (couteaux) est
        enfoncée, il attaque, à chaque fois que c'est possible.

        On regarde à chaque image si la touche est enfoncée (get_pressed,
        comme pour les flèches). Pas besoin de compter le temps : attaquer()
        et commencer_lancer() ne font rien tant que l'animation précédente
        n'est pas finie, donc la suivante part dès la fin de la précédente.
        A est lue en premier : si on appuie sur les deux en même temps,
        c'est l'épée qui gagne."""
        touches = pygame.key.get_pressed()
        if touches[pygame.K_a]:
            self.attaquer()
        if touches[pygame.K_s]:
            self.commencer_lancer()

    def mettre_a_jour(self, dt, etage, obstacles=()):
        """`obstacles` : hitbox des monstres, que le joueur ne traverse pas.
        Pendant un coup d'épée ou un lancer, il reste sur place. Une
        animation commencée va jusqu'au bout : la protection, la marche ou
        l'attaque suivante ne commencent qu'après."""
        self.avancer_transition(dt)        # avant tout : même pendant une attaque
        # Les flèches sont lues à chaque image, quoi qu'il fasse : sinon un appui
        # fait pendant une attaque serait pris pour un nouvel appui ensuite.
        self.horloge += dt
        self.recharge = max(0.0, self.recharge - dt)
        # Un double appui est gardé en mémoire (MEMOIRE_DOUBLE_APPUI s) : fait
        # pendant une esquive, il lance la suivante dès la fin de celle-ci
        # (on peut enchaîner les esquives) ; trop vieux, il est oublié.
        double_appui = self.lire_double_appui()
        en_combat = any(monstre.en_chasse for monstre in etage.monstres)
        # Course : on note combien de temps il marchait déjà, puis on remet le
        # compteur à 0. Seule la marche (tout en bas) le remet à sa valeur + dt :
        # tout le reste (arrêt, attaque, bouclier, esquive, pétrification, combat)
        # passe par un « return » avant, et le compteur reste donc à 0.
        temps_marche, self.temps_marche = self.temps_marche, 0.0
        if double_appui:
            self.appui_en_attente = (double_appui, self.horloge)
        elif self.appui_en_attente and self.horloge - self.appui_en_attente[1] > MEMOIRE_DOUBLE_APPUI:
            self.appui_en_attente = None
        # Pétrifié (regard du basilic) : il ne fait plus rien, pas même se
        # protéger ; il reste dans la pose où il a été figé.
        if self.petrifie > 0:
            self.petrifie = max(0.0, self.petrifie - dt)
            return
        # Pendant une esquive, il ne fait rien d'autre (ni attaque, ni bouclier).
        if self.esquive:
            self.avancer_esquive(dt, etage, obstacles)
            return
        self.lire_attaques()
        if self.en_attaque:
            self.avancer_attaque(dt)
            return
        if self.en_lancer:
            self.avancer_lancer(dt, etage)
            return
        # Protection : tant que E est enfoncée (get_pressed, comme les
        # flèches), il reste immobile derrière son bouclier, dans le sens où
        # il regardait. Dès qu'on la relâche, il se relève.
        self.protege = bool(pygame.key.get_pressed()[pygame.K_e])
        if self.protege:
            self.regarder_de_cote()
            self.premiere_image()
            return
        # Double appui : esquive (en combat si au moins un monstre le poursuit).
        if self.appui_en_attente and self.recharge == 0:
            self.commencer_esquive(self.appui_en_attente[0], en_combat)
            self.appui_en_attente = None
            if self.esquive:
                self.avancer_esquive(dt, etage, obstacles)
                return
        direction = self.lire_clavier()
        en_mouvement = direction.length_squared() > 0
        # Course : hors combat, après DELAI_COURSE s de marche sans s'arrêter.
        if en_mouvement and not en_combat:
            self.temps_marche = temps_marche + dt
        facteur = FACTEUR_COURSE if self.temps_marche >= DELAI_COURSE else 1.0
        self.deplacer(direction, dt, etage, obstacles, facteur)
        self.choisir_sens(direction)
        # L'animation de marche accélère aussi : sinon ses pieds glisseraient sur le sol.
        self.animer_marche(dt * facteur, en_mouvement)

    def choisir_sens(self, direction):
        """Il regarde là où il va.
        - S'il va à droite ou à gauche (diagonales comprises), il est de
          profil : les diagonales gardent le profil, plus lisible.
        - Tout droit vers le bas : de face ; tout droit vers le haut : de
          dos. Son CÔTÉ (vers_gauche) ne change pas : s'il attaque ensuite,
          il frappe du côté où il regardait avant.
        - À l'arrêt, rien ne change."""
        if direction.x:
            self.vers_gauche = direction.x < 0
            self.regarder_de_cote()
        elif direction.y > 0:
            self.sens = "face"
        elif direction.y < 0:
            self.sens = "dos"

    def animer_marche(self, dt, en_mouvement):
        """Fait défiler les images de marche quand il bouge ; à l'arrêt, il
        reste sur la première. % (modulo) : après la dernière image, on
        revient à la première (voir Entite.image_suivante).
        Le modulo est fait à CHAQUE image du jeu, pas seulement quand
        l'animation avance : les planches n'ont pas toutes le même nombre
        d'images (profil 6, face et dos 5). S'il tourne alors qu'il est sur
        la 6e image de profil, le numéro est ramené dans la planche de face
        au lieu de déborder (IndexError)."""
        if not en_mouvement:
            self.premiere_image()
            return
        self.image_suivante(dt, DUREE_IMAGE_ANIMATION)
        self.image_courante %= len(self.planches[self.sens])

    def avancer_attaque(self, dt):
        """Passe à l'image suivante du coup d'épée toutes les
        DUREE_IMAGE_ATTAQUE secondes. Après la dernière, le coup est fini
        (pas de modulo ici : le coup ne se répète pas)."""
        if (self.image_suivante(dt, DUREE_IMAGE_ATTAQUE)
                and self.image_courante == len(self.planches["attaque_droite"])):
            self.en_attaque = False
            self.premiere_image()

    def avancer_lancer(self, dt, etage):
        """Joue l'animation de lancer (une image toutes les
        DUREE_IMAGE_LANCER secondes). Quand la dernière image a été montrée,
        le couteau part et l'animation est finie. Si S est encore enfoncée,
        lire_attaques en recommence une à l'image suivante du jeu.
        Pendant l'animation, il ne marche pas mais vise avec les flèches."""
        self.suivre_fleches_de_cote()
        if (self.image_suivante(dt, DUREE_IMAGE_LANCER)
                and self.image_courante == len(self.planches["lancer_droite"])):
            self.lancer_couteau(etage)
            self.en_lancer = False
            self.premiere_image()

    def zone_epee(self):
        """Rectangle (en pixels) où l'épée frappe, ou None si elle ne frappe
        pas en ce moment.

        L'épée ne frappe que pendant les IMAGES_FRAPPE (quand elle passe
        devant lui), pas pendant la préparation.
        La zone part de l'axe du joueur (pas du bord de sa hitbox : un monstre
        juste au-dessus de lui, un peu devant, est touché) et va PORTEE_EPEE
        pixels devant lui. En hauteur, elle va de ZONE_EPEE_HAUT pixels
        au-dessus de ses pieds à ZONE_EPEE_BAS pixels en dessous.
        """
        if not (self.en_attaque and self.image_courante in IMAGES_FRAPPE):
            return None
        pieds = self.hitbox.bottom
        zone = pygame.FRect(0, pieds - ZONE_EPEE_HAUT, PORTEE_EPEE,
                            ZONE_EPEE_HAUT + ZONE_EPEE_BAS)
        if self.vers_gauche:
            zone.right = self.hitbox.centerx
        else:
            zone.left = self.hitbox.centerx
        return zone

    def frapper(self, monstres):
        """Frappe les monstres dont la hitbox touche la zone de l'épée.
        Dégâts du coup = dégâts de l'épée + dégâts du joueur ;
        Personnage.recevoir_degats retire ensuite la défense du monstre.

        La zone reste active pendant plusieurs images du jeu : sans
        précaution, un monstre serait frappé à chacune. On garde donc les
        monstres déjà touchés dans un ensemble (set), vidé à chaque coup :
        un coup d'épée = au plus une fois des dégâts par monstre.
        """
        zone = self.zone_epee()
        if zone is None:
            return
        for monstre in monstres:
            if monstre not in self.touches and zone.colliderect(monstre.hitbox):
                monstre.recevoir_degats(DEGATS_EPEE + self.degats, self)
                self.touches.add(monstre)

    # --- Affichage ---

    def dessiner(self, surface):
        """Choisit la planche (marche dans un des 4 sens ; ou attaque, lancer,
        protection, du côté où il regarde), puis pose l'image courante sur
        la hitbox grâce à l'ancrage de la planche."""
        cote = "gauche" if self.vers_gauche else "droite"
        if self.en_attaque:
            nom = "attaque_" + cote
        elif self.en_lancer:
            nom = "lancer_" + cote
        elif self.protege:
            nom = "protection_" + cote
        elif self.esquive:
            nom = self.esquive[0]
        else:
            nom = self.sens
        image = self.planches[nom][self.image_courante]
        if self.petrifie > 0:
            image = self.en_pierre(image)
        dx, dy = self.ancrages[self.armure_affichee][nom]
        position = image.get_rect(midbottom=(self.hitbox.centerx + dx,
                                             self.hitbox.bottom + dy))
        surface.blit(image, position)

        # Explosion du changement d'armure, par-dessus lui, centrée sur son
        # CORPS (le rectangle de ses pixels visibles), pas sur ses pieds.
        explosion = self.image_explosion()
        if explosion:
            corps = image.get_bounding_rect(min_alpha=128).move(position.topleft)
            surface.blit(explosion, explosion.get_rect(center=corps.center))

        zone = self.zone_epee()
        if AFFICHER_ZONE_EPEE and zone:
            pygame.draw.rect(surface, COULEUR_ZONE_EPEE, zone, 1)   # 1 = contour seul
