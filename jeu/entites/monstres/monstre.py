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

import math
import random

import pygame

from config import (DELAI_VISEE_LASER_CHARGE, TAILLE_CASE, MARGE_ABANDON,
                    DUREE_IMAGE_ANIMATION,
                    ECART_MIN_TIR, DISTANCE_TIR_MONSTRES, TOLERANCE_PLACEMENT,
                    DISTANCES_TIR_REPLI, FACTEUR_VITESSE_RECUL, IMMOBILISATION_TOUCHE,
                    DUREE_CLIGNOTEMENT, PERIODE_CLIGNOTEMENT, COULEUR_TOUCHE,
                    DUREE_LUEUR_RENFORT, PERIODE_LUEUR_RENFORT, COULEUR_RENFORT,
                    APPROCHE_FACE, POIDS_ALIGNEMENT, DUREE_IMAGE_MORT, ECHELLE_PROJECTILES,
                    BARRE_VIE_MONSTRES, MARGE_BARRE_VIE, COULEUR_BARRE_VIE)
from jeu.entites.attaques import AttaqueChargee, AttaqueContact, AttaqueRegard, AttaqueZone
from jeu.entites.depouille import Depouille
from jeu.entites.entite import Personnage
from jeu.entites.projectile import AttaqueDistance, sprites, trajectoire_touche
from jeu.entites.zone import EffetSol, Regard, SpriteAuSol
from jeu.images import agrandir, miroir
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


def par_type(valeur, t):
    """Un réglage de fiche peut être commun à tous les types (un nombre :
    PORTEE_TIR_SLIME = 200) ou propre à chacun (un dictionnaire {type:
    valeur} : TAILLES_TIR_SLIME = {3: 1, 4: 2}). Renvoie la valeur du type t
    dans les deux cas. isinstance(valeur, dict) : « est-ce un dictionnaire ? »."""
    return valeur[t] if isinstance(valeur, dict) else valeur


def tirs_par_type(nom, types, nombre_sprites=1, **reglages):
    """Table TIRS d'une espèce : {type: AttaqueDistance}, une attaque pour
    chaque type de `types` (ceux qui tirent).
      - ses sprites : "<nom><type>" (f"slime{t}" colle le nom et le numéro),
        suivis de ses images de rémanence s'il en a (nombre_sprites) ;
      - les autres réglages (portee, taille, vitesse, espacement,
        immobilisation, poids…) sont passés tels quels à AttaqueDistance,
        après avoir pris la valeur du type (voir par_type).
    **reglages rassemble tous les arguments nommés restants dans un
    dictionnaire ; **valeurs les redonne à AttaqueDistance comme arguments
    nommés. On écrit ainsi une seule fois ce que les six fiches répétaient.
    Exemple : tirs_par_type("slime", (3, 4), portee=200, taille={3: 1, 4: 2})
    -> {3: AttaqueDistance(("slime3",), portee=200, taille=1),
        4: AttaqueDistance(("slime4",), portee=200, taille=2)}"""
    tirs = {}
    for t in types:
        valeurs = {cle: par_type(valeur, t) for cle, valeur in reglages.items()}
        tirs[t] = AttaqueDistance(sprites(f"{nom}{t}", par_type(nombre_sprites, t)), **valeurs)
    return tirs


def contacts_par_type(nom, types, **reglages):
    """{type: AttaqueContact} : pour chaque type, une attaque de contact avec
    SA propre animation ("<nom><type>" : clé dans images["contacts"]) et les
    mêmes réglages (portee, image_coup) pour tous les types, sauf ceux
    donnés par type dans un dictionnaire (degats={1: 2, 2: 3}, voir par_type)."""
    return {t: AttaqueContact(f"{nom}{t}", **{cle: par_type(valeur, t) for cle, valeur in reglages.items()})
            for t in types}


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
    BARRE_VIE = BARRE_VIE_MONSTRES  # (longueur, épaisseur, % de PV par px) de sa barre de vie
    TIRS = {}           # type: son AttaqueDistance (voir projectile.py) ;
                        # un type absent de la table n'a pas d'attaque à distance
    ATTAQUES = {}       # type: (attaques…), AttaqueContact et AttaqueDistance mêlées ;
                        # en général assembler_attaques(contacts, TIRS)
    IA_A_DISTANCE = None  # None : IA déduite de ses attaques (voir est_a_distance) ;
                          # True / False : IA « à distance » / « contact » imposée
                          # (le mage 3 frappe au contact mais doit garder ses distances)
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
        # Dégâts propres (ajoutés à ceux de chaque attaque) et rythme (s entre
        # deux attaques) : voir config.py.
        pv, defense, self.degats, vitesse, self.rythme = self.STATS[puissance]
        self.echelle = self.ECHELLES[puissance]
        # La hitbox grandit avec l'échelle. round() arrondit à l'entier le
        # plus proche : une hitbox se mesure en pixels entiers.
        largeur = round(self.HITBOX[0] * self.echelle)
        hauteur = round(self.HITBOX[1] * self.echelle)
        super().__init__(centre, largeur, hauteur, vitesse, pv, defense)
        self.recharge = 0.0             # secondes avant de pouvoir refrapper
        self.immobile = 0.0             # secondes pendant lesquelles il reste sur place (après certains tirs, ou touché)
        self.clignotement = 0.0         # secondes de clignotement rouge restantes (après un coup reçu)
        self.lueur_renfort = 0.0        # secondes de lueur violette restantes (renforcé par un mage)
        self.en_chasse = False          # poursuit-il le joueur ?
        self.attaque_en_cours = None    # AttaqueContact dont il joue l'animation, ou None

        # Images de l'animation, tournées à droite, agrandies selon l'échelle,
        # et les mêmes retournées pour quand il va à gauche. On le fait une
        # fois ici, à la création du monstre, et pas à chaque image.
        self.images = self.agrandir(images[self.NOM][puissance - 1])
        self.images_gauche = miroir(self.images)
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
        # Hauteur du dessin au-dessus de ses pieds : sa barre de vie se pose au-dessus.
        self.hauteur_dessin = dessin.height
        self.demi_corps = (dessin.width / 2, dessin.height / 2)
        # Les attaques de SON type, triées par sorte avec isinstance (« cet
        # objet est-il de cette classe ? »). get() renvoie () si le type
        # n'est pas dans la table : aucune attaque.
        attaques = self.ATTAQUES.get(puissance, ())
        self.attaques_contact = [a for a in attaques if isinstance(a, AttaqueContact)]
        self.attaques_distance = [a for a in attaques if isinstance(a, AttaqueDistance)]
        for attaque in self.attaques_distance:
            self.equiper_tir(attaque, images)   # prépare les images du projectile
            # Le tir de remplacement à la verticale aussi (la boule de feu du
            # dragon en phase 2 : elle n'est pas dans sa liste d'attaques).
            if attaque.en_verticale:
                self.equiper_tir(attaque.en_verticale, images)
        # Attaques « au sol » (AttaqueZone, le sceau du basilic 3) : leur
        # sprite (planche agrandie comme les projectiles, voir SpriteAuSol),
        # et celle qu'il fera au prochain tir (choisie à l'avance, voir choisir_zone).
        self.attaques_zone = [a for a in attaques if isinstance(a, AttaqueZone)]
        self.sprites_zone = {
            a: SpriteAuSol(images=tuple(agrandir(image, ECHELLE_PROJECTILES)
                                        for image in images["zones"][a.animation]),
                           sequence=a.sequence,
                           ancre=(a.centre[0] * ECHELLE_PROJECTILES,
                                  a.centre[1] * ECHELLE_PROJECTILES),
                           images_dessus=a.images_dessus)
            for a in self.attaques_zone}
        # Regard pétrifiant (basilic 3) : la planche de son cône, agrandie comme
        # les projectiles (elle sera tournée vers le joueur à chaque lancer).
        self.attaques_regard = [a for a in attaques if isinstance(a, AttaqueRegard)]
        self.planches_regard = {a: [agrandir(image, ECHELLE_PROJECTILES) for image in images["zones"][a.cone]]
                                for a in self.attaques_regard}
        # Tirs précédés d'une charge (laser chargé du fantôme 3) : on prépare
        # les images de leur projectile comme pour un tir normal. tir_charge :
        # (attaque, direction) pendant une charge, sinon None (voir lancer_charge).
        self.attaques_chargees = [a for a in attaques if isinstance(a, AttaqueChargee)]
        for attaque in self.attaques_chargees:
            self.equiper_tir(attaque.tir, images)
        self.tir_charge = None
        self.prochaine_zone = self.choisir_zone()
        # Quelle IA ? Voir est_a_distance.
        self.a_distance = self.est_a_distance(puissance)
        # Sa prochaine attaque de contact, choisie à l'avance (voir
        # choisir_contact) : c'est sa portée qui dit où il s'arrête.
        self.prochain_contact = self.choisir_contact()
        # Animation de chaque attaque de contact : (vers la droite, vers la
        # gauche), agrandie une fois ici. Sans animation propre, c'est son
        # animation classique.
        self.planches_contact = {}
        for attaque in self.attaques_contact:
            if attaque.animation is None:
                self.planches_contact[attaque] = (self.images, self.images_gauche)
            else:
                planche = images["contacts"][attaque.animation]
                if attaque.ordre:       # images rejouées dans un autre ordre (os du squelette)
                    planche = [planche[i] for i in attaque.ordre]
                droite = self.agrandir(planche)
                self.planches_contact[attaque] = (droite, miroir(droite))
        # Effets au sol de ses attaques de contact (os du squelette) : les deux
        # couches, agrandies comme les projectiles, vers la droite et la gauche.
        self.planches_sol = {}
        for attaque in self.attaques_contact:
            if attaque.effet_sol:
                couches = {}
                for couche in ("derriere", "devant"):
                    cle = getattr(attaque.effet_sol, couche)
                    droite = [agrandir(image, ECHELLE_PROJECTILES) for image in images["zones"][cle]]
                    couches[couche] = (droite, miroir(droite))
                self.planches_sol[attaque] = couches
        # Animation jouée en lançant une attaque au sol (le mage qui frappe le
        # sol de son bâton) : elle passe par le même chemin qu'une attaque de
        # contact, mais sans coup (blesse=False).
        for attaque in self.attaques_zone + self.attaques_regard + self.attaques_chargees:
            for anim in (attaque.lancer, getattr(attaque, "soutien", None)):
                if anim:
                    droite = self.agrandir(images["contacts"][anim.animation])
                    self.planches_contact[anim] = (droite, miroir(droite))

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
        any(...) : vrai si au moins un élément est vrai.

        Une espèce peut imposer son IA avec IA_A_DISTANCE (True ou False) :
        le mage 3 a une frappe au contact, mais c'est un lanceur de sorts. Il
        garde ses distances et ne frappe que si le joueur vient au contact."""
        if cls.IA_A_DISTANCE is not None:
            return cls.IA_A_DISTANCE
        attaques = cls.ATTAQUES.get(puissance, ())
        return (any(isinstance(a, (AttaqueDistance, AttaqueZone, AttaqueRegard, AttaqueChargee))
                    for a in attaques)
                and not any(isinstance(a, AttaqueContact) for a in attaques))

    def recevoir_degats(self, degats, source=None):
        """Comme pour tout Personnage (super() appelle la version de
        Personnage), puis le monstre est cloué sur place IMMOBILISATION_TOUCHE
        secondes : il ne se déplace plus mais continue de s'animer (et peut
        toujours attaquer). max() : si une immobilisation plus longue est
        déjà en cours (après le laser du gros fantôme), on la garde.
        Au début de cette immobilisation, il clignote en rouge pendant
        DUREE_CLIGNOTEMENT secondes (voir dessiner). Le clignotement a son
        propre compte à rebours : il est plus court que l'immobilisation, et
        une immobilisation qui ne vient pas d'un coup (après un tir) ne doit
        pas le faire clignoter."""
        super().recevoir_degats(degats, source)
        self.immobile = max(self.immobile, IMMOBILISATION_TOUCHE)
        self.clignotement = DUREE_CLIGNOTEMENT

    def mourir(self, images):
        """Sa dépouille : l'animation de mort de son type ("slime2"…), agrandie
        à son échelle, retournée s'il regardait à gauche, posée là où il est.
        Si le fichier de mort manque, la liste d'images est vide : la
        dépouille est finie tout de suite (le monstre disparaît comme avant)."""
        planche = images["morts"].get(f"{self.NOM}{self.puissance}", [])
        animation = self.agrandir(planche)
        if self.vers_gauche:
            animation = miroir(animation)
        durees = self.DUREES_MORT or [DUREE_IMAGE_MORT] * len(animation)
        return Depouille(self.hitbox, animation, durees, self.decalage_pieds, type(self))

    def agrandir(self, planche):
        """Les images d'une planche agrandies à l'échelle du monstre."""
        return [agrandir(image, self.echelle) for image in planche]

    # --- Attaques ---

    def attaquer(self, joueur, etage):
        """Choisit et lance une attaque, si la recharge est finie et qu'il
        n'est pas déjà en train de frapper. Une seule recharge pour toutes.

        1. Contact : si le joueur est à portée de l'attaque de contact
           qu'il a choisie à l'avance (prochain_contact), il la lance et en
           choisit une nouvelle. Il commence son animation ; le coup portera
           plus tard (voir avancer_contact).
        2. Sinon, à distance : parmi ses attaques à distance qui peuvent
           toucher le joueur, une au hasard, selon leur poids (le dragon :
           boule de feu 0,7, traînée 0,3). random.choices tire un élément
           avec une chance proportionnelle à son poids ; il renvoie une liste
           (d'un seul élément ici), d'où le [0]. Si une seule attaque peut
           toucher, c'est elle, quel que soit son poids. Si le tir choisi
           est vertical et que l'attaque a une remplaçante (en_verticale),
           c'est la remplaçante qui part : le tirage reste le même.
        """
        if self.recharge > 0 or self.attaque_en_cours:
            return
        if self.prochain_contact and self.joueur_a_portee(joueur, self.prochain_contact.portee):
            self.commencer_contact(self.prochain_contact, joueur)
            if self.prochain_contact.effet_sol:
                self.poser_effet_sol(self.prochain_contact, etage)
            self.prochain_contact = self.choisir_contact()
            self.recharge = self.rythme
            return
        # Attaque au sol tirée à l'avance : il attend que le joueur soit à
        # portée et visible pour la poser (et ne tire pas en attendant).
        # Le regard pétrifiant (basilic 3) passe par le même tirage à l'avance.
        # Le laser chargé (fantôme 3) aussi : il attend que le joueur soit dans
        # un de ses 8 axes (comme pour un tir), puis commence sa charge.
        if isinstance(self.prochaine_zone, AttaqueChargee):
            direction = self.direction_de_tir(joueur, etage, self.prochaine_zone.tir)
            if direction is not None:
                self.lancer_charge(self.prochaine_zone, direction, joueur)
            return
        if self.prochaine_zone:
            if self.zone_possible(joueur, etage, self.prochaine_zone):
                if isinstance(self.prochaine_zone, AttaqueRegard):
                    self.lancer_regard(self.prochaine_zone, joueur, etage)
                else:
                    self.poser_zone(self.prochaine_zone, etage)
            return
        tirs = []                       # (attaque, direction) des tirs possibles
        for attaque in self.attaques_distance:
            direction = self.direction_de_tir(joueur, etage, attaque)
            if direction is not None:
                tirs.append((attaque, direction))
        if tirs:
            poids = [attaque.poids for attaque, _ in tirs]
            attaque, direction = random.choices(tirs, weights=poids)[0]
            if attaque.en_verticale and abs(direction.x) < 0.1:     # tir vertical
                attaque = attaque.en_verticale
            self.tirer(direction, etage, attaque=attaque, degats=attaque.degats + self.degats)
            self.recharge = self.rythme
            self.prochaine_zone = self.choisir_zone()
            # Certaines attaques le clouent sur place un moment (le gros
            # fantôme, pour ne pas avancer dans la traînée de son laser).
            self.immobile = attaque.immobilisation
        # Sinon la recharge reste à 0 : il réessaiera à l'image suivante,
        # et tirera dès que le joueur passera dans un de ses axes.

    def choisir_zone(self):
        """Tire au hasard si sa prochaine attaque à distance sera une attaque
        au sol (laquelle) ou un tir (None). Les tirs comptent ensemble, avec
        la somme de leurs poids : basilic 3 = sceau 0,4 contre tir 0,6, donc
        40 % de sceaux. None aussi s'il n'a pas d'attaque au sol.

        Pourquoi à l'avance, comme choisir_contact ? Le tir ne part que si le
        joueur est dans un des 8 axes ; le sceau, dès qu'il est à portée.
        Choisis au dernier moment parmi ceux qui sont possibles, le sceau
        sortirait presque à chaque fois (le joueur est rarement pile dans un
        axe). Tiré à l'avance, chacun sort selon son poids."""
        speciales = self.attaques_zone + self.attaques_regard + self.attaques_chargees   # au sol, regard, chargé
        if not speciales:
            return None
        choix = speciales + [None]
        poids = ([a.poids for a in speciales]
                 + [sum(a.poids for a in self.attaques_distance)])
        return random.choices(choix, weights=poids)[0]

    def zone_possible(self, joueur, etage, attaque):
        """Peut-il poser l'attaque au sol sur le joueur ? Il faut qu'il soit à
        portée (distance entre les centres) et qu'aucun mur ne les sépare
        (ligne_libre, la même vérification que pour se placer de face). On
        prend les cases « vues » (etage.vue) : la lave ne cache pas le joueur."""
        centre = pygame.Vector2(self.hitbox.center)
        return (centre.distance_to(joueur.hitbox.center) <= attaque.portee
                and ligne_libre(self.hitbox.center, joueur.hitbox.center, etage.vue))

    def poser_zone(self, attaque, etage):
        """Demande à l'étage de lancer la colonne sous le joueur, avec SES
        réglages (l'étage s'occupe du reste : voir Etage.atk_en_un_point).
        Puis immobilisation, recharge, et tirage de la prochaine attaque à distance."""
        if attaque.soutien and random.random() < attaque.proba_soutien and etage.joueur:
            # Parfois, un sort de soutien à la place (mage) : il joue son
            # animation sur place ; l'effet arrive à l'image du buff.
            self.commencer_contact(attaque.soutien, etage.joueur)
            duree = sum(attaque.soutien.durees)
            self.immobile = duree
            self.recharge = duree + self.rythme
            self.prochaine_zone = self.choisir_zone()
            return
        degats = attaque.degats + self.degats      # ceux de l'attaque + ses dégâts propres
        # L'étage renvoie la durée de toute l'attaque (dernière colonne finie).
        duree = etage.atk_en_un_point(self.sprites_zone[attaque], degats, attaque.moment,
                                      attaque.rayons, attaque.repetitions, source=self)
        if attaque.lancer and etage.joueur:
            self.commencer_contact(attaque.lancer, etage.joueur)   # il joue son animation de lancer
        # Bloqué (sur place, sans attaquer) jusqu'à la fin de la dernière
        # colonne, puis son rythme habituel avant la prochaine attaque.
        self.immobile = max(attaque.immobilisation, duree)
        self.recharge = duree + self.rythme
        self.prochaine_zone = self.choisir_zone()

    def lancer_regard(self, attaque, joueur, etage):
        """Regard pétrifiant : il se tourne vers le joueur et joue l'animation
        de son œil qui s'allume (sans coup), et l'étage reçoit le cône de
        lumière (Regard, rangé avec les projectiles), tourné vers le joueur.
        Il reste sur place jusqu'à la fin, puis son rythme habituel.
        Angle : atan2 donne l'angle du vecteur monstre -> joueur ; -vers.y
        car l'axe Y de l'écran descend alors que rotate() compte les angles
        vers le haut."""
        self.commencer_contact(attaque.lancer, joueur)
        vers = pygame.Vector2(joueur.hitbox.center) - pygame.Vector2(self.hitbox.center)
        angle = math.degrees(math.atan2(-vers.y, vers.x))
        etage.projectiles.append(Regard(self, attaque, self.planches_regard[attaque],
                                        self.point_oeil(attaque), angle))
        duree = len(self.planches_regard[attaque]) * attaque.duree_image
        self.immobile = duree
        self.recharge = duree + self.rythme
        self.prochaine_zone = self.choisir_zone()

    def lancer_charge(self, attaque, direction, joueur):
        """Début du laser chargé : il se tourne vers le joueur et joue son
        animation de charge (les yeux qui s'allument, sans coup). La direction
        est gardée dans tir_charge ; DELAI_VISEE_LASER_CHARGE s plus tard, il
        vise une dernière fois (viser_charge), et le tir part à la fin de
        l'animation (tirer_charge) dans cette direction finale.
        Il reste sur place pendant la charge ; recharge = charge + rythme."""
        self.commencer_contact(attaque.lancer, joueur)
        self.tir_charge = (attaque, direction)
        self.temps_charge = 0.0         # s depuis le début de la charge
        self.vise = False               # a-t-il déjà visé une dernière fois ?
        duree = sum(attaque.lancer.durees)
        self.immobile = duree
        self.recharge = duree + self.rythme
        self.prochaine_zone = self.choisir_zone()

    def viser_charge(self, joueur, etage):
        """Dernière visée, au milieu de la charge : il se tourne vers le
        joueur et prend la direction de tir qui le touche (direction_de_tir).
        Si aucune ne le touche (hors des axes, trop près, derrière un mur),
        il prend quand même, parmi les 8 directions, la plus proche de celle
        du joueur : le laser partira, et pourra le manquer.
        max(..., key=vers.dot) : la direction dont le produit scalaire avec
        le vecteur monstre -> joueur est le plus grand, donc la mieux alignée."""
        attaque, direction = self.tir_charge
        self.vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        nouvelle = self.direction_de_tir(joueur, etage, attaque.tir)
        if nouvelle is None:
            vers = pygame.Vector2(joueur.hitbox.center) - pygame.Vector2(self.hitbox.center)
            if vers.length() > 0:
                nouvelle = max(DIRECTIONS_TIR, key=vers.dot)
        self.tir_charge = (attaque, nouvelle or direction)
        self.vise = True

    def tirer_charge(self, etage):
        """Fin de la charge : le laser part dans la direction gardée."""
        attaque, direction = self.tir_charge
        self.tir_charge = None
        self.tirer(direction, etage, attaque=attaque.tir, degats=attaque.tir.degats + self.degats)
        self.immobile = attaque.tir.immobilisation

    def point_oeil(self, attaque):
        """Point de l'écran où se trouve son œil (attaque.oeil, en px du
        dessin) dans l'image de l'animation `lancer`, posée comme dans
        dessiner : bas de l'image sur ses pieds, centrée sur la hitbox.
        Regardant à gauche, l'image est retournée : x part de la droite."""
        image = self.planches_contact[attaque.lancer][0][0]
        largeur, hauteur = image.get_size()
        bas = (self.hitbox.bottom + self.decalage_pieds
               + round(attaque.lancer.decalage_bas * self.echelle))
        x = attaque.oeil[0] * self.echelle
        if self.vers_gauche:
            x = largeur - x
        return (self.hitbox.centerx - largeur // 2 + x, bas - hauteur + attaque.oeil[1] * self.echelle)

    def poser_effet_sol(self, attaque, etage):
        """Pose l'effet au sol d'une attaque de contact (os du squelette) sous
        ses pieds : deux couches, rangées avec les projectiles. C'est lui qui
        blesse (l'animation du squelette a blesse=False)."""
        degats = attaque.degats + self.degats
        for couche, (droite, gauche) in self.planches_sol[attaque].items():
            images = gauche if self.vers_gauche else droite
            etage.projectiles.append(EffetSol(self, self.hitbox.center, attaque.effet_sol, images,
                                              degats, self.vers_gauche, couche))

    def choisir_contact(self):
        """Tire au hasard sa prochaine attaque de contact, selon leurs poids
        (le dragon : onde de choc 0,6, combustion 0,4). None s'il n'en a pas.

        Pourquoi la choisir À L'AVANCE ? Parce que chaque attaque a sa
        portée, et que c'est elle qui dit jusqu'où il s'approche. S'il
        choisissait au dernier moment parmi celles qui touchent, le dragon
        entrerait toujours d'abord dans la grande portée de l'onde (160 px)
        avant celle des flammes (60 px) : il ferait presque toujours l'onde.
        Choisie avant, chaque attaque sort selon son poids, et il s'arrête
        à la bonne distance pour elle. Une seule attaque : pas de tirage."""
        if len(self.attaques_contact) <= 1:
            return self.attaques_contact[0] if self.attaques_contact else None
        poids = [attaque.poids for attaque in self.attaques_contact]
        return random.choices(self.attaques_contact, weights=poids)[0]

    @property
    def portee_contact(self):
        """Portée de sa prochaine attaque de contact : il s'arrête là pour
        la lancer (voir ia_contact). @property : on l'utilise comme un
        attribut (self.portee_contact), mais sa valeur est recalculée à
        chaque lecture. 0 s'il n'a pas d'attaque de contact."""
        return self.prochain_contact.portee if self.prochain_contact else 0

    def commencer_contact(self, attaque, joueur):
        """Début d'une attaque de contact : il se tourne vers le joueur et
        repart de la première image de l'animation de l'attaque."""
        self.attaque_en_cours = attaque
        self.vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        self.premiere_image()
        self.porter_coup(joueur, None)  # au cas où le coup porte dès l'image 0

    def avancer_contact(self, dt, joueur, etage=None):
        """Fait avancer l'animation de l'attaque en cours. Chaque image dure
        DUREE_IMAGE_ANIMATION secondes, sauf si l'attaque donne ses propres
        durées (durees : une par image, comme le tourbillon du minotaure 3).
        Après la dernière image, l'attaque est finie (pas de modulo : elle
        ne se répète pas)."""
        attaque = self.attaque_en_cours
        # Laser chargé : dernière visée DELAI_VISEE_LASER_CHARGE s après le début.
        if self.tir_charge and attaque is self.tir_charge[0].lancer:
            self.temps_charge += dt
            if not self.vise and self.temps_charge >= DELAI_VISEE_LASER_CHARGE and etage:
                self.viser_charge(joueur, etage)
        if attaque.durees:
            duree = attaque.durees[self.image_courante]
        else:
            duree = DUREE_IMAGE_ANIMATION
        if not self.image_suivante(dt, duree):
            return
        if self.image_courante == len(self.planches_contact[self.attaque_en_cours][0]):
            self.attaque_en_cours = None
            self.image_courante = 0
            # C'était la charge du laser : le tir part maintenant.
            if self.tir_charge and attaque is self.tir_charge[0].lancer and etage:
                self.tirer_charge(etage)
            return
        self.porter_coup(joueur, etage)

    def porter_coup(self, joueur, etage=None):
        """À l'image du coup, le joueur prend les dégâts s'il est encore à
        portée : en s'écartant pendant l'animation, il peut l'esquiver.
        image_coup peut être négatif (-1 = dernière image) : le modulo par le
        nombre d'images le ramène à un numéro normal (-1 % 4 = 3).

        Une attaque peut frapper plusieurs fois (images_coup : le tourbillon
        du minotaure 3 frappe à chaque tour). « attaque.images_coup or
        (attaque.image_coup,) » : la liste des images de coup si elle n'est
        pas vide, sinon un tuple qui ne contient que image_coup. À chaque
        coup, on revérifie la portée : le joueur qui s'éloigne pendant les
        premiers tours évite les suivants.
        Dégâts d'un coup : ceux de l'attaque + les dégâts propres du monstre."""
        attaque = self.attaque_en_cours
        if attaque.buff and etage and self.image_courante == attaque.buff.image:
            # Sceau de soutien : l'étage renforce les monstres autour de lui.
            rx, ry = attaque.buff.rayons
            etage.buff_de_zone((self.hitbox.center, (rx * self.echelle, ry * self.echelle)),
                               attaque.buff.soin, attaque.buff.degats_bonus)
        if not attaque.blesse:          # animation seule (lancer d'un sceau, soutien)
            return
        nombre = len(self.planches_contact[attaque][0])
        coups = {image % nombre for image in (attaque.images_coup or (attaque.image_coup,))}
        if self.image_courante in coups and self.joueur_a_portee(joueur, attaque.portee):
            joueur.recevoir_degats(attaque.degats + self.degats, self)

    def joueur_a_portee(self, joueur, portee=None):
        """Vrai si l'écart entre les deux hitbox est d'au plus `portee` px
        (la portée de sa prochaine attaque de contact si on ne précise rien) :
        on agrandit la hitbox du monstre de `portee` de chaque côté et on
        regarde si elle touche celle du joueur."""
        if portee is None:
            portee = self.portee_contact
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

        Il ne tire pas dans son dos : tourné vers la droite, pas de tir vers
        la gauche (ni en diagonale vers la gauche), et inversement. Sans
        cette règle, un monstre qui recule (tourné vers sa fuite) tirait
        derrière lui. Haut et bas restent permis : ils ne sont pas dans son
        dos. S'il veut tirer, il doit d'abord se retourner (il le fait tout
        seul quand il s'arrête : voir mettre_a_jour).
        """
        if self.ecart_avec(joueur) < ECART_MIN_TIR:
            return None
        vers_joueur = pygame.Vector2(joueur.hitbox.center) - pygame.Vector2(self.hitbox.center)
        if vers_joueur.length() > attaque.portee + joueur.hitbox.width:
            return None             # bien trop loin : inutile de simuler le tir
        direction = max(DIRECTIONS_TIR, key=vers_joueur.dot)
        if self.dans_son_dos(direction):
            return None
        if trajectoire_touche(self.hitbox.center, direction, attaque, joueur, etage):
            return direction
        return None

    def dans_son_dos(self, direction):
        """Vrai si `direction` part vers le côté opposé à celui où il regarde.
        0,1 et pas 0 : les directions sont calculées avec des cosinus, et
        un tir vertical peut avoir un x minuscule (6e-17) au lieu de 0."""
        if self.vers_gauche:
            return direction.x > 0.1
        return direction.x < -0.1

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
        self.clignotement = max(0.0, self.clignotement - dt)
        self.lueur_renfort = max(0.0, self.lueur_renfort - dt)

        # Pendant une attaque de contact, il reste sur place et joue
        # l'animation de l'attaque jusqu'au bout.
        if self.attaque_en_cours:
            self.avancer_contact(dt, joueur, etage)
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
        # Un monstre à distance arrêté DE LUI-MÊME regarde le joueur qu'il
        # vise. Mais pas s'il est cloué sur place (immobile > 0 : il vient
        # d'être frappé, ou de tirer) : il garde alors son sens. Sinon, un
        # monstre qui fuit se retournait vers le joueur à chaque coup reçu,
        # puis repartait : il alternait sans arrêt entre droite et gauche.
        if (direction.length_squared() == 0 and self.a_distance and self.en_chasse
                and self.immobile == 0):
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
        demi-largeurs + la moitié de la portée de sa prochaine attaque de
        contact). On essaie d'abord le côté où
        se trouve déjà le monstre, puis l'autre. None si aucun ne convient
        (dans la roche, ou mur sur le chemin)."""
        ecart = (self.hitbox.width + joueur.hitbox.width) / 2 + self.portee_contact / 2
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
        if not self.attaques_distance:
            # Que des attaques au sol (mage 1) : pas de trajectoire à tester,
            # il suffit de voir le joueur depuis ce point.
            return (case_du_point(*point) in etage.praticables
                    and ligne_libre(self.hitbox.center, point, etage.praticables)
                    and ligne_libre(point, joueur.hitbox.center, etage.praticables))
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
            self.premiere_image()
        elif self.image_suivante(dt, DUREE_IMAGE_ANIMATION):
            # % (modulo) : après la dernière image, on revient à la première.
            self.image_courante %= len(self.images)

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
        if self.en_rouge():
            image = teinter(image, COULEUR_TOUCHE)
        elif self.en_violet():          # renforcé par un mage (le rouge passe avant)
            image = teinter(image, COULEUR_RENFORT)
        position = image.get_rect(midbottom=(self.hitbox.centerx,
                                             self.hitbox.bottom + self.decalage_pieds))
        if self.attaque_en_cours:       # image qui déborde sous les pieds (onde du mage)
            position.y += round(self.attaque_en_cours.decalage_bas * self.echelle)
        surface.blit(image, position)
        self.dessiner_barre_vie(surface)

    def dessiner_barre_vie(self, surface):
        """Barre rouge au-dessus du dessin : elle perd 1 px tous les
        `pourcent` % de PV perdus (BARRE_VIE). Calcul en nombres entiers :
        PV perdus × 100 / PV max = % perdus ; // pourcent = px perdus
        (// est la division entière : 14 // 5 = 2). Le bord gauche reste fixe,
        la barre raccourcit par la droite.
        Les pieds sont sur le bas de la hitbox (voir decalage_pieds) : le haut
        du dessin est donc hauteur_dessin px plus haut."""
        longueur, epaisseur, pourcent = self.BARRE_VIE
        perdus = (self.pv_max - self.pv) * 100 // (self.pv_max * pourcent)
        reste = max(0, longueur - perdus)
        if reste == 0:
            return
        gauche = round(self.hitbox.centerx - longueur / 2)
        haut = round(self.hitbox.bottom - self.hauteur_dessin - MARGE_BARRE_VIE - epaisseur)
        pygame.draw.rect(surface, COULEUR_BARRE_VIE, (gauche, haut, reste, epaisseur))

    def briller_renfort(self):
        """Il vient d'être soigné / renforcé par un sceau de soutien : il
        clignote en violet DUREE_LUEUR_RENFORT secondes (voir en_violet)."""
        self.lueur_renfort = DUREE_LUEUR_RENFORT

    def en_violet(self):
        """Vrai pendant les phases violettes de la lueur de renfort : même
        calcul que en_rouge (phases paires colorées, impaires normales)."""
        if self.lueur_renfort == 0:
            return False
        ecoule = DUREE_LUEUR_RENFORT - self.lueur_renfort
        return int(ecoule / PERIODE_LUEUR_RENFORT) % 2 == 0

    def en_rouge(self):
        """Vrai pendant les phases rouges du clignotement.

        Le temps déjà écoulé depuis le coup, divisé par la durée d'une
        phase et arrondi vers le bas (int), numérote les phases : 0, 1, 2,
        3… Les phases paires (0, 2…) sont rouges, les impaires normales :
        % 2 donne le reste de la division par 2 (0 = pair). Le monstre
        devient donc rouge TOUT DE SUITE au moment du coup (phase 0)."""
        if self.clignotement == 0:
            return False
        ecoule = DUREE_CLIGNOTEMENT - self.clignotement
        return int(ecoule / PERIODE_CLIGNOTEMENT) % 2 == 0


def teinter(image, couleur):
    """Copie de `image` teintée de `couleur` (pour le clignotement rouge).

    fill() avec BLEND_RGB_MAX garde, pour chaque pixel et chaque canal
    (rouge, vert, bleu), le plus grand des deux : le pixel ou `couleur`.
    Avec (255, 0, 0), le rouge de tous les pixels monte au maximum, le vert
    et le bleu ne changent pas : le dessin vire au rouge en gardant ses
    ombres et ses reflets. « RGB » et pas « RGBA » : la transparence n'est
    pas touchée, le fond autour du monstre reste invisible.
    copy() : on ne modifie pas l'image d'origine, partagée par toute
    l'animation."""
    copie = image.copy()
    copie.fill(couleur, special_flags=pygame.BLEND_RGB_MAX)
    return copie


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
