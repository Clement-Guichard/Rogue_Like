"""Attaques physiques du joueur : le coup d'épée (A) et les techniques au
contact (choisies par 1 à 4, lancées par A gardée). Ce sont des AttaqueContact, exactement comme les attaques
des monstres (voir attaques.py) : le Joueur les joue avec le même code
(Personnage.commencer_attaque / avancer_attaque).

Coups (instances de dégâts) : plages d'images (première, dernière, zone).
Pendant chaque plage, un monstre qui touche la zone prend `degats` + les
dégâts du joueur, au plus UNE fois par plage. Le tourbillon a 2 plages (2
tours) : un monstre resté dans la zone est touché 2 fois.
"""

from config import (DEGATS_EPEE, VOLUME_EPEE, DUREE_IMAGE_ATTAQUE, IMAGES_FRAPPE, PORTEE_EPEE,
                    ZONE_EPEE_HAUT, ZONE_EPEE_BAS,
                    PORTEE_LAME, HAUT_LAME, RAYON_TOURBILLON, PORTEE_RUEE, HAUT_RUEE,
                    DISTANCE_RUEE, VITESSES_RUEE, RAYON_ECLAIRS, ZONE_TECHNIQUE_BAS,
                    COUTS_PM_TECHNIQUES, DEGATS_TECHNIQUES, VOLUMES_TECHNIQUES)
from jeu.entites.attaques import AttaqueContact, Deplacement, Zone

# Coup d'épée (touche A) : 4 images ; il frappe pendant les IMAGES_FRAPPE, dans
# le rectangle devant lui (PORTEE_EPEE, de ZONE_EPEE_HAUT au-dessus de ses pieds
# à ZONE_EPEE_BAS en dessous). Planches "attaque_droite" / "attaque_gauche".
# son : souffle qui fend l'air (proposition AV), rangé à côté de AtaqueDroite.png.
EPEE = AttaqueContact("attaque", durees=(DUREE_IMAGE_ATTAQUE,) * 4, degats=DEGATS_EPEE,
                      son="AtaqueDroite.wav", volume=VOLUME_EPEE,
                      coups=((IMAGES_FRAPPE[0], IMAGES_FRAPPE[-1],
                              Zone("devant", (PORTEE_EPEE, ZONE_EPEE_HAUT, ZONE_EPEE_BAS))),))


def technique(nom, **reglages):
    """La fiche de la technique `nom`, avec son coût en PM, ses dégâts et le
    volume de son bruitage pris dans config.py (COUTS_PM_TECHNIQUES,
    DEGATS_TECHNIQUES, VOLUMES_TECHNIQUES)."""
    return AttaqueContact(nom, cout_pm=COUTS_PM_TECHNIQUES[nom], degats=DEGATS_TECHNIQUES[nom],
                          volume=VOLUMES_TECHNIQUES[nom], **reglages)


TOURBILLON = Zone("ellipse", RAYON_TOURBILLON)     # ellipse au sol centrée sur ses pieds
ECLAIRS = Zone("ellipse", RAYON_ECLAIRS)

# --- Les 4 techniques (planches : Armure_normale/AtaquesContact/AtkContactSpé1..4) ---
# son : bruitage joué au lancement, rangé dans le même dossier que la planche de
# l'armure normale ; commun aux 3 armures (fabriqué par Claude outputs/bruitages/).
TECHNIQUES = {
    # 1 : lame de lumière. Lever, la lame brille, l'aura s'allonge, coup à l'image 13 (+ impact 14).
    "lame": technique("lame", durees=(0.1,) * 20, son="LameDeLumiere.wav",
                      coups=((13, 14, Zone("devant", (PORTEE_LAME, HAUT_LAME, ZONE_TECHNIQUE_BAS))),)),
    # 2 : tourbillon. Préparation (0-2), 2 tours en 1 s (3-12, puis 13-22), fin (23-27).
    "tourbillon": technique("tourbillon", durees=(0.1,) * 3 + (0.05,) * 20 + (0.1,) * 5, son="Tourbillon.wav",
                            coups=((3, 12, TOURBILLON), (13, 22, TOURBILLON))),
    # 3 : ruée offensive. Préparation (0-2), ruée de 180 px (3-8), freinage (9-11). De côté seulement.
    "ruee": technique("ruee", durees=(0.1,) * 3 + (0.05,) * 6 + (0.1,) * 3, son="RueeOffensive.wav",
                      coups=((3, 8, Zone("devant", (PORTEE_RUEE, HAUT_RUEE, ZONE_TECHNIQUE_BAS))),),
                      deplacement=Deplacement((3, 8), DISTANCE_RUEE, VITESSES_RUEE)),
    # 4 : déchaînement d'éclairs. Lever (0-1), épée levée à la verticale (2), la foudre la frappe 6 fois
    # (3-8), épée chargée (9), épée à l'horizontale (10), la lame touche le sol (11),
    # tempête d'1 s (12-31), fin (32-34) : 2,5 s. 4 coups de 5 images (0,25 s)
    # pendant la tempête.
    "eclairs": technique("eclairs", durees=(0.1,) * 12 + (0.05,) * 20 + (0.1,) * 3, son="DechainementEclairs.wav",
                         coups=((12, 16, ECLAIRS), (17, 21, ECLAIRS), (22, 26, ECLAIRS), (27, 31, ECLAIRS))),
}

# Dessin seulement (voir Joueur.ancrage_technique) : repère du chevalier SEUL dans
# une image de la planche (les effets dépassent sous ses pieds). La case 92 × 79 de
# AtaqueDroite est posée à (marge gauche, marge haut) dans chaque image ; son casque
# est à x = 28,5 et le bas de ses pieds à y = 78 dans cette case.
# Repère = (marge gauche + 28,5, marge haut + 78). Les images du tourbillon sont
# calées casque au-dessus des pieds : axe x = 115, pieds y = 133.
REPERES_TECHNIQUES = {
    "lame": (100 + 28.5, 115 + 78),
    "tourbillon": (115, 133),
    "ruee": (170 + 28.5, 40 + 78),
    "eclairs": (110 + 28.5, 110 + 78),
    # Lancer des tirs spéciaux (tirs_speciaux.py) : la case 92 × 71 de
    # LancerCouteau est posée à (40, 30) ; casque à x = 42, pieds à y = 70.
    "lancer_magique": (40 + 42, 30 + 70),
    "lancer_eventail": (40 + 42, 30 + 70),      # même mise en page que LancerMagique
    # LancerCouronne : MarcheDroite (casque à x = 41, pieds à y = 70) posée à (36, 30).
    "lancer_couronne": (36 + 41, 30 + 70),
}

# Fichier de chaque planche (cherché dans tous les sous-dossiers de l'armure)
# et son nombre d'images.
PLANCHES_TECHNIQUES = {
    "lame": ("LameDeLumiere.png", 20),
    "tourbillon": ("Tourbillon.png", 28),
    "ruee": ("RueeOffensive.png", 12),
    "eclairs": ("DechainementEclairs.png", 35),
    "lancer_magique": ("LancerMagique.png", 8),     # lancer des tirs spéciaux (tirs_speciaux.py)
    "lancer_eventail": ("LancerEventail.png", 8),
    "lancer_couronne": ("LancerCouronne.png", 44),
}
