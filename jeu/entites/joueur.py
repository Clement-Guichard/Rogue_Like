"""Le joueur : un chevalier piloté au clavier et à la souris (voir commandes.py).

Un appui court lance le coup d'épée ou un couteau, un appui long l'attaque spéciale
choisie : une technique au contact (techniques.py) ou un tir spécial (tirs_speciaux.py).
Il peut aussi se protéger derrière son bouclier, esquiver, courir et boire des potions.

Son image dépend de ce qu'il fait et du sens où il regarde : on choisit une planche (voir
images.py), puis l'image courante dans cette planche.
"""

import math

import pygame

from config import (SOIN_POTIONS, MANA_POTIONS, TAILLES_POTIONS, RESERVE_POTIONS_MAX, HITBOX_JOUEUR,
                    ECHELLE_JOUEUR, VITESSE_JOUEUR, PV_JOUEUR, PM_JOUEUR, XP_MAX,
                    XP_ARMURE_ANTHRACITE, XP_ARMURE_DOREE, DEGATS_BASE_JOUEUR, XP_PAR_DEGAT,
                    DEFENSE_BASE_JOUEUR, DEFENSE_PAR_ARMURE, DUREE_APPUI_LONG, TECHNIQUE_DE_DEPART, TIR_DE_DEPART,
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
import commandes
import sons
from entites.techniques import EPEE, TECHNIQUES, REPERES_TECHNIQUES
from entites.tirs_speciaux import TIRS_SPECIAUX_PAR_ARMURE
from entites.depouille import Depouille
from entites.brulure import dessiner_flammes, force_flammes
from entites.entite import Personnage, teinter, melanger
from entites.projectile import AttaqueDistance, sprites
from images import ARMURES, cle_armure

# Le couteau lancé : une fiche par armure, où seules les images changent
COUTEAU_PAR_ARMURE = {armure: AttaqueDistance(sprites("couteau" + cle_armure(armure)), portee=PORTEE_COUTEAU,
                                              degats=DEGATS_COUTEAU, agrandissement_hitbox=HITBOX_COUTEAU,
                                              son=SON_COUTEAU)
                      for armure in ARMURES}
# Les armures, dans l'ordre où il les gagne
ORDRE_ARMURES = ("normale", "anthracite", "doree")
# Action de déplacement -> direction (x, y) ; y descend
DIRECTIONS = {"droite": (1, 0), "gauche": (-1, 0), "bas": (0, 1), "haut": (0, -1)}
# Attaques spéciales, dans l'ordre où la molette les fait défiler
ORDRE_TECHNIQUES = ("lame", "tourbillon", "ruee", "eclairs")
ORDRE_TIRS = ("comete", "eclair", "eventail", "couronne")
# Actions impossibles pendant la pétrification (les potions ont leur propre test)
ACTIONS_BLOQUEES_PETRIFIE = ("epee", "couteau", "bouclier", *DIRECTIONS)
# Sens du regard -> direction
REGARD = {"droite": (1, 0), "gauche": (-1, 0), "face": (0, 1), "dos": (0, -1)}


def voisine(ordre, choix, sens):
    """L'élément de `ordre` juste après `choix` (sens = 1) ou juste avant (sens = -1), sans
    dépasser les bouts."""
    i = ordre.index(choix) + sens
    return ordre[max(0, min(len(ordre) - 1, i))]


def ancrage(planche):
    """Décalage (dx, dy) à appliquer aux images d'une planche pour poser le chevalier sur sa
    hitbox.

    dx : le casque est centré au-dessus de la hitbox. D'une planche à l'autre, c'est la
         partie du corps qui bouge le moins : le chevalier ne saute pas de côté quand il
         change d'animation. On le mesure sur les premières lignes du dessin.
    dy : lignes vides sous le dessin le plus bas de toute la planche, pour qu'un pied levé
         ne fasse pas sauter le personnage."""
    image = planche[0]
    dessin = image.get_bounding_rect(min_alpha=128)
    hauteur = round(HAUTEUR_CASQUE * ECHELLE_JOUEUR)
    haut = image.subsurface((0, dessin.top, image.get_width(), hauteur))
    casque = haut.get_bounding_rect(min_alpha=128)
    bas = max(im.get_bounding_rect(min_alpha=128).bottom for im in planche)
    return image.get_width() / 2 - casque.centerx, image.get_height() - bas


def ancrage_technique(nom, planche):
    """Décalage des planches de techniques ("lame_droite"…). Leurs effets débordent du
    chevalier : on utilise donc sa position mesurée dans REPERES_TECHNIQUES. Vers la
    gauche (miroir), dx change de signe."""
    repere = REPERES_TECHNIQUES[nom_technique(nom)]
    x, y = (v * ECHELLE_JOUEUR for v in repere)
    image = planche[0]
    dx = image.get_width() / 2 - x
    return (-dx if nom.endswith("_gauche") else dx), image.get_height() - y


def nom_technique(nom):
    """Nom d'une planche sans son côté : "ruee_gauche" -> "ruee"."""
    return nom.rsplit("_", 1)[0]


def ancrage_esquive(nom, planche, planches):
    """Décalage des planches d'esquive, dont les effets débordent aussi du chevalier. Chaque
    image est celle de la marche, posée au milieu d'une case plus grande : on reprend
    l'ancrage de la marche, et on descend l'image de la marge du bas."""
    marche = planches["droite"]
    dx, dy = ancrage(marche)
    marge_bas = (planche[0].get_height() - marche[0].get_height()) // 2
    return (-dx if nom.startswith("esquive_gauche") else dx), dy + marge_bas


def ancrage_planche(nom, planche, planches):
    """Décalage d'une planche, selon sa famille."""
    if nom.startswith("esquive"):
        return ancrage_esquive(nom, planche, planches)
    if nom_technique(nom) in REPERES_TECHNIQUES:
        return ancrage_technique(nom, planche)
    return ancrage(planche)


class Joueur(Personnage):
    MARCHE_DANS_LAVE = True

    def __init__(self, centre, images, xp_illimitee=False):
        """xp_illimitee : True en mode Ascension. L'XP n'a plus de maximum, mais l'armure et les
        dégâts ne progressent plus après XP_MAX."""
        self.xp_illimitee = xp_illimitee
        largeur, hauteur = HITBOX_JOUEUR
        super().__init__(centre, largeur, hauteur, VITESSE_JOUEUR, PV_JOUEUR, DEFENSE_BASE_JOUEUR)
        # {armure: {nom de planche: images}}, voir la propriété planches
        self.armures = images["joueur"]
        # Décalage de chaque planche, calculé une fois pour toutes
        self.ancrages = {armure: {nom: ancrage_planche(nom, planche, planches)
                                  for nom, planche in planches.items()}
                         for armure, planches in self.armures.items()}
        self.xp = 0
        # Changement d'armure : l'armure affichée suit celle que donne l'XP avec un temps de
        # retard, celui de l'explosion de lumière (voir avancer_transition).
        self.explosions = images["explosions_armure"]
        self.armure_affichee = self.armure
        self.transition = None              # armure vers laquelle il passe, ou None
        self.temps_transition = 0.0
        # sens : "droite", "gauche", "face" ou "dos", pour la marche.
        # vers_gauche : son côté, pour ce qui n'a que deux versions (attaques, bouclier). De
        # face ou de dos, il garde le côté qu'il avait.
        self.sens = "droite"
        self.vers_gauche = False
        self.en_lancer = False              # lancer de couteau en cours ?
        self.tir_special = None             # tir spécial en cours de lancement, ou None
        self.tir_parti = False              # ses projectiles sont-ils partis ?
        self.protege = False                # derrière son bouclier ?
        # Attaques spéciales choisies, une par catégorie
        self.technique_choisie = TECHNIQUE_DE_DEPART
        self.tir_choisi = TIR_DE_DEPART
        # Catégorie que la molette fait défiler, et moment de son dernier cran
        self.categorie = "contact"
        self.derniere_molette = None
        # Appui en cours sur chaque touche d'attaque : sa durée, et si l'action courte et
        # l'action longue ont déjà été traitées (voir lire_attaques)
        self.appuis = {action: {"duree": 0.0, "court": False, "long": False}
                       for action in ("epee", "couteau")}
        self.petrifie = 0.0                 # s de pétrification restantes
        # Brûlure : pertes de PV à venir, et s avant la prochaine
        self.coups_brulure = 0
        self.attente_brulure = 0.0
        self.attente_lave = 0.0             # s avant la prochaine perte due à la lave
        self.dans_lave = False
        self.attente_cri = 0.0              # s avant de pouvoir crier à nouveau
        self.attente_impossible = 0.0       # s avant de rejouer le son « impossible »
        # Soin en cours de chaque sorte, ou None : {"total": points à rendre, "donne": points
        # déjà rendus, "temps": s depuis le début, "canal": canal de son bruitage}
        self.soins = {"vie": None, "mana": None}
        self.images_pierre = {}             # voir en_pierre
        self.premiere_image()
        self.esquive = None                 # (nom de la planche, direction, distance), ou None
        self.temps_marche = 0.0             # s de marche continue, pour la course
        self.marchait = False               # marchait-il à l'image précédente ?
        # Double appui (voir lire_double_appui)
        self.recharge = 0.0                 # s avant de pouvoir esquiver à nouveau
        self.horloge = 0.0                  # s depuis le début
        self.directions_avant = set()          # directions enfoncées à l'image précédente
        self.premiers_appuis = {}           # direction -> (moment, vers_gauche) du 1er appui
        self.appui_en_attente = None        # (double appui, moment) pas encore utilisé

        self.couteaux = COUTEAUX_DEPART
        self.pm_max = PM_JOUEUR
        self.pm = self.pm_max
        self.reserve = {"vie": [], "mana": []}      # tailles rangées, de la plus petite à la plus grande
        for attaque in COUTEAU_PAR_ARMURE.values():
            self.equiper_tir(attaque, images)
        for tirs in TIRS_SPECIAUX_PAR_ARMURE.values():
            for tir in tirs.values():
                self.equiper_tir(tir.projectile, images)
        # Ses tirs partent du milieu du corps, et apparaissent en sortant du dessin.
        dessin = self.planches["droite"][0].get_bounding_rect(min_alpha=128)
        self.hauteur_tir = dessin.height // 2
        self.demi_corps = (dessin.width / 2, dessin.height / 2)

    def recevoir_degats(self, degats, source=None):
        """Le bouclier arrête les coups qui viennent d'en face. Pendant une technique au
        contact, la perte de PV est réduite."""
        if self.bouclier_arrete(source):
            sons.jouer(SON_PARADE)
            return
        if ESQUIVE_INVINCIBLE and self.esquive:
            return
        if self.attaque_en_cours in TECHNIQUES.values():
            # ceil : la perte réduite est arrondie au-dessus, donc jamais nulle.
            perte = max(1, degats - self.defense)
            self.pv = max(0, self.pv - math.ceil(perte * FACTEUR_DEGATS_TECHNIQUE))
        else:
            super().recevoir_degats(degats, source)
        self.reagir_au_coup()

    def reagir_au_coup(self):
        """Réaction à toute perte de PV : il clignote en rouge et crie, au plus une fois
        toutes les ECART_CRIS_TOUCHE s."""
        self.clignotement = DUREE_CLIGNOTEMENT
        if self.attente_cri <= 0:
            sons.jouer(SON_TOUCHE)
            self.attente_cri = ECART_CRIS_TOUCHE

    def bouclier_arrete(self, source):
        """Vrai si son bouclier arrête un coup venu de `source` : il se protège, le coup vient
        d'en face, et il n'est pas imparable (comme les colonnes)."""
        return self.protege and not getattr(source, "imparable", False) and self.vient_de_face(source)

    def bruler(self, coups, source):
        """Une attaque l'enflamme, sauf si elle a été arrêtée. coups : nombre de pertes de PV."""
        if self.bouclier_arrete(source) or (ESQUIVE_INVINCIBLE and self.esquive):
            return
        self.allumer(coups)

    def allumer(self, coups):
        """Il prend feu : `coups` pertes de PV à venir. S'il brûlait déjà, le décompte repart
        sans s'additionner."""
        if self.coups_brulure == 0:
            self.attente_brulure = INTERVALLE_BRULURE
        self.coups_brulure = max(self.coups_brulure, coups)

    def bouger(self, deplacement, etage, obstacles=()):
        """Comme toute entité, mais ses déplacements sont ralentis dans la lave."""
        if etage.dans_la_lave(self.hitbox):
            deplacement = deplacement * RALENTISSEMENT_LAVE
        super().bouger(deplacement, etage, obstacles)

    def avancer_lave(self, dt, etage):
        """Dans la lave, il perd des PV à intervalle régulier, sans aucune protection, et prend
        feu. Le compte à rebours continue hors de la lave : en ressortir pour y rentrer
        aussitôt ne fait pas perdre de PV plus vite."""
        self.dans_lave = etage.dans_la_lave(self.hitbox)
        self.attente_lave = max(0.0, self.attente_lave - dt)
        if self.attente_lave > 0 or not self.dans_lave:
            return
        self.pv = max(0, self.pv - DEGATS_LAVE)
        self.reagir_au_coup()
        self.allumer(COUPS_BRULURE)
        self.attente_lave = INTERVALLE_LAVE

    def avancer_brulure(self, dt):
        """Compte à rebours de la brûlure, qui ignore la défense et le bouclier. On ajoute
        l'intervalle au lieu de remettre l'attente à sa valeur, pour garder un rythme exact."""
        if self.coups_brulure == 0:
            return
        self.attente_brulure -= dt
        if self.attente_brulure <= 0:
            self.pv = max(0, self.pv - DEGATS_BRULURE)
            self.reagir_au_coup()
            self.coups_brulure -= 1
            self.attente_brulure += INTERVALLE_BRULURE

    def reste_brulure(self):
        """Secondes de brûlure restantes."""
        if self.coups_brulure == 0:
            return 0.0
        return (self.coups_brulure - 1) * INTERVALLE_BRULURE + self.attente_brulure

    def petrifier(self, duree, source):
        """Regard du basilic : il est figé `duree` secondes, sauf s'il lui tourne le dos ou
        s'abrite derrière son bouclier. Renvoie True s'il est pétrifié."""
        if self.protege or not self.regarde_vers(source):
            return False
        self.petrifie = max(self.petrifie, duree)
        return True

    def regarde_vers(self, source):
        """Vrai si `source` est du côté où il regarde, dans l'un des 4 sens : l'angle entre son
        regard et la source est alors inférieur à 90° (produit scalaire positif)."""
        vers = pygame.Vector2(source.hitbox.center) - pygame.Vector2(self.hitbox.center)
        return vers.dot(REGARD[self.sens]) > 0

    def en_pierre(self, image):
        """Version « pierre » d'une image, en gris bleuté. Faite une fois par image, puis
        gardée."""
        pierre = self.images_pierre.get(id(image))
        if pierre is None:
            # copy() : grayscale lit mal les images découpées dans une planche (subsurface).
            pierre = pygame.transform.grayscale(image.copy())
            pierre.fill(TEINTE_PIERRE, special_flags=pygame.BLEND_RGB_MULT)
            self.images_pierre[id(image)] = pierre
        return pierre

    def vient_de_face(self, source):
        """Vrai si `source` est du côté où il regarde (gauche ou droite), celui du bouclier.
        Sans source connue, le coup est considéré comme venant de face."""
        if source is None:
            return True
        sens = -1 if self.vers_gauche else 1
        return (source.hitbox.centerx - self.hitbox.centerx) * sens > 0

    def mourir(self):
        """Sa dépouille, posée exactement comme l'image de marche, dont l'animation de mort
        reprend la position."""
        nom = "mort_gauche" if self.vers_gauche else "mort_droite"
        images = self.planches[nom]
        dx, dy = self.ancrages[self.armure_affichee][nom]
        return Depouille(self.hitbox.move(dx, 0), images,
                         [DUREE_IMAGE_MORT_JOUEUR] * len(images), dy, Joueur)

    @property
    def armure(self):
        """Armure que lui donne son XP."""
        if self.xp >= XP_ARMURE_DOREE:
            return "doree"
        if self.xp >= XP_ARMURE_ANTHRACITE:
            return "anthracite"
        return "normale"

    @property
    def planches(self):
        """Les planches de l'armure affichée : le reste du code n'a pas à savoir qu'il y en a
        plusieurs."""
        return self.armures[self.armure_affichee]

    def avancer_transition(self, dt):
        """Joue l'explosion de lumière quand l'XP donne une nouvelle armure. L'armure affichée
        change à l'image IMAGE_CHANGEMENT_ARMURE, quand l'explosion la cache. Il peut continuer
        à se battre pendant ce temps."""
        if self.transition is None:
            if self.armure == self.armure_affichee:
                return
            self.transition = self.armure
            self.temps_transition = 0.0
            sons.jouer(SON_TRANSFORMATION)
        self.temps_transition += dt
        image = int(self.temps_transition / DUREE_IMAGE_TRANSITION)
        if image >= IMAGE_CHANGEMENT_ARMURE:
            self.armure_affichee = self.transition
        if image >= len(self.explosions[self.transition]):
            self.transition = None

    def image_explosion(self):
        """Image de l'explosion à montrer, ou None hors transition."""
        if self.transition is None:
            return None
        planche = self.explosions[self.transition]
        image = int(self.temps_transition / DUREE_IMAGE_TRANSITION)
        return planche[min(image, len(planche) - 1)]

    def gagner_xp(self, points):
        """Ajoute de l'XP, jusqu'à XP_MAX en mode Conquête, et met à jour sa défense, qui
        dépend de son armure."""
        self.xp += points
        if not self.xp_illimitee:
            self.xp = min(XP_MAX, self.xp)
        self.defense = DEFENSE_BASE_JOUEUR + DEFENSE_PAR_ARMURE * self.rang_armure

    @property
    def rang_armure(self):
        """Nombre de changements d'armure déjà faits (0, 1 ou 2)."""
        return ORDRE_ARMURES.index(self.armure)

    @property
    def degats(self):
        """Dégâts ajoutés à ceux de ses attaques : ils augmentent avec l'XP, jusqu'à XP_MAX."""
        return DEGATS_BASE_JOUEUR + min(self.xp, XP_MAX) // XP_PAR_DEGAT

    # --- Commandes ---

    @staticmethod
    def lire_clavier():
        """Direction voulue, d'après les touches de déplacement enfoncées. Un booléen vaut 1 ou
        0 : deux touches opposées s'annulent, et deux touches voisines donnent une diagonale."""
        dx = commandes.enfoncee("droite") - commandes.enfoncee("gauche")
        dy = commandes.enfoncee("bas") - commandes.enfoncee("haut")
        return pygame.Vector2(dx, dy)

    def regarder_de_cote(self):
        """Se met de profil, de son côté : les attaques et la protection n'ont pas d'images de
        face ni de dos."""
        self.sens = "gauche" if self.vers_gauche else "droite"

    def suivre_cote_vise(self):
        """Pendant un lancer, il se met de profil du côté visé, sans bouger."""
        dx = self.lire_clavier().x
        if dx:
            self.vers_gauche = dx < 0
        self.regarder_de_cote()

    def attaquer(self):
        """Lance un coup d'épée. Comme les autres méthodes appelées par lire_attaques, renvoie
        True si l'appui est traité, False s'il faut réessayer à l'image suivante."""
        if not (self.attaque_en_cours or self.en_lancer or self.protege):
            self.regarder_de_cote()
            self.commencer_attaque(EPEE)
            return True
        return False

    def recuperer_pm(self, pm):
        """Rend `pm` PM, sans dépasser le maximum."""
        self.pm = min(self.pm_max, self.pm + pm)

    # --- Potions et réserve ---

    def jauge(self, sorte):
        """(valeur, maximum) de la jauge que remplit cette sorte de potion. Les points d'un
        soin en cours comptent déjà, sinon une potion pourrait être bue pour rien."""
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
        """Points rendus par une potion."""
        return (SOIN_POTIONS if sorte == "vie" else MANA_POTIONS)[taille]

    def boire(self, sorte, taille):
        """Boit une potion : les points qui manquent, au plus, sont rendus petit à petit par
        avancer_soins. Une potion bue pendant un soin s'y ajoute."""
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
        """Joue la mélodie de la potion, dans sa version la plus courte qui dure autant que le
        soin restant (une note toutes les DUREE_NOTE_POTION s)."""
        soin = self.soins[sorte]
        duree = (soin["total"] - soin["donne"]) / VITESSE_SOIN
        notes = min(NB_SONS_POTION, max(1, math.ceil(duree / DUREE_NOTE_POTION - 1e-9)))
        son = SON_POTION_VIE if sorte == "vie" else SON_POTION_MANA
        if soin["canal"]:
            soin["canal"].fadeout(100)
        # _replace : le même Son, avec le nom complet du fichier
        soin["canal"] = sons.jouer(son._replace(fichier=f"{son.fichier}_{notes:02d}.wav"))

    def avancer_soins(self, dt):
        """Rend les points des soins en cours. On calcule le nombre entier de points dus depuis
        le début, et on rend la différence : rien ne se perd dans les arrondis."""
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
                self.soins[sorte] = None

    def couleur_soin(self):
        """Couleur du clignotement de soin à cette image, ou None. La vie passe avant le mana."""
        for sorte in ("vie", "mana"):
            soin = self.soins[sorte]
            if soin and int(soin["temps"] / PERIODE_CLIGNOTEMENT_SOIN) % 2 == 0:
                return COULEUR_SOIN[sorte]
        return None

    def signaler_impossible(self):
        """Joue le son « action impossible », au plus une fois toutes les ECART_IMPOSSIBLE s."""
        if self.attente_impossible <= 0:
            sons.jouer(SON_IMPOSSIBLE)
            self.attente_impossible = ECART_IMPOSSIBLE

    def ranger_potion(self, sorte, taille):
        """Range une potion dans la réserve. Renvoie (rangée ?, taille lâchée ou None) : si la
        réserve est pleine, la nouvelle remplace la plus petite, à condition d'être plus
        grande qu'elle."""
        reserve = self.reserve[sorte]
        lachee = None
        if len(reserve) >= RESERVE_POTIONS_MAX:
            plus_petite = reserve[0]
            if TAILLES_POTIONS.index(taille) <= TAILLES_POTIONS.index(plus_petite):
                return False, None
            lachee = reserve.pop(0)
        reserve.append(taille)
        reserve.sort(key=TAILLES_POTIONS.index)
        return True, lachee

    def boire_reserve(self, sorte):
        """Boit une potion de la réserve : la plus petite qui suffit à remplir la jauge, ou à
        défaut la plus grande. Renvoie True si une potion a été bue."""
        reserve = self.reserve[sorte]
        if not reserve or self.jauge_pleine(sorte) or self.petrifie > 0:
            self.signaler_impossible()
            return False
        valeur, maximum = self.jauge(sorte)
        manque = maximum - valeur
        taille = next((t for t in reserve if self.gain(sorte, t) >= manque), reserve[-1])
        reserve.remove(taille)
        self.boire(sorte, taille)
        return True

    def commencer_technique(self, nom):
        """Lance la technique `nom`, si elle est possible. Le coup d'épée part dès le début de
        l'appui : on ne sait qu'après DUREE_APPUI_LONG s qu'il s'agissait d'une technique, qui
        le remplace alors s'il n'a pas encore frappé."""
        epee_remplacable = self.attaque_en_cours is EPEE and self.image_courante < EPEE.coups[0][0]
        if (self.attaque_en_cours and not epee_remplacable) or self.en_lancer or self.protege:
            return False
        technique = TECHNIQUES[nom]
        if self.pm < technique.cout_pm:
            self.signaler_impossible()
            return True
        self.pm -= technique.cout_pm
        self.regarder_de_cote()
        self.commencer_attaque(technique)
        return True

    def commencer_lancer(self):
        """Commence l'animation de lancer du couteau, qui ne part qu'à la fin."""
        if self.attaque_en_cours or self.en_lancer or self.protege:
            return False
        if self.couteaux == 0:
            self.signaler_impossible()
            return True
        self.en_lancer = True
        self.suivre_cote_vise()
        self.premiere_image()
        return True

    def commencer_tir_special(self, nom):
        """Commence le lancer du tir spécial `nom`. Il remplace un lancer de couteau en cours.
        Les PM sont dépensés tout de suite, les couteaux quand le tir part."""
        if self.attaque_en_cours or self.protege:
            return False
        tir = TIRS_SPECIAUX_PAR_ARMURE[self.armure_affichee][nom]
        if self.pm < tir.lancer.cout_pm or self.couteaux < tir.nombre:
            self.signaler_impossible()
            return True
        self.pm -= tir.lancer.cout_pm
        self.en_lancer = False
        self.suivre_cote_vise()
        self.tir_special = tir
        self.tir_parti = False
        self.commencer_attaque(tir.lancer)
        return True

    def avancer_tir_special(self, etage):
        """Quand le lancer d'un tir spécial arrive à son image de départ, fait partir ses
        projectiles, une seule fois."""
        tir = self.tir_special
        if tir is None:
            return
        if self.attaque_en_cours is not tir.lancer:
            self.tir_special = None
            return
        if not self.tir_parti and self.image_courante >= tir.image_depart:
            self.tir_parti = True
            self.couteaux -= tir.nombre
            # Un seul son de vol pour toute la volée
            for i, direction_lame in enumerate(tir.directions(self.direction_visee())):
                self.tirer(direction_lame, etage, attaque=tir.projectile, avec_son=(i == 0))

    def direction_visee(self):
        """Direction d'un tir : celle des touches enfoncées, sinon droit devant lui."""
        direction = self.lire_clavier()
        if direction.length_squared() == 0:
            direction = self.devant()
        return direction

    def lancer_couteau(self, etage):
        """Lâche le couteau dans la direction visée."""
        self.couteaux -= 1
        self.tirer(self.direction_visee(), etage, attaque=COUTEAU_PAR_ARMURE[self.armure_affichee])

    # --- Esquive ---

    def lire_double_appui(self):
        """Repère un double appui sur une direction. Renvoie (direction, vers_gauche), où
        vers_gauche est le côté où il regardait au 1er appui, ou None.

        Un appui est une touche enfoncée maintenant qui ne l'était pas à l'image précédente. On
        retient le côté du 1er appui, car cet appui le fait se retourner : une esquive en
        arrière doit retrouver le côté où il regardait avant."""
        enfoncees = {nom for nom in DIRECTIONS if commandes.enfoncee(nom)}
        resultat = None
        for nom in enfoncees - self.directions_avant:
            premier = self.premiers_appuis.get(nom)
            if premier and self.horloge - premier[0] <= DELAI_DOUBLE_APPUI:
                resultat = (pygame.Vector2(DIRECTIONS[nom]), premier[1])
                del self.premiers_appuis[nom]
            else:
                self.premiers_appuis[nom] = (self.horloge, self.vers_gauche)
        self.directions_avant = enfoncees
        return resultat

    def commencer_esquive(self, appui, en_combat):
        """En combat, commence une esquive dans la direction du double appui, sans se
        retourner. Hors combat, le double appui est ignoré."""
        if not en_combat:
            return
        direction, self.vers_gauche = appui
        self.regarder_de_cote()
        if direction.y:
            mouvement = "haut" if direction.y < 0 else "bas"
        else:
            mouvement = "avant" if (direction.x < 0) == self.vers_gauche else "arriere"
        self.esquive = (f"esquive_{self.sens}_{mouvement}", direction, DISTANCE_ESQUIVE)
        self.premiere_image()
        sons.jouer(SON_ESQUIVE)

    def avancer_esquive(self, dt, etage, obstacles):
        """Fait avancer l'esquive : l'image i parcourt la part VITESSES_ESQUIVE[i] / somme de la
        distance."""
        _, direction, distance = self.esquive
        part = VITESSES_ESQUIVE[self.image_courante] / sum(VITESSES_ESQUIVE)
        vitesse = distance * part / DUREE_IMAGE_ESQUIVE
        self.bouger(direction * vitesse * dt, etage, obstacles)
        if (self.image_suivante(dt, DUREE_IMAGE_ESQUIVE)
                and self.image_courante == len(VITESSES_ESQUIVE)):
            self.esquive = None
            self.recharge = RECHARGE_ESQUIVE
            self.premiere_image()

    # --- Mise à jour ---

    def lire_attaques(self, dt=0.0):
        """Lit les touches d'attaque à chaque image.

        L'action courte (épée, couteau) part dès l'appui. Si la touche reste enfoncée
        DUREE_APPUI_LONG s, l'action longue (attaque spéciale choisie) la remplace. Chaque
        action n'est lancée qu'une fois par appui : self.appuis retient ce qui a été traité,
        jusqu'à ce que la touche soit relâchée."""
        # (action, action courte, action longue, avec quoi lancer l'action longue)
        for action, court, long, choix in (("epee", self.attaquer, self.commencer_technique,
                                            self.technique_choisie),
                                           ("couteau", self.commencer_lancer, self.commencer_tir_special,
                                            self.tir_choisi)):
            appui = self.appuis[action]
            if not commandes.enfoncee(action):
                appui.update(duree=0.0, court=False, long=False)
                continue
            appui["duree"] += dt
            if appui["duree"] >= DUREE_APPUI_LONG:
                if not appui["long"]:
                    appui["long"] = long(choix)
            elif not appui["court"]:
                appui["court"] = court()

    def mettre_a_jour(self, dt, etage, obstacles=()):
        """Une image de jeu. `obstacles` : hitbox des monstres, qu'il ne traverse pas. Une
        animation commencée va jusqu'au bout avant toute autre action."""
        # Ce qui avance quoi qu'il fasse
        self.avancer_transition(dt)
        self.horloge += dt
        self.decompter_attentes(dt)
        self.avancer_soins(dt)
        self.avancer_brulure(dt)
        self.avancer_lave(dt, etage)
        # Lu à chaque image, sinon un appui fait pendant une attaque serait compté ensuite
        self.retenir_double_appui()
        en_combat = any(monstre.en_chasse for monstre in etage.monstres)
        # Remis à zéro ici, et rétabli seulement par la marche, en fin de méthode : toute
        # autre action, qui passe par un « return », interrompt donc la course.
        temps_marche, self.temps_marche = self.temps_marche, 0.0
        marchait, self.marchait = self.marchait, False
        if self.petrifie > 0:
            self.rester_petrifie(dt)
            return
        if self.esquive:
            self.avancer_esquive(dt, etage, obstacles)
            return
        self.lire_attaques(dt)
        if self.attaque_en_cours:
            self.avancer_attaque(dt, etage, etage.monstres, obstacles)
            self.avancer_tir_special(etage)
            return
        if self.en_lancer:
            self.avancer_lancer(dt, etage)
            return
        # Immobile derrière son bouclier tant que la touche est enfoncée
        self.protege = commandes.enfoncee("bouclier")
        if self.protege:
            self.regarder_de_cote()
            self.premiere_image()
            return
        if self.appui_en_attente and self.recharge == 0:
            self.commencer_esquive(self.appui_en_attente[0], en_combat)
            self.appui_en_attente = None
            if self.esquive:
                self.avancer_esquive(dt, etage, obstacles)
                return
        direction = self.lire_clavier()
        en_mouvement = direction.length_squared() > 0
        if en_mouvement:
            self.temps_marche = temps_marche + dt
        facteur = FACTEUR_COURSE if self.temps_marche >= DELAI_COURSE else 1.0
        self.deplacer(direction, dt, etage, obstacles, facteur)
        self.choisir_sens(direction)
        # Le rythme de l'animation suit la vitesse, sinon ses pieds glisseraient.
        self.animer_marche(dt * facteur, en_mouvement, marchait)

    def decompter_attentes(self, dt):
        """Fait descendre ses comptes à rebours jusqu'à 0."""
        self.recharge = max(0.0, self.recharge - dt)
        self.clignotement = max(0.0, self.clignotement - dt)
        self.attente_cri = max(0.0, self.attente_cri - dt)
        self.attente_impossible = max(0.0, self.attente_impossible - dt)

    def retenir_double_appui(self):
        """Garde un double appui en mémoire pendant MEMOIRE_DOUBLE_APPUI s : fait pendant une
        esquive, il lance la suivante dès que possible."""
        double_appui = self.lire_double_appui()
        if double_appui:
            self.appui_en_attente = (double_appui, self.horloge)
        elif self.appui_en_attente and self.horloge - self.appui_en_attente[1] > MEMOIRE_DOUBLE_APPUI:
            self.appui_en_attente = None

    def rester_petrifie(self, dt):
        """Pétrifié, il reste dans la pose où il a été figé et ne peut rien faire."""
        self.petrifie = max(0.0, self.petrifie - dt)
        if any(commandes.enfoncee(action) for action in ACTIONS_BLOQUEES_PETRIFIE):
            self.signaler_impossible()
        self.ignorer_appuis_en_cours()

    def tourner_molette(self, sens):
        """Choisit l'attaque spéciale suivante (sens = 1) ou précédente (-1) de la catégorie.
        Un mouvement de molette envoie souvent plusieurs crans : ceux qui se suivent à moins de
        DELAI_MOLETTE s ne comptent que pour un."""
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
        """Passe des attaques au contact à celles à distance, et inversement."""
        self.categorie = "distance" if self.categorie == "contact" else "contact"

    def ignorer_appuis_en_cours(self):
        """L'appui en cours sur une touche d'attaque ne lancera rien : il faudra la relâcher.
        Sert après la pétrification et après un clic sur un bouton."""
        for appui in self.appuis.values():
            appui["court"] = appui["long"] = True

    def choisir_sens(self, direction):
        """Il regarde là où il va, de profil en diagonale. De face ou de dos, son côté
        (vers_gauche) ne change pas : c'est de ce côté qu'il attaquera."""
        if direction.x:
            self.vers_gauche = direction.x < 0
            self.regarder_de_cote()
        elif direction.y > 0:
            self.sens = "face"
        elif direction.y < 0:
            self.sens = "dos"

    def animer_marche(self, dt, en_mouvement, marchait):
        """Fait défiler les images de marche, en boucle, avec un bruit de pas quand un pied
        touche le sol. À l'arrêt, il reste sur la première image.

        Le modulo est fait aussi avant de lire la durée, car les planches n'ont pas toutes le
        même nombre d'images."""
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
        """Un bruit de pas."""
        sons.jouer(SON_PAS)

    def avancer_lancer(self, dt, etage):
        """Avance l'animation de lancer ; le couteau part à la fin."""
        self.suivre_cote_vise()
        if (self.image_suivante(dt, DUREE_IMAGE_LANCER)
                and self.image_courante == len(self.planches["lancer_droite"])):
            self.lancer_couteau(etage)
            self.en_lancer = False
            self.premiere_image()

    def nombre_images(self, attaque):
        """Nombre d'images de la planche d'une de ses attaques."""
        return len(self.planches[f"{attaque.animation}_droite"])

    # --- Affichage ---

    def rect_image(self, nom, image):
        """Rectangle où dessiner `image`, une image de la planche `nom`, pour qu'elle soit posée
        sur la hitbox (voir ancrage)."""
        dx, dy = self.ancrages[self.armure_affichee][nom]
        return image.get_rect(midbottom=(self.hitbox.centerx + dx, self.hitbox.bottom + dy))

    def dessiner(self, surface):
        """Choisit la planche selon ce qu'il fait, puis dessine l'image courante avec les effets
        en cours (coup reçu, soin, pétrification, lave, brûlure, changement d'armure)."""
        cote = "gauche" if self.vers_gauche else "droite"
        if self.attaque_en_cours:
            nom = f"{self.attaque_en_cours.animation}_{cote}"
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
            image = teinter(image, COULEUR_TOUCHE)
        elif couleur_soin:
            image = melanger(image, couleur_soin, PART_COULEUR_SOIN)
        position = self.rect_image(nom, image)
        if self.dans_lave:
            # Le bas de l'image, sous la surface de la lave, n'est pas dessiné.
            hauteur = self.hitbox.bottom - PROFONDEUR_LAVE - position.top
            image = image.subsurface((0, 0, image.get_width(), max(1, min(image.get_height(), hauteur))))
        surface.blit(image, position)
        # Par-dessus lui, sur les pixels visibles de son corps
        explosion = self.image_explosion()
        if self.coups_brulure > 0 or explosion:
            corps = image.get_bounding_rect(min_alpha=128).move(position.topleft)
            if self.coups_brulure > 0:
                dessiner_flammes(surface, corps, self.horloge, id(self) % 100003,
                                 force_flammes(self.reste_brulure()))
            if explosion:
                surface.blit(explosion, explosion.get_rect(center=corps.center))
