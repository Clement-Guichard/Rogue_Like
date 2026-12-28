"""Classe de base de tous les monstres, et outils pour les déplacer en groupe.

Chaque espèce (slime.py, fantome.py…) est une sous-classe de Monstre qui remplit une
« fiche » d'attributs de classe (NOM, STATS…), lue par Monstre.__init__.

Vocabulaire :
  classe : rang de l'espèce, de 1 (slime, basilic) à 4 (dragon)
  type   : niveau d'un monstre dans son espèce, appelé « puissance » dans le code
           (« type » est déjà un mot de Python)

Attaques : un monstre a une attaque au contact et une attaque de loin prêtes à l'avance,
tirées au sort. Quand sa recharge est finie, il lance la première si le joueur est à
portée, sinon la seconde dès qu'elle est possible (voir attaquer).

Déplacement, selon l'attribut A_DISTANCE de l'espèce :
  ia_contact  : il poursuit le joueur et se place à côté de lui ;
  ia_distance : il reste à DISTANCE_TIR_MONSTRES du joueur, dans un de ses axes de tir.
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
                    APPROCHE_FACE, POIDS_ALIGNEMENT, DETOUR_PLACE_BIAIS, GARDER_PLACE, MARGE_MURS,
                    DUREE_IMAGE_MORT, ECHELLE_PROJECTILES, PORTEE_MONSTRES,
                    BARRE_VIE_MONSTRES, MARGE_BARRE_VIE, COULEUR_BARRE_VIE)
import sons
from entites.attaques import AttaqueContact, AttaqueZone, Variantes, coups_autour
from entites.depouille import Depouille
from entites.entite import Personnage, phase_coloree, teinter, melanger
from entites.projectile import AttaqueDistance, sprites, trajectoire_touche
from entites.ricochet import dessiner_arc
from entites.zone import SpriteAuSol
from images import agrandir, miroir
from niveau.grille import VOISINES_8, case_du_point, centre_case, prochaine_case

# Places autour du joueur où un monstre au contact vient frapper : (dx, dy) = de quel côté
PLACES = {"gauche": (-1, 0), "droite": (1, 0), "haut": (0, -1), "bas": (0, 1)}

# Les 8 directions de tir, de 45° en 45° à partir de la droite
DIRECTIONS_TIR = [pygame.Vector2(1, 0).rotate(angle) for angle in range(0, 360, 45)]


def animations_de(attaques):
    """Toutes les AttaqueContact qu'un monstre peut jouer avec ces attaques, y compris les
    variantes et les animations de lancement des projectiles et des colonnes."""
    for attaque in attaques:
        if isinstance(attaque, AttaqueContact):
            yield attaque
        elif isinstance(attaque, Variantes):
            yield from attaque.attaques
        elif attaque.lancer:
            yield attaque.lancer


def assembler_attaques(contacts, tirs):
    """Table ATTAQUES d'une espèce, {type: (attaques…)}, à partir de ses attaques au contact
    {type: AttaqueContact} et de ses tirs {type: AttaqueDistance}. Un type peut n'être que
    dans une des deux tables.

    C'est une fonction, car une compréhension écrite dans le corps d'une classe ne voit
    pas les autres attributs de cette classe."""
    return {t: ((contacts[t],) if t in contacts else ())
               + ((tirs[t],) if t in tirs else ())
            for t in sorted(contacts.keys() | tirs.keys())}


def par_type(valeur, t):
    """Valeur d'un réglage pour le type t. Un réglage est soit commun à tous les types, soit
    un dictionnaire {type: valeur}."""
    return valeur[t] if isinstance(valeur, dict) else valeur


def tirs_par_type(nom, types, nombre_sprites=1, **reglages):
    """Table TIRS d'une espèce, {type: AttaqueDistance}, pour chaque type de `types`. Les
    `reglages` sont ceux d'AttaqueDistance, communs ou propres à chaque type (voir
    par_type) :
      tirs_par_type("slime", (3, 4), portee=200, taille={3: 1, 4: 2})
      -> {3: AttaqueDistance(("slime3",), portee=200, taille=1),
          4: AttaqueDistance(("slime4",), portee=200, taille=2)}"""
    tirs = {}
    for t in types:
        valeurs = {cle: par_type(valeur, t) for cle, valeur in reglages.items()}
        tirs[t] = AttaqueDistance(sprites(f"{nom}{t}", par_type(nombre_sprites, t)), **valeurs)
    return tirs


def contacts_par_type(nom, types, image_coup, portee=PORTEE_MONSTRES, **reglages):
    """{type: AttaqueContact} pour chaque type de `types` : un seul coup, à l'image
    `image_coup`, tout autour du monstre. Les `reglages` sont ceux d'AttaqueContact,
    communs ou propres à chaque type (voir par_type)."""
    return {t: AttaqueContact(f"{nom}{t}", coups=coups_autour((image_coup,), portee),
                              **{cle: par_type(valeur, t) for cle, valeur in reglages.items()})
            for t in types}


class Monstre(Personnage):
    """Base commune à tous les monstres. Leur hitbox ne couvre que la base du corps (les
    pieds) ; l'image, plus grande, est dessinée autour."""

    # --- Fiche de l'espèce, à remplir par chaque sous-classe ---
    NOM = ""            # clé de ses images, ex. "slime"
    DUREES_MORT = None  # durée de chaque image de sa mort (None : DUREE_IMAGE_MORT pour toutes)
    CLASSE = 0          # 1 à 4, sert au tirage des apparitions
    BUTIN = True        # False : il ne laisse que de l'XP
    STATS = {}          # {type: (PV, défense, dégâts, vitesse, rythme)}
    HITBOX = (0, 0)     # (largeur, hauteur) en px du sprite
    ECHELLES = {}       # {type: échelle}
    AGRO = 0            # px de chemin en dessous desquels il poursuit le joueur
    BARRE_VIE = BARRE_VIE_MONSTRES
    TIRS = {}           # {type: AttaqueDistance}, voir tirs_par_type
    ATTAQUES = {}       # {type: (attaques…)}, voir assembler_attaques
    A_DISTANCE = False  # choisit son IA, et sa catégorie dans le tirage des apparitions
    # Sons, communs à l'espèce ou {type: Son}. Celui de la marche est joué quand l'animation
    # arrive sur l'image IMAGE_SON_MARCHE (ou sur l'une d'elles, si c'est un tuple).
    SON_MARCHE = None
    IMAGE_SON_MARCHE = 0
    SON_TOUCHE = None
    SON_MORT = None

    # --- État commun à tous les monstres de la partie ---
    difficulte = 0      # D, voir config.DIFFICULTES
    e = 0               # étages déjà franchis en mode Ascension, sinon 0
    attenuation = 1.0   # multiplie le volume de leurs sons

    def __init__(self, centre, images, puissance):
        if puissance not in self.STATS:
            raise ValueError(f"{type(self).__name__} : type {puissance} "
                             f"impossible, choisir parmi {tuple(self.STATS)}")
        self.puissance = puissance
        # Le dragon repasse par __init__ en changeant de phase : on lit donc les sons dans la
        # fiche de la classe, et non dans les attributs du type précédent.
        espece = type(self)
        self.SON_MARCHE = par_type(espece.SON_MARCHE, puissance)
        self.SON_TOUCHE = par_type(espece.SON_TOUCHE, puissance)
        # Toujours un tuple, pour n'avoir qu'un cas dans animer
        images_son = espece.IMAGE_SON_MARCHE
        self.images_son_marche = images_son if isinstance(images_son, tuple) else (images_son,)
        pv, defense, self.degats, vitesse, self.rythme = self.STATS[puissance]
        # Renforts dus à la difficulté (D) et à l'étage du mode Ascension (E)
        d, e = Monstre.difficulte, Monstre.e
        pv = max(1, pv + PV_PAR_DIFFICULTE * d + PV_PAR_ETAGE * e)
        defense += d + e // ETAGES_PAR_DEFENSE
        self.degats += d + e // ETAGES_PAR_DEGAT
        # Dégâts avant les renforts des mages, voir mage.renforcer
        self.degats_depart = self.degats
        self.echelle = self.ECHELLES[puissance]
        largeur = round(self.HITBOX[0] * self.echelle)
        hauteur = round(self.HITBOX[1] * self.echelle)
        super().__init__(centre, largeur, hauteur, vitesse, pv, defense)
        self.distance_joueur = math.inf # px, voir poids_son
        self.recharge = 0.0             # s avant sa prochaine attaque
        self.immobile = 0.0             # s pendant lesquelles il reste sur place
        self.paralyse = 0.0             # s pendant lesquelles il est figé
        self.lueur_renfort = 0.0        # s de lueur violette restantes
        self.en_chasse = False          # poursuit-il le joueur ?
        self.place = None               # (nom, point), voir attribuer_places

        # Images de marche, dans les deux sens
        self.images = self.agrandir(images[self.NOM][puissance - 1])
        self.images_gauche = miroir(self.images)
        self.vers_gauche = False
        self.premiere_image()

        # Il reste des lignes vides sous le dessin : on descend l'image d'autant pour poser
        # les pieds sur le bas de la hitbox.
        dessin = self.images[0].get_bounding_rect(min_alpha=128)
        self.decalage_pieds = self.images[0].get_height() - dessin.bottom
        # Le tir part du milieu du corps. L'écart se mesure depuis le centre de la hitbox.
        self.hauteur_tir = round(dessin.height / 2 - self.hitbox.height / 2)
        self.hauteur_dessin = dessin.height
        self.demi_corps = (dessin.width / 2, dessin.height / 2)
        self.preparer_attaques(images, puissance)

    def preparer_attaques(self, images, puissance):
        """Range les attaques de son type et prépare leurs images."""
        # De loin : projectiles, colonnes, et attaques sans projectile (regard, soutien)
        attaques = self.ATTAQUES.get(puissance, ())
        self.attaques_contact = [a for a in attaques if isinstance(a, AttaqueContact) and not a.a_distance]
        self.attaques_loin = [a for a in attaques if a not in self.attaques_contact]
        self.attaques_distance = [a for a in attaques if isinstance(a, AttaqueDistance)]
        for attaque in self.attaques_distance:
            self.equiper_tir(attaque, images)
            if isinstance(attaque.en_verticale, AttaqueDistance):
                self.equiper_tir(attaque.en_verticale, images)
        # Colonnes : agrandies comme les projectiles, quelle que soit la taille du monstre
        self.sprites_zone = {
            a: SpriteAuSol(images=tuple(agrandir(image, ECHELLE_PROJECTILES)
                                        for image in images["zones"][a.animation]),
                           sequence=a.sequence,
                           ancre=(a.centre[0] * ECHELLE_PROJECTILES,
                                  a.centre[1] * ECHELLE_PROJECTILES),
                           images_dessus=a.images_dessus)
            for a in attaques if isinstance(a, AttaqueZone)}
        # Planches (vers la droite, vers la gauche) de toutes ses animations d'attaque
        self.planches_contact = {}
        for anim in animations_de(attaques):
            if anim.animation is None:
                self.planches_contact[anim] = (self.images, self.images_gauche)
            else:
                self.planches_contact[anim] = self.deux_sens(images["contacts"][anim.animation])
        self.tir_charge = None          # (projectile, direction) pendant une animation de lancement
        # Ses prochaines attaques, tirées au sort à l'avance
        self.prochain_contact = self.choisir_contact()
        self.prochaine_loin = self.choisir_loin()

    def recevoir_degats(self, degats, source=None):
        """Comme pour tout Personnage, puis il reste un instant sur place et clignote en
        rouge. max() : une immobilisation plus longue déjà en cours est gardée."""
        super().recevoir_degats(degats, source)
        self.immobile = max(self.immobile, IMMOBILISATION_TOUCHE)
        self.clignotement = DUREE_CLIGNOTEMENT
        if self.SON_TOUCHE:
            sons.jouer(self.SON_TOUCHE, self.poids_son())

    def mourir(self, images):
        """Joue son bruitage de mort et renvoie sa dépouille, posée là où il est. Sans
        planche de mort, la dépouille est finie tout de suite."""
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
        """La planche agrandie à son échelle : (vers la droite, vers la gauche)."""
        droite = self.agrandir(planche)
        return droite, miroir(droite)

    def vers(self, cible):
        """Vecteur qui va du centre du monstre au centre de la `cible`."""
        return pygame.Vector2(cible.hitbox.center) - pygame.Vector2(self.hitbox.center)

    def paralyser(self, duree):
        """Le fige pendant `duree` s : ni déplacement, ni attaque, ni animation. Il peut
        toujours prendre des coups."""
        self.paralyse = max(self.paralyse, duree)

    def bloquer(self, duree):
        """Le garde sur place pendant une attaque de loin qui dure `duree` s ; sa recharge ne
        commence qu'ensuite."""
        self.immobile = duree
        self.recharge = duree + self.rythme

    # --- Attaques ---

    def attaquer(self, joueur, etage):
        """Lance une attaque si sa recharge, commune à toutes, est finie : celle au contact
        si le joueur est à portée, sinon celle de loin dès qu'elle est possible.

        Chacune a été tirée au sort à l'avance. En choisissant au dernier moment parmi
        celles qui sont possibles, les plus faciles à lancer (grande portée, colonnes)
        sortiraient presque toujours, quels que soient leurs poids."""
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
        """Tire au sort sa prochaine attaque de loin, ou None s'il n'en a pas."""
        return tirer_au_sort(self.attaques_loin)

    def lancer_loin(self, attaque, joueur, etage):
        """Lance l'attaque de loin `attaque` si elle est possible, et renvoie True dans ce
        cas. Le joueur doit être :
          - pour un projectile, dans un axe de tir (il part après l'animation de lancement,
            s'il y en a une) ;
          - pour une colonne, à portée et visible ;
          - pour des Variantes, dans la zone de l'une d'elles ;
          - pour une attaque sans projectile, à portée."""
        if isinstance(attaque, AttaqueDistance):
            direction = self.direction_de_tir(joueur, etage, attaque)
            if direction is None:
                return False
            # Tir vertical remplacé par une colonne (la grande traînée du dragon)
            if (isinstance(attaque.en_verticale, AttaqueZone)
                    and abs(direction.x) < 0.1):
                return self.lancer_loin(attaque.en_verticale, joueur, etage)
            if attaque.lancer:
                self.commencer_contact(attaque.lancer, joueur)
                self.tir_charge = (attaque, direction)
                self.temps_charge = 0.0
                self.vise = attaque.visee is None   # faux : il visera encore une fois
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
        """La variante dont la zone contient le joueur, s'il n'y a pas de mur entre eux ;
        sinon None."""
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
        """Lance le projectile, ou celui qui le remplace à la verticale (en_verticale)."""
        if isinstance(attaque.en_verticale, AttaqueDistance) and abs(direction.x) < 0.1:
            attaque = attaque.en_verticale
        self.tirer(direction, etage, attaque)
        self.immobile = attaque.immobilisation

    def zone_possible(self, joueur, etage, attaque):
        """Vrai si le joueur est à portée de la colonne et qu'aucun mur ne les sépare. La lave
        ne le cache pas."""
        centre = pygame.Vector2(self.hitbox.center)
        return (centre.distance_to(joueur.hitbox.center) <= attaque.portee
                and ligne_libre(self.hitbox.center, joueur.hitbox.center, etage.vue))

    def poser_zone(self, attaque, etage):
        """Demande à l'étage de faire sortir les colonnes sous le joueur, et reste sur place
        jusqu'à la fin de la dernière."""
        degats = attaque.degats + self.degats
        duree = etage.atk_en_un_point(self.sprites_zone[attaque], degats, attaque.moment,
                                      attaque.rayons, attaque.repetitions, source=self,
                                      son=attaque.son,
                                      quand_touche=attaque.quand_touche)
        if attaque.lancer and etage.joueur:
            self.commencer_contact(attaque.lancer, etage.joueur)
        self.bloquer(duree)
        self.immobile = max(attaque.immobilisation, duree)

    def viser_charge(self, joueur, etage):
        """Dernière visée pendant l'animation de lancement. Si aucune direction ne touche le
        joueur, il prend quand même la mieux alignée avec lui : le tir part, mais peut le
        manquer."""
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
        """Tire au sort sa prochaine attaque au contact, ou None s'il n'en a pas."""
        if len(self.attaques_contact) == 1:
            return self.attaques_contact[0]
        return tirer_au_sort(self.attaques_contact)

    @property
    def portee_contact(self):
        """Portée de sa prochaine attaque au contact, à laquelle il s'arrête (0 sans attaque)."""
        return self.prochain_contact.distance_lancement if self.prochain_contact else 0

    def commencer_contact(self, attaque, joueur):
        """Se tourne vers le joueur et commence une attaque ou une animation sans coup."""
        self.vers_gauche = joueur.hitbox.centerx < self.hitbox.centerx
        self.commencer_attaque(attaque)

    def avancer_contact(self, dt, joueur, etage):
        """Fait avancer l'attaque en cours. Pour un tir avec animation de lancement, il vise une
        dernière fois au moment prévu, puis le projectile part à la fin."""
        attaque = self.attaque_en_cours
        charge = self.tir_charge and attaque is self.tir_charge[0].lancer
        if charge:
            self.temps_charge += dt
            if not self.vise and self.temps_charge >= self.tir_charge[0].visee:
                self.viser_charge(joueur, etage)
        cibles = etage.monstres if attaque.cibles == "allies" else [joueur]
        if self.avancer_attaque(dt, etage, cibles) and charge:
            tir, direction = self.tir_charge
            self.tir_charge = None
            self.tirer_projectile(tir, direction, etage)

    def nombre_images(self, attaque):
        """Nombre d'images de la planche d'une de ses attaques."""
        return len(self.planches_contact[attaque][0])

    def joueur_a_portee(self, joueur, portee=None):
        """Vrai si l'écart entre les deux hitbox est d'au plus `portee` px (par défaut, la
        portée de sa prochaine attaque au contact)."""
        if portee is None:
            portee = self.portee_contact
        zone = self.hitbox.inflate(2 * portee, 2 * portee)
        return zone.colliderect(joueur.hitbox)

    def ecart_avec(self, joueur):
        """Écart en px entre les deux hitbox, sur l'axe où il est le plus grand (0 si elles se
        touchent)."""
        a, b = self.hitbox, joueur.hitbox
        ecart_x = max(0, b.left - a.right, a.left - b.right)
        ecart_y = max(0, b.top - a.bottom, a.top - b.bottom)
        return max(ecart_x, ecart_y)

    def direction_de_tir(self, joueur, etage, attaque):
        """Direction dans laquelle tirer sur le joueur, ou None si c'est impossible : joueur
        trop près, trop loin, hors des axes ou derrière un mur.

        On prend, parmi les 8 directions, la mieux alignée avec le joueur (le plus grand
        produit scalaire), puis on simule le tir. Il ne tire pas dans son dos : un monstre
        qui recule doit d'abord se retourner."""
        if self.ecart_avec(joueur) < ECART_MIN_TIR:
            return None
        vers_joueur = self.vers(joueur)
        if vers_joueur.length() > attaque.portee + joueur.hitbox.width:
            return None             # inutile de simuler le tir
        direction = max(DIRECTIONS_TIR, key=vers_joueur.dot)
        if self.dans_son_dos(direction):
            return None
        if trajectoire_touche(self.hitbox.center, direction, attaque, joueur, etage):
            return direction
        return None

    def dans_son_dos(self, direction):
        """Vrai si `direction` part du côté opposé à celui où il regarde. On compare à 0,1 et
        non à 0, car rotate() laisse des arrondis."""
        if self.vers_gauche:
            return direction.x > 0.1
        return direction.x < -0.1

    # --- Comportement commun ---

    @property
    def gabarit(self):
        """(rx, ry) : nombre de cases à garder libres de chaque côté de la sienne pour que sa
        hitbox ne touche pas la bande de collision des murs. Recalculé à chaque lecture, car
        la hitbox du dragon grandit en phase 2."""
        def cases(demi):
            return max(1, math.ceil((demi + MARGE_MURS - TAILLE_CASE // 2) / TAILLE_CASE))
        return cases(self.hitbox.width / 2), cases(self.hitbox.height / 2)

    def cases_libres(self, etage):
        """Cases où il peut aller : celles où son corps tient ou, s'il vole, celles où la lave
        compte comme du sol."""
        return etage.vue if self.VOLE else etage.praticables_pour(self.gabarit)

    def mettre_a_jour(self, dt, etage, carte, joueur, obstacles=(), attaques=True):
        """Une image de jeu : décider s'il poursuit le joueur, se déplacer, s'animer, attaquer.
        obstacles : hitbox du joueur et des autres monstres, qu'il ne traverse pas.
        attaques=False : il finit son attaque en cours, mais n'en commence pas d'autre."""
        # Paralysé : seuls les comptes à rebours avancent.
        if self.paralyse > 0:
            self.paralyse = max(0.0, self.paralyse - dt)
            self.decompter_lueurs(dt)
            return
        self.mesurer_distance(joueur)
        case = self.case_sur_carte(carte)
        self.detecter(carte.get(case))

        self.recharge = max(0.0, self.recharge - dt)
        self.immobile = max(0.0, self.immobile - dt)
        self.decompter_lueurs(dt)

        # Il reste sur place pendant une attaque.
        if self.attaque_en_cours:
            self.avancer_contact(dt, joueur, etage)
            return

        # Chaque IA renvoie une direction ; un vecteur nul le laisse sur place.
        direction = pygame.Vector2(0, 0)
        facteur = 1.0
        if self.en_chasse and self.immobile == 0:
            if self.A_DISTANCE:
                direction = self.ia_distance(carte, joueur, case, etage, obstacles)
                # Il recule moins vite qu'il n'avance, pour qu'on puisse le rattraper. Le
                # produit scalaire est négatif quand il s'éloigne du joueur.
                if direction.dot(self.vers(joueur)) < 0:
                    facteur = FACTEUR_VITESSE_RECUL
            else:
                direction = self.ia_contact(carte, joueur, case, etage)
        self.deplacer(direction, dt, etage, obstacles, facteur)

        # Il regarde où il va, ou vers le joueur s'il s'est arrêté de lui-même pour tirer.
        # S'il est immobilisé, il garde son sens : un monstre qui fuit se retournerait sinon
        # à chaque coup reçu.
        if (direction.length_squared() == 0 and self.A_DISTANCE and self.en_chasse
                and self.immobile == 0):
            direction = pygame.Vector2(joueur.hitbox.centerx - self.hitbox.centerx, 0)
        if direction.x < -0.1:
            self.vers_gauche = True
        elif direction.x > 0.1:
            self.vers_gauche = False

        # Il s'anime pendant toute la poursuite, même arrêté, pour ne pas avoir l'air figé.
        self.animer(dt, en_mouvement=self.en_chasse or self.immobile > 0)
        if attaques:
            self.attaquer(joueur, etage)

    def detecter(self, distance):
        """Commence ou abandonne la poursuite selon `distance` (en pas sur la carte, None =
        trop loin). Les deux seuils sont différents, sinon un joueur à la limite le ferait
        hésiter sans arrêt."""
        if distance is None:
            self.en_chasse = False
        elif distance * TAILLE_CASE <= self.AGRO:
            self.en_chasse = True
        elif distance * TAILLE_CASE > self.AGRO + MARGE_ABANDON:
            self.en_chasse = False

    # --- Les deux IA de déplacement ---

    def ia_contact(self, carte, joueur, case, etage):
        """Il suit le chemin vers le joueur. Une fois près de lui, il va à la place qu'on lui
        a donnée (voir attribuer_places), de préférence à sa gauche ou à sa droite, sur sa
        ligne. Sans place, il va droit sur lui et s'arrête dès qu'il est à portée."""
        centre = pygame.Vector2(self.hitbox.center)
        if self.place is not None:
            nom, place = self.place
            # S'il y a de la roche entre lui et sa place, il la contourne par le chemin. On
            # part du centre de sa case : avec sa position exacte, la réponse pourrait
            # changer à chaque image et il hésiterait.
            depart = centre_case(case) if case is not None else centre
            if not ligne_libre(depart, place, self.cases_libres(etage)):
                return self.direction_vers_joueur(carte, joueur, case)
            point = pygame.Vector2(place)
            dx, dy = PLACES[nom]
            # Pour s'aligner avec le joueur avant d'arriver contre lui, il vise un point
            # d'autant plus éloigné que son écart est grand, et corrige cet écart en priorité.
            if dx:      # à gauche ou à droite
                ecart = abs(centre.y - joueur.hitbox.centery)
                point.x += dx * ecart
                vers_point = point - centre
                vers_point.y *= POIDS_ALIGNEMENT
            else:       # au-dessus ou en dessous
                ecart = abs(centre.x - joueur.hitbox.centerx)
                point.y += dy * ecart
                vers_point = point - centre
                vers_point.x *= POIDS_ALIGNEMENT
            if ecart <= TOLERANCE_PLACEMENT and self.joueur_a_portee(joueur):
                return pygame.Vector2(0, 0)
            if not self.pas_libre(vers_point, etage):
                # Cette trajectoire le pousse contre la roche : il va droit à sa place.
                return place - centre
            return vers_point
        if self.joueur_a_portee(joueur):
            return pygame.Vector2(0, 0)
        # S'il vole, il va droit sur le joueur par-dessus la lave, que le chemin contournerait.
        if self.VOLE and ligne_libre(centre, joueur.hitbox.center, etage.vue):
            return pygame.Vector2(joueur.hitbox.center) - centre
        return self.direction_vers_joueur(carte, joueur, case)

    def pas_libre(self, direction, etage):
        """Vrai si un petit pas dans `direction` ne lui fait pas toucher un mur."""
        pas = direction.normalize() * (TAILLE_CASE / 3)
        return self.sans_mur(self.hitbox.move(pas.x, pas.y), etage)

    def hitbox_sur(self, point):
        """Une copie de sa hitbox, centrée sur `point`."""
        zone = self.hitbox.copy()
        zone.center = point
        return zone

    def sans_mur(self, zone, etage):
        """Vrai si le rectangle `zone` ne touche aucun mur (ni la lave, s'il ne vole pas)."""
        return not any(zone.colliderect(m) for m in etage.murs_autour(zone, lave=not self.VOLE))

    def places_autour(self, joueur, etage):
        """Les places (nom, point) d'où il peut frapper le joueur et où son corps tient.

        On ne vérifie pas ici s'il peut y aller en ligne droite : cela dépend de sa position
        au pixel près, et il changerait de place à chaque image."""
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
        """Il se place sur un « point de tir » : à DISTANCE_TIR_MONSTRES du joueur, dans l'un
        des 8 axes, car il ne tire que dans ces directions.

        On essaie les axes du plus proche de lui au plus éloigné, et on garde le premier point
        valable (voir point_de_tir_valable), en se rapprochant du joueur s'il n'y en a aucun
        (DISTANCES_TIR_REPLI). Si rien ne convient, il recule s'il est trop près, sinon il
        suit le chemin vers le joueur jusqu'à trouver un point de tir."""
        centre = pygame.Vector2(self.hitbox.center)
        centre_joueur = pygame.Vector2(joueur.hitbox.center)
        vers_moi = centre - centre_joueur       # du joueur vers le monstre
        axes = sorted(DIRECTIONS_TIR, key=vers_moi.dot, reverse=True)
        for distance in (DISTANCE_TIR_MONSTRES, *DISTANCES_TIR_REPLI):
            for axe in axes:
                point = centre_joueur + axe * distance
                if self.point_de_tir_valable(point, axe, joueur, etage, obstacles):
                    vers_point = point - centre
                    if vers_point.length() <= TOLERANCE_PLACEMENT:
                        return pygame.Vector2(0, 0)
                    return vers_point
        if vers_moi.length() < DISTANCE_TIR_MONSTRES:
            return self.direction_de_fuite(carte, centre_joueur, case)
        return self.direction_vers_joueur(carte, joueur, case)

    def point_de_tir_valable(self, point, axe, joueur, etage, obstacles=()):
        """Vrai s'il peut aller au `point` en ligne droite, si aucun autre monstre n'y est, et
        si un tir dans l'axe toucherait le joueur. Ce dernier test est le plus coûteux : il
        est fait en dernier."""
        libres = self.cases_libres(etage)
        if case_du_point(*point) not in libres or not ligne_libre(self.hitbox.center, point, libres):
            return False
        zone = self.hitbox_sur(point)
        if any(zone.colliderect(obstacle) for obstacle in obstacles):
            return False
        if not self.attaques_distance:
            # Il n'a que des attaques au sol : il suffit de voir le joueur.
            return ligne_libre(point, joueur.hitbox.center, libres)
        return trajectoire_touche(point, -axe, self.attaques_distance[0], joueur, etage)

    def direction_de_fuite(self, carte, centre_joueur, case):
        """Direction de la case voisine la plus éloignée du joueur. S'il est acculé, il reste
        sur place."""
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
        """Sa case sur la carte des distances, ou None.

        En glissant le long d'un mur, il peut être sur une case trop proche de la roche, absente
        de la carte. On prend alors la plus proche de lui (à égalité, du joueur) parmi celles
        qui l'entourent, et il y revient en ligne droite."""
        x, y = case_du_point(*self.hitbox.center)
        if (x, y) in carte:
            return (x, y)
        autour = [(x + dx, y + dy) for dy in range(-2, 3) for dx in range(-2, 3)
                  if (x + dx, y + dy) in carte]
        centre = pygame.Vector2(self.hitbox.center)
        return min(autour, key=lambda c: (centre.distance_to(centre_case(c)), carte[c]),
                   default=None)

    def direction_vers_joueur(self, carte, joueur, case):
        """Direction de la case voisine la plus proche du joueur, d'après la carte. Tout près
        de lui, il va droit sur lui."""
        centre = pygame.Vector2(self.hitbox.center)
        if case != case_du_point(*centre):
            # Il s'est écarté de la carte (voir case_sur_carte) : il y revient.
            return pygame.Vector2(centre_case(case)) - centre
        if carte[case] <= 1:
            return pygame.Vector2(joueur.hitbox.center) - centre
        suivante = prochaine_case(carte, case)
        if suivante is None:
            return pygame.Vector2(0, 0)
        return pygame.Vector2(centre_case(suivante)) - centre

    def mesurer_distance(self, joueur):
        """Retient sa distance au joueur en ligne droite, pour le volume de ses sons."""
        self.distance_joueur = pygame.Vector2(self.hitbox.center).distance_to(joueur.hitbox.center)

    def poids_son(self):
        """Multiplicateur du volume de ses sons, selon sa distance au joueur."""
        return sons.poids_distance(self.distance_joueur) * Monstre.attenuation

    def animer(self, dt, en_mouvement):
        """Fait défiler les images de marche, en boucle ; à l'arrêt, il reste sur la première."""
        if not en_mouvement:
            self.premiere_image()
        elif self.image_suivante(dt, DUREE_IMAGE_ANIMATION):
            self.image_courante %= len(self.images)
            if self.SON_MARCHE and self.image_courante in self.images_son_marche:
                sons.jouer(self.SON_MARCHE, self.poids_son())

    def dessiner(self, surface):
        """Dessine l'image de sa marche ou de son attaque, les pieds sur le bas de sa hitbox,
        avec les effets en cours (coup reçu, paralysie, renfort)."""
        if self.attaque_en_cours:
            droite, gauche = self.planches_contact[self.attaque_en_cours]
        else:
            droite, gauche = self.images, self.images_gauche
        images = gauche if self.vers_gauche else droite
        image = images[self.image_courante]
        if self.en_rouge():
            image = teinter(image, COULEUR_TOUCHE)
        elif self.paralyse > 0:
            image = melanger(image, COULEUR_PARALYSIE, PART_COULEUR_PARALYSIE)
        elif self.en_violet():
            image = teinter(image, COULEUR_RENFORT)
        position = image.get_rect(midbottom=(self.hitbox.centerx,
                                             self.hitbox.bottom + self.decalage_pieds))
        if self.attaque_en_cours:
            position.y += round(self.attaque_en_cours.decalage_bas * self.echelle)
        surface.blit(image, position)
        if self.paralyse > 0:
            self.dessiner_eclairs_paralysie(surface, image, position)
        self.dessiner_barre_vie(surface)

    def dessiner_eclairs_paralysie(self, surface, image, position):
        """De petits arcs électriques, placés au hasard sur le dessin du monstre paralysé. La
        graine change toutes les PERIODE_ECLAIRS_PARALYSIE s, et dépend du monstre."""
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
        """Barre de vie au-dessus du dessin, qui raccourcit par la droite de 1 px tous les
        `pourcent` % de PV perdus."""
        longueur, epaisseur, pourcent = self.BARRE_VIE
        perdus = (self.pv_max - self.pv) * 100 // (self.pv_max * pourcent)
        reste = max(0, longueur - perdus)
        if reste == 0:
            return
        gauche = round(self.hitbox.centerx - longueur / 2)
        haut = round(self.hitbox.bottom - self.hauteur_dessin - MARGE_BARRE_VIE - epaisseur)
        pygame.draw.rect(surface, COULEUR_BARRE_VIE, (gauche, haut, reste, epaisseur))

    def briller_renfort(self):
        """Il vient d'être renforcé par un mage : il clignote en violet."""
        self.lueur_renfort = DUREE_LUEUR_RENFORT

    def decompter_lueurs(self, dt):
        """Comptes à rebours du clignotement rouge et de la lueur violette."""
        self.clignotement = max(0.0, self.clignotement - dt)
        self.lueur_renfort = max(0.0, self.lueur_renfort - dt)

    def en_violet(self):
        """Vrai pendant les phases violettes de la lueur de renfort."""
        return phase_coloree(self.lueur_renfort, DUREE_LUEUR_RENFORT, PERIODE_LUEUR_RENFORT)


def tirer_au_sort(attaques):
    """Une des `attaques`, tirée au hasard selon leurs poids, ou None s'il n'y en a pas."""
    if not attaques:
        return None
    return random.choices(attaques, weights=[a.poids for a in attaques])[0]


def ligne_libre(depart, arrivee, libres, pas=TAILLE_CASE / 3):
    """Vrai si tous les points du segment de `depart` à `arrivee`, testés tous les `pas` px,
    sont sur une case de `libres`. Le départ n'est pas testé : en glissant le long d'un mur,
    un monstre peut être sur une case non praticable, et doit pouvoir s'en aller."""
    depart, arrivee = pygame.Vector2(depart), pygame.Vector2(arrivee)
    nombre = max(1, int(depart.distance_to(arrivee) // pas))
    return all(case_du_point(*depart.lerp(arrivee, i / nombre)) in libres
               for i in range(1, nombre + 1))


def attribuer_places(monstres, joueur, etage):
    """Répartit les places autour du joueur entre les monstres au contact proches de lui :
    une place par monstre, un monstre par place. Sans cela, ceux qui arrivent du même côté
    se pousseraient sans fin. Appelée à chaque image, avant de les déplacer.

    Méthode gloutonne : les paires (monstre, place) sont acceptées de la moins à la plus
    coûteuse. Le coût est la distance à parcourir, augmentée pour les places au-dessus et en
    dessous, et réduite pour la place déjà visée, pour qu'un monstre n'hésite pas entre deux
    places presque aussi proches."""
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
    # Tri sur le coût seul, car les monstres ne se comparent pas
    paires.sort(key=lambda paire: paire[0])
    servis, prises = set(), set()
    for cout, nom, point, monstre in paires:
        if monstre in servis or nom in prises:
            continue
        monstre.place = (nom, point)
        servis.add(monstre)
        prises.add(nom)


def separer_monstres(monstres, etage):
    """Écarte les monstres superposés (apparus collés, par exemple), chacun de la moitié du
    chevauchement, sur l'axe où il est le plus petit."""
    for i, a in enumerate(monstres):
        for b in monstres[i + 1:]:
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
            # bouger() respecte les murs.
            a.bouger(-poussee, etage)
            b.bouger(poussee, etage)
