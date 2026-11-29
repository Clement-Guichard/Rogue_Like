"""Attaques au contact (corps à corps) des monstres.

Un monstre a une LISTE d'attaques (ATTAQUES dans la fiche de son espèce),
qui peut mélanger deux sortes d'objets :
  AttaqueContact   (ce fichier)       il frappe le joueur tout près de lui ;
  AttaqueDistance  (projectile.py)    il lance un projectile.
Une espèce peut en avoir plusieurs de chaque sorte, ou une seule.

Comme AttaqueDistance, une AttaqueContact est une dataclass figée : elle
est partagée par tous les monstres qui l'utilisent, aucun ne doit pouvoir
la modifier. Figée, elle peut aussi servir de clé de dictionnaire (voir
Monstre.planches_contact).
"""

from dataclasses import dataclass

from config import PORTEE_MONSTRES


@dataclass(frozen=True)
class EffetAuSol:
    """Effet posé sous les pieds du monstre pendant une attaque de contact
    (les os qui jaillissent autour du squelette) : voir zone.py (EffetSol).
    Ce sont ces os qui blessent, pas l'attaque elle-même (blesse=False)."""
    derriere: str                   # clé de la planche dessinée sous tout le monde
    devant: str                     # clé de la planche dessinée devant tout le monde
    duree_image: float              # s par image
    centre: tuple                   # px du dessin : point posé sur les pieds du monstre
    rayons: tuple                   # ((image, rayon en px du dessin), …) : zone dangereuse à cette image
    devant_seulement: bool = False  # True : seulement du côté où il regarde (arcs du squelette 3)


@dataclass(frozen=True)
class EffetBuff:
    """Renfort donné par une animation (sceau de soutien du mage) : à l'image
    `image`, l'étage soigne et renforce les monstres de l'ellipse centrée sur
    le lanceur (Etage.buff_de_zone)."""
    image: int                      # image de l'animation où l'effet a lieu
    rayons: tuple                   # (rx, ry) en px du dessin, × échelle du lanceur
    soin: float                     # part des PV max rendue
    degats_bonus: int = 0           # ajoutés aux dégâts propres


@dataclass(frozen=True)
class AttaqueContact:
    animation: str | None = None    # clé de son animation dans images["contacts"] ;
                                    # None = l'animation classique du monstre
    portee: float = PORTEE_MONSTRES # px : écart max entre les hitbox pour frapper ; c'est
                                    # aussi là que le monstre s'arrête pour la lancer
    image_coup: int = -1            # image de l'animation où le coup porte ; -1 = la
                                    # dernière (comme dans une liste Python : liste[-1])
    poids: float = 1                # chance relative d'être choisie (voir Monstre.choisir_contact)
    images_coup: tuple = ()         # attaque qui frappe plusieurs fois (tourbillon) : les
                                    # images où un coup porte ; vide = seulement image_coup
    durees: tuple = ()              # durée (s) de chaque image ; vide = DUREE_IMAGE_ANIMATION
                                    # pour toutes
    degats: int = 0                 # dégâts d'un coup ; le monstre y ajoute ses dégâts propres
    blesse: bool = True             # False : animation seule, sans coup (le mage qui lance un sceau)
    ordre: tuple = ()               # images de sa planche dans l'ordre joué (vide = 0, 1, 2…)
    effet_sol: EffetAuSol | None = None   # effet posé à ses pieds au lancement (os du squelette)
    buff: EffetBuff | None = None   # renfort donné pendant l'animation (sceau de soutien du mage)
    decalage_bas: float = 0         # px du dessin (avant agrandissement) sous les pieds de la marche :
                                    # l'image est descendue d'autant (onde du mage qui déborde en bas)


@dataclass(frozen=True)
class AttaqueZone:
    """Attaque à distance « au sol » : une zone apparaît sous le joueur et le
    blesse un peu plus tard s'il n'en est pas sorti (le sceau écarlate du
    basilic 3). Le monstre la lance avec Etage.atk_en_un_point (voir zone.py)."""
    animation: str                  # clé de sa planche dans images["zones"]
    sequence: tuple                 # ((image de la planche, durée en s), …) : ordre de lecture
    moment: float                   # s entre l'apparition et le coup (une seule fois par colonne)
    images_dessus: tuple            # images dessinées devant tout le monde (le pilier)
    rayons: tuple                   # demi-axes (px à l'écran) de l'ellipse dangereuse
    centre: tuple                   # centre du cercle dans une image de la planche (px du dessin)
    portee: float                   # distance max (centre à centre) au joueur pour la poser
    poids: float = 1                # chance relative face aux tirs (voir Monstre.choisir_zone)
    degats: int = 0                 # dégâts de la colonne ; le monstre y ajoute ses dégâts propres
    immobilisation: float = 0       # s sur place après l'avoir posée
    repetitions: int = 1            # nombre de colonnes à la suite (lancées à INTERVALLE_COLONNES s
                                    # d'intervalle, réglé dans l'étage : voir Etage.atk_en_un_point)
    lancer: AttaqueContact | None = None   # animation jouée par le monstre en la lançant (sans coup)
    soutien: AttaqueContact | None = None  # sort joué À LA PLACE, parfois (sceau de soutien du mage)
    proba_soutien: float = 0        # chance de jouer `soutien` au lieu de l'attaque



@dataclass(frozen=True)
class AttaqueRegard:
    """Regard pétrifiant (basilic 3) : l'œil du monstre s'allume, puis un cône
    de lumière part de son œil vers le joueur. Le joueur dans la lumière est
    pétrifié (voir zone.py, Regard, et Joueur.petrifier). Comme AttaqueZone,
    elle est tirée à l'avance face aux tirs (Monstre.choisir_zone)."""
    cone: str                       # clé de la planche du cône dans images["zones"]
    lancer: AttaqueContact          # animation jouée par le monstre (œil qui s'allume), sans coup
    duree_image: float              # s par image du cône
    images_coup: tuple              # images où la lumière pétrifie
    longueur: float                 # px à l'écran
    demi_angle: float               # degrés
    oeil: tuple                     # px du dessin : sommet du cône dans une image de `lancer`
    portee: float                   # distance max (centre à centre) au joueur pour le lancer
    petrification: float            # s
    poids: float = 1                # chance relative face aux tirs


@dataclass(frozen=True)
class AttaqueChargee:
    """Tir précédé d'une charge (laser chargé du fantôme 3) : le monstre vise
    le joueur, joue l'animation `lancer` (ses yeux qui s'allument, sans coup),
    puis tire `tir` dans la direction visée au début. Comme AttaqueRegard,
    elle est tirée à l'avance face aux tirs (Monstre.choisir_zone).
    L'animation s'appelle `lancer`, comme pour AttaqueZone et AttaqueRegard :
    Monstre prépare ses images avec la même boucle."""
    tir: object                     # l'AttaqueDistance tirée à la fin de la charge
    lancer: AttaqueContact          # animation de charge, sans coup
    poids: float = 1                # chance relative face aux tirs
