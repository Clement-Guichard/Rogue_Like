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
    Pour les espèces dont l'attribut A_DISTANCE vaut False.
  - IA « à distance » (ia_distance) : il se tient à DISTANCE_TIR_MONSTRES
    du joueur, dans un des 8 axes de tir, et ne vient jamais au contact.
    Pour les espèces dont l'attribut A_DISTANCE vaut True (basilic,
    fantôme, mage). Le même attribut sert au tirage des apparitions.
Pour un comportement vraiment différent, une espèce peut redéfinir
attaquer() dans sa sous-classe : c'est du polymorphisme. Jeu appelle
monstre.mettre_a_jour() sans savoir de quel type est le monstre, et chaque
type réagit à sa façon.
"""

import math
import random

import pygame

from config import (PV_PAR_DIFFICULTE, PV_PAR_ETAGE, ETAGES_PAR_DEGAT, ETAGES_PAR_DEFENSE,
                    FONDU_SON_CHARGE, TAILLE_CASE, MARGE_ABANDON,
                    DUREE_IMAGE_ANIMATION,
                    ECART_MIN_TIR, DISTANCE_TIR_MONSTRES, TOLERANCE_PLACEMENT,
                    DISTANCES_TIR_REPLI, FACTEUR_VITESSE_RECUL, IMMOBILISATION_TOUCHE,
                    DUREE_CLIGNOTEMENT, COULEUR_TOUCHE,
                    DUREE_LUEUR_RENFORT, PERIODE_LUEUR_RENFORT, COULEUR_RENFORT,
                    COULEUR_PARALYSIE, PART_COULEUR_PARALYSIE,
                    NB_ECLAIRS_PARALYSIE, PERIODE_ECLAIRS_PARALYSIE,
                    APPROCHE_FACE, POIDS_ALIGNEMENT, DETOUR_PLACE_BIAIS, GARDER_PLACE, MARGE_MURS, DUREE_IMAGE_MORT, ECHELLE_PROJECTILES, PORTEE_MONSTRES,
                    BARRE_VIE_MONSTRES, MARGE_BARRE_VIE, COULEUR_BARRE_VIE)
from jeu import sons
from jeu.entites.attaques import AttaqueContact, AttaqueZone, Variantes, coups_autour
from jeu.entites.depouille import Depouille
from jeu.entites.entite import Personnage, phase_coloree, teinter, melanger
from jeu.entites.projectile import AttaqueDistance, sprites, trajectoire_touche
from jeu.entites.ricochet import dessiner_arc
from jeu.entites.zone import SpriteAuSol
from jeu.images import agrandir, miroir
from jeu.niveau.grille import VOISINES_8, case_du_point, centre_case, prochaine_case

# Places autour du joueur où un monstre au contact vient frapper (voir
# places_autour) : (dx, dy) = de quel côté du joueur.
PLACES = {"gauche": (-1, 0), "droite": (1, 0), "haut": (0, -1), "bas": (0, 1)}

# Les 8 directions de tir, de 45° en 45°, rangées par angle (0° = vers la
# droite, 90° = vers le BAS car l'axe Y de l'écran descend).
# On part du vecteur (1, 0), qui pointe à droite, et on le fait tourner de
# 0°, 45°, 90°… avec rotate() (angle en degrés).
DIRECTIONS_TIR = [pygame.Vector2(1, 0).rotate(angle) for angle in range(0, 360, 45)]


def animations_de(attaques):
    """Toutes les AttaqueContact qu'un monstre peut jouer avec cette liste
    d'attaques : les attaques physiques, les variantes (regard), et les
    animations de lancement des projectiles et des colonnes."""
    for attaque in attaques:
        if isinstance(attaque, AttaqueContact):
            yield attaque
        elif isinstance(attaque, Variantes):
            yield from attaque.attaques
        elif attaque.lancer:
            yield attaque.lancer


def assembler_attaques(contacts, tirs):
    """Table ATTAQUES d'une espèce : {type: (attaques…)} avec, pour chaque
    type présent dans `contacts` ({type: AttaqueContact}) OU dans `tirs`
    ({type: AttaqueDistance}), son attaque de contact s'il en a une, puis
    son attaque à distance s'il en a une.
      assembler_attaques(contacts, {})  -> contact seulement
      assembler_attaques({}, tirs)      -> distance seulement (basilic, fantôme)
    contacts.keys() | tirs.keys() : l'union des clés (tous les types qui ont
    au moins une attaque) ; (x,) est un tuple d'un seul élément.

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
    dans les deux cas."""
    return valeur[t] if isinstance(valeur, dict) else valeur


def tirs_par_type(nom, types, nombre_sprites=1, **reglages):
    """Table TIRS d'une espèce : {type: AttaqueDistance}, une attaque pour
    chaque type de `types` (ceux qui tirent).
      - ses sprites : "<nom><type>" (f"slime{t}" colle le nom et le numéro),
        suivis de ses images de rémanence s'il en a (nombre_sprites) ;
      - les autres réglages (portee, taille, vitesse, espacement,
        immobilisation, poids…) sont passés tels quels à AttaqueDistance,
        après avoir pris la valeur du type (voir par_type).
    **reglages rassemble les arguments nommés restants dans un dictionnaire ;
    **valeurs les redonne à AttaqueDistance. Exemple : tirs_par_type("slime", (3, 4), portee=200, taille={3: 1, 4: 2})
    -> {3: AttaqueDistance(("slime3",), portee=200, taille=1),
        4: AttaqueDistance(("slime4",), portee=200, taille=2)}"""
    tirs = {}
    for t in types:
        valeurs = {cle: par_type(valeur, t) for cle, valeur in reglages.items()}
        tirs[t] = AttaqueDistance(sprites(f"{nom}{t}", par_type(nombre_sprites, t)), **valeurs)
    return tirs


def contacts_par_type(nom, types, image_coup, portee=PORTEE_MONSTRES, **reglages):
    """{type: AttaqueContact} : pour chaque type, une attaque de contact avec
    SA propre animation ("<nom><type>" : clé dans images["contacts"]), un coup
    à l'image `image_coup` dans la zone « autour » de portée `portee`, et les
    mêmes autres réglages pour tous les types, sauf ceux donnés par type dans
    un dictionnaire (degats={1: 2, 2: 3}, voir par_type)."""
    return {t: AttaqueContact(f"{nom}{t}", coups=coups_autour((image_coup,), portee),
                              **{cle: par_type(valeur, t) for cle, valeur in reglages.items()})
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
    BUTIN = True        # False : il ne laisse que de l'XP, pas d'objets (voir items.loot)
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
    A_DISTANCE = False  # True : monstre « à distance » (IA à distance, et
                        # catégorie « à distance » du tirage des apparitions)
    # Bruit de déplacement (ailes du basilic) : un Son de config.py, ou None
    # (silence). Joué quand l'animation de marche ARRIVE sur l'image
    # IMAGE_SON_MARCHE, donc une fois par tour d'animation (voir animer).
    # IMAGE_SON_MARCHE peut aussi être un tuple d'images (le squelette pose
    # un pied aux images 0 et 2) : le son part à chacune.
    SON_MARCHE = None
    IMAGE_SON_MARCHE = 0
    # Son quand il est touché par le joueur (voir recevoir_degats), ou None.
    SON_TOUCHE = None
    # Difficulté de la partie, D (-1 à 2) : écrite par Jeu.nouvelle_partie avant
    # la création des étages, et lue par chaque monstre à sa création (__init__).
    # Elle est la même pour tous les monstres : un attribut de la CLASSE suffit.
    difficulte = 0
    # E du mode Ascension illimitée (0 au 1er étage, + 1 à chaque étage ; toujours
    # 0 en Conquête du donjon) : écrit par l'Etage juste avant de créer ses monstres.
    e = 0
    # Volume de tous les sons des monstres (× ce nombre) : 1 en jouant ; baissé
    # quand le joueur meurt (ATTENUATION_MONSTRES_MORT, écrit par Jeu).
    attenuation = 1.0
    SON_MORT = None     # son joué quand il meurt (au début de sa dépouille) ; None = pas de son
    # Ces sons peuvent être communs à l'espèce (une valeur) ou propres à
    # chaque type (un dictionnaire {type: valeur}, comme les slimes) : voir __init__.

    def __init__(self, centre, images, puissance):
        # On refuse un type qui n'existe pas (par exemple un fantôme de
        # type 3) : mieux vaut une erreur claire tout de suite qu'un plantage
        # plus loin. self.STATS est la fiche de la classe réelle du monstre
        # (Slime, Fantome…), et ses clés sont les types possibles.
        if puissance not in self.STATS:
            raise ValueError(f"{type(self).__name__} : type {puissance} "
                             f"impossible, choisir parmi {tuple(self.STATS)}")
        self.puissance = puissance
        # Sons de son type (voir par_type) : posés sur CE monstre, ces attributs
        # cachent ceux de la classe ; animer et recevoir_degats les lisent ici.
        # On lit ceux de la CLASSE (type(self)) : le dragon repasse par ici en
        # changeant de phase, et doit repartir de la fiche, pas de l'ancien type.
        espece = type(self)
        self.SON_MARCHE = par_type(espece.SON_MARCHE, puissance)
        self.SON_TOUCHE = par_type(espece.SON_TOUCHE, puissance)
        # Image(s) de la marche où joue SON_MARCHE : toujours un tuple (une seule
        # image est mise dans un tuple d'un élément), pour que animer n'ait qu'un cas.
        images_son = espece.IMAGE_SON_MARCHE
        self.images_son_marche = images_son if isinstance(images_son, tuple) else (images_son,)
        # Dégâts propres (ajoutés à ceux de chaque attaque) et rythme (s entre
        # deux attaques) : voir config.py.
        pv, defense, self.degats, vitesse, self.rythme = self.STATS[puissance]
        # Difficulté D (voir config.DIFFICULTES) et étage E (mode Ascension, voir
        # config.MODES) : PV + PV_PAR_DIFFICULTE × D + PV_PAR_ETAGE × E (au moins 1),
        # défense + D + E // ETAGES_PAR_DEFENSE, dégâts propres + D + E // ETAGES_PAR_DEGAT
        # (// : division arrondie à l'inférieur).
        # Le dragon repasse ici en phase 2 : il repart de sa fiche, D et E ne
        # sont donc jamais comptés deux fois.
        d, e = Monstre.difficulte, Monstre.e
        pv = max(1, pv + PV_PAR_DIFFICULTE * d + PV_PAR_ETAGE * e)
        defense += d + e // ETAGES_PAR_DEFENSE
        self.degats += d + e // ETAGES_PAR_DEGAT
        # Dégâts propres de départ (avant les renforts des mages) : le soutien
        # du mage s'en sert pour son plafond (voir mage.renforcer).
        self.degats_depart = self.degats
        self.echelle = self.ECHELLES[puissance]
        # La hitbox grandit avec l'échelle (en pixels entiers).
        largeur = round(self.HITBOX[0] * self.echelle)
        hauteur = round(self.HITBOX[1] * self.echelle)
        super().__init__(centre, largeur, hauteur, vitesse, pv, defense)
        self.distance_joueur = math.inf   # px, mise à jour à chaque image (voir poids_son) ; inf = silence
        self.recharge = 0.0             # secondes avant de pouvoir refrapper
        self.immobile = 0.0             # secondes pendant lesquelles il reste sur place (après certains tirs, ou touché)
        self.paralyse = 0.0             # secondes pendant lesquelles il est figé (couteau-éclair, voir paralyser)
        self.lueur_renfort = 0.0        # secondes de lueur violette restantes (renforcé par un mage)
        self.en_chasse = False          # poursuit-il le joueur ?
        self.place = None               # (nom, point) : sa place autour du joueur (voir attribuer_places)

        # Images de l'animation, tournées à droite, agrandies selon l'échelle,
        # et les mêmes retournées pour quand il va à gauche. On le fait une
        # fois ici, à la création du monstre, et pas à chaque image.
        self.images = self.agrandir(images[self.NOM][puissance - 1])
        self.images_gauche = miroir(self.images)
        self.vers_gauche = False
        self.premiere_image()           # image_courante et temps_image (voir Entite)

        # Dans le pack, il reste quelques lignes vides sous le dessin (plus ou
        # moins selon la créature) : le rectangle des pixels visibles dit de
        # combien descendre l'image pour poser les pieds sur la hitbox.
        dessin = self.images[0].get_bounding_rect(min_alpha=128)
        self.decalage_pieds = self.images[0].get_height() - dessin.bottom
        # Le tir part du milieu du corps. Le projectile part du centre de la
        # hitbox, dont le bas est aux pieds : on monte donc de la moitié du
        # dessin, moins la moitié de la hitbox (la hitbox du dragon couvre tout
        # son corps : sans ce « moins », il tirait du haut de sa tête).
        self.hauteur_tir = round(dessin.height / 2 - self.hitbox.height / 2)
        # Hauteur du dessin au-dessus de ses pieds : sa barre de vie se pose au-dessus.
        self.hauteur_dessin = dessin.height
        self.demi_corps = (dessin.width / 2, dessin.height / 2)
        self.preparer_attaques(images, puissance)

    def preparer_attaques(self, images, puissance):
        """Range les attaques de son type et prépare leurs images, une fois
        pour toutes (appelée par __init__)."""
        # Ses attaques, en deux tirages (document « Attaques des monstres » : les
        # pourcentages sont donnés « des contacts » et « des tirs ») :
        #  - au contact : ses AttaqueContact ;
        #  - de loin : ses projectiles (AttaqueDistance), ses colonnes (AttaqueZone),
        #    et ses attaques sans projectile lancées de loin (AttaqueContact
        #    marquée a_distance, ou Variantes : regard du basilic, soutien du mage).
        # get() renvoie () si le type n'est pas dans la table : aucune attaque.
        attaques = self.ATTAQUES.get(puissance, ())
        self.attaques_contact = [a for a in attaques if isinstance(a, AttaqueContact) and not a.a_distance]
        self.attaques_loin = [a for a in attaques if a not in self.attaques_contact]
        self.attaques_distance = [a for a in attaques if isinstance(a, AttaqueDistance)]   # les projectiles
        for attaque in self.attaques_distance:
            self.equiper_tir(attaque, images)   # prépare les images du projectile
            # Le tir de remplacement à la verticale aussi (la boule de feu du
            # dragon en phase 1). En phase 2, le remplaçant est sa colonne (une
            # AttaqueZone, déjà dans sa liste) : rien à préparer ici.
            if isinstance(attaque.en_verticale, AttaqueDistance):
                self.equiper_tir(attaque.en_verticale, images)
        # Colonnes (AttaqueZone) : leur sprite, planche agrandie comme les projectiles
        # (ECHELLE_PROJECTILES), quelle que soit la taille du monstre.
        self.sprites_zone = {
            a: SpriteAuSol(images=tuple(agrandir(image, ECHELLE_PROJECTILES)
                                        for image in images["zones"][a.animation]),
                           sequence=a.sequence,
                           ancre=(a.centre[0] * ECHELLE_PROJECTILES,
                                  a.centre[1] * ECHELLE_PROJECTILES),
                           images_dessus=a.images_dessus)
            for a in attaques if isinstance(a, AttaqueZone)}
        # Toutes les animations qu'il peut jouer (attaques physiques, animations
        # de lancement, regard, soutien) : (vers la droite, vers la gauche),
        # agrandies une fois ici. Sans animation propre : sa marche.
        self.planches_contact = {}
        for anim in animations_de(attaques):
            if anim.animation is None:
                self.planches_contact[anim] = (self.images, self.images_gauche)
            else:
                self.planches_contact[anim] = self.deux_sens(images["contacts"][anim.animation])
        self.tir_charge = None          # (projectile, direction) pendant une animation de lancement
        # Ses prochaines attaques, tirées au sort à l'avance selon leurs poids
        # (voir choisir_contact, choisir_loin) : une au contact, une de loin.
        self.prochain_contact = self.choisir_contact()
        self.prochaine_loin = self.choisir_loin()

    def recevoir_degats(self, degats, source=None):
        """Comme pour tout Personnage, puis le monstre est cloué sur place
        IMMOBILISATION_TOUCHE secondes : il ne se déplace plus mais continue de
        s'animer (et peut toujours attaquer). max() : une immobilisation plus
        longue déjà en cours (après le laser du gros fantôme) est gardée.
        Il clignote en rouge DUREE_CLIGNOTEMENT secondes : un compte à rebours
        à part, car une immobilisation après un tir ne doit pas le faire clignoter."""
        super().recevoir_degats(degats, source)
        self.immobile = max(self.immobile, IMMOBILISATION_TOUCHE)
        self.clignotement = DUREE_CLIGNOTEMENT
        if self.SON_TOUCHE:             # son « touché » de son espèce / de son type
            sons.jouer(self.SON_TOUCHE, self.poids_son())

    def mourir(self, images):
        """Sa dépouille : l'animation de mort de son type ("slime2"…), agrandie
        à son échelle, retournée s'il regardait à gauche, posée là où il est.
        Si le fichier de mort manque, la liste d'images est vide : la
        dépouille est finie tout de suite (le monstre disparaît comme avant).
        Mort pendant la charge d'un tir (laser chargé) : le son de la charge est coupé.
        Son de mort de son espèce (SON_MORT), s'il en a un."""
        if self.tir_charge:
            sons.arreter(*self.son_attaque, FONDU_SON_CHARGE)
        planche = images["morts"].get(f"{self.NOM}{self.puissance}", [])
        animation = self.agrandir(planche)
        if self.vers_gauche:
            animation = miroir(animation)
        durees = self.DUREES_MORT or [DUREE_IMAGE_MORT] * len(animation)
        if self.SON_MORT:
            sons.jouer(self.SON_MORT, self.poids_son())
        return Depouille(self.hitbox, animation, durees, self.decalage_pieds, type(self))

    def agrandir(self, planche):
        """Les images d'une planche agrandies à l'échelle du monstre."""
        return [agrandir(image, self.echelle) for image in planche]

    def deux_sens(self, planche):
        """(vers la droite, vers la gauche) : la planche agrandie à son échelle,
        et son miroir pour quand il regarde à gauche."""
        droite = self.agrandir(planche)
        return droite, miroir(droite)

    def vers(self, cible):
        """Vecteur qui va du centre du monstre au centre de la `cible`."""
        return pygame.Vector2(cible.hitbox.center) - pygame.Vector2(self.hitbox.center)

    def paralyser(self, duree):
        """Paralysie (couteau-éclair) : pendant `duree` s, il est figé : il ne
        bouge plus, n'attaque plus, ne s'anime plus (une attaque commencée
        reprend là où elle en était). max() : une paralysie plus longue déjà
        en cours est gardée. Il peut toujours prendre des coups."""
        self.paralyse = max(self.paralyse, duree)

    def bloquer(self, duree):
        """Après le lancement d'une attaque de loin qui dure `duree` s (colonne,
        regard, lancement d'un tir) : il reste sur place jusqu'à la fin, puis
        attend son rythme habituel."""
        self.immobile = duree
        self.recharge = duree + self.rythme

    # --- Attaques ---

    def attaquer(self, joueur, etage):
        """Lance une attaque, si la recharge est finie et qu'il n'est pas déjà en
        train d'en jouer une. Une seule recharge pour toutes.

        Ses deux prochaines attaques ont été tirées au sort à l'avance, selon
        leurs poids (prochain_contact, prochaine_loin) :
          1. joueur à portée de l'attaque de contact : il la lance ;
          2. sinon, il lance l'attaque de loin dès qu'elle est possible (voir
             lancer_loin) ; tant qu'elle ne l'est pas, il attend (il ne lance
             pas autre chose à la place).
        Après chaque lancement, il tire au sort la suivante de la même sorte."""
        if self.recharge > 0 or self.attaque_en_cours:
            return
        if self.prochain_contact and self.joueur_a_portee(joueur):
            self.commencer_contact(self.prochain_contact, joueur)
            self.prochain_contact = self.choisir_contact()
            self.recharge = self.rythme
            return
        if self.prochaine_loin and self.lancer_loin(self.prochaine_loin, joueur, etage):
            self.prochaine_loin = self.choisir_loin()

    def choisir_loin(self):
        """Tire au hasard sa prochaine attaque de loin, selon leurs poids (le
        basilic 3 : tir 1, regard 0,5 -> 67 % / 33 %). None s'il n'en a pas.
        Pourquoi à l'avance ? Un tir ne part que si le joueur est dans un des 8
        axes ; une colonne, dès qu'il est visible. Choisie au dernier moment
        parmi celles qui sont possibles, la colonne sortirait presque à chaque
        fois. Tirée à l'avance, chacune sort selon son poids."""
        return tirer_au_sort(self.attaques_loin)

    def lancer_loin(self, attaque, joueur, etage):
        """Lance l'attaque de loin `attaque` si c'est possible maintenant ;
        renvoie True si elle est partie.
          - projectile : le joueur doit être dans un de ses axes de tir
            (direction_de_tir). Avec une animation de lancement (le laser chargé),
            il joue d'abord l'animation, et le projectile part à la fin ;
          - colonne : le joueur doit être à portée et visible (zone_possible) ;
          - Variantes (regard du basilic) : la variante dont la zone vise le joueur ;
          - attaque sans projectile (soutien du mage) : à portée.
        Une attaque qui dure (colonne, regard, lancement) le bloque jusqu'à la fin."""
        if isinstance(attaque, AttaqueDistance):
            direction = self.direction_de_tir(joueur, etage, attaque)
            if direction is None:
                return False
            # Vers le haut ou le bas, une attaque peut avoir une remplaçante qui
            # n'est pas un projectile (la grande traînée du dragon -> ses colonnes) :
            # on lance alors celle-ci, avec ses propres règles (colonne ci-dessous).
            if (isinstance(attaque.en_verticale, AttaqueZone)
                    and abs(direction.x) < 0.1):
                return self.lancer_loin(attaque.en_verticale, joueur, etage)
            if attaque.lancer:
                self.commencer_contact(attaque.lancer, joueur)
                self.tir_charge = (attaque, direction)
                self.temps_charge = 0.0     # s depuis le début du lancement
                self.vise = attaque.visee is None   # il visera une dernière fois à attaque.visee s
                self.bloquer(sum(attaque.lancer.durees))
                return True
            self.tirer_projectile(attaque, direction, etage)
            self.recharge = self.rythme
            return True
        if isinstance(attaque, AttaqueZone):
            if not self.zone_possible(joueur, etage, attaque):
                return False
            self.poser_zone(attaque, etage)
            return True
        if isinstance(attaque, Variantes):
            attaque = self.variante_visee(attaque, joueur, etage)
            if attaque is None:
                return False
        elif not self.joueur_a_portee(joueur, attaque.distance_lancement):
            return False
        self.commencer_contact(attaque, joueur)
        self.bloquer(self.duree_animation(attaque))
        return True

    def variante_visee(self, variantes, joueur, etage):
        """La variante (direction) dont la zone de coup contient le joueur, s'il
        n'y a pas de mur entre eux ; sinon None. Il regarde du côté du joueur."""
        if not ligne_libre(self.hitbox.center, joueur.hitbox.center, etage.vue):
            return None
        vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        for variante in variantes.attaques:
            premiere, _, zone = variante.coups[0]
            if zone.touche(self.hitbox, vers_gauche, premiere, joueur.hitbox):
                return variante
        return None

    def duree_animation(self, attaque):
        """Durée totale (s) de l'animation d'une attaque."""
        if attaque.durees:
            return sum(attaque.durees)
        return self.nombre_images(attaque) * DUREE_IMAGE_ANIMATION

    def tirer_projectile(self, attaque, direction, etage):
        """Lance le projectile. Si le tir est vertical et que l'attaque a une
        remplaçante (en_verticale : la traînée du dragon, sans dessin vertical),
        c'est la remplaçante qui part. Certaines attaques le clouent ensuite sur
        place un moment (le gros fantôme, pour ne pas avancer dans son laser)."""
        if isinstance(attaque.en_verticale, AttaqueDistance) and abs(direction.x) < 0.1:
            attaque = attaque.en_verticale
        self.tirer(direction, etage, attaque)
        self.immobile = attaque.immobilisation

    def zone_possible(self, joueur, etage, attaque):
        """Peut-il poser la colonne sur le joueur ? Il faut qu'il soit à
        portée (distance entre les centres) et qu'aucun mur ne les sépare
        (ligne_libre, la même vérification que pour se placer de face). On
        prend les cases « vues » (etage.vue) : la lave ne cache pas le joueur."""
        centre = pygame.Vector2(self.hitbox.center)
        return (centre.distance_to(joueur.hitbox.center) <= attaque.portee
                and ligne_libre(self.hitbox.center, joueur.hitbox.center, etage.vue))

    def poser_zone(self, attaque, etage):
        """Demande à l'étage de lancer la colonne sous le joueur, avec SES
        réglages (l'étage s'occupe du reste : voir Etage.atk_en_un_point).
        Il joue son animation de lancement s'il en a une, et reste bloqué
        (sur place, sans attaquer) jusqu'à la fin de la dernière colonne,
        puis son rythme habituel."""
        degats = attaque.degats + self.degats      # ceux de l'attaque + ses dégâts propres
        duree = etage.atk_en_un_point(self.sprites_zone[attaque], degats, attaque.moment,
                                      attaque.rayons, attaque.repetitions, source=self,
                                      son=attaque.son,
                                      quand_touche=attaque.quand_touche)
        if attaque.lancer and etage.joueur:
            self.commencer_contact(attaque.lancer, etage.joueur)
        self.bloquer(duree)
        self.immobile = max(attaque.immobilisation, duree)

    def viser_charge(self, joueur, etage):
        """Dernière visée, pendant l'animation de lancement : il se tourne vers
        le joueur et prend la direction de tir qui le touche (direction_de_tir).
        Si aucune ne le touche (hors des axes, trop près, derrière un mur),
        il prend quand même, parmi les 8 directions, la mieux alignée avec
        celle du joueur (le plus grand produit scalaire) : le tir partira, et
        pourra le manquer."""
        attaque, direction = self.tir_charge
        self.vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        nouvelle = self.direction_de_tir(joueur, etage, attaque)
        if nouvelle is None:
            vers = self.vers(joueur)
            if vers.length() > 0:
                nouvelle = max(DIRECTIONS_TIR, key=vers.dot)
        self.tir_charge = (attaque, nouvelle or direction)
        self.vise = True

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
        if len(self.attaques_contact) == 1:
            return self.attaques_contact[0]
        return tirer_au_sort(self.attaques_contact)

    @property
    def portee_contact(self):
        """Portée de sa prochaine attaque de contact : il s'arrête là pour
        la lancer (voir ia_contact). 0 s'il n'a pas d'attaque de contact."""
        return self.prochain_contact.distance_lancement if self.prochain_contact else 0

    def commencer_contact(self, attaque, joueur):
        """Début d'une attaque de contact (ou d'une animation sans coup) : il se
        tourne vers le joueur, puis l'attaque est jouée par le code commun à
        tous (Personnage.commencer_attaque / avancer_attaque)."""
        self.vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        self.commencer_attaque(attaque)

    def avancer_contact(self, dt, joueur, etage):
        """Fait avancer l'attaque en cours (Personnage.avancer_attaque). En
        plus, pour un tir avec animation de lancement (le laser chargé) :
        dernière visée `visee` s après le début, et le projectile part quand
        l'animation est finie."""
        attaque = self.attaque_en_cours
        charge = self.tir_charge and attaque is self.tir_charge[0].lancer
        if charge:
            self.temps_charge += dt
            if not self.vise and self.temps_charge >= self.tir_charge[0].visee:
                self.viser_charge(joueur, etage)
        # Ses cibles : le joueur, ou les monstres pour une attaque qui vise ses
        # alliés (le sceau de soutien du mage).
        cibles = etage.monstres if attaque.cibles == "allies" else [joueur]
        if self.avancer_attaque(dt, etage, cibles) and charge:
            # Fin de l'animation de lancement : le projectile part dans la direction gardée.
            tir, direction = self.tir_charge
            self.tir_charge = None
            self.tirer_projectile(tir, direction, etage)

    def nombre_images(self, attaque):
        """Nombre d'images d'une de ses attaques : celui de sa planche."""
        return len(self.planches_contact[attaque][0])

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
        vers_joueur = self.vers(joueur)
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

    @property
    def gabarit(self):
        """Nombre de cases (en largeur, en hauteur) à garder libres de chaque
        côté de son centre pour que sa hitbox, posée au centre d'une case, ne
        touche pas la bande de collision des murs (MARGE_MURS, 10 px).
        Exemple, squelette de 45 × 26 px : demi-largeur 22,5 + 10 = 32,5 px ;
        le centre d'une case (centre_case) est à 7 px de son bord (15 // 2),
        il manque 25,5 px, soit 2 cases (de 15 px). Au moins 1 (ce qu'on
        prenait pour tous avant).
        Une « propriété » (@property) : on l'écrit monstre.gabarit, sans
        parenthèses, mais elle est recalculée à chaque fois (la hitbox du
        dragon grandit en phase 2)."""
        def cases(demi):
            return max(1, math.ceil((demi + MARGE_MURS - TAILLE_CASE // 2) / TAILLE_CASE))
        return cases(self.hitbox.width / 2), cases(self.hitbox.height / 2)

    def cases_libres(self, etage):
        """Cases où il peut aller : pour ceux qui marchent, celles où son
        corps tient (voir gabarit et Etage.praticables_pour) ; pour ceux qui
        volent (VOLE), les cases « vues », où la lave compte comme du sol
        (voir Etage.calculer_praticables)."""
        return etage.vue if self.VOLE else etage.praticables_pour(self.gabarit)

    def mettre_a_jour(self, dt, etage, carte, joueur, obstacles=(), attaques=True):
        """Une image de jeu pour ce monstre : décider s'il poursuit le joueur,
        se déplacer, s'animer, attaquer. `obstacles` : hitbox du joueur et
        des autres monstres, qu'il ne traverse pas.
        attaques=False (le joueur est mort, voir Jeu.jouer_mort) : il continue
        de bouger, mais ne commence plus d'attaque ; celle qu'il avait commencée
        va jusqu'au bout (le dragon finit même sa transition). Le coup peut
        encore « porter » sur le joueur mort : sans effet, il n'a plus de PV."""
        # Paralysé : tout est figé, sauf les comptes à rebours de la
        # paralysie et du clignotement rouge (un coup reçu le fait clignoter).
        if self.paralyse > 0:
            self.paralyse = max(0.0, self.paralyse - dt)
            self.decompter_lueurs(dt)
            return
        self.mesurer_distance(joueur)
        case = self.case_sur_carte(carte)
        self.detecter(carte.get(case))

        # Les comptes à rebours descendent jusqu'à 0 : recharge des attaques,
        # et temps sur place après certains tirs (il peut toujours frapper
        # au contact pendant ce temps).
        self.recharge = max(0.0, self.recharge - dt)
        self.immobile = max(0.0, self.immobile - dt)
        self.decompter_lueurs(dt)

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
            if self.A_DISTANCE:
                direction = self.ia_distance(carte, joueur, case, etage, obstacles)
                # Il s'éloigne du joueur si sa direction et la direction du
                # joueur font plus de 90° : leur produit scalaire est alors
                # négatif. Il recule moins vite, pour qu'on puisse le rattraper.
                if direction.dot(self.vers(joueur)) < 0:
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
        if (direction.length_squared() == 0 and self.A_DISTANCE and self.en_chasse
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
        if attaques:
            self.attaquer(joueur, etage)

    def detecter(self, distance):
        """Commence ou abandonne la poursuite selon `distance` (en pas sur la
        carte ; None = trop loin). Deux seuils différents (une « hystérésis ») :
        il commence la poursuite à son AGRO et ne l'abandonne qu'au-delà de
        AGRO + MARGE_ABANDON. Avec un seul seuil, un joueur pile à la limite
        le ferait hésiter sans arrêt."""
        if distance is None:
            self.en_chasse = False
        elif distance * TAILLE_CASE <= self.AGRO:
            self.en_chasse = True
        elif distance * TAILLE_CASE > self.AGRO + MARGE_ABANDON:
            self.en_chasse = False

    # --- Les deux IA de déplacement ---

    def ia_contact(self, carte, joueur, case, etage):
        """IA « contact » : il suit le chemin vers le joueur. Une fois assez
        près (APPROCHE_FACE), il va à la place autour du joueur qu'on lui a
        donnée (attribuer_places) : de préférence « de face », à gauche ou à
        droite du joueur, sur la même ligne (là, le couteau du joueur, lancé
        droit devant, le touche) ; sinon au-dessus ou en dessous.
        Sans place (toutes prises, ou murs autour du joueur), il fait comme
        avant : il va droit sur lui et s'arrête dès qu'il est à portée."""
        centre = pygame.Vector2(self.hitbox.center)
        if self.place is not None:
            nom, place = self.place
            # De la roche entre lui et sa place : il la contourne en suivant le
            # chemin vers le joueur. On part du centre de sa case (et pas de sa
            # position exacte) : sinon, au bord d'une case, la réponse changeait
            # d'une image à l'autre et il hésitait entre les deux sans avancer.
            depart = centre_case(case) if case is not None else centre
            if not ligne_libre(depart, place, self.cases_libres(etage)):
                return self.direction_vers_joueur(carte, joueur, case)
            point = pygame.Vector2(place)
            dx, dy = PLACES[nom]
            # « Entonnoir » : tant qu'il n'est pas sur la ligne (ou la colonne)
            # du joueur, il vise un point plus loin de lui, d'autant plus loin
            # que l'écart est grand. Il ne peut donc pas arriver à portée en
            # biais : il s'aligne d'abord, puis s'approche.
            # On grossit aussi l'écart à corriger (POIDS_ALIGNEMENT) : il s'aligne
            # AVANT d'arriver contre le joueur, au lieu d'y arriver en biais.
            if dx:      # à gauche ou à droite : sur la ligne du joueur
                ecart = abs(centre.y - joueur.hitbox.centery)
                point.x += dx * ecart
                vers_point = point - centre
                vers_point.y *= POIDS_ALIGNEMENT
            else:       # au-dessus ou en dessous : sur sa colonne
                ecart = abs(centre.x - joueur.hitbox.centerx)
                point.y += dy * ecart
                vers_point = point - centre
                vers_point.x *= POIDS_ALIGNEMENT
            if ecart <= TOLERANCE_PLACEMENT and self.joueur_a_portee(joueur):
                return pygame.Vector2(0, 0)     # en place : aligné et à portée
            if not self.pas_libre(vers_point, etage):
                # L'entonnoir le pousse contre la roche : il va droit à sa
                # place (le chemin en ligne droite vient d'être vérifié).
                return place - centre
            return vers_point
        if self.joueur_a_portee(joueur):
            return pygame.Vector2(0, 0)
        # Ceux qui volent (le dragon) vont droit sur le joueur quand rien de
        # solide ne les sépare (la lave ne compte pas : etage.vue). Avec la
        # carte des distances seule, contourner la lave coûte souvent autant
        # de pas que la traverser (les pas en diagonale comptent pour 1) : il
        # la contournait au lieu de voler par-dessus.
        if self.VOLE and ligne_libre(centre, joueur.hitbox.center, etage.vue):
            return pygame.Vector2(joueur.hitbox.center) - centre
        return self.direction_vers_joueur(carte, joueur, case)

    def pas_libre(self, direction, etage):
        """Vrai si un petit pas (un tiers de case) dans `direction` ne le fait
        pas toucher un mur."""
        pas = direction.normalize() * (TAILLE_CASE / 3)
        return self.sans_mur(self.hitbox.move(pas.x, pas.y), etage)

    def hitbox_sur(self, point):
        """Une copie de sa hitbox, posée avec son centre sur `point`."""
        zone = self.hitbox.copy()
        zone.center = point
        return zone

    def sans_mur(self, zone, etage):
        """Vrai si le rectangle `zone` ne touche aucun mur (ni la lave, pour
        ceux qui marchent). Regarder la seule case d'un point ne suffit pas :
        pour un gros monstre, le centre peut être libre et le corps dans la
        roche."""
        return not any(zone.colliderect(m) for m in etage.murs_autour(zone, lave=not self.VOLE))

    def places_autour(self, joueur, etage):
        """Les places d'où il peut frapper le joueur (PLACES) : à sa gauche et
        à sa droite, sur sa ligne ; au-dessus et en dessous, sur sa colonne.
        Juste assez près pour être à portée : les deux demi-tailles + la
        moitié de la portée de sa prochaine attaque de contact. On ne garde
        que celles où son corps tient (case de ses cases libres, corps hors
        des murs). On ne regarde PAS s'il peut y aller en ligne droite : ça
        dépend de sa position au pixel près, et sa place changeait alors
        d'une image à l'autre ; s'il y a de la roche entre eux, il la
        contourne (voir ia_contact). Renvoie une liste de (nom, point)."""
        ecart_x = (self.hitbox.width + joueur.hitbox.width) / 2 + self.portee_contact / 2
        ecart_y = (self.hitbox.height + joueur.hitbox.height) / 2 + self.portee_contact / 2
        centre_joueur = pygame.Vector2(joueur.hitbox.center)
        libres = self.cases_libres(etage)
        places = []
        for nom, (dx, dy) in PLACES.items():
            point = centre_joueur + pygame.Vector2(dx * ecart_x, dy * ecart_y)
            if case_du_point(*point) in libres and self.sans_mur(self.hitbox_sur(point), etage):
                places.append((nom, point))
        return places

    def ia_distance(self, carte, joueur, case, etage, obstacles=()):
        """IA « à distance » : il va se placer sur un « point de tir », à
        DISTANCE_TIR_MONSTRES du joueur, dans un des 8 axes de tir, et
        attend là que sa recharge finisse (attaquer() tire tout seul).

        Pourquoi un axe ? Il ne tire que dans 8 directions (DIRECTIONS_TIR) :
        à 200 px mais 20° à côté d'un axe, son tir passerait à côté. Le point
        de tir, c'est donc : centre du joueur + axe × 200 px.

        On essaie les 8 axes, du plus proche de lui au plus éloigné (il
        prend le point de tir de SON côté du joueur, pas celui d'en face).
        On garde le premier qui convient (voir point_de_tir_valable). Un
        point déjà occupé par un autre monstre (`obstacles`) ne convient pas :
        sinon, deux monstres qui visaient le même point se collaient l'un à
        l'autre et le second ne pouvait jamais tirer.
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
        # Du plus grand produit scalaire (axe le mieux aligné avec lui) au plus petit.
        axes = sorted(DIRECTIONS_TIR, key=vers_moi.dot, reverse=True)
        # La distance idéale, puis les distances de repli (* « déballe » le tuple).
        for distance in (DISTANCE_TIR_MONSTRES, *DISTANCES_TIR_REPLI):
            for axe in axes:
                point = centre_joueur + axe * distance
                if self.point_de_tir_valable(point, axe, joueur, etage, obstacles):
                    vers_point = point - centre
                    if vers_point.length() <= TOLERANCE_PLACEMENT:
                        return pygame.Vector2(0, 0)     # il y est : il ne bouge plus
                    return vers_point
        if vers_moi.length() < DISTANCE_TIR_MONSTRES:
            return self.direction_de_fuite(carte, centre_joueur, case)
        return self.direction_vers_joueur(carte, joueur, case)

    def point_de_tir_valable(self, point, axe, joueur, etage, obstacles=()):
        """Vrai si le monstre peut aller au `point` (sur une de ses cases
        libres, chemin en ligne droite libre), si aucun des `obstacles` (les
        autres monstres) n'y est déjà, et si, de là, un tir dans l'axe
        toucherait le joueur (même test que pour un vrai tir :
        trajectoire_touche, avec sa 1re attaque). Ce dernier test est le plus
        coûteux : on ne le fait que si le point est accessible."""
        libres = self.cases_libres(etage)
        if case_du_point(*point) not in libres or not ligne_libre(self.hitbox.center, point, libres):
            return False
        zone = self.hitbox_sur(point)
        if any(zone.colliderect(obstacle) for obstacle in obstacles):
            return False                    # un autre monstre y est déjà
        if not self.attaques_distance:
            # Que des attaques au sol (mage 1) : pas de trajectoire à tester,
            # il suffit de voir le joueur depuis ce point.
            return ligne_libre(point, joueur.hitbox.center, libres)
        return trajectoire_touche(point, -axe, self.attaques_distance[0], joueur, etage)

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
        absente de la carte : on prend alors, parmi celles qui l'entourent
        (rayon de 2 cases), la case de la carte la plus proche de LUI (à
        égalité, la plus proche du joueur). Il y revient en ligne droite.
        (Avant, on prenait la plus proche du joueur : près d'un coin, elle
        était souvent derrière la roche, et il poussait contre le coin sans
        fin.)
        Renvoie None si aucune n'est sur la carte.
        """
        x, y = case_du_point(*self.hitbox.center)
        if (x, y) in carte:
            return (x, y)
        autour = [(x + dx, y + dy) for dy in range(-2, 3) for dx in range(-2, 3)
                  if (x + dx, y + dy) in carte]
        centre = pygame.Vector2(self.hitbox.center)
        return min(autour, key=lambda c: (centre.distance_to(centre_case(c)), carte[c]),
                   default=None)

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

    def mesurer_distance(self, joueur):
        """Distance en ligne droite (centre à centre, px) entre lui et le joueur,
        gardée pour le volume de ses sons. (La distance de la carte des chemins
        ne convient pas : elle s'arrête à l'abandon de la poursuite, ≈ 700 px.)"""
        self.distance_joueur = pygame.Vector2(self.hitbox.center).distance_to(joueur.hitbox.center)

    def poids_son(self):
        """Nombre par lequel multiplier le volume de ses sons (réglé dans
        config.py) : un poids selon sa distance au joueur (sons.poids_distance :
        1 tout près, 0,5 au bord de la vue) × Monstre.attenuation (baissé après
        la mort du joueur)."""
        return sons.poids_distance(self.distance_joueur) * Monstre.attenuation

    def animer(self, dt, en_mouvement):
        """Fait défiler les images quand le monstre bouge ; à l'arrêt, il
        reste sur la première."""
        if not en_mouvement:
            self.premiere_image()
        elif self.image_suivante(dt, DUREE_IMAGE_ANIMATION):
            self.image_courante %= len(self.images)     # en boucle
            # Bruit de déplacement : seulement au moment où l'on ARRIVE sur
            # l'image choisie (le coup d'aile), pas à chaque image du jeu.
            if self.SON_MARCHE and self.image_courante in self.images_son_marche:
                sons.jouer(self.SON_MARCHE, self.poids_son())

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
        elif self.paralyse > 0:         # paralysé (couteau-éclair) : bleuté tant que ça dure
            image = melanger(image, COULEUR_PARALYSIE, PART_COULEUR_PARALYSIE)
        elif self.en_violet():          # renforcé par un mage (le rouge passe avant)
            image = teinter(image, COULEUR_RENFORT)
        position = image.get_rect(midbottom=(self.hitbox.centerx,
                                             self.hitbox.bottom + self.decalage_pieds))
        if self.attaque_en_cours:       # image qui déborde sous les pieds (onde du mage, os)
            position.y += round(self.attaque_en_cours.decalage_bas * self.echelle)
        surface.blit(image, position)
        if self.paralyse > 0:
            self.dessiner_eclairs_paralysie(surface, image, position)
        self.dessiner_zone_attaque(surface)     # seulement si AFFICHER_ZONES_CONTACT
        self.dessiner_barre_vie(surface)

    def dessiner_eclairs_paralysie(self, surface, image, position):
        """Petits éclairs qui crépitent sur le monstre paralysé : NB_ECLAIRS_PARALYSIE
        arcs de 6 à 12 px (dessinés comme l'arc du ricochet), qui partent de
        points tirés au hasard sur son dessin, dans des directions au hasard.
        La graine du tirage change toutes les PERIODE_ECLAIRS_PARALYSIE s : les
        éclairs sautent d'un endroit à l'autre. id(self) dans la graine : deux
        monstres paralysés en même temps n'ont pas les mêmes éclairs."""
        corps = image.get_bounding_rect(min_alpha=128).move(position.x, position.y)
        tirage = int(self.paralyse / PERIODE_ECLAIRS_PARALYSIE)
        rng = random.Random(id(self) * 1000 + tirage)
        for _ in range(NB_ECLAIRS_PARALYSIE):
            a = (rng.uniform(corps.left, corps.right), rng.uniform(corps.top, corps.bottom))
            angle = rng.uniform(0, 2 * math.pi)
            longueur = rng.uniform(6, 12)
            b = (a[0] + math.cos(angle) * longueur, a[1] + math.sin(angle) * longueur)
            dessiner_arc(surface, a, b, rng.randrange(10 ** 6), 1)

    def dessiner_barre_vie(self, surface):
        """Barre rouge au-dessus du dessin : elle perd 1 px tous les
        `pourcent` % de PV perdus (BARRE_VIE), calcul en nombres entiers. Le
        bord gauche reste fixe, la barre raccourcit par la droite. Le haut du
        dessin est hauteur_dessin px au-dessus du bas de la hitbox (les pieds)."""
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

    def decompter_lueurs(self, dt):
        """Les comptes à rebours du clignotement rouge et de la lueur violette
        descendent jusqu'à 0."""
        self.clignotement = max(0.0, self.clignotement - dt)
        self.lueur_renfort = max(0.0, self.lueur_renfort - dt)

    def en_violet(self):
        """Vrai pendant les phases violettes de la lueur de renfort (voir phase_coloree)."""
        return phase_coloree(self.lueur_renfort, DUREE_LUEUR_RENFORT, PERIODE_LUEUR_RENFORT)


def tirer_au_sort(attaques):
    """Une des `attaques`, tirée au hasard selon leurs poids ; None s'il n'y en a pas."""
    if not attaques:
        return None
    return random.choices(attaques, weights=[a.poids for a in attaques])[0]


def ligne_libre(depart, arrivee, libres, pas=TAILLE_CASE / 3):
    """Vrai si tous les points du segment depart → arrivee tombent sur une
    case de `libres` (les cases praticables). On ne teste pas le point de
    départ : en glissant le long d'un mur, le monstre est parfois sur une
    case non praticable, et il doit quand même pouvoir s'en aller. On avance
    de `pas` pixels à la fois (un tiers de case : on ne saute aucune case)."""
    depart, arrivee = pygame.Vector2(depart), pygame.Vector2(arrivee)
    nombre = max(1, int(depart.distance_to(arrivee) // pas))
    # lerp : depart.lerp(arrivee, 0.5) est le milieu du segment.
    return all(case_du_point(*depart.lerp(arrivee, i / nombre)) in libres
               for i in range(1, nombre + 1))


def attribuer_places(monstres, joueur, etage):
    """Répartit les places autour du joueur (Monstre.places_autour) entre les
    monstres au contact proches de lui (APPROCHE_FACE) : une place par
    monstre, un monstre par place. Appelée à chaque image, avant de les
    déplacer.

    Pourquoi : avant, chacun visait la place de SON côté du joueur. Ceux qui
    arrivaient du même côté visaient le même point : le deuxième se collait
    au premier et poussait sans fin, même quand l'autre côté était libre
    (la « file d'attente »).

    Méthode « gloutonne » : on range toutes les paires (monstre, place) de la
    moins chère à la plus chère, et on les accepte dans cet ordre, sauf si le
    monstre ou la place est déjà servi. Coût = distance jusqu'à la place,
    + DETOUR_PLACE_BIAIS pour au-dessus et en dessous : les places de face
    (gauche, droite) restent prioritaires ; - GARDER_PLACE pour la place
    qu'il visait déjà. Sans ce bonus, un monstre entre deux places presque
    aussi proches (ou dont le chemin frôle un coin de roche à 1 px près)
    changeait d'avis à chaque image et ne bougeait plus.
    Un monstre sans place (toutes prises) suit le chemin et frappe s'il est
    à portée, comme avant."""
    paires = []
    for monstre in monstres:
        ancienne = monstre.place[0] if monstre.place else None
        monstre.place = None
        if monstre.A_DISTANCE or not monstre.en_chasse:
            continue
        centre = pygame.Vector2(monstre.hitbox.center)
        if centre.distance_to(joueur.hitbox.center) > APPROCHE_FACE:
            continue
        for nom, point in monstre.places_autour(joueur, etage):
            cout = centre.distance_to(point)
            if PLACES[nom][1]:              # au-dessus ou en dessous
                cout += DETOUR_PLACE_BIAIS
            if nom == ancienne:
                cout -= GARDER_PLACE
            paires.append((cout, nom, point, monstre))
    # On trie sur le coût seul (key) : deux monstres ne se comparent pas.
    paires.sort(key=lambda paire: paire[0])
    servis, prises = set(), set()
    for cout, nom, point, monstre in paires:
        if monstre in servis or nom in prises:
            continue
        monstre.place = (nom, point)
        servis.add(monstre)
        prises.add(nom)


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
