"""Constantes du jeu, regroupées ici pour être modifiées à un seul endroit."""

import sys
from pathlib import Path
from typing import NamedTuple

# True quand le jeu tourne dans un navigateur (voir .github/web/construire.py)
NAVIGATEUR = sys.platform == "emscripten"

# Dossier des images et des sons : à côté du dossier jeu/, ou à côté de ce fichier dans la
# version navigateur. Calculé depuis ce fichier, il est trouvé d'où que le jeu soit lancé.
DOSSIER_RESSOURCES = Path(__file__).resolve().parents[0 if NAVIGATEUR else 1] / "Sprites et musiques"

############################################## outils pour les sons #############################################

class Son(NamedTuple):
    """Un bruitage ou une musique. Le fichier est cherché par son nom dans « Sprites et musiques »."""
    fichier: str | tuple | None     # un tuple contient des variantes, tirées au hasard ; None = silence
    volume: float = 1.0             # de 0 (muet) à 1 (niveau du fichier)


def variantes(debut, nombre=4):
    """Noms des variantes d'un son : variantes("Pas", 2) -> ("Pas_1.wav", "Pas_2.wav")."""
    return tuple(f"{debut}_{k}.wav" for k in range(1, nombre + 1))


def trio(chargement, vol, impact, volume):
    """Les trois sons d'un tir spécial, au même volume."""
    return Son(chargement, volume), Son(vol, volume), Son(impact, volume)


############################################ construction des étages ############################################

# Dimensions de la fenêtre par défaut (part de l'écran). Elle ne montre qu'une partie de
# l'étage : la « vue », centrée sur le joueur, qui le suit quand il se déplace.
PART_ECRAN_LARGEUR = 0.97
PART_ECRAN_HAUTEUR = 0.9

# True (plein écran) ou False (en fenêtre).
# F11 bascule de l'un à l'autre pendant la partie.
PLEIN_ECRAN = False

# Dans un navigateur, l'image a toujours cette taille ; la page l'agrandit ou la réduit.
TAILLE_NAVIGATEUR = (1600, 900)

# Bande en haut de la fenêtre pour l'interface (PV, PM, XP, couteaux, potions,
# symboles des attaques spéciales)
HAUTEUR_BANDEAU = 74
COULEUR_BANDEAU = (22, 17, 24)          # fond de la bande
COULEUR_BORD_BANDEAU = (110, 92, 70)    # trait qui la sépare du jeu

# Barres et compteurs de la bande
COULEUR_PV = (195, 60, 64)
COULEUR_PM = (60, 110, 230)
COULEUR_XP = (232, 190, 92)
COULEUR_FOND_BARRE = (43, 34, 42)
COULEUR_TEXTE = (235, 235, 235)
ECHELLE_ICONE_COUTEAU = 2

# Symboles des attaques spéciales : à gauche celles au contact, à droite les tirs.
# Un cadre entoure la catégorie sélectionnée.
HAUTEUR_SYMBOLE = 62
ECART_SYMBOLES = 8
ECART_GROUPES_SYMBOLES = 30
COULEUR_CADRE_CATEGORIE = (40, 200, 40)
EPAISSEUR_CADRE_CATEGORIE = 3

# Couleur du texte « Vous êtes mort », après la défaite du joueur
COULEUR_MORT = (200, 60, 60)

# Taille RÉELLE d'un étage, en pixels. L'étage est généré en entier dès sa
# création ; seul l'affichage se limite à la vue. La salle du dragon (voir
# Etage.tirer_salle_dragon) a sa propre taille, LARGEUR_ARENE × HAUTEUR_ARENE
TAILLE_CASE = 15  # côté d'une case, en pixels
LARGEUR_ETAGE = 150 * TAILLE_CASE
HAUTEUR_ETAGE = 83 * TAILLE_CASE

# Les images du pack sont agrandies d'un facteur ENTIER (2) pour ne pas être déformées
TAILLE_BLOC_PACK = 20
ECHELLE = 2
TAILLE_BLOC = TAILLE_BLOC_PACK * ECHELLE

# Bande de collision invisible le long des murs (un quart de bloc = 10 px)
MARGE_MURS = TAILLE_BLOC // 4

FPS = 60
DT_MAX = 0.05             # pas de temps maximal par image, en secondes

# Nombre d'étages du mode Conquête, le dernier étant la salle du dragon
NB_ETAGES = 5

# Types de cases de la grille
MUR = 0
SOL = 1
ESCALIER = 2
LAVE = 3        # évitée par les monstres au sol, mais les tirs passent au-dessus

# Zone jouable : MARGE_BORD cases de roche l'entourent, et le sol en occupe
# une part comprise entre SOL_MIN et SOL_MAX
MARGE_BORD = 3
SOL_MIN = 0.70
SOL_MAX = 0.80
COULEUR_SOL = (26, 31, 46)

# Massifs de roche, tracés par un « pinceau » qui avance au hasard. Les couples sont des (min, max).
PART_MASSIFS_BORD = 0.6       # part des massifs qui partent d'un bord, les autres sont des îlots
LONGUEUR_MASSIF = (15, 60)    # nombre de pas du pinceau
TAILLE_MASSIF = (60, 120)     # épaisseur du pinceau, en px
PERSISTANCE = 0.5             # à chaque pas, probabilité de ne pas retirer sa direction au hasard

# Distances minimales à respecter pendant la génération, en px
EPAISSEUR_MUR_MIN = 30
LARGEUR_PASSAGE_MIN = 60
DEGAGEMENT_MUR = 40           # entre un mur et un monstre ou un décor
ECART_MIN = 80                # entre deux monstres, ou entre deux décors
DISTANCE_MIN_MONSTRES = 450   # chemin entre le départ et un monstre, à garder au-delà des AGRO

# Petits éléments de décor (herbes, os…), sans collision
NB_DECORS_MIN = 25
NB_DECORS_MAX = 35

# Le joueur disparaît dans l'escalier, puis sort d'une porte à l'étage suivant. Durées de chaque image, en s.
TAILLE_ESCALIER = 40
IMAGES_ESCALIER = 10
DUREES_DISPARITION = (0.12, 0.12) + (0.09,) * 8
DUREES_APPARITION = (0.09,) * 8 + (0.12, 0.12)

################################################ salle du dragon ################################################

# En mode Ascension, probabilité que l'étage soit la salle du dragon, selon le nombre d'étages
# depuis le dernier dragon. La dernière valeur sert ensuite jusqu'à ce qu'il apparaisse.
CHANCES_SALLE_DRAGON = (0, 1 / 30, 1 / 20, 1 / 10, 1 / 2)

# Dimensions en px. Le nombre de cases est impair : la salle a une case exactement au centre.
LARGEUR_ARENE = 149 * TAILLE_CASE
HAUTEUR_ARENE = 69 * TAILLE_CASE

# Coins en escalier : rectangles de roche (x, y, largeur, hauteur) du coin haut-gauche, recopiés
# par symétrie. PASSAGE_ARENE est la hauteur laissée libre entre deux coins, devant la porte.
COINS_ARENE = ((0, 0, 195, 180), (195, 0, 105, 105), (0, 180, 105, 105))
PASSAGE_ARENE = 105

# L'escalier est teinté de rouge tant que le dragon est vivant
TEINTE_SORTIE_FERMEE = (255, 90, 90)

# Flaque de lave animée, centrée sur l'escalier. Les cases de lave sont déduites du dessin.
IMAGES_LAVE = 24
DUREE_IMAGE_LAVE = 0.125
MARGE_HAUT_LAVE = 56          # px du dessin réservés à la fumée, au-dessus de la flaque

# Dans la lave, le joueur est ralenti, brûle et perd des PV à intervalle régulier,
# sans que sa défense, son bouclier ou une esquive ne le protègent
DEGATS_LAVE = 3
INTERVALLE_LAVE = 0.5
RALENTISSEMENT_LAVE = 0.5
PROFONDEUR_LAVE = 10          # px du bas de son dessin cachés par la lave

# À la mort du dragon, la lave refroidit puis disparaît, du bord vers le centre
DUREE_EVAPORATION = 2.0
FONDU_CASE_LAVE = 0.6         # s pour qu'une case refroidisse puis s'efface
COULEUR_LAVE_REFROIDIE = (70, 55, 65)

# Bouffées de vapeur lâchées par les cases qui refroidissent
PROBA_VAPEUR = 0.35
DUREE_VAPEUR = 1.4
MONTEE_VAPEUR = 34            # px parcourus vers le haut
RAYONS_VAPEUR = (3, 10)       # px du dessin, au début et à la fin
COULEUR_VAPEUR = (20, 16, 18)
OPACITE_VAPEUR = 200          # au début, de 0 à 255

################################################ sons des étages ################################################

# La musique de victoire est jouée une fois, quand la lave a fini de s'évaporer
MUSIQUE_ETAGE = Son("Gouffre.wav", 0.2)
MUSIQUE_VICTOIRE = Son("Victoire_KC155.wav", 0.5)

# Pas qui s'éloignent dans l'escalier, puis qui se rapprochent derrière la porte
SON_ENTREE_ESCALIER = Son("EntreeEscalier_DR.wav", 0.4)
SON_ARRIVEE_PORTE = Son("ArriveePorte_DS.wav", 0.4)

# Le bouillonnement tourne en boucle et baisse avec la distance entre le joueur et la lave
SON_BOUILLONNEMENT_LAVE = Son("LaveBouillonnement_KC137.wav", 0.4)
SON_EVAPORATION_LAVE = Son("LaveEvaporation_KC163.wav", 0.4)

############################################## constantes du joueur #############################################

# Chaque entité a une statistique de vitesse, relative au joueur (1).
# Vitesse réelle en pixels par seconde = vitesse × VITESSE_REFERENCE.
VITESSE_REFERENCE = 225   # px/s pour une vitesse de 1
VITESSE_JOUEUR = 1

# Comme pour les cases, les sprites des monstres et du joueur sont multipliés par
# une échelle. La hitbox du joueur est un petit rectangle à ses pieds. Les planches
# de profil (attaque, lancer, protection) n'existent que vers la droite : la version
# gauche est leur miroir. Chaque planche est calée sur le CASQUE
HITBOX_JOUEUR = (20, 12)
ECHELLE_JOUEUR = 1            # ≈ 64 px de haut
HAUTEUR_CASQUE = 8            # px du sprite

# Tant que le joueur a des PV, il reste en vie ; tant qu'il a des PM, il peut lancer des sorts.
# Les dégâts du joueur sont ajoutés à ceux de ses techniques, sa défense est soustraite aux dégâts reçus
PV_JOUEUR = 100
PM_JOUEUR = 100
DEFENSE_BASE_JOUEUR = 0
DEGATS_BASE_JOUEUR = 0

# Quand le joueur meurt, son gémissement part avec l'animation (image 0) ; la musique de mort
# part quand il commence à s'évaporer (image IMAGE_MUSIQUE_MORT, la 3e). L'écran « Vous êtes
# mort » n'apparaît qu'à la fin de la musique
DUREE_IMAGE_MORT_JOUEUR = 0.1 # 16 images : 1,6 s
IMAGE_MUSIQUE_MORT = 2

# L'XP du joueur est bloquée à 200 en mode Conquête, il change d'armure tous les 100 XP.
# Chaque image de l'animation de changement d'armure dure DUREE_IMAGE_TRANSITION, et
# l'armure change exactement à l'image IMAGE_CHANGEMENT_ARMURE.
# À chaque changement d'armure (XP_ARMURE_ANTHRACITE, XP_ARMURE_DOREE), le joueur gagne
# de la défense (retirée de chaque coup reçu) : 0, 2, puis 4 en or. Tous les 50 points d'XP,
# les dégâts du joueur montent de 1
XP_MAX = 200
XP_ARMURE_ANTHRACITE = 100
XP_ARMURE_DOREE = 200
DUREE_IMAGE_TRANSITION = 0.15
IMAGE_CHANGEMENT_ARMURE = 2
DEFENSE_PAR_ARMURE = 2
XP_PAR_DEGAT = 50

# En combat (au moins un monstre le poursuit), le joueur peut esquiver par un double appui
# rapide dans la direction de son choix. L'esquive est composée d'une forte poussée, puis
# d'un freinage, et le joueur peut prendre des dégâts durant une esquive.
DELAI_DOUBLE_APPUI = 0.25     # s : temps maximal entre les deux appuis sur la même touche
DUREE_IMAGE_ESQUIVE = 0.05    # 6 images = 0,3 s
DISTANCE_ESQUIVE = 135
VITESSES_ESQUIVE = (0.7, 1.0, 0.85, 0.6, 0.3, 0.1)
RECHARGE_ESQUIVE = 0.0
MEMOIRE_DOUBLE_APPUI = 0.3    # on mémorise les doubles appuis
ESQUIVE_INVINCIBLE = False

# Après 1 s de marche, le joueur se met à courir, sa vitesse est multipliée par 1,5
DELAI_COURSE = 1.0
FACTEUR_COURSE = 1.5

# Durée (s) de chaque image de marche, par planche : de profil, de face et de dos
DUREES_IMAGES_MARCHE = {
    "droite": (0.15, 0.15, 0.15, 0.15, 0.15, 0.15),
    "gauche": (0.15, 0.15, 0.15, 0.15, 0.15, 0.15),
    "face": (0.15, 0.225, 0.225, 0.15, 0.15),
    "dos": (0.225, 0.225, 0.15, 0.15, 0.15),
}

# Images où un pied touche le sol : un bruit de pas y est joué.
IMAGES_APPUI_MARCHE = {"droite": (1, 4), "gauche": (1, 4), "face": (1, 3), "dos": (0, 2)}

############################################### attaques du joueur ##############################################

# Un appui court lance l'attaque normale (épée ou couteau), un appui long l'attaque spéciale
# sélectionnée. DUREE_APPUI_LONG doit rester sous 0,3 s : au-delà, le couteau serait déjà parti.
DUREE_APPUI_LONG = 0.25
DELAI_MOLETTE = 0.2           # s : les crans de molette plus rapprochés ne comptent que pour un
TECHNIQUE_DE_DEPART = "lame"
TIR_DE_DEPART = "comete"

# Coup d'épée. La zone de frappe est un rectangle devant le joueur, mesuré en px depuis ses pieds.
DEGATS_EPEE = 7
DUREE_IMAGE_ATTAQUE = 0.15    # 4 images = 0,6 s
IMAGES_FRAPPE = (3,)          # images où l'épée touche
PORTEE_EPEE = 45
ZONE_EPEE_HAUT = 60
ZONE_EPEE_BAS = 25

# Techniques au contact. Les dégâts sont ceux d'un coup : le tourbillon en porte 2, les éclairs 4.
# Pendant une technique, les dégâts reçus sont multipliés par FACTEUR_DEGATS_TECHNIQUE.
DEGATS_TECHNIQUES = {"lame": 30, "tourbillon": 12, "ruee": 16, "eclairs": 10}
COUTS_PM_TECHNIQUES = {"lame": 30, "tourbillon": 20, "ruee": 15, "eclairs": 30}
FACTEUR_DEGATS_TECHNIQUE = 0.5

# Zones des techniques, en px depuis les pieds du joueur : un rectangle devant lui pour la lame
# et la ruée, une ellipse au sol (demi-largeur, demi-hauteur) pour le tourbillon et les éclairs
ZONE_TECHNIQUE_BAS = 25
PORTEE_LAME = 160
HAUT_LAME = 40
PORTEE_RUEE = 95
HAUT_RUEE = 45
RAYON_TOURBILLON = (90, 40)
RAYON_ECLAIRS = (100, 45)

# Déplacement pendant la ruée, arrêté par les murs et les monstres
DISTANCE_RUEE = 180
VITESSES_RUEE = (1, 1, 0.9, 0.7, 0.45, 0.2)   # vitesse relative à chaque image

# Projectiles du joueur et des monstres
VITESSE_TIR = 1.5             # vitesse par défaut
HITBOX_PROJECTILE = (12, 12)  # px, pour un projectile de taille 1
ECHELLE_PROJECTILES = 2
DEBUT_ESTOMPE = 0.6           # part de la portée à partir de laquelle il devient transparent

# Lancer de couteau, qui part à la fin de l'animation
DEGATS_COUTEAU = 5
PORTEE_COUTEAU = 300
HITBOX_COUTEAU = 2            # agrandissement de sa hitbox, pour toucher plus facilement
ECHELLE_COUTEAUX = 1
DUREE_IMAGE_LANCER = 0.15     # 2 images : un couteau toutes les 0,3 s

# Tirs spéciaux, qui coûtent des PM et un couteau par lame lancée
DEGATS_TIRS = {"eventail": 12, "couronne": 12, "comete": 17, "eclair": 10}
COUTS_PM_TIRS = {"eventail": 5, "couronne": 15, "comete": 10, "eclair": 10}

# Comète : elle explose sur le premier monstre touché, le seul blessé
PORTEE_COMETE = 450
VITESSE_COMETE = VITESSE_TIR * 1.5
DECALAGE_COMETE = 12                      # px entre l'avant de l'image et le centre de la hitbox
DUREE_IMAGE_EXPLOSION_COMETE = 0.075

# Éventail : lames réparties sur ANGLE_EVENTAIL degrés
NB_LAMES_EVENTAIL = 5
ANGLE_EVENTAIL = 90
PORTEE_EVENTAIL = 300
VITESSE_EVENTAIL = VITESSE_TIR * 1.2

# Couronne : les lames tournent autour du joueur et blessent au contact, puis partent dans toutes les directions
NB_LAMES_COURONNE = 6
ANGLE_COURONNE = 360
PORTEE_COURONNE = 350
VITESSE_COURONNE = VITESSE_TIR * 1.5
DEGATS_CONTACT_COURONNE = 4               # à chaque passage d'une lame
RAYONS_COURONNE = (66, 44)                # ellipse balayée par les lames, en px

# Couteau-éclair : il paralyse chaque monstre touché
PORTEE_COUTEAU_ECLAIR = 450
VITESSE_COUTEAU_ECLAIR = VITESSE_TIR * 1.5
PARALYSIE_COUTEAU_ECLAIR = 2.0

# Ricochet du couteau-éclair, vers le monstre le plus proche pas encore touché
RAYON_RICOCHET = 220                      # px : distance maximale d'un saut
REBONDS_RICOCHET = 3
INTERVALLE_RICOCHET = 0.15
FORCES_ARC = (1, 1, 0.6, 0.3)             # opacité de l'arc électrique à chaque image
DUREE_IMAGE_ARC = 0.05
DUREE_IMAGE_IMPACT_ECLAIR = 0.05

# Apparence d'un monstre paralysé : teinté de bleu et parcouru de petits éclairs
COULEUR_PARALYSIE = (80, 160, 255)
PART_COULEUR_PARALYSIE = 0.45             # 0 = image normale, 1 = tout bleu
NB_ECLAIRS_PARALYSIE = 3
PERIODE_ECLAIRS_PARALYSIE = 0.08          # s entre deux changements de place des éclairs

################################################# loot du joueur ################################################

# Le loot dépend du produit C × T (classe × type du monstre). Il détermine l'XP gagnée et la taille
# des potions, qui fixe à son tour le nombre de couteaux.
XP_PAR_CT = 2
CT_POTION_MOYENNE = 4
CT_POTION_GRANDE = 8

# Potions de vie ou de mana : PV ou PM rendus selon leur taille
TAILLES_POTIONS = ("petite", "moyenne", "grande")
SOIN_POTIONS = {"petite": 10, "moyenne": 25, "grande": 50}
MANA_POTIONS = {"petite": 10, "moyenne": 25, "grande": 50}
PROBA_FIOLE_MANA = 0.5
RESERVE_POTIONS_MAX = 5       # par sorte : 5 de vie et 5 de mana

# Le soin est progressif, et le joueur clignote tant qu'il dure
VITESSE_SOIN = 30             # points rendus par seconde
COULEUR_SOIN = {"vie": (80, 255, 110), "mana": (80, 160, 255)}
PART_COULEUR_SOIN = 0.55
PERIODE_CLIGNOTEMENT_SOIN = 0.15

# Couteaux en poche, et nombre (min, max) par tas selon la taille des potions du même monstre
COUTEAUX_DEPART = 10
COUTEAUX_MAX = 99
COUTEAUX_LOOT = {"petite": (1, 3), "moyenne": (3, 6), "grande": (6, 10)}

# Objets au sol : taille, et zone de ramassage en px
ECHELLE_ITEMS = 2
HITBOX_POTION = (40, 40)
HITBOX_COUTEAUX = (40, 40)

# Un objet au sol clignote de plus en plus vite avant de disparaître (s depuis son apparition)
CLIGNOTEMENT_LENT = 5.0
CLIGNOTEMENT_RAPIDE = 8.0
DUREE_VIE_ITEM = 10.0
DUREE_TEMPS_CLIGNOTEMENT = 0.15

################################################# sons du joueur ################################################

# Déplacements
SON_PAS = Son(variantes("Pas_DA"), 0.2)
SON_ESQUIVE = Son("Esquive_DE.wav", 0.2)

# Coups reçus et mort. Des coups rapprochés ne donnent qu'un cri toutes les ECART_CRIS_TOUCHE s.
SON_TOUCHE = Son("CriTouche.wav", 0.1)
ECART_CRIS_TOUCHE = 0.4
SON_PARADE = Son(variantes("Parade_EH"), 0.1)
SON_GEMISSEMENT_MORT = Son("GemissementMort_KC134.wav", 0.07)
MUSIQUE_MORT_JOUEUR = Son("MortJoueur_KC119.wav", 0.3)

# Changement d'armure
SON_TRANSFORMATION = Son("TransformationArmure_KC114.wav", 0.3)

# Attaques normales
SON_EPEE = Son("AttaqueDroite.wav", 0.2)
SON_COUTEAU = Son(variantes("LancerCouteau_DT", 3), 0.15)

# Techniques au contact
SONS_TECHNIQUES = {
    "lame": Son("LameDeLumiere.wav", 0.6),
    "tourbillon": Son("Tourbillon.wav", 0.8),
    "ruee": Son("RueeOffensive.wav", 0.6),
    "eclairs": Son("DechainementEclairs.wav", 0.9),
}

# Tirs spéciaux : chargement, vol, impact
SONS_TIRS = {
    "comete": trio("Comete_T1.wav", "Comete_P1.wav", "Comete_I9.wav", 0.6),
    "eclair": trio("Eclair_T6.wav", "Eclair_P6.wav", "Eclair_I15.wav", 0.6),
    "eventail": trio("Eventail_T1.wav", "Eventail_P10.wav", "Eventail_I18.wav", 0.6),
    "couronne": trio("Couronne_T12.wav", "Couronne_P10.wav", "Couronne_I18.wav", 0.8),
}

# Fondu par défaut (ms) qui coupe le son de vol d'un projectile quand il touche quelque chose
FONDU_SON_VOL = 30

# Potions : début du nom des fichiers, complété par un numéro (_01 à _12) égal au nombre de
# notes de la mélodie. Il est choisi pour que la mélodie dure autant que le soin.
SON_POTION_VIE = Son("SoinVie_CG", 0.3)
SON_POTION_MANA = Son("SoinMana_CH", 0.3)
NB_SONS_POTION = 12
DUREE_NOTE_POTION = 0.15

# Action impossible (plus de couteaux, pas assez de PM…), répétée au plus toutes les ECART_IMPOSSIBLE s
SON_IMPOSSIBLE = Son("ActionImpossible.wav", 0.6)
ECART_IMPOSSIBLE = 0.5

############################################ apparitions des monstres ###########################################

# Les monstres d'un étage : NB_MONSTRES_A_DISTANCE à distance, les autres au contact
NB_MONSTRES = 12
NB_MONSTRES_A_DISTANCE = 5
MAX_MAGES = 3

# Probabilité (%) de chaque classe, par étage. La dernière ligne sert aussi aux étages suivants.
PROBA_CLASSES = {             # étage: (classe 1, classe 2, classe 3)
    1: (70, 30, 0),
    2: (40, 40, 20),
    3: (20, 50, 30),
    4: (10, 50, 40),
}

# Probabilité (%) de chaque type, par étage, selon le nombre de types de l'espèce
PROBA_TYPES_4 = {             # slime, squelette
    1: (50, 20, 20, 10),
    2: (20, 30, 30, 20),
    3: (10, 25, 35, 30),
    4: (0, 20, 40, 40),
}
PROBA_TYPES_3 = {             # basilic, fantôme, minotaure
    1: (50, 30, 20),
    2: (30, 40, 30),
    3: (10, 50, 40),
    4: (0, 50, 50),
}
PROBA_TYPES_2 = {             # mage
    1: (80, 20),
    2: (70, 30),
    3: (50, 50),
    4: (30, 70),
}

######################################## constantes communes aux monstres #######################################

# Chaque espèce a une classe (1 à 4) et plusieurs types, du plus faible au plus fort. Dans les
# sections suivantes, un dictionnaire {type: valeur} donne une valeur par type, et :
#   STATS     (PV, défense, dégâts ajoutés à chaque attaque, vitesse, secondes entre deux attaques)
#   HITBOX    base du corps, en px du sprite, multipliée par l'ÉCHELLE du type
#   AGRO      longueur du chemin jusqu'au joueur, en px, sous laquelle le monstre le poursuit
#   POIDS     probabilité relative de choisir cette attaque
#   SPRITES   nombre d'images d'un projectile : la tête, puis sa traînée
#   DECALAGE_BAS   px du sprite dessinés sous les pieds du monstre

# Poursuite du joueur, abandonnée au-delà de AGRO + MARGE_ABANDON
MARGE_ABANDON = 250
DELAI_CARTE_CHEMINS = 0.15    # s entre deux calculs des chemins

# Placement des monstres au contact, sur les côtés du joueur plutôt qu'en biais
APPROCHE_FACE = 150           # px : distance à partir de laquelle il vise une place autour du joueur
POIDS_ALIGNEMENT = 2          # correction de l'écart vertical, par rapport à l'horizontal
DETOUR_PLACE_BIAIS = 100      # px de détour acceptés avant de se placer au-dessus ou en dessous
GARDER_PLACE = 50             # px d'avantage à la place déjà visée, pour ne pas hésiter
PORTEE_MONSTRES = 20          # px : portée par défaut d'une attaque au contact

# Placement des monstres à distance, dans l'un des 8 axes de tir
DISTANCE_TIR_MONSTRES = 200
DISTANCES_TIR_REPLI = (160, 120, 80)   # essayées dans l'ordre si la première est impossible
ECART_MIN_TIR = 4 * TAILLE_CASE        # en dessous, il ne tire pas
TOLERANCE_PLACEMENT = 10
FACTEUR_VITESSE_RECUL = 0.5

# Un monstre touché est immobilisé et clignote en rouge (le joueur clignote aussi)
IMMOBILISATION_TOUCHE = 0.2
DUREE_CLIGNOTEMENT = 0.1
PERIODE_CLIGNOTEMENT = 0.05
COULEUR_TOUCHE = (255, 0, 0)

# Lueur d'un monstre renforcé par le sceau de soutien d'un mage
DUREE_LUEUR_RENFORT = 0.6
PERIODE_LUEUR_RENFORT = 0.1
COULEUR_RENFORT = (170, 110, 255)

# Durée d'une image, en s
DUREE_IMAGE_ANIMATION = 0.15
DUREE_IMAGE_MORT = 0.1

# Barres de vie : (longueur en px, épaisseur en px, % de PV représentés par 1 px)
BARRE_VIE_MONSTRES = (20, 2, 5)
BARRE_VIE_DRAGON = (50, 4, 2)
MARGE_BARRE_VIE = 3
COULEUR_BARRE_VIE = (220, 30, 30)

# Attaques en colonnes (mages et dragon)
INTERVALLE_COLONNES = 0.7     # s entre le départ de deux colonnes

# Brûlure du joueur (slime de feu, dragon, lave), qui ignore la défense et le bouclier
DEGATS_BRULURE = 1
INTERVALLE_BRULURE = 1.0
COUPS_BRULURE = 7

# Flammes dessinées sur le joueur qui brûle, dimensions en px
NB_FLAMMES_BRULURE = 4
DUREE_FLAMME_BRULURE = 0.45
HAUTEUR_FLAMME_BRULURE = 13
LARGEUR_FLAMME_BRULURE = 7
MONTEE_FLAMME_BRULURE = 8
EXTINCTION_BRULURE = 0.6      # s : les flammes rapetissent à la fin de la brûlure
COULEURS_FLAMMES_BRULURE = (  # du bord au cœur : (couleur, part de la largeur, part de la hauteur)
    ((196, 70, 54), 1.0, 1.0),
    ((240, 152, 62), 0.65, 0.72),
    ((250, 226, 140), 0.32, 0.4),
)

########################################### sons communs aux monstres ###########################################

# Le volume baisse avec la distance au joueur : il est entier jusqu'à DISTANCE_SON_PLEIN px,
# puis descend régulièrement et vaut POIDS_SON_BORD à DISTANCE_SON_BORD px (le bord de la vue)
DISTANCE_SON_PLEIN = 50
DISTANCE_SON_BORD = 860
POIDS_SON_BORD = 0.5

# Multiplie le volume des monstres après la mort du joueur, pour laisser entendre la musique
ATTENUATION_MONSTRES_MORT = 0.5

# Fondu (ms) qui coupe le son d'une attaque en charge si le monstre meurt
FONDU_SON_CHARGE = 100

# Fondu (ms) qui coupe le son d'une colonne (sceau d'un mage, colonne de feu du dragon) si son lanceur meurt
FONDU_SON_COLONNE = 100

##################################################### slimes ####################################################

# Classe 1, au contact : mini, moyen, gros, gros slime de feu
STATS_SLIME = {
    1: (20, 0, 0, 0.2, 1.5),
    2: (30, 0, 0, 0.2, 1.5),
    3: (40, 1, 0, 0.2, 1.5),
    4: (40, 1, 0, 0.4, 1.5),
}
HITBOX_SLIME = (18, 9)
ECHELLES_SLIME = {1: 2, 2: 2.25, 3: 2.5, 4: 2.75}
AGRO_SLIME = 200

# Attaque au contact
DEGATS_CONTACT_SLIME = {1: 2, 2: 3, 3: 5, 4: 7}
IMAGE_COUP_SLIME = 2          # image où le coup porte

# Tir (types 3 et 4)
DEGATS_TIR_SLIME = {3: 5, 4: 7}
PORTEE_TIR_SLIME = 250
TAILLES_TIR_SLIME = {3: 1, 4: 2}
SPRITES_TIR_SLIME = {3: 1, 4: 1}
VITESSES_TIR_SLIME = {3: 350 / VITESSE_REFERENCE, 4: 450 / VITESSE_REFERENCE}

# Types dont les attaques brûlent le joueur
TYPES_BRULANTS_SLIME = (4,)

################################################ sons des slimes ################################################

# Glissement, joué quand la marche arrive à l'image IMAGE_SON_MARCHE_SLIME (corps écrasé)
IMAGE_SON_MARCHE_SLIME = 1
SONS_MARCHE_SLIME = {
    1: Son(variantes("MarcheSlime1_GF"), 0.1),
    2: Son(variantes("MarcheSlime2_GE"), 0.1),
    3: Son(variantes("MarcheSlime3_FJ"), 0.1),
    4: Son(variantes("MarcheSlime4_FU"), 0.05),
}

# Attaque au contact
SONS_ATTAQUE_SLIME = {
    1: Son("AtkSlime1_GS.wav", 0.15),
    2: Son("AtkSlime2_GR.wav", 0.1),
    3: Son("AtkSlime3_GV.wav", 0.1),
    4: Son("AtkSlime4_GY.wav", 0.1),
}

# Tir : vol, puis impact sur le joueur ou un mur
SONS_VOL_SLIME = {3: Son("VolSlime3_P26.wav", 0.1), 4: Son("VolSlime4_P29.wav", 0.1)}
SONS_IMPACT_SLIME = {3: Son("ImpactSlime3_I43.wav", 0.1), 4: Son("ImpactSlime4_I46.wav", 0.1)}

# Coup reçu
SONS_TOUCHE_SLIME = {
    1: Son("ToucheSlime_HD.wav", 0.1),
    2: Son("ToucheSlime_HD.wav", 0.1),
    3: Son("ToucheSlime_HD.wav", 0.1),
    4: Son("ToucheSlime4_HI.wav", 0.15),
}

#################################################### basilics ###################################################

# Classe 1, à distance : marron, bleu, bleu aux yeux rouges
STATS_BASILIC = {
    1: (20, 0, 0, 0.4, 3),
    2: (25, 0, 0, 0.4, 3),
    3: (30, 1, 0, 0.6, 2.5),
}
HITBOX_BASILIC = (15, 8)
ECHELLES_BASILIC = {1: 2, 2: 2.25, 3: 2.5}
AGRO_BASILIC = 450

# Crachat acide
DEGATS_TIR_BASILIC = {1: 4, 2: 5, 3: 7}
PORTEE_TIR_BASILIC = 450
TAILLES_TIR_BASILIC = {1: 1, 2: 1.5, 3: 2}
SPRITES_TIR_BASILIC = {1: 1, 2: 1, 3: 1}
VITESSES_TIR_BASILIC = {1: 400 / VITESSE_REFERENCE, 2: 400 / VITESSE_REFERENCE, 3: 1.5}

# Regard pétrifiant (type 3) : un cône de lumière part de son œil et fige le joueur, sauf
# si celui-ci tourne le dos au basilic ou s'abrite derrière son bouclier
POIDS_REGARD_BASILIC = 0.5         # le crachat a un poids de 1
IMAGES_REGARD_BASILIC = 14
DUREE_IMAGE_REGARD = 0.09
IMAGES_COUP_REGARD = (7, 8, 9, 10) # images où la lumière pétrifie
LONGUEUR_REGARD = 230              # px
DEMI_ANGLE_REGARD = 18             # degrés
DECALAGES_BAS_REGARD = {"droite": 13, "diag_haut": -3, "diag_bas": 67}
PETRIFICATION = 2.0                # s
TEINTE_PIERRE = (205, 214, 232)

############################################### sons des basilics ###############################################

# Battement d'ailes, joué quand la marche arrive à l'image IMAGE_AILES_BASILIC (ailes rabattues)
IMAGE_AILES_BASILIC = 2
SON_AILES_BASILIC = Son(variantes("AilesBasilic_EV"), 0.03)

# Attaques : crachat (départ, puis impact sur le joueur ou un mur) et regard
SON_CRACHAT_BASILIC = Son("CrachatBasilic_P16.wav", 0.1)
SON_IMPACT_CRACHAT_BASILIC = Son("CrachatBasilic_I27.wav", 0.1)
SON_REGARD_BASILIC = Son("RegardBasilic_FA.wav", 0.2)

# Coup reçu
SON_TOUCHE_BASILIC = Son("ToucheBasilic_C22.wav", 0.075)

################################################### squelettes ##################################################

# Classe 2, au contact : petit, couronné or, couronné bleu, bleu aux yeux rouges
STATS_SQUELETTE = {
    1: (20, 1, 0, 0.6, 1),
    2: (25, 1, 0, 0.6, 1),
    3: (30, 2, 0, 0.6, 1),
    4: (30, 2, 0, 0.6, 1),
}
HITBOX_SQUELETTE = (12, 7)
ECHELLES_SQUELETTE = {1: 3, 2: 3.25, 3: 3.5, 4: 3.75}
AGRO_SQUELETTE = 300

# Coup d'épée
DEGATS_CONTACT_SQUELETTE = {1: 4, 2: 5, 3: 6, 4: 8}
IMAGE_COUP_SQUELETTE = 2
POIDS_CONTACT_SQUELETTE = 0.6

# Os qui jaillissent du sol (types 3 et 4), en anneaux de plus en plus larges : devant
# le type 3, tout autour du type 4
DEGATS_OS_SQUELETTE = {3: 8, 4: 10}
POIDS_OS_SQUELETTE = 0.4
PORTEE_OS_SQUELETTE = 30
IMAGES_OS_SQUELETTE = 11
DUREE_IMAGE_OS_SQUELETTE = 0.6 / IMAGES_OS_SQUELETTE
RAYONS_OS_SQUELETTE = ((4, 11), (5, 19), (6, 27), (7, 27), (8, 27))   # (image, rayon en px du sprite)
OS_DEVANT_SEULEMENT = {3: True, 4: False}
DECALAGE_BAS_OS_SQUELETTE = {3: 13, 4: 14}

# Onde de choc à distance (types 3 et 4)
DEGATS_TIR_SQUELETTE = {3: 6, 4: 8}
PORTEE_TIR_SQUELETTE = 300
TAILLES_TIR_SQUELETTE = {3: 1.5, 4: 2}
SPRITES_TIR_SQUELETTE = {3: 1, 4: 1}
VITESSES_TIR_SQUELETTE = {3: 1.5, 4: 1.5}

############################################## sons des squelettes ##############################################

# Pas, joués aux images de marche où un pied se pose
IMAGES_SON_MARCHE_SQUELETTE = (0, 2)
SON_MARCHE_SQUELETTE = Son(variantes("MarcheSquelette_IB"), 0.2)

# Attaques au contact
SON_EPEE_SQUELETTE = Son("AtkSquelette_ID.wav", 0.2)
SONS_OS_SQUELETTE = {3: Son("OsSquelette3_II.wav", 0.5), 4: Son("OsSquelette4_IN.wav", 0.5)}

# Onde de choc, coupée en fondu (ms) quand elle touche le joueur ou un mur
SONS_ONDE_SQUELETTE = {3: Son("OndeSquelette3_P49.wav", 0.1), 4: Son("OndeSquelette4_P49.wav", 0.1)}
FONDU_ONDE_SQUELETTE = 80

# Coup reçu
SON_TOUCHE_SQUELETTE = Son(variantes("ToucheSquelette_IF"), 0.3)

#################################################### fantômes ###################################################

# Classe 2, à distance : gris, noir, gros noir
STATS_FANTOME = {
    1: (20, 1, 0, 0.4, 3),
    2: (25, 1, 0, 0.4, 3),
    3: (30, 2, 0, 0.4, 2.5),
}
HITBOX_FANTOME = (12, 7)
ECHELLES_FANTOME = {1: 2, 2: 2.25, 3: 2.5}
AGRO_FANTOME = 450

# Tir : boule de brume (types 1 et 2) ou laser (type 3)
DEGATS_TIR_FANTOME = {1: 5, 2: 7, 3: 9}
POIDS_TIR_FANTOME = {1: 1, 2: 1, 3: 0.6}
PORTEE_TIR_FANTOME = {1: 550, 2: 550, 3: 825}
TAILLES_TIR_FANTOME = {1: 1, 2: 1.5, 3: 2}
SPRITES_TIR_FANTOME = {1: 1, 2: 1, 3: 7}
VITESSES_TIR_FANTOME = {1: 1.5, 2: 1.5, 3: 1180 / VITESSE_REFERENCE}
ESPACEMENT_TIR_FANTOME = 3    # images entre deux sprites du laser ; accordé à sa vitesse pour qu'ils se touchent
IMMOBILISATION_TIR_FANTOME = {1: 0, 2: 0, 3: 1}   # s sur place après le tir

# Laser chargé (type 3), plus long et plus puissant, annoncé par une animation de charge
DEGATS_LASER_CHARGE_FANTOME = 15
POIDS_LASER_CHARGE_FANTOME = 0.4
IMAGES_CHARGE_FANTOME = 32
DUREES_CHARGE_FANTOME = (0.06,) * IMAGES_CHARGE_FANTOME
DELAI_VISEE_LASER_CHARGE = 1.0            # s après le début de la charge : la direction ne change plus
PORTEE_LASER_CHARGE_FANTOME = 1000
SPRITES_LASER_CHARGE_FANTOME = 12
DUREE_IMAGE_LASER_CHARGE = 0.05
IMMOBILISATION_LASER_CHARGE_FANTOME = 1

############################################### sons des fantômes ###############################################

# Souffle de brume, joué quand la marche arrive à l'image IMAGE_SON_MARCHE_FANTOME (corps au plus haut)
IMAGE_SON_MARCHE_FANTOME = 1
SONS_MARCHE_FANTOME = {
    1: Son(variantes("MarcheFantome1_HR"), 0.05),
    2: Son(variantes("MarcheFantome2_HN"), 0.05),
    3: Son(variantes("MarcheFantome3_HS"), 0.05),
}

# Tir, coupé en fondu (ms) quand il touche le joueur ou un mur
SONS_TIR_FANTOME = {
    1: Son("VolFantome1_P34.wav", 0.1),
    2: Son("VolFantome2_P32.wav", 0.1),
    3: Son("LaserFantome3_P35.wav", 0.1),
}
FONDUS_TIR_FANTOME = {1: 30, 2: 30, 3: 300}

# Laser chargé
SON_CHARGE_FANTOME = Son("ChargeFantome3_HV.wav", 0.1)
SON_LASER_CHARGE_FANTOME = Son("LaserChargeFantome3_P43.wav", 0.1)
FONDU_LASER_CHARGE_FANTOME = 550

################################################### minotaures ##################################################

# Classe 3, au contact : marron, bleu, rouge
STATS_MINOTAURE = {
    1: (30, 2, 0, 0.6, 2),
    2: (40, 2, 0, 0.6, 2),
    3: (50, 2, 0, 0.6, 2),
}
HITBOX_MINOTAURE = (15, 8)
ECHELLES_MINOTAURE = {1: 2, 2: 2.25, 3: 2.5}
AGRO_MINOTAURE = 300

# Coup de hache
DEGATS_HACHE_MINOTAURE = {1: 7, 2: 10, 3: 15}
IMAGE_COUP_MINOTAURE = 2
POIDS_HACHE_MINOTAURE = 0.7

# Tourbillon (type 3) : 2 images de préparation, 4 par tour avec un coup à chaque tour,
# puis 12 d'étourdissement. Le nombre de tours doit correspondre à la planche.
DEGATS_TOURBILLON_MINOTAURE = 5   # par coup
POIDS_TOURBILLON_MINOTAURE = 0.3
PORTEE_TOURBILLON_MINOTAURE = 30
TOURS_TOURBILLON_MINOTAURE = 6
IMAGES_TOURBILLON_MINOTAURE = 2 + 4 * TOURS_TOURBILLON_MINOTAURE + 12
DUREES_TOURBILLON_MINOTAURE = (0.2, 0.46) + (0.08,) * (4 * TOURS_TOURBILLON_MINOTAURE) + (0.125,) * 12
IMAGES_COUP_TOURBILLON_MINOTAURE = tuple(2 + 4 * k for k in range(TOURS_TOURBILLON_MINOTAURE))

# Onde de choc à distance (types 2 et 3)
DEGATS_TIR_MINOTAURE = {2: 10, 3: 15}
PORTEE_TIR_MINOTAURE = 300
TAILLES_TIR_MINOTAURE = {2: 1.5, 3: 2}
SPRITES_TIR_MINOTAURE = {2: 1, 3: 3}
VITESSES_TIR_MINOTAURE = {2: 1.5, 3: 1.5}
ESPACEMENT_TIR_MINOTAURE = 3      # images entre deux sprites de la traînée

############################################## sons des minotaures ##############################################

# Pas, joué quand la marche arrive à l'image IMAGE_SON_MARCHE_MINOTAURE (sabot posé)
IMAGE_SON_MARCHE_MINOTAURE = 1
SON_MARCHE_MINOTAURE = Son(variantes("MarcheMinotaure_JB"), 0.3)

# Attaques au contact
SON_HACHE_MINOTAURE = Son("AtkMinotaure_JT.wav", 0.55)
SON_TOURBILLON_MINOTAURE = Son("TourbillonMinotaure3_KA.wav", 0.4)

# Onde de choc, coupée en fondu (ms) quand elle touche le joueur ou un mur
SONS_ONDE_MINOTAURE = {2: Son("OndeMinotaure2_JX.wav", 0.1), 3: Son("OndeMinotaure3_KB.wav", 0.15)}
FONDU_ONDE_MINOTAURE = 80

# Coup reçu
SON_TOUCHE_MINOTAURE = Son(variantes("ToucheMinotaure_JQ"), 0.15)

##################################################### mages #####################################################

# Classe 3, à distance : gris (type 1) et violet (type 3). Il n'y a pas de type 2.
STATS_MAGE = {
    1: (20, 2, 0, 0.6, 2.5),
    3: (30, 2, 0, 0.6, 2),
}
HITBOX_MAGE = (14, 6)
ECHELLES_MAGE = {1: 2, 3: 2.25}
AGRO_MAGE = 450

# Frappe du bâton au contact (type 3)
DEGATS_CONTACT_MAGE = {3: 10}
PORTEE_CONTACT_MAGE = 30
IMAGES_CONTACT_MAGE = 11
IMAGE_COUP_MAGE = 5
DUREES_CONTACT_MAGE = (0.15, 0.12, 0.14, 0.22, 0.06, 0.12, 0.10, 0.10, 0.10, 0.10, 0.10)
DECALAGE_BAS_CONTACT_MAGE = 22

# Sceau d'attaque : un cercle se trace sous le joueur, se charge, puis un pilier d'énergie en jaillit
DEGATS_SCEAU_MAGE = {1: 10, 3: 15}
REPETITIONS_SCEAU_MAGE = {1: 2, 3: 3}     # nombre de piliers à la suite
PORTEE_SCEAU_MAGE = 520
RAYONS_SCEAU_MAGE = (40, 18)              # demi-axes de la zone touchée, en px
MOMENTS_SCEAU_MAGE = {1: 1.65, 3: 0.75}   # s avant que le pilier ne touche

# Animation du sceau d'attaque : suites de (image, durée en s), à accorder avec MOMENTS_SCEAU_MAGE
IMAGES_SCEAU_MAGE = 17
IMAGES_DESSUS_SCEAU_MAGE = tuple(range(9, 15))   # images dessinées devant les personnages
CENTRE_SCEAU_MAGE = (24, 84)                     # centre du cercle dans l'image, en px du sprite
SEQUENCE_SCEAU_MAGE1 = (tuple((i, 0.08) for i in range(0, 4))           # tracé
                        + tuple((i, 0.15) for i in range(4, 8)) * 2     # charge, jouée deux fois
                        + ((8, 0.06),)                                  # éclair
                        + tuple((i, 0.07) for i in range(9, 15))        # pilier
                        + ((15, 0.12), (16, 0.12)))                     # extinction
SEQUENCE_SCEAU_MAGE3 = (tuple((i, 0.06) for i in range(0, 4))
                        + tuple((i, 0.10) for i in range(4, 8))
                        + ((8, 0.05),)
                        + tuple((i, 0.06) for i in range(9, 15))
                        + ((15, 0.10), (16, 0.10)))
SEQUENCES_SCEAU_MAGE = {1: SEQUENCE_SCEAU_MAGE1, 3: SEQUENCE_SCEAU_MAGE3}

# Geste du mage qui lance le sceau d'attaque
IMAGES_LANCER_MAGE = 8
DUREES_LANCER_MAGE = (0.10, 0.10, 0.14, 0.05, 0.12, 0.12, 0.10, 0.10)

# Sceau de soutien : il soigne les monstres proches et, pour le type 3, augmente leurs dégâts
PROBA_SOUTIEN_MAGE = 0.3                  # sinon, le mage lance le sceau d'attaque
RAYONS_SOUTIEN_MAGE = (112, 48)           # demi-axes de la zone, en px du sprite
SOIN_SOUTIEN_MAGE = 0.5                   # part des PV max rendue
BONUS_SOUTIEN_MAGE = {1: 0, 3: 2}         # dégâts ajoutés à chaque sceau
BONUS_MAX_SOUTIEN_MAGE = 5                # bonus total maximal d'un monstre
IMAGES_SOUTIEN_MAGE = 18
IMAGE_EFFET_SOUTIEN_MAGE = 13             # image où les monstres sont renforcés
DUREES_SOUTIEN_MAGE = (0.15, 0.12, 0.16, 0.06, 0.10, 0.08, 0.08, 0.08, 0.12,
                       0.12, 0.12, 0.12, 0.08, 0.12, 0.12, 0.12, 0.14, 0.14)
DECALAGE_BAS_SOUTIEN_MAGE = 46

################################################# sons des mages ################################################

# Anneau d'air, joué quand la marche arrive à l'image IMAGE_SON_MARCHE_MAGE
IMAGE_SON_MARCHE_MAGE = 1
SON_MARCHE_MAGE = Son(variantes("MarcheMage_KC10"), 0.07)

# Sceaux. Celui d'attaque est joué à chaque pilier.
SONS_SCEAU_MAGE = {1: Son("SceauMage1_KC23.wav", 0.9), 3: Son("SceauMage3_KC23.wav", 0.9)}
SON_SOUTIEN_MAGE = Son("SoutienMage_KC20.wav", 0.5)

##################################################### dragon ####################################################

# Classe 4, seul dans sa salle. Le « type » est ici la phase du combat : les constantes
# en DRAGON2 sont propres à la phase 2.
STATS_DRAGON = {
    1: (300, 3, 0, 0.6, 2),
    2: (300, 4, 0, 0.6, 2),
}
HITBOX_DRAGON = (68, 66)      # tout le corps, et pas seulement sa base
ECHELLES_DRAGON = {1: 2, 2: 2.5}
AGRO_DRAGON = 1000

# Rugissement quand il détecte le joueur, puis au début de la phase 2 : suite de (image, durée en s)
IMAGES_RUGISSEMENT_DRAGON = 9
SEQUENCE_RUGISSEMENT_DRAGON = ((0, 0.12), (1, 0.12), (2, 0.18), (3, 0.24), (4, 0.05),
                               *((5, 0.10), (6, 0.12), (7, 0.14)) * 5,   # ondes répétées pendant le cri
                               (8, 0.22))

# Battement d'ailes au contact (phase 1). Les portées partent du bord de la hitbox.
DEGATS_ONDE_DRAGON = 15
POIDS_ONDE_DRAGON = 0.6
PORTEE_ONDE_DRAGON = 60
IMAGE_COUP_ONDE_DRAGON = 2

# Combustion au contact (phase 1) : des flammes entourent son corps
DEGATS_COMBUSTION_DRAGON = 15
POIDS_COMBUSTION_DRAGON = 0.4
PORTEE_COMBUSTION_DRAGON = 40
IMAGE_COUP_COMBUSTION_DRAGON = 2

# Boule de feu à distance (phase 1)
DEGATS_TIR_DRAGON = 15
POIDS_TIR_DRAGON = 0.7
PORTEE_TIR_DRAGON = 450
TAILLES_TIR_DRAGON = {1: 4}
SPRITES_TIR_DRAGON = {1: 1}
VITESSES_TIR_DRAGON = {1: 1.5}

# Traînée de flammes à distance (les deux phases)
DEGATS_TRAINEE_DRAGON = 15
POIDS_TRAINEE_DRAGON = 0.3
PORTEE_TRAINEE_DRAGON = 600
TAILLE_TRAINEE_DRAGON = 2
SPRITES_TRAINEE_DRAGON = 10
VITESSE_TRAINEE_DRAGON = 3
ESPACEMENT_TRAINEE_DRAGON = 4     # images entre deux flammes
IMMOBILISATION_TRAINEE_DRAGON = 1 # s sur place après le tir
DEGATS_TRAINEE_DRAGON2 = 18
POIDS_TRAINEE_DRAGON2 = 0.3
SPRITES_TRAINEE_DRAGON2 = 16

# Passage en phase 2, quand ses PV tombent à SEUIL_PHASE2_DRAGON de leur maximum.
# Un coup trop puissant ne peut pas les faire descendre plus bas avant la transition.
SEUIL_PHASE2_DRAGON = 0.5
SOIN_PHASE2_DRAGON = 0        # part des PV max rendue
IMAGES_TRANSITION_DRAGON = 18
DUREES_TRANSITION_DRAGON = (0.10, 0.10, 0.10, 0.10, 0.15, 0.15, 0.15, 0.15, 0.06,
                            0.07, 0.08, 0.12, 0.12, 0.10, 0.10, 0.10, 0.15, 0.20)
DECALAGE_BAS_TRANSITION_DRAGON = 12

# Grand battement d'ailes au contact (phase 2)
DEGATS_ONDE_DRAGON2 = 16
POIDS_ONDE_DRAGON2 = 0.6
PORTEE_ONDE_DRAGON2 = 60
IMAGE_COUP_ONDE_DRAGON2 = 2

# Explosion de feu au contact (phase 2)
DEGATS_EXPLOSION_DRAGON2 = 18
POIDS_EXPLOSION_DRAGON2 = 0.4
PORTEE_EXPLOSION_DRAGON2 = 40
IMAGES_EXPLOSION_DRAGON2 = 9
IMAGE_COUP_EXPLOSION_DRAGON2 = 5
DUREES_EXPLOSION_DRAGON2 = (0.08, 0.08, 0.10, 0.14, 0.04, 0.08, 0.10, 0.15, 0.17)

# Colonnes de feu à distance (phase 2), sur le même principe que le sceau d'attaque des mages
DEGATS_COLONNE_DRAGON2 = 16
POIDS_COLONNE_DRAGON2 = 0.7
REPETITIONS_COLONNE_DRAGON2 = 3
PORTEE_COLONNE_DRAGON2 = 2000
RAYONS_COLONNE_DRAGON2 = (40, 18)
MOMENT_COLONNE_DRAGON2 = 1.13

# Animation des colonnes de feu : suite de (image, durée en s), à accorder avec MOMENT_COLONNE_DRAGON2
IMAGES_COLONNE_DRAGON2 = 17
IMAGES_DESSUS_COLONNE_DRAGON2 = tuple(range(9, 15))
CENTRE_COLONNE_DRAGON2 = (24, 100)
SEQUENCE_COLONNE_DRAGON2 = (tuple((i, 0.08) for i in range(0, 4))      # le magma s'étale
                            + tuple((i, 0.17) for i in range(4, 8))    # bouillonnement
                            + ((8, 0.06),)                             # éruption
                            + tuple((i, 0.07) for i in range(9, 15))   # colonne
                            + ((15, 0.14), (16, 0.14)))                # refroidissement

# Mort
DUREES_MORT_DRAGON = (0.14, 0.14, 0.14, 0.07, 0.08, 0.10, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11)

################################################# sons du dragon ################################################

# Vol, joué quand la marche arrive à l'image IMAGE_SON_VOL_DRAGON (ailes rabattues)
IMAGE_SON_VOL_DRAGON = 4
SONS_VOL_DRAGON = {1: Son(variantes("VolDragon1_KC32"), 0.2), 2: Son(variantes("VolDragon2_KC32"), 0.2)}

# Rugissements et transition vers la phase 2
SON_RUGISSEMENT_DRAGON = Son("RugissementDragon_C47.wav", 1.0)
SON_TRANSITION_DRAGON = Son("TransitionDragon_KC105.wav", 0.5)
SON_RUGISSEMENT_DRAGON2 = Son("RugissementDragon2_C50.wav", 1.0)

# Attaques au contact
SONS_AILES_DRAGON = {1: Son("AilesDragon1_KC40.wav", 0.5), 2: Son("AilesDragon2_KC46.wav", 0.5)}
SON_COMBUSTION_DRAGON = Son("CombustionDragon1_KC85.wav", 0.6)
SON_EXPLOSION_DRAGON2 = Son("ExplosionDragon2_KC101.wav", 0.6)

# Attaques à distance, avec le fondu (ms) qui coupe le son quand le tir touche le joueur ou un mur
SON_BOULE_DRAGON = Son("BouleDragon1_KC58.wav", 0.6)
FONDU_BOULE_DRAGON = 100
SONS_TRAINEE_DRAGON = {1: Son("TraineeDragon1_KC52.wav", 1.0), 2: Son("TraineeDragon2_KC56.wav", 1.0)}
FONDU_TRAINEE_DRAGON = {1: 600, 2: 1000}
SON_COLONNE_DRAGON2 = Son("ColonneDragon2_KC74.wav", 0.5)

# Coup reçu et mort
SON_TOUCHE_DRAGON = Son("ToucheDragon_KC81.wav", 0.2)
SON_MORT_DRAGON = Son("MortDragon2_KC111.wav", 1.0)

##################################################### autre #####################################################

# Modes de jeu : (nom du bouton, mode)
CONQUETE = 0
ASCENSION = 1
MODES = (("Conquête du donjon", CONQUETE), ("Ascension illimitée", ASCENSION))

# Difficultés : (nom du bouton, D). Chaque monstre gagne PV_PAR_DIFFICULTE × D PV,
# D points de défense et D points de dégâts.
DIFFICULTES = (("Facile", -1), ("Normal", 0), ("Difficile", 1), ("Cauchemar", 2))
PV_PAR_DIFFICULTE = 5

# Mode Ascension : les monstres se renforcent avec le nombre d'étages franchis
PV_PAR_ETAGE = 2
ETAGES_PAR_DEGAT = 2          # étages à franchir pour + 1 dégât
ETAGES_PAR_DEFENSE = 3        # étages à franchir pour + 1 défense

# Boutons des menus, dimensions en px
LARGEUR_BOUTON = 460
HAUTEUR_BOUTON = 66
ECART_BOUTONS = 14
COULEUR_FOND_MENU = (22, 17, 24)
COULEUR_BOUTON = (43, 34, 42)
COULEUR_BOUTON_SURVOL = (78, 60, 52)
COULEUR_BORD_BOUTON = (110, 92, 70)
COULEUR_DETAIL_BOUTON = (170, 160, 150)   # petite ligne sous le nom du bouton

# Bouton pause, dans le coin en haut à droite de la vue
TAILLE_BOUTON_PAUSE = 56
MARGE_BOUTON_PAUSE = 14

# Écrans de fin et titres
COULEUR_VICTOIRE = (232, 190, 92)
OPACITE_VOILE = 170           # voile sombre posé sur le jeu, de 0 à 255

# Nombre de sons qui peuvent être joués en même temps
NB_CANAUX_SONS = 16
