"""Attaques physiques du joueur : le coup d'épée et les techniques au contact.

Ce sont des AttaqueContact, comme les attaques des monstres (voir attaques.py). Le
tourbillon et les éclairs ont plusieurs coups : un monstre qui reste dans la zone est
touché une fois par coup.
"""

from config import (DEGATS_EPEE, SON_EPEE, DUREE_IMAGE_ATTAQUE, IMAGES_FRAPPE, PORTEE_EPEE,
                    ZONE_EPEE_HAUT, ZONE_EPEE_BAS, PORTEE_LAME, HAUT_LAME, RAYON_TOURBILLON,
                    PORTEE_RUEE, HAUT_RUEE, DISTANCE_RUEE, VITESSES_RUEE, RAYON_ECLAIRS,
                    ZONE_TECHNIQUE_BAS, COUTS_PM_TECHNIQUES, DEGATS_TECHNIQUES, SONS_TECHNIQUES)
from entites.attaques import AttaqueContact, Deplacement, Zone

EPEE = AttaqueContact("attaque", durees=(DUREE_IMAGE_ATTAQUE,) * 4, degats=DEGATS_EPEE,
                      son=SON_EPEE,
                      coups=((IMAGES_FRAPPE[0], IMAGES_FRAPPE[-1],
                              Zone("devant", (PORTEE_EPEE, ZONE_EPEE_HAUT, ZONE_EPEE_BAS))),))


def technique(nom, **reglages):
    """La fiche de la technique `nom`, avec son coût, ses dégâts et son bruitage."""
    return AttaqueContact(nom, cout_pm=COUTS_PM_TECHNIQUES[nom], degats=DEGATS_TECHNIQUES[nom],
                          son=SONS_TECHNIQUES[nom], **reglages)


TOURBILLON = Zone("ellipse", RAYON_TOURBILLON)
ECLAIRS = Zone("ellipse", RAYON_ECLAIRS)

TECHNIQUES = {
    # Préparation, puis la lame s'abat (13-14)
    "lame": technique("lame", durees=(0.1,) * 20,
                      coups=((13, 14, Zone("devant", (PORTEE_LAME, HAUT_LAME, ZONE_TECHNIQUE_BAS))),)),
    # Préparation (0-2), un coup par tour (3-12, puis 13-22), fin (23-27)
    "tourbillon": technique("tourbillon", durees=(0.1,) * 3 + (0.05,) * 20 + (0.1,) * 5,
                            coups=((3, 12, TOURBILLON), (13, 22, TOURBILLON))),
    # Préparation (0-2), ruée (3-8), freinage (9-11)
    "ruee": technique("ruee", durees=(0.1,) * 3 + (0.05,) * 6 + (0.1,) * 3,
                      coups=((3, 8, Zone("devant", (PORTEE_RUEE, HAUT_RUEE, ZONE_TECHNIQUE_BAS))),),
                      deplacement=Deplacement((3, 8), DISTANCE_RUEE, VITESSES_RUEE)),
    # L'épée levée attire la foudre (0-11), 4 coups pendant la tempête (12-31), fin (32-34)
    "eclairs": technique("eclairs", durees=(0.1,) * 12 + (0.05,) * 20 + (0.1,) * 3,
                         coups=((12, 16, ECLAIRS), (17, 21, ECLAIRS), (22, 26, ECLAIRS), (27, 31, ECLAIRS))),
}

# Position (axe du casque, bas des pieds) du chevalier dans une image de chaque planche, pour
# la caler sur lui (voir Joueur.ancrage_technique) : les effets débordent autour de lui.
# Somme de la marge ajoutée autour du dessin et de la position dans le dessin d'origine.
REPERES_TECHNIQUES = {
    "lame": (100 + 28.5, 115 + 78),
    "tourbillon": (115, 133),
    "ruee": (170 + 28.5, 40 + 78),
    "eclairs": (110 + 28.5, 110 + 78),
    # Animations de lancer des tirs spéciaux (tirs_speciaux.py)
    "lancer_magique": (40 + 42, 30 + 70),
    "lancer_eventail": (40 + 42, 30 + 70),
    "lancer_couronne": (36 + 41, 30 + 70),
}

# Fichier de chaque planche et son nombre d'images
PLANCHES_TECHNIQUES = {
    "lame": ("LameDeLumiere.png", 20),
    "tourbillon": ("Tourbillon.png", 28),
    "ruee": ("RueeOffensive.png", 12),
    "eclairs": ("DechainementEclairs.png", 35),
    "lancer_magique": ("LancerMagique.png", 8),
    "lancer_eventail": ("LancerEventail.png", 8),
    "lancer_couronne": ("LancerCouronne.png", 44),
}
