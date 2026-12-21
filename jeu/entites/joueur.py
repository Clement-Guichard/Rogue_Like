"""Le joueur : un chevalier piloté au clavier.

Flèches = se déplacer ; A courte = coup d'épée vers le côté où il regarde ;
S courte = lancer un couteau (dans la direction des flèches, sinon devant lui) ;
E maintenue = protection derrière le bouclier (immobile, aucun dégât
venant d'en face ; les coups dans le dos passent).
Touches 1 à 4 = choisir la technique au contact (lame de lumière, tourbillon,
ruée offensive, déchaînement d'éclairs ; voir techniques.py), lancée par A
gardée. Touches 5 à 8 = choisir le tir spécial (comète, éclair, éventail,
couronne ; voir tirs_speciaux.py), lancé par S gardée.
Deux appuis rapides sur une flèche = esquive (en combat : pas chassé dans
les 4 directions sans se retourner ; hors combat : rien).
Après DELAI_COURSE s de marche sans s'arrêter (en combat comme hors
combat), il court : vitesse, animation et pas × FACTEUR_COURSE.

Ses planches d'images (voir images.py) : marche dans 4 sens (droite,
gauche, face, dos) ; attaque, lancer et protection vers la droite et vers
la gauche. À chaque image du jeu, on choisit la planche selon ce qu'il fait
et le sens où il regarde, puis l'image courante dans cette planche.
"""

import math

import pygame

from config import (SOIN_POTIONS, MANA_POTIONS, TAILLES_POTIONS, RESERVE_POTIONS_MAX, HITBOX_JOUEUR,
                    ECHELLE_JOUEUR, VITESSE_JOUEUR, PV_JOUEUR, PM_JOUEUR, JOUEUR_INVINCIBLE, XP_MAX,
                    XP_ARMURE_ANTHRACITE, XP_ARMURE_DOREE, DEGATS_BASE_JOUEUR, XP_PAR_DEGAT,
                    DEFENSE_PAR_ARMURE, DUREE_APPUI_LONG, TECHNIQUE_DE_DEPART, TIR_DE_DEPART,
                    DELAI_MOLETTE, HAUTEUR_CASQUE, COUTEAUX_DEPART, DEGATS_COUTEAU, PORTEE_COUTEAU,
                    HITBOX_COUTEAU, DUREE_IMAGE_LANCER, DUREE_IMAGE_TRANSITION,
                    IMAGE_CHANGEMENT_ARMURE, TEINTE_PIERRE, DELAI_DOUBLE_APPUI, DUREE_IMAGE_ESQUIVE,
                    DISTANCE_ESQUIVE, VITESSES_ESQUIVE, RECHARGE_ESQUIVE, ESQUIVE_INVINCIBLE,
                    DELAI_COURSE, FACTEUR_COURSE, MEMOIRE_DOUBLE_APPUI, DUREE_IMAGE_MORT_JOUEUR,
                    DUREE_CLIGNOTEMENT, COULEUR_TOUCHE, SON_TOUCHE, ECART_CRIS_TOUCHE,
                    SON_IMPOSSIBLE, ECART_IMPOSSIBLE, VITESSE_SOIN, SON_POTION_VIE, SON_POTION_MANA,
                    NB_SONS_POTION, DUREE_NOTE_POTION, COULEUR_SOIN, PART_COULEUR_SOIN,
                    PERIODE_CLIGNOTEMENT_SOIN, DUREES_IMAGES_MARCHE, IMAGES_APPUI_MARCHE, SON_PAS,
                    SON_ESQUIVE, SON_COUTEAU, SON_PARADE, SON_TRANSFORMATION, DEGATS_BRULURE,
                    INTERVALLE_BRULURE, FACTEUR_DEGATS_TECHNIQUE, DEGATS_LAVE, INTERVALLE_LAVE,
                    COUPS_BRULURE, RALENTISSEMENT_LAVE, PROFONDEUR_LAVE)
from jeu import commandes, sons
from jeu.entites.techniques import EPEE, TECHNIQUES, REPERES_TECHNIQUES
from jeu.entites.tirs_speciaux import TIRS_SPECIAUX_PAR_ARMURE
from jeu.entites.depouille import Depouille
from jeu.entites.brulure import dessiner_flammes, force_flammes
from jeu.entites.entite import Personnage, teinter, melanger
from jeu.entites.projectile import AttaqueDistance, sprites
from jeu.images import ARMURES, cle_armure

# Le couteau lancé : une attaque à distance comme celles des monstres.
# Taille (1) et vitesse (VITESSE_TIR) par défaut, mais une hitbox doublée
# (HITBOX_COUTEAU) : l'image reste la même, il touche plus facilement.
# Un couteau par armure, aux couleurs de l'armure : seules les images changent
# ("couteau", "couteau_anthracite", "couteau_doree" : voir images.py, cle_armure).
COUTEAU_PAR_ARMURE = {armure: AttaqueDistance(sprites("couteau" + cle_armure(armure)), portee=PORTEE_COUTEAU,
                                              degats=DEGATS_COUTEAU, agrandissement_hitbox=HITBOX_COUTEAU,
                                              son=SON_COUTEAU)
                      for armure in ARMURES}
# Les armures dans l'ordre où il les gagne : la place dans ce tuple (0, 1, 2)
# est le nombre de changements d'armure (voir rang_armure).
ORDRE_ARMURES = ("normale", "anthracite", "doree")
# Action de déplacement -> direction (x, y) ; l'axe y de l'écran pointe vers
# le bas. Les touches de ces actions (flèches ou Z, Q, S, D) : voir commandes.py.
DIRECTIONS = {"droite": (1, 0), "gauche": (-1, 0), "bas": (0, 1), "haut": (0, -1)}
# Chiffres qui CHOISISSENT la technique au contact (lancée ensuite par A
# gardée) : rangée du haut ET pavé numérique.
TOUCHES_TECHNIQUES = {pygame.K_1: "lame", pygame.K_KP1: "lame",
                      pygame.K_2: "tourbillon", pygame.K_KP2: "tourbillon",
                      pygame.K_3: "ruee", pygame.K_KP3: "ruee",
                      pygame.K_4: "eclairs", pygame.K_KP4: "eclairs"}
# Chiffres qui CHOISISSENT le tir spécial (lancé ensuite par S gardée), voir
# tirs_speciaux.py : rangée du haut ET pavé numérique.
TOUCHES_TIRS = {pygame.K_5: "comete", pygame.K_KP5: "comete",
                pygame.K_6: "eclair", pygame.K_KP6: "eclair",
                pygame.K_7: "eventail", pygame.K_KP7: "eventail",
                pygame.K_8: "couronne", pygame.K_KP8: "couronne"}
# Les attaques spéciales dans l'ordre des numéros (1 à 4, puis 5 à 8), pour la
# molette (voir tourner_molette). dict.fromkeys garde l'ordre et retire les
# doublons (chaque attaque y est deux fois : rangée du haut et pavé numérique).
ORDRE_TECHNIQUES = tuple(dict.fromkeys(TOUCHES_TECHNIQUES.values()))
ORDRE_TIRS = tuple(dict.fromkeys(TOUCHES_TIRS.values()))
# Actions qui déclenchent le son « impossible » pendant la pétrification :
# épée, couteau, bouclier, les 4 directions. (Les chiffres ne font que
# choisir une technique : rien à signaler.) Les potions ont déjà leur
# propre test dans boire_reserve.
ACTIONS_BLOQUEES_PETRIFIE = ("epee", "couteau", "bouclier", *DIRECTIONS)
# Sens du regard -> direction « droit devant ».
REGARD = {"droite": (1, 0), "gauche": (-1, 0), "face": (0, 1), "dos": (0, -1)}


def voisine(ordre, choix, sens):
    """L'élément de `ordre` juste après `choix` (sens = 1) ou juste avant
    (sens = -1), sans dépasser les bouts : max / min bloquent l'indice entre
    0 et le dernier."""
    i = ordre.index(choix) + sens
    return ordre[max(0, min(len(ordre) - 1, i))]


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


def ancrage_technique(nom, planche):
    """Décalage des planches des techniques ("lame_droite", "ruee_gauche"…).
    Comme pour l'esquive, ancrage() ne marche pas : les effets (aura, éclairs,
    onde de choc) dépassent du chevalier, et sous ses pieds. On utilise le
    repère mesuré sur le chevalier SEUL (voir techniques.py) : son axe doit
    tomber au milieu de la hitbox, le bas de ses pieds sur le bas de la hitbox.
      dx = demi-largeur de l'image - x de l'axe ;
      dy = hauteur de l'image - y des pieds.
    Vers la gauche (miroir), l'axe est à (largeur - x) : dx change de signe."""
    repere = REPERES_TECHNIQUES[nom_technique(nom)]
    x, y = (v * ECHELLE_JOUEUR for v in repere)
    image = planche[0]
    dx = image.get_width() / 2 - x
    return (-dx if nom.endswith("_gauche") else dx), image.get_height() - y


def nom_technique(nom):
    """Nom d'une planche sans son côté : "ruee_gauche" -> "ruee"."""
    return nom.rsplit("_", 1)[0]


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


def ancrage_planche(nom, planche, planches):
    """Décalage d'une planche : chaque famille de planches a sa façon de le mesurer."""
    if nom.startswith("esquive"):
        return ancrage_esquive(nom, planche, planches)
    if nom_technique(nom) in REPERES_TECHNIQUES:
        return ancrage_technique(nom, planche)
    return ancrage(planche)


class Joueur(Personnage):
    MARCHE_DANS_LAVE = True     # il peut y entrer, mais il s'y brûle (avancer_lave)

    def __init__(self, centre, images, xp_illimitee=False):
        """xp_illimitee : True en Ascension illimitée : l'XP n'a plus de
        maximum, mais ce qui en dépend (armure, défense, dégâts) s'arrête à XP_MAX."""
        self.xp_illimitee = xp_illimitee
        largeur, hauteur = HITBOX_JOUEUR    # px à l'écran, indépendante des images
        super().__init__(centre, largeur, hauteur, VITESSE_JOUEUR, PV_JOUEUR)
        # Planches de chaque armure : {"normale": {"droite": [...], …}, "doree": {...}}.
        # Celles qu'on utilise sont données par self.planches (propriété, plus bas).
        self.armures = images["joueur"]
        # Décalage de chaque planche de chaque armure, calculé une fois pour toutes.
        self.ancrages = {armure: {nom: ancrage_planche(nom, planche, planches)
                                  for nom, planche in planches.items()}
                         for armure, planches in self.armures.items()}
        self.xp = 0                         # points d'expérience (jusqu'à XP_MAX, sauf xp_illimitee)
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
        # Coup d'épée ou technique en cours : self.attaque_en_cours (voir Personnage).
        self.en_lancer = False              # une animation de lancer est-elle en cours ?
        # Tir spécial (S gardée) dont le lancer est en cours, ou None ; et
        # son projectile est-il déjà parti ? (voir avancer_tir_special)
        self.tir_special = None
        self.tir_parti = False
        self.protege = False                # derrière son bouclier (touche E) ?
        # Attaque spéciale au contact choisie (touches 1 à 4), lancée par A
        # gardée DUREE_APPUI_LONG s, et tir spécial choisi (touches 5 à 8),
        # lancé par S gardée. Leurs symboles sont bleus dans la bande du haut.
        self.technique_choisie = TECHNIQUE_DE_DEPART
        self.tir_choisi = TIR_DE_DEPART
        # Config 2 : catégorie que la molette fait défiler ("contact" : 1 à 4,
        # "distance" : 5 à 8), et heure du dernier cran de molette (None : jamais).
        self.categorie = "contact"
        self.derniere_molette = None
        # Appui en cours sur l'épée et le couteau (A et S, ou clics droit et
        # gauche, voir lire_attaques) : depuis combien de temps la touche est
        # enfoncée ("duree"), et ce qui a déjà été traité pendant CET appui :
        # l'action courte ("court" : épée, couteau) et l'action longue
        # ("long" : technique, tir spécial).
        self.appuis = {action: {"duree": 0.0, "court": False, "long": False}
                       for action in ("epee", "couteau")}
        self.petrifie = 0.0                 # s de pétrification restantes (regard du basilic)
        # Brûlure (slime de feu, voir bruler) : pertes de PV encore à venir,
        # et s avant la prochaine.
        self.coups_brulure = 0
        self.attente_brulure = 0.0
        self.attente_lave = 0.0             # s avant la prochaine perte dans la lave (voir avancer_lave)
        self.dans_lave = False              # ses pieds sont-ils dans la lave ? (pour le dessin)
        self.attente_cri = 0.0              # s avant de pouvoir crier à nouveau (voir recevoir_degats)
        self.attente_impossible = 0.0       # s avant de pouvoir rejouer le son « impossible »
        # Soins en cours (potions, voir boire) : pour chaque sorte, None ou un
        # dictionnaire {total : points à rendre, donne : déjà rendus,
        # temps : s depuis le début, canal : canal qui joue son son}.
        self.soins = {"vie": None, "mana": None}
        # Immortalité (outil de test) : touche M pendant la partie (voir Jeu.gerer_evenements),
        # ou JOUEUR_INVINCIBLE pour l'être dès le début. Elle dure jusqu'à la fin de la partie.
        self.immortel = JOUEUR_INVINCIBLE
        self.images_pierre = {}             # versions « pierre » des images déjà utilisées
        self.premiere_image()               # image_courante et temps_image (voir Entite)
        # Esquive (deux appuis rapides sur une flèche, voir lire_double_appui) :
        # - esquive : None, ou (nom de la planche, direction, distance) pendant une esquive ;
        # - recharge : s restantes avant de pouvoir esquiver à nouveau ;
        # - horloge : temps écoulé depuis le début (pour mesurer l'écart entre deux appuis) ;
        # - fleches_avant : flèches enfoncées à l'image précédente ;
        # - premiers_appuis : flèche -> (moment du 1er appui, côté et sens du regard À CE MOMENT).
        self.esquive = None
        # Course : temps de marche continue, en combat ou non (voir mettre_a_jour).
        self.temps_marche = 0.0
        # Bruits de pas (voir animer_marche) : marchait-il à l'image précédente ?
        # et numéro de la dernière variante jouée (pour ne pas la rejouer de suite).
        self.marchait = False
        self.recharge = 0.0
        self.horloge = 0.0
        self.fleches_avant = set()
        self.premiers_appuis = {}
        self.appui_en_attente = None        # (double appui, moment) pas encore utilisé

        # Couteaux : son attaque à distance (voir lancer_couteau).
        self.couteaux = COUTEAUX_DEPART     # nombre de couteaux en poche
        # Points de magie : comme les PV (pm_max et pm), dépensés par les techniques.
        self.pm_max = PM_JOUEUR
        self.pm = self.pm_max
        # Réserve de potions : pour chaque sorte, la liste des tailles rangées,
        # de la plus petite à la plus grande (5 au plus : RESERVE_POTIONS_MAX).
        self.reserve = {"vie": [], "mana": []}
        for attaque in COUTEAU_PAR_ARMURE.values():     # un couteau par armure
            self.equiper_tir(attaque, images)
        for tirs in TIRS_SPECIAUX_PAR_ARMURE.values():  # les tirs spéciaux (S gardée),
            for tir in tirs.values():                   # une série par armure
                self.equiper_tir(tir.projectile, images)
        # Le couteau part du milieu du corps et n'apparaît qu'en sortant du
        # dessin, comme les tirs des monstres (voir Monstre.__init__).
        dessin = self.planches["droite"][0].get_bounding_rect(min_alpha=128)
        self.hauteur_tir = dessin.height // 2
        self.demi_corps = (dessin.width / 2, dessin.height / 2)

    def recevoir_degats(self, degats, source=None):
        """Derrière son bouclier, il ne prend aucun dégât des coups qui
        viennent d'en face du bouclier. Sinon (pas protégé, ou coup venu de
        dans son dos), c'est la règle de tous les personnages
        (Personnage.recevoir_degats, appelée par super()).
        Un coup arrêté par le bouclier fait le bruit de la parade (choc métallique)."""
        if self.bouclier_arrete(source):
            sons.jouer(SON_PARADE)
            return
        if ESQUIVE_INVINCIBLE and self.esquive:
            return
        if self.attaque_en_cours in TECHNIQUES.values():
            # Pendant une technique au contact (toute l'animation) : la perte
            # habituelle (dégâts - défense, au moins 1) multipliée par
            # FACTEUR_DEGATS_TECHNIQUE, arrondie au-dessus (ceil : 7 -> 4, 1 -> 1).
            perte = max(1, degats - self.defense)
            self.pv = max(0, self.pv - math.ceil(perte * FACTEUR_DEGATS_TECHNIQUE))
        else:
            super().recevoir_degats(degats, source)
        # Pas de réaction quand le bouclier ou l'esquive ont arrêté le coup :
        # les « return » plus haut sortent avant d'arriver ici.
        self.reagir_au_coup()

    def reagir_au_coup(self):
        """Ce que fait TOUT dégât encaissé (coup, tir, brûlure), pour que le
        joueur voie qu'il perd des PV sans regarder sa barre de vie :
          - il clignote en rouge, comme les monstres (voir en_rouge) ;
          - il crie, sauf s'il vient déjà de crier (un seul cri pour des coups
            rapprochés : ECART_CRIS_TOUCHE)."""
        self.clignotement = DUREE_CLIGNOTEMENT
        if self.attente_cri <= 0:
            sons.jouer(SON_TOUCHE)
            self.attente_cri = ECART_CRIS_TOUCHE

    def bouclier_arrete(self, source):
        """Vrai si son bouclier arrête un coup venu de `source` : il est
        protégé (touche E), le coup vient d'en face, et il n'est pas imparable
        (le pilier du sceau, qui sort du sol : getattr lit l'attribut s'il
        existe, sinon False). Sert aux dégâts et à la brûlure (bruler)."""
        return self.protege and not getattr(source, "imparable", False) and self.vient_de_face(source)

    def bruler(self, coups, source):
        """Attaque du slime de feu (voir jeu/entites/brulure.py) : il va
        perdre DEGATS_BRULURE PV toutes les INTERVALLE_BRULURE s, `coups` fois.
        Rien si le coup a été arrêté (bouclier, esquive) : la même règle que
        pour les dégâts. Sinon, il prend feu (allumer)."""
        if self.bouclier_arrete(source) or (ESQUIVE_INVINCIBLE and self.esquive):
            return
        self.allumer(coups)

    def allumer(self, coups):
        """Il prend feu : `coups` pertes à venir. S'il brûlait déjà, le
        décompte repart à `coups` sans changer le rythme (max() : on garde
        le plus long des deux)."""
        if self.coups_brulure == 0:                 # nouvelle brûlure : 1re perte dans 1 s
            self.attente_brulure = INTERVALLE_BRULURE
        self.coups_brulure = max(self.coups_brulure, coups)

    def bouger(self, deplacement, etage, obstacles=()):
        """Comme pour tout le monde (Entite.bouger), mais dans la lave chaque
        déplacement (marche, course, esquive, techniques) est multiplié par
        RALENTISSEMENT_LAVE."""
        if etage.dans_la_lave(self.hitbox):
            deplacement = deplacement * RALENTISSEMENT_LAVE
        super().bouger(deplacement, etage, obstacles)

    def avancer_lave(self, dt, etage):
        """Dans la lave (le milieu de ses pieds sur une case de lave), il perd
        DEGATS_LAVE PV toutes les INTERVALLE_LAVE s, directement (ni défense,
        ni bouclier, ni esquive), et il prend feu (la brûlure continue quand
        il en sort). Le compte à rebours tourne aussi hors de la lave, sans
        descendre sous 0 : y entrer brûle tout de suite, mais ressortir et
        rentrer aussitôt ne fait pas perdre plus vite."""
        self.dans_lave = etage.dans_la_lave(self.hitbox)
        self.attente_lave = max(0.0, self.attente_lave - dt)
        if self.attente_lave > 0 or not self.dans_lave:
            return
        self.pv = max(0, self.pv - DEGATS_LAVE)
        self.reagir_au_coup()
        self.allumer(COUPS_BRULURE)
        self.attente_lave = INTERVALLE_LAVE

    def avancer_brulure(self, dt):
        """Le compte à rebours de la brûlure : à 0, il perd DEGATS_BRULURE PV
        (directement : ni défense, ni bouclier), il réagit comme à tout dégât
        (clignotement rouge et cri, voir reagir_au_coup), et le
        compte repart (+= : le retard d'une image n'est pas perdu, le rythme
        reste exactement d'une perte par seconde)."""
        if self.coups_brulure == 0:
            return
        self.attente_brulure -= dt
        if self.attente_brulure <= 0:
            self.pv = max(0, self.pv - DEGATS_BRULURE)
            self.reagir_au_coup()
            self.coups_brulure -= 1
            self.attente_brulure += INTERVALLE_BRULURE

    def reste_brulure(self):
        """Secondes de brûlure restantes (0 s'il ne brûle pas) : les pertes
        encore à venir après la prochaine, plus l'attente de la prochaine."""
        if self.coups_brulure == 0:
            return 0.0
        return (self.coups_brulure - 1) * INTERVALLE_BRULURE + self.attente_brulure

    def petrifier(self, duree, source):
        """Regard pétrifiant : il est figé `duree` secondes, sauf s'il pare.
        Deux parades (choix de Clément) :
          - il tourne le dos au basilic : il ne croise pas son regard ;
          - il le regarde, mais abrité derrière son bouclier.
        Renvoie True s'il est pétrifié (le cône arrête alors d'essayer).
        max() : une pétrification déjà en cours n'est pas raccourcie."""
        if self.protege or not self.regarde_vers(source):
            return False
        self.petrifie = max(self.petrifie, duree)
        return True

    def regarde_vers(self, source):
        """Vrai si `source` est du côté où il regarde, dans les 4 sens
        (droite, gauche, face = vers le bas, dos = vers le haut) : le produit
        scalaire entre son regard et le vecteur vers la source est positif
        quand ils font moins de 90°."""
        vers = pygame.Vector2(source.hitbox.center) - pygame.Vector2(self.hitbox.center)
        return vers.dot(REGARD[self.sens]) > 0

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
        """Mort à 0 PV, sauf s'il est immortel (outil de test, touche M) :
        ses PV baissent alors jusqu'à 0, puis restent à 0."""
        return not self.immortel and super().est_mort()

    def mourir(self):
        """Sa dépouille : l'animation de mort (il tombe en avant en partant en
        poussière), du côté où il regarde, posée exactement comme la marche.
        L'image 0 de la mort EST l'image 0 de la marche, au milieu d'une case
        plus large (même marge à gauche et à droite) : l'ancrage calculé pour
        cette planche (voir ancrage) la cale donc au même endroit, sans saut.
        La dépouille ne fait que dérouler les images (voir depouille.py) ;
        Jeu attend qu'elle ait fini pour afficher l'écran « Vous êtes mort ».
        hitbox.move(dx, 0) : une COPIE de la hitbox, décalée de l'ancrage
        horizontal (la dépouille centre son image sur sa hitbox)."""
        nom = "mort_gauche" if self.vers_gauche else "mort_droite"
        images = self.planches[nom]
        dx, dy = self.ancrages[self.armure_affichee][nom]
        return Depouille(self.hitbox.move(dx, 0), images,
                         [DUREE_IMAGE_MORT_JOUEUR] * len(images), dy, Joueur)

    @property
    def armure(self):
        """Armure portée selon l'XP : "normale", puis "anthracite" à
        XP_ARMURE_ANTHRACITE, puis "doree" à XP_ARMURE_DOREE (seuil le plus
        haut testé d'abord). Recalculée à chaque lecture (comme degats) : dès
        que l'XP atteint un seuil, il change d'armure, sans autre code."""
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
        Le son (SON_TRANSFORMATION) part au début de l'explosion, une seule fois.
        Purement visuel et sonore : il continue de bouger et de se battre pendant ce temps."""
        if self.transition is None:
            if self.armure == self.armure_affichee:
                return
            self.transition = self.armure
            self.temps_transition = 0.0
            sons.jouer(SON_TRANSFORMATION)   # une seule fois, au début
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
        """Ajoute de l'XP, sans dépasser XP_MAX (sans limite si xp_illimitee).
        Sa défense suit son armure :
        DEFENSE_PAR_ARMURE par changement d'armure (0, puis 2, puis 4).
        Pourquoi pas une propriété comme degats ? Personnage.__init__ écrit
        déjà self.defense = 0 : une propriété sans « setter » refuserait cette
        écriture. On la met donc à jour ici, au seul endroit où l'XP change
        (elle ne baisse jamais)."""
        self.xp += points
        if not self.xp_illimitee:
            self.xp = min(XP_MAX, self.xp)
        self.defense = DEFENSE_PAR_ARMURE * self.rang_armure

    def test_dragon(self):
        """Outil de test (touche G) : le mettre dans l'état d'un joueur qui
        arrive au dragon après avoir combattu. On ne touche PAS à l'armure
        directement : on lui donne l'XP maximale, et tout ce qui suit l'XP
        change tout seul (armure dorée + son explosion, sprites, défense,
        dégâts). Plus 50 couteaux en poche, et une petite et une moyenne
        potion de vie et de mana dans la réserve (rangées comme si on les
        ramassait : ranger_potion respecte la limite de la réserve)."""
        self.gagner_xp(XP_MAX)
        self.couteaux = 50
        for sorte in ("vie", "mana"):
            for taille in ("petite", "moyenne"):
                self.ranger_potion(sorte, taille)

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
        @property : on écrit joueur.degats, sans parenthèses, et la valeur est
        recalculée à chaque lecture ; elle suit donc toujours l'XP.
        Au-delà de XP_MAX (Ascension illimitée), elle ne monte plus : min(…)."""
        return DEGATS_BASE_JOUEUR + min(self.xp, XP_MAX) // XP_PAR_DEGAT

    # --- Commandes ---

    @staticmethod
    def lire_clavier():
        """Direction voulue d'après les touches de déplacement enfoncées
        (flèches ou Z, Q, S, D selon la configuration, voir commandes.py).

        get_pressed() dit quelles touches sont enfoncées EN CE MOMENT
        (contrairement aux événements KEYDOWN, qui n'arrivent qu'une fois
        à l'appui). Un booléen vaut 1 ou 0 dans un calcul : droite - gauche
        donne 1, -1 ou 0 (les deux flèches opposées s'annulent).
        Haut + droite donne (1, -1) : une diagonale, sans code en plus.
        L'axe Y de l'écran pointe vers le bas, d'où bas - haut.
        """
        dx = commandes.enfoncee("droite") - commandes.enfoncee("gauche")
        dy = commandes.enfoncee("bas") - commandes.enfoncee("haut")
        return pygame.Vector2(dx, dy)

    def regarder_de_cote(self):
        """Se met de profil, du côté vers_gauche. Attaque, lancer et
        protection n'ont pas d'images de face ni de dos : s'il regardait
        vers le haut ou le bas, il se tourne sur le côté (et le reste
        ensuite, au lieu de revenir de face d'un coup)."""
        self.sens = "gauche" if self.vers_gauche else "droite"

    def suivre_fleches_de_cote(self):
        """Pendant un lancer, les flèches servent à viser : il se met de profil,
        du côté visé (vers_gauche) s'il y a une flèche, sans bouger."""
        dx = self.lire_clavier().x
        if dx:
            self.vers_gauche = dx < 0
        self.regarder_de_cote()

    def attaquer(self):
        """Lance un coup d'épée (A enfoncée, voir lire_attaques).
        Sans effet si un coup ou un lancer est déjà en cours (on ne peut pas
        enchaîner plus vite que l'animation) ou s'il est derrière son
        bouclier."""
        if not (self.attaque_en_cours or self.en_lancer or self.protege):
            self.regarder_de_cote()
            self.commencer_attaque(EPEE)
            return True                     # le coup est parti
        return False                        # pas maintenant (lire_attaques réessaiera)

    def recuperer_pm(self, pm):
        """Rend `pm` PM (fiole de mana), sans dépasser le maximum (comme soigner)."""
        self.pm = min(self.pm_max, self.pm + pm)

    # --- Potions et réserve ---

    def jauge(self, sorte):
        """(valeur, maximum) de la jauge que remplit cette sorte de potion.
        La valeur compte aussi les points d'un soin EN COURS pas encore
        rendus : pendant qu'une potion agit, la jauge est déjà « remplie »
        d'autant (sinon une potion ramassée pendant le soin serait bue pour rien)."""
        valeur, maximum = (self.pv, self.pv_max) if sorte == "vie" else (self.pm, self.pm_max)
        soin = self.soins[sorte]
        if soin:
            valeur += soin["total"] - soin["donne"]
        return valeur, maximum

    def jauge_pleine(self, sorte):
        valeur, maximum = self.jauge(sorte)
        return valeur >= maximum

    @staticmethod
    def gain(sorte, taille):
        """Combien rend une potion : SOIN_POTIONS (vie) ou MANA_POTIONS (mana)."""
        return (SOIN_POTIONS if sorte == "vie" else MANA_POTIONS)[taille]

    def boire(self, sorte, taille):
        """L'effet d'une potion, qu'elle vienne du sol ou de la réserve : un
        SOIN PROGRESSIF. Les points ne sont pas rendus d'un coup :
        avancer_soins les rend petit à petit (VITESSE_SOIN par seconde).
        On ne compte que les points qui manquent (pas la peine de jouer 1,67 s
        de son pour 5 PV). Une 2e potion bue pendant le soin s'y ajoute."""
        valeur, maximum = self.jauge(sorte)
        points = min(self.gain(sorte, taille), maximum - valeur)
        if points <= 0:
            return
        if self.soins[sorte]:
            self.soins[sorte]["total"] += points
        else:
            self.soins[sorte] = {"total": points, "donne": 0, "temps": 0.0, "canal": None}
        self.jouer_son_soin(sorte)

    def jouer_son_soin(self, sorte):
        """Joue le son de potion qui dure autant que le soin restant.

        Durée du soin : points restants / VITESSE_SOIN. Les fichiers sont
        numérotés par nombre de notes (une toutes les DUREE_NOTE_POTION s) :
        on prend le plus petit qui dure au moins autant que le soin.
        math.ceil arrondit vers le haut (0,33 s / 0,15 = 2,2 → 3 notes).
        Au-delà de NB_SONS_POTION notes, on garde le plus long.
        Si un son de cette potion joue encore, on l'éteint en 0,1 s d'abord."""
        soin = self.soins[sorte]
        duree = (soin["total"] - soin["donne"]) / VITESSE_SOIN
        notes = min(NB_SONS_POTION, max(1, math.ceil(duree / DUREE_NOTE_POTION - 1e-9)))
        son = SON_POTION_VIE if sorte == "vie" else SON_POTION_MANA
        if soin["canal"]:
            soin["canal"].fadeout(100)
        # _replace : le même Son avec un autre fichier (le nom complet), même volume.
        soin["canal"] = sons.jouer(son._replace(fichier=f"{son.fichier}_{notes:02d}.wav"))

    def avancer_soins(self, dt):
        """Rend les points des soins en cours, VITESSE_SOIN par seconde.
        On calcule combien de points ENTIERS doivent être rendus depuis le
        début (int arrondit vers le bas), et on rend la différence avec ce qui
        l'est déjà : les PV restent des nombres entiers, et rien ne se perd."""
        for sorte, soin in self.soins.items():
            if not soin:
                continue
            soin["temps"] += dt
            cible = min(soin["total"], int(soin["temps"] * VITESSE_SOIN))
            if cible > soin["donne"]:
                if sorte == "vie":
                    self.soigner(cible - soin["donne"])
                else:
                    self.recuperer_pm(cible - soin["donne"])
                soin["donne"] = cible
            if soin["donne"] >= soin["total"]:
                self.soins[sorte] = None        # soin fini (le son finit tout seul)

    def couleur_soin(self):
        """Couleur du clignotement de soin à cette image, ou None : phases de
        PERIODE_CLIGNOTEMENT_SOIN s, une sur deux colorée (la 1re tout de suite).
        Vie et mana en même temps : le vert passe devant."""
        for sorte in ("vie", "mana"):
            soin = self.soins[sorte]
            if soin and int(soin["temps"] / PERIODE_CLIGNOTEMENT_SOIN) % 2 == 0:
                return COULEUR_SOIN[sorte]
        return None

    def signaler_impossible(self):
        """Joue le son « action impossible » (au plus un toutes les
        ECART_IMPOSSIBLE s, même si la touche reste enfoncée)."""
        if self.attente_impossible <= 0:
            sons.jouer(SON_IMPOSSIBLE)
            self.attente_impossible = ECART_IMPOSSIBLE

    def ranger_potion(self, sorte, taille):
        """Range une potion dans la réserve. Renvoie (rangée, lâchée) :
          - place libre           : (True, None) ;
          - réserve pleine, et la nouvelle est plus grande que la plus petite
            rangée : on les échange → (True, taille de la petite lâchée) ;
          - sinon                 : (False, None), elle reste au sol.
        On compare les rangs des tailles dans TAILLES_POTIONS (0 petite, 1 moyenne, 2 grande)."""
        reserve = self.reserve[sorte]
        lachee = None
        if len(reserve) >= RESERVE_POTIONS_MAX:
            plus_petite = reserve[0]            # la liste est triée : la plus petite est devant
            if TAILLES_POTIONS.index(taille) <= TAILLES_POTIONS.index(plus_petite):
                return False, None              # pas mieux que ce qu'il a déjà
            lachee = reserve.pop(0)             # on la retire de la réserve
        reserve.append(taille)
        reserve.sort(key=TAILLES_POTIONS.index)  # on garde la liste triée
        return True, lachee

    def boire_reserve(self, sorte):
        """Boit une potion de la réserve (touche D ou F). Rien si la jauge est
        pleine, si la réserve est vide, ou s'il est pétrifié.
        Laquelle ? La plus petite qui suffit à remplir la jauge (pour ne pas
        gâcher une grande quand il manque 5 PV) ; si aucune ne suffit, la plus
        grande. Renvoie True si une potion a été bue."""
        reserve = self.reserve[sorte]
        if not reserve or self.jauge_pleine(sorte) or self.petrifie > 0:
            self.signaler_impossible()
            return False
        valeur, maximum = self.jauge(sorte)
        manque = maximum - valeur
        # Liste triée de la plus petite à la plus grande : la première qui
        # suffit est donc la plus petite qui suffit ; sinon la dernière (la plus grande).
        taille = next((t for t in reserve if self.gain(sorte, t) >= manque), reserve[-1])
        reserve.remove(taille)
        self.boire(sorte, taille)
        return True

    def commencer_technique(self, nom):
        """A gardée : lance la technique `nom` (voir techniques.py), du
        côté où il regarde. Rien si un lancer ou une autre technique est en
        cours, ou derrière le bouclier. Un coup d'épée en cours est REMPLACÉ
        par la technique s'il n'a pas encore frappé (images avant son premier
        coup) : l'épée part dès l'appui sur A, et c'est seulement quand A
        est restée enfoncée DUREE_APPUI_LONG s qu'on sait que c'était une
        technique. S'il a déjà frappé, la technique attendra la fin du coup
        (lire_attaques réessaie à chaque image). Elle coûte technique.cout_pm
        PM : s'il n'en a pas assez, elle ne part pas (et il ne perd rien).
        Renvoie True si l'appui est traité (technique partie, ou refusée
        faute de PM), False s'il faut réessayer plus tard."""
        epee_remplacable = self.attaque_en_cours is EPEE and self.image_courante < EPEE.coups[0][0]
        if (self.attaque_en_cours and not epee_remplacable) or self.en_lancer or self.protege:
            return False
        technique = TECHNIQUES[nom]
        if self.pm < technique.cout_pm:
            self.signaler_impossible()
            return True                     # pas assez de PM : le coup d'épée continue
        self.pm -= technique.cout_pm
        self.regarder_de_cote()
        self.commencer_attaque(technique)   # remplace le coup d'épée pas encore porté
        return True

    def commencer_lancer(self):
        """S enfoncée : commence l'animation de lancer (voir avancer_lancer).
        Le couteau ne part qu'à la FIN de l'animation.

        Impossible sans couteau en poche, pendant un coup d'épée ou un autre
        lancer, ou derrière le bouclier. Renvoie True si l'appui est traité
        (lancer commencé, ou refusé faute de couteau), False s'il faut
        réessayer plus tard (voir lire_attaques)."""
        if self.attaque_en_cours or self.en_lancer or self.protege:
            return False
        if self.couteaux == 0:
            self.signaler_impossible()      # plus de couteau en poche
            return True
        self.en_lancer = True
        self.suivre_fleches_de_cote()
        self.premiere_image()
        return True

    def commencer_tir_special(self, nom):
        """S gardée : lance le tir spécial `nom` (voir tirs_speciaux.py).
        Comme une technique : son lancer est une AttaqueContact sans coup,
        jouée par commencer_attaque ; il coûte lancer.cout_pm PM et tir.nb_lames
        couteaux (5 pour l'éventail et la couronne, 1 pour les autres ; pas assez
        de PM ou de couteaux : rien ne part, son « impossible ») ; les couteaux
        sont retirés de la poche quand le tir part (avancer_tir_special).
        Rien pendant une autre attaque ou derrière le bouclier. Un lancer de
        couteau normal en cours est REMPLACÉ (le couteau n'est pas encore
        parti : il ne part qu'à la fin de son animation).
        Renvoie True si l'appui est traité (tir parti, ou refusé faute de PM
        ou de couteau), False s'il faut réessayer plus tard."""
        if self.attaque_en_cours or self.protege:
            return False
        tir = TIRS_SPECIAUX_PAR_ARMURE[self.armure_affichee][nom]     # aux couleurs de son armure
        if self.pm < tir.lancer.cout_pm or self.couteaux < tir.nb_lames:
            self.signaler_impossible()
            return True
        self.pm -= tir.lancer.cout_pm
        self.en_lancer = False              # le couteau normal pas encore parti est oublié
        self.suivre_fleches_de_cote()       # il se tourne du côté visé
        self.tir_special = tir
        self.tir_parti = False
        self.commencer_attaque(tir.lancer)
        return True

    def avancer_tir_special(self, etage):
        """Appelée à chaque image pendant une attaque (voir mettre_a_jour) :
        quand le lancer d'un tir spécial arrive à son image_depart, ses
        projectiles partent, une seule fois (tir.nb_lames couteaux retirés),
        dans la direction visée (direction_visee) ; un tir multiple les répartit
        autour d'elle (TirSpecial.directions). Quand le lancer est fini (ou
        n'est plus l'attaque en cours), on oublie le tir."""
        tir = self.tir_special
        if tir is None:
            return
        if self.attaque_en_cours is not tir.lancer:
            self.tir_special = None
            return
        if not self.tir_parti and self.image_courante >= tir.image_depart:
            self.tir_parti = True
            self.couteaux -= tir.nb_lames   # les couteaux quittent la poche
            # Son du vol : une seule fois pour toute la volée (avec la 1re lame).
            for i, direction_lame in enumerate(tir.directions(self.direction_visee())):
                self.tirer(direction_lame, etage, attaque=tir.projectile, avec_son=(i == 0))

    def direction_visee(self):
        """Direction d'un couteau ou d'un tir spécial : celle des flèches
        enfoncées À CE MOMENT (8 directions possibles) ; sans flèche, droit
        devant lui (le côté où il regarde)."""
        direction = self.lire_clavier()
        if direction.length_squared() == 0:
            direction = self.devant()
        return direction

    def lancer_couteau(self, etage):
        """Lâche le couteau (appelé à la dernière image du lancer), dans la
        direction visée. Dégâts = dégâts du couteau + dégâts du joueur, comme
        pour l'épée."""
        self.couteaux -= 1
        self.tirer(self.direction_visee(), etage, attaque=COUTEAU_PAR_ARMURE[self.armure_affichee])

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
        enfoncees = {nom for nom in DIRECTIONS if commandes.enfoncee(nom)}
        resultat = None
        for nom in enfoncees - self.fleches_avant:             # les directions qu'on vient d'enfoncer
            premier = self.premiers_appuis.get(nom)
            if premier and self.horloge - premier[0] <= DELAI_DOUBLE_APPUI:
                resultat = (pygame.Vector2(DIRECTIONS[nom]), premier[1], premier[2])
                del self.premiers_appuis[nom]                  # un 3e appui recommence à zéro
            else:
                self.premiers_appuis[nom] = (self.horloge, self.vers_gauche, self.sens)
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
        sons.jouer(SON_ESQUIVE)      # appui au sol + souffle (version DE)

    def avancer_esquive(self, dt, etage, obstacles):
        """Fait avancer l'esquive en cours : une image toutes les
        DUREE_IMAGE_ESQUIVE s. Pendant l'image i, il parcourt la part
        VITESSES_ESQUIVE[i] / somme de la distance : vite au début, puis il freine.
        bouger() respecte les murs et les monstres, comme la marche.
        Après la dernière image, l'esquive est finie et la recharge commence
        (RECHARGE_ESQUIVE ; 0 : esquives à volonté)."""
        _, direction, distance = self.esquive
        part = VITESSES_ESQUIVE[self.image_courante] / sum(VITESSES_ESQUIVE)
        vitesse = distance * part / DUREE_IMAGE_ESQUIVE           # px/s pendant cette image
        self.bouger(direction * vitesse * dt, etage, obstacles)
        if (self.image_suivante(dt, DUREE_IMAGE_ESQUIVE)
                and self.image_courante == len(VITESSES_ESQUIVE)):
            self.esquive = None
            self.recharge = RECHARGE_ESQUIVE
            self.premiere_image()

    # --- Mise à jour ---

    def lire_attaques(self, dt=0.0):
        """Lit les touches d'attaque à chaque image (get_pressed, comme pour
        les flèches).

        Chiffres 1 à 4 : choisissent l'attaque spéciale au contact
        (technique_choisie) ; 5 à 8 : le tir spécial (tir_choisi). Une de
        chaque à la fois ; son symbole est bleu dans la bande du haut.

        A : UN appui = UN coup d'épée, qui part dès l'appui. Si A reste
        enfoncée DUREE_APPUI_LONG s, c'est la technique choisie qui part à
        la place (elle remplace le coup d'épée pas encore porté, voir
        commencer_technique). Une seule technique par appui : pour en
        relancer une, il faut relâcher A.
        S : exactement pareil, avec le couteau à la place de l'épée et le
        tir choisi à la place de la technique. Le couteau ne part qu'à la
        fin de son lancer : le tir spécial le remplace avant.
        Les deux touches suivent donc la même règle : une boucle sur les deux.
        Pour chacune, self.appuis[action] compte la durée de l'appui et retient
        ce qui a déjà été traité (les méthodes renvoient True quand l'appui est
        traité, False s'il faut réessayer à l'image suivante) ; tout est remis
        à zéro quand la touche est relâchée."""
        touches = pygame.key.get_pressed()
        # Le premier chiffre enfoncé, ou None (next(..., None)).
        chiffre = next((nom for touche, nom in TOUCHES_TECHNIQUES.items() if touches[touche]), None)
        if chiffre:
            self.technique_choisie = chiffre
        chiffre = next((nom for touche, nom in TOUCHES_TIRS.items() if touches[touche]), None)
        if chiffre:
            self.tir_choisi = chiffre
        # (action, action courte, action longue, avec quoi lancer l'action longue)
        for action, court, long, choix in (("epee", self.attaquer, self.commencer_technique,
                                            self.technique_choisie),
                                           ("couteau", self.commencer_lancer, self.commencer_tir_special,
                                            self.tir_choisi)):
            appui = self.appuis[action]
            if not commandes.enfoncee(action):  # relâchée : le prochain appui repart de zéro
                appui.update(duree=0.0, court=False, long=False)
                continue
            appui["duree"] += dt
            if appui["duree"] >= DUREE_APPUI_LONG:
                if not appui["long"]:
                    appui["long"] = long(choix)
            elif not appui["court"]:
                appui["court"] = court()

    def mettre_a_jour(self, dt, etage, obstacles=()):
        """`obstacles` : hitbox des monstres, que le joueur ne traverse pas.
        Pendant un coup d'épée ou un lancer, il reste sur place. Une
        animation commencée va jusqu'au bout : la protection, la marche ou
        l'attaque suivante ne commencent qu'après."""
        self.avancer_transition(dt)        # avant tout : même pendant une attaque
        self.horloge += dt
        self.decompter_attentes(dt)
        self.avancer_soins(dt)             # potions : même pendant une attaque ou une esquive
        self.avancer_brulure(dt)           # brûlure : quoi qu'il fasse, même pétrifié
        self.avancer_lave(dt, etage)       # lave (salle du dragon) : idem
        # Les flèches sont lues à chaque image, quoi qu'il fasse : sinon un appui
        # fait pendant une attaque serait pris pour un nouvel appui ensuite.
        self.retenir_double_appui()
        en_combat = any(monstre.en_chasse for monstre in etage.monstres)
        # Course : on note combien de temps il marchait déjà, puis on remet le
        # compteur à 0. Seule la marche (tout en bas) le remet à sa valeur + dt :
        # tout le reste (arrêt, attaque, bouclier, esquive, pétrification)
        # passe par un « return » avant, et le compteur reste donc à 0.
        temps_marche, self.temps_marche = self.temps_marche, 0.0
        # Même principe pour les pas : seule la marche remet marchait à True.
        marchait, self.marchait = self.marchait, False
        if self.petrifie > 0:
            self.rester_petrifie(dt)
            return
        # Pendant une esquive, il ne fait rien d'autre (ni attaque, ni bouclier).
        if self.esquive:
            self.avancer_esquive(dt, etage, obstacles)
            return
        self.lire_attaques(dt)
        if self.attaque_en_cours:
            # Coup d'épée ou technique : le même code que les attaques des monstres
            # (Personnage.avancer_attaque). Ses cibles : les monstres.
            self.avancer_attaque(dt, etage, etage.monstres, obstacles)
            self.avancer_tir_special(etage)     # lancer d'un tir spécial : le projectile part-il ?
            return
        if self.en_lancer:
            self.avancer_lancer(dt, etage)
            return
        # Protection : tant que la touche du bouclier (E ou Espace) est
        # enfoncée, il reste immobile derrière son bouclier, dans le sens où
        # il regardait. Dès qu'on la relâche, il se relève.
        self.protege = commandes.enfoncee("bouclier")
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
        # Course : après DELAI_COURSE s de marche sans s'arrêter, en combat comme hors combat.
        if en_mouvement:
            self.temps_marche = temps_marche + dt
        facteur = FACTEUR_COURSE if self.temps_marche >= DELAI_COURSE else 1.0
        self.deplacer(direction, dt, etage, obstacles, facteur)
        self.choisir_sens(direction)
        # L'animation de marche accélère aussi : sinon ses pieds glisseraient sur le sol.
        self.animer_marche(dt * facteur, en_mouvement, marchait)

    def decompter_attentes(self, dt):
        """Ses comptes à rebours descendent jusqu'à 0 : recharge de l'esquive,
        clignotement rouge, attente avant de crier ou de rejouer « impossible »."""
        self.recharge = max(0.0, self.recharge - dt)
        self.clignotement = max(0.0, self.clignotement - dt)
        self.attente_cri = max(0.0, self.attente_cri - dt)
        self.attente_impossible = max(0.0, self.attente_impossible - dt)

    def retenir_double_appui(self):
        """Un double appui est gardé en mémoire (MEMOIRE_DOUBLE_APPUI s) : fait
        pendant une esquive, il lance la suivante dès la fin de celle-ci (on
        peut enchaîner les esquives) ; trop vieux, il est oublié."""
        double_appui = self.lire_double_appui()
        if double_appui:
            self.appui_en_attente = (double_appui, self.horloge)
        elif self.appui_en_attente and self.horloge - self.appui_en_attente[1] > MEMOIRE_DOUBLE_APPUI:
            self.appui_en_attente = None

    def rester_petrifie(self, dt):
        """Pétrifié (regard du basilic) : il ne fait plus rien, pas même se
        protéger ; il reste dans la pose où il a été figé. Une touche d'action
        enfoncée (épée, couteau, bouclier, flèches) joue le son « impossible ».
        A ou S gardée pendant la pétrification : rien ne partira à la fin, il
        faudra relâcher la touche et appuyer de nouveau."""
        self.petrifie = max(0.0, self.petrifie - dt)
        if any(commandes.enfoncee(action) for action in ACTIONS_BLOQUEES_PETRIFIE):
            self.signaler_impossible()
        self.ignorer_appuis_en_cours()

    def tourner_molette(self, sens):
        """Un cran de molette (config 2) : sens = 1 vers le haut (attaque
        suivante), -1 vers le bas (précédente), dans la catégorie choisie.
        Ça ne boucle pas : arrivé à 4 (ou 8), tourner vers le haut ne fait rien.
        Un coup de molette envoie souvent plusieurs crans à la suite : seul le
        1er compte. Un cran arrivé moins de DELAI_MOLETTE s après le précédent
        fait partie du même coup (on retient l'heure de CHAQUE cran : tant
        qu'on tourne, on reste dans le même coup)."""
        meme_coup = (self.derniere_molette is not None
                     and self.horloge - self.derniere_molette < DELAI_MOLETTE)
        self.derniere_molette = self.horloge
        if meme_coup:
            return
        if self.categorie == "contact":
            self.technique_choisie = voisine(ORDRE_TECHNIQUES, self.technique_choisie, sens)
        else:
            self.tir_choisi = voisine(ORDRE_TIRS, self.tir_choisi, sens)

    def changer_categorie(self):
        """Clic sur la molette (config 2) : passe des attaques de contact à
        celles à distance, et inversement. Chaque catégorie garde son attaque
        choisie."""
        self.categorie = "distance" if self.categorie == "contact" else "contact"

    def ignorer_appuis_en_cours(self):
        """L'appui en cours sur l'épée et le couteau ne lancera rien : il
        faudra relâcher puis appuyer de nouveau. Sert pendant la pétrification,
        et au lancement de la partie (le clic gauche sur le bouton de
        difficulté ne doit pas lancer un couteau)."""
        for appui in self.appuis.values():
            appui["court"] = appui["long"] = True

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

    def animer_marche(self, dt, en_mouvement, marchait):
        """Fait défiler les images de marche (en boucle) quand il bouge ; à
        l'arrêt, il reste sur la première.
        Chaque image a sa propre durée (DUREES_IMAGES_MARCHE) : de face et de
        dos, certaines durent plus longtemps pour que les pas soient réguliers.
        Le modulo est fait AVANT de lire la durée : les planches n'ont pas
        toutes le même nombre d'images (profil 6, face et dos 5). S'il tourne
        alors qu'il est sur la 6e image de profil, le numéro est ramené dans
        la planche de face au lieu de déborder (IndexError).

        Bruit de pas : quand l'animation ARRIVE sur une image où un pied
        touche le sol (IMAGES_APPUI_MARCHE). Et aussi au départ (il ne
        marchait pas à l'image précédente) si la 1re image est déjà un
        appui (de dos) : sinon le premier pas serait muet."""
        if not en_mouvement:
            self.premiere_image()
            return
        self.marchait = True
        durees = DUREES_IMAGES_MARCHE[self.sens]
        self.image_courante %= len(durees)
        a_avance = self.image_suivante(dt, durees[self.image_courante])
        self.image_courante %= len(durees)
        if (a_avance or not marchait) and self.image_courante in IMAGES_APPUI_MARCHE[self.sens]:
            self.jouer_pas()

    def jouer_pas(self):
        """Un bruit de pas : une des variantes de SON_PAS, tirée au hasard
        mais différente de la précédente (deux pas identiques de suite
        sonneraient « mécaniques ») : sons.jouer s'en charge."""
        sons.jouer(SON_PAS)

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

    def nombre_images(self, attaque):
        """Nombre d'images d'une de ses attaques : celui de sa planche "<animation>_droite"."""
        return len(self.planches[f"{attaque.animation}_droite"])

    # --- Affichage ---

    def rect_image(self, nom, image):
        """Rectangle où dessiner `image`, une image de la planche `nom` : posée
        sur la hitbox grâce à l'ancrage de la planche (le bas du dessin sur le
        bas de la hitbox). Sert aussi aux animations d'escalier (voir Etage)."""
        dx, dy = self.ancrages[self.armure_affichee][nom]
        return image.get_rect(midbottom=(self.hitbox.centerx + dx, self.hitbox.bottom + dy))

    def dessiner(self, surface):
        """Choisit la planche (marche dans un des 4 sens ; ou attaque, lancer,
        protection, du côté où il regarde), puis pose l'image courante sur
        la hitbox grâce à l'ancrage de la planche."""
        cote = "gauche" if self.vers_gauche else "droite"
        if self.attaque_en_cours:
            nom = f"{self.attaque_en_cours.animation}_{cote}"     # "attaque_droite", "lame_gauche"…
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
        couleur_soin = self.couleur_soin()
        if self.en_rouge():
            image = teinter(image, COULEUR_TOUCHE)     # coup reçu (voir recevoir_degats)
        elif couleur_soin:
            image = melanger(image, couleur_soin, PART_COULEUR_SOIN)   # potion (voir boire)
        position = self.rect_image(nom, image)
        if self.dans_lave:
            # Enfoncé dans la lave : on ne dessine que le haut de l'image, jusqu'à
            # PROFONDEUR_LAVE px au-dessus du bas de ses pieds (= bas de la hitbox).
            # subsurface : un morceau de l'image, sans la recopier.
            hauteur = self.hitbox.bottom - PROFONDEUR_LAVE - position.top
            image = image.subsurface((0, 0, image.get_width(), max(1, min(image.get_height(), hauteur))))
        surface.blit(image, position)
        # Brûlure et explosion du changement d'armure : par-dessus lui, sur son
        # CORPS (le rectangle de ses pixels visibles), pas sur ses pieds.
        explosion = self.image_explosion()
        if self.coups_brulure > 0 or explosion:
            corps = image.get_bounding_rect(min_alpha=128).move(position.topleft)
            if self.coups_brulure > 0:
                # Des flammes sur son corps. id(self) : sa graine de tirage (voir brulure.py).
                dessiner_flammes(surface, corps, self.horloge, id(self) % 100003,
                                 force_flammes(self.reste_brulure()))
            if explosion:
                surface.blit(explosion, explosion.get_rect(center=corps.center))

        self.dessiner_zone_attaque(surface)     # seulement si AFFICHER_ZONES_CONTACT
