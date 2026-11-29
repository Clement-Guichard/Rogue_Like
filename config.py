"""Constantes du jeu, regroupées ici pour être modifiées à un seul endroit."""

# --- Fenêtre et grille ---
# La fenêtre occupe PART_ECRAN de l'écran du joueur ; le nombre de cases en
# découle (calculé au lancement, dans Jeu). Plus l'écran est grand, plus
# les étages sont grands.
PART_ECRAN = 0.9
TAILLE_CASE = 15          # côté d'une case, en pixels, indépendant des sprites

# --- Sprites ---
# Les images du pack sont agrandies d'un facteur ENTIER (2) : avec 1,6 par
# exemple, certains pixels deviendraient 1 pixel écran et d'autres 2, et le
# pixel art aurait l'air déformé.
TAILLE_BLOC_PACK = 20
ECHELLE = 2
TAILLE_BLOC = TAILLE_BLOC_PACK * ECHELLE   # un bloc de roche fait 40 px à l'écran
# Bande de collision invisible le long des murs (un quart de bloc = 10 px) :
# les dessins dépassent des hitbox, sans elle ils mordaient sur la roche.
MARGE_MURS = TAILLE_BLOC // 4

FPS = 60
DT_MAX = 0.05             # pas de temps maximal par image, en secondes

# --- Vitesses ---
# Chaque entité a une statistique de vitesse, relative au joueur (1).
# Vitesse réelle en pixels par seconde = vitesse × VITESSE_REFERENCE.
VITESSE_REFERENCE = 225       # px/s pour une vitesse de 1

# --- Joueur ---
HITBOX_JOUEUR = (20, 12)      # px à l'écran : base du corps (ne dépend pas des images)
ECHELLE_JOUEUR = 1            # sprites du chevalier déjà à leur taille (≈ 64 px de haut)
# Les planches de profil (attaque, lancer, protection) n'existent que vers la
# droite : la version gauche est leur miroir. Chaque planche est calée sur le
# CASQUE (les HAUTEUR_CASQUE premières lignes du dessin de sa 1re image) : le
# chevalier ne saute pas de côté en changeant d'animation.
HAUTEUR_CASQUE = 8            # px du sprite
VITESSE_JOUEUR = 1            # la référence
PV_JOUEUR = 100
JOUEUR_INVINCIBLE = True      # en développement : les PV baissent mais le joueur ne meurt pas

XP_MAX = 200                  # l'XP du joueur ne dépasse pas cette valeur
# Armure du chevalier selon son XP (avec le couteau lancé assorti) :
# normale, puis anthracite à XP_ARMURE_ANTHRACITE, puis dorée à XP_ARMURE_DOREE.
XP_ARMURE_ANTHRACITE = 100
XP_ARMURE_DOREE = 200
# Transition quand il change d'armure : une explosion de lumière de 5 images
# jouée sur lui (rouge et noire vers l'anthracite, dorée vers l'or).
# L'armure dessinée change à l'image IMAGE_CHANGEMENT_ARMURE (0 = 1re) :
# la 3e, quand l'explosion est la plus grande et le cache presque entièrement.
DUREE_IMAGE_TRANSITION = 0.15     # s par image : 5 × 0,15 = 0,75 s en tout
IMAGE_CHANGEMENT_ARMURE = 2
# Statistique de dégâts du joueur (comme celle des monstres), indépendante de
# l'arme : DEGATS_BASE_JOUEUR, + 1 tous les XP_PAR_DEGAT points d'XP.
# Un coup inflige : dégâts de l'arme + dégâts du joueur (puis − défense du monstre).
DEGATS_BASE_JOUEUR = 0
XP_PAR_DEGAT = 50             # 0 XP : +0 ; 50 : +1 ; 100 : +2 ; 150 : +3 ; 200 : +4
# À chaque changement d'armure (XP_ARMURE_ANTHRACITE, XP_ARMURE_DOREE), le joueur gagne
# de la défense (retirée de chaque coup reçu) : 0, 2, puis 4 en or.
DEFENSE_PAR_ARMURE = 2

# --- Esquive : appuyer deux fois rapidement sur une flèche (voir Joueur.lire_double_appui) ---
# En combat (au moins un monstre le poursuit) : pas chassé dans les 4 directions,
# sans se retourner (il reste de profil, du côté où il regardait).
# Hors combat : pas d'esquive (voir la course, plus bas).
DELAI_DOUBLE_APPUI = 0.25     # s : temps maximal entre les deux appuis sur la même flèche
DUREE_IMAGE_ESQUIVE = 0.05    # s par image : 6 images = 0,3 s
DISTANCE_ESQUIVE = 90         # px parcourus pendant une esquive (en combat)
# Part de la distance parcourue à chaque image : forte d'un coup (poussée),
# puis elle retombe (freinage). Mêmes valeurs que pour fabriquer les planches.
VITESSES_ESQUIVE = (0.7, 1.0, 0.85, 0.6, 0.3, 0.1)
RECHARGE_ESQUIVE = 0.0        # s d'attente après une esquive (0 : à volonté)
MEMOIRE_DOUBLE_APPUI = 0.3    # s : un double appui fait pendant une esquive (ou une attaque) est gardé
                              # aussi longtemps, et l'esquive suivante part dès que possible
ESQUIVE_INVINCIBLE = False    # True : aucun dégât pendant une esquive

# --- Course : hors combat, après DELAI_COURSE s de marche sans s'arrêter, il va plus vite ---
DELAI_COURSE = 1.0            # s de marche continue avant de courir
FACTEUR_COURSE = 1.5          # vitesse (et rythme de l'animation de marche) multipliés par ce facteur

# --- Loot (page 2 du document de Clément) ---
# Ce que laisse un monstre dépend du produit C × T (classe × type) :
#   XP = XP_PAR_CT × C × T, donnée directement au joueur ;
#   potions : petites si C×T < CT_POTION_MOYENNE, moyennes jusqu'à
#   CT_POTION_GRANDE exclu, grandes au-delà ; 1 ou 2 au hasard, toujours 2
#   à partir de CT_DEUX_POTIONS ;
#   couteaux : un tas de COUTEAUX_LOOT[taille des potions] couteaux (bornes
#   comprises), toujours le maximum (10) à partir de CT_DEUX_POTIONS.
#   Les armes viendront plus tard.
XP_PAR_CT = 2
CT_POTION_MOYENNE = 4
CT_POTION_GRANDE = 8
CT_DEUX_POTIONS = 12
SOIN_POTIONS = {"petite": 10, "moyenne": 25, "grande": 50}   # PV rendus (valeurs provisoires)
HITBOX_POTION = (40, 40)      # px à l'écran : zone où le joueur la ramasse (centrée sur la potion)
COUTEAUX_LOOT = {"petite": (1, 3), "moyenne": (3, 6), "grande": (6, 10)}   # (min, max) par tas
HITBOX_COUTEAUX = (40, 40)    # px à l'écran : zone de ramassage d'un tas de couteaux
# Durée de vie des objets au sol (en secondes depuis leur apparition) :
CLIGNOTEMENT_LENT = 5.0       # dès 5 s : clignote doucement (visible 2 temps sur 3)
CLIGNOTEMENT_RAPIDE = 8.0     # dès 8 s : clignote vite (visible 1 temps sur 3)
DUREE_VIE_ITEM = 10.0         # à 10 s : disparaît
DUREE_TEMPS_CLIGNOTEMENT = 0.15   # s : durée d'un « temps » du clignotement
ECHELLE_ITEMS = 2             # images de potions 10 × 11 → 20 × 22 px à l'écran
# Couteaux détaillés (27/11, planches de 4 × 24 × 11, dessin de 20 × 7) :
# taille 1 pour le couteau lancé et le tas au sol.
ECHELLE_COUTEAUX = 1
ECHELLE_ICONE_COUTEAU = 2     # icône du compteur dans l'interface : 40 × 14 px

# --- Coup d'épée du joueur (touche A) ---
# Réglés par Clément le 27/11 (avant : 7 dégâts, 0,08 s par image).
DEGATS_EPEE = 9               # dégâts de l'arme, auxquels s'ajoutent ceux du joueur
DUREE_IMAGE_ATTAQUE = 0.15    # s par image : le coup dure 4 × 0,15 = 0,6 s
IMAGES_FRAPPE = (2, 3)        # images du coup où l'épée est devant lui (numérotées à partir de 0)
# Zone de frappe : un rectangle devant le joueur, mesuré depuis le milieu de
# ses pieds. Les hitbox des monstres sont à leurs pieds : la zone monte donc
# bien au-dessus des pieds du joueur, là où passe l'épée (au-dessus de sa tête
# puis devant lui), pour toucher aussi un monstre placé en haut ou en bas.
PORTEE_EPEE = 45              # px : de l'axe du joueur jusqu'au bout de la zone
ZONE_EPEE_HAUT = 60           # px : la zone monte jusqu'à 60 px au-dessus de ses pieds
ZONE_EPEE_BAS = 25            # px : et descend jusqu'à 25 px en dessous
AFFICHER_ZONE_EPEE = False    # True pour voir le contour de la zone de frappe (réglages)

# --- Couteaux du joueur (touche S) : son attaque à distance ---
# Un couteau lancé est un projectile, comme ceux des monstres (AttaqueDistance).
# Il part dans la direction des flèches enfoncées, sinon du côté où il regarde.
COUTEAUX_DEPART = 10          # couteaux en poche au début de la partie
DEGATS_COUTEAU = 5            # dégâts de l'arme, auxquels s'ajoutent ceux du joueur (provisoire)
PORTEE_COUTEAU = 300          # px parcourus (taille 1 et vitesse VITESSE_TIR par défaut)
HITBOX_COUTEAU = 2            # hitbox du couteau lancé × 2 (l'image garde sa taille) : plus facile de toucher
# Lancer : l'animation (2 images) est jouée en entier, le couteau part à la
# fin. S maintenue : elle recommence aussitôt. Cadence = 2 × DUREE_IMAGE_LANCER.
DUREE_IMAGE_LANCER = 0.15     # s par image : un couteau toutes les 0,3 s

# --- Monstres (tous types) ---
# Statistiques tirées du document « Statistiques monstres » de Clément.
# Chaque espèce a une CLASSE (1 à 4) et plusieurs TYPES (1 à 4, appelés
# « puissance » dans le code). Pour chaque type, STATS_… donne :
#   (PV, défense, dégâts propres, vitesse, rythme)
# La vitesse est relative au joueur (1). La défense est enregistrée mais ne
# sert pas encore : elle sera utilisée par le combat (étape 4).
# Rythme : secondes entre deux attaques du monstre (contact, tir ou sceau :
# une seule recharge pour toutes).
# Dégâts : chaque ATTAQUE a les siens (DEGATS_… dans la section de l'espèce,
# d'après la liste « Attaques des monstres ») ; les dégâts propres du monstre
# (0 pour tous, 28/11) s'y ajoutent. Ils ne servent plus qu'à être augmentés
# par un sort de renfort (le sceau de soutien du mage).
# Les probabilités d'apparition (selon la classe, le type et l'étage) sont
# calculées dans jeu/niveau/apparitions.py.
#
# Chaque monstre a aussi une ÉCHELLE qui dépend de son type (ECHELLES_…) :
# les plus puissants sont un peu plus gros. Les hitbox sont données en
# pixels DU PACK et multipliées par l'échelle.
# Attention : une échelle non entière (2,25…) rend les pixels un peu
# irréguliers (certains font 2 pixels d'écran, d'autres 3).
# Détection du joueur : chaque espèce a son AGRO (AGRO_… dans sa section) =
# distance, en px de CHEMIN (en contournant les murs), sous laquelle elle se
# met à poursuivre le joueur. Elle n'abandonne qu'au-delà de AGRO + MARGE_ABANDON.
MARGE_ABANDON = 250           # px : écart entre détection et abandon de la poursuite
DELAI_CARTE_CHEMINS = 0.15    # s entre deux calculs de la carte des distances
DUREE_IMAGE_ANIMATION = 0.15  # s par image d'animation
PORTEE_MONSTRES = 20          # px : portée par défaut d'une attaque au contact (voir AttaqueContact)
# Monstres « à distance » (qui n'ont QUE des attaques à distance : basilic,
# fantôme) : ils ne viennent pas au contact, ils se placent à cette distance
# du joueur (de centre à centre), dans un des 8 axes de tir.
DISTANCE_TIR_MONSTRES = 200   # px
TOLERANCE_PLACEMENT = 10      # px : assez près du point visé, il ne bouge plus
DISTANCES_TIR_REPLI = (160, 120, 80)   # px : essayées dans l'ordre si aucun point à 200 px ne convient (couloir)
FACTEUR_VITESSE_RECUL = 0.5   # vitesse d'un monstre à distance quand il s'éloigne du joueur (× sa vitesse)
PROPORTION_A_DISTANCE = 0.4   # part des monstres à distance dans le tirage (4 pour 6 au contact)
IMMOBILISATION_TOUCHE = 0.2   # s : un monstre touché ne se déplace plus (il continue de s'animer)
# Au début de ce temps, il clignote en rouge : rouge, normal, rouge…
DUREE_CLIGNOTEMENT = 0.1      # s de clignotement après un coup (≤ IMMOBILISATION_TOUCHE)
PERIODE_CLIGNOTEMENT = 0.05   # s par phase (0,1 s = 1 éclat rouge puis normal)
COULEUR_TOUCHE = (255, 0, 0)  # teinte du clignotement
# Lueur des monstres renforcés par le sceau de soutien du mage (28/11) : sans elle, on ne
# voyait pas qui avait été soigné ou renforcé. Même principe que le clignotement rouge.
DUREE_LUEUR_RENFORT = 0.6        # s de lueur après le renfort
PERIODE_LUEUR_RENFORT = 0.1      # s par phase (violet, normal, violet… : 3 éclats)
COULEUR_RENFORT = (170, 110, 255)  # teinte violette (celle du sceau de soutien)
# Escalier et porte (voir Etage) : le joueur disparaît dans l'escalier, puis
# sort d'une porte à l'étage suivant. Planches de 10 images ; durée de
# chaque image en s (≈ 1 s). L'apparition est la disparition à l'envers.
IMAGES_ESCALIER = 10
DUREES_DISPARITION = (0.12, 0.12) + (0.09,) * 8
DUREES_APPARITION = (0.09,) * 8 + (0.12, 0.12)
DUREE_IMAGE_MORT = 0.1      # s par image de l'animation de mort (9 ou 10 images : ≈ 1 s) ; le dragon a ses propres durées
# Monstres au contact : près du joueur, ils viennent se placer à sa gauche
# ou à sa droite (« de face », sur la même ligne) plutôt qu'en biais, pour
# qu'on puisse les toucher au couteau.
APPROCHE_FACE = 150           # px (centre à centre) : en dessous, il vise le côté du joueur
POIDS_ALIGNEMENT = 2          # il corrige l'écart vertical 2 fois plus vite que l'horizontal

# --- Attaques à distance (projectiles), monstres et plus tard joueur ---
# Chaque attaque à distance est décrite par un objet AttaqueDistance
# (jeu/entites/projectile.py) : images, portée, taille, vitesse. Les valeurs
# propres à chaque espèce (PORTEE_TIR_…, TAILLES_TIR_…, SPRITES_TIR_…, VITESSES_TIR_…) sont dans sa section.
# Un monstre tire au même rythme que son attaque au contact (son rythme,
# recharge commune aux deux attaques), dans une des 8 directions, si le joueur
# est dans l'axe, sans mur entre eux, et à au moins ECART_MIN_TIR.
ECART_MIN_TIR = 2 * TAILLE_CASE   # px : écart minimal entre les hitbox pour tirer (2 cases)
VITESSE_TIR = 1.5             # vitesse par défaut d'un projectile, relative au joueur (337 px/s)
HITBOX_PROJECTILE = (12, 12)  # px à l'écran pour une taille de 1, au niveau du sol (comme les pieds)
DEBUT_ESTOMPE = 0.6           # part de la portée à partir de laquelle il devient transparent
ECHELLE_PROJECTILES = 2       # agrandissement des images du pack (entier : pixels nets)

# --- Slimes (classe 1) : mini, moyen, gros, gros slime de feu ---
STATS_SLIME = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (6, 3, 0, 0.2, 2),
    2: (10, 3, 0, 0.2, 2),
    3: (12, 3, 0, 0.2, 2),
    4: (15, 3, 0, 0.4, 2),
}
DEGATS_CONTACT_SLIME = {1: 2, 2: 3, 3: 5, 4: 7}   # type: dégâts de son attaque au contact
DEGATS_TIR_SLIME = {3: 5, 4: 7}                   # type: dégâts de son tir
HITBOX_SLIME = (18, 9)        # px du pack : base du corps (image 39 × 26)
ECHELLES_SLIME = {1: 2, 2: 2.25, 3: 2.5, 4: 2.75}
AGRO_SLIME = 200   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_SLIME = 250   # px : distance parcourue par son projectile
# Attaque de contact : Slime<t>/Slime<t>_AtkContact.png (4 images). Le coup porte à
# l'image IMAGE_COUP_SLIME (numérotées à partir de 0 : 2 = la 3e, la détente / le poing tendu).
IMAGE_COUP_SLIME = 2
# Seuls les types 3 et 4 tirent : les types absents de ces tables n'ont pas d'attaque à distance.
TAILLES_TIR_SLIME = {3: 1, 4: 2}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_SLIME = {3: 1, 4: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_SLIME = {3: 350 / VITESSE_REFERENCE, 4: 450 / VITESSE_REFERENCE}   # type: vitesse du projectile (350 et 450 px/s)

# --- Basilics (classe 1) : marron, bleu, bleu aux yeux rouges ---
STATS_BASILIC = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (10, 3, 0, 0.4, 2.5),
    2: (12, 3, 0, 0.4, 2.5),
    3: (15, 3, 0, 0.6, 2),
}
DEGATS_TIR_BASILIC = {1: 4, 2: 5, 3: 7}           # type: dégâts de son tir
HITBOX_BASILIC = (15, 8)      # px du pack : base du corps (image 25 × 25)
ECHELLES_BASILIC = {1: 2, 2: 2.25, 3: 2.5}
AGRO_BASILIC = 450   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_BASILIC = 450   # px : distance parcourue par son projectile
TAILLES_TIR_BASILIC = {1: 1, 2: 1.5, 3: 2}   # type: taille du projectile (1 = naturelle : image 36 px, hitbox 12 × 12)
SPRITES_TIR_BASILIC = {1: 1, 2: 1, 3: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_BASILIC = {1: 400 / VITESSE_REFERENCE, 2: 400 / VITESSE_REFERENCE, 3: 1.5}   # type: vitesse du projectile (400, 400 et 337 px/s)
POIDS_TIR_BASILIC = 1   # un seul tir pour tous les types (le sceau du 3 a été retiré le 28/11 : réservé aux mages)
# Sceau écarlate (Basilisk3/Basilisk3_Sceau.png, 17 images de 48 × 96) : PLUS UTILISÉ par le
# basilic depuis le 28/11 ; réglages gardés comme modèle pour les sceaux des mages. Un
# cercle de runes se trace sous le joueur, se charge, puis un pilier d'énergie en jaillit.
POIDS_SCEAU_BASILIC = 0.4          # chance de le choisir (40 %) au lieu du tir habituel
PORTEE_SCEAU_BASILIC = 400         # px (centre à centre) : distance max pour poser le sceau
IMAGES_SCEAU_BASILIC = 17          # images de la planche
# Ordre de lecture : (image de la planche, durée en s). Tracé du cercle (0-3), charge
# (4-7, jouée 2 fois), éclair (8), pilier (9-14), extinction (15-16) : 2,2 s en tout,
# dont 1,6 s avant le pilier pour sortir du cercle.
SEQUENCE_SCEAU_BASILIC = (tuple((i, 0.08) for i in range(0, 4))
                          + tuple((i, 0.15) for i in range(4, 8)) * 2
                          + ((8, 0.06),)
                          + tuple((i, 0.07) for i in range(9, 15))
                          + ((15, 0.12), (16, 0.12)))
# Moment du coup (s après l'apparition) : quand le pilier sort vraiment, au début de
# l'image 10 (tracé 0,32 + charge 1,2 + éclair 0,06 + image 9 0,07 = 1,65 s).
# Le joueur est touché si le centre de sa hitbox est dans le cercle à cet instant.
MOMENT_SCEAU_BASILIC = 1.65
IMAGES_DESSUS_SCEAU_BASILIC = tuple(range(9, 15))   # pilier : dessiné devant tout le monde
RAYONS_SCEAU_BASILIC = (40, 18)    # px à l'écran : demi-axes de l'ellipse (dessin 20 × 9, × 2)
CENTRE_SCEAU_BASILIC = (24, 84)    # px du dessin : centre du cercle dans une image de la planche
DEGATS_SCEAU_BASILIC = 7          # dégâts du sceau (+ dégâts propres du monstre)
IMMOBILISATION_SCEAU_BASILIC = 1.0 # s sur place après avoir posé le sceau

# Regard pétrifiant (basilic 3, 28/11) : son œil s'allume, puis un cône de lumière rouge
# translucide part de son œil vers le joueur. Le joueur dans la lumière est PÉTRIFIÉ (figé,
# en gris pierre, sans dégât), sauf s'il tourne le dos au basilic ou s'abrite derrière son
# bouclier. Planches : Basilisk3_AtkRegard.png (le basilic, 33 × 33) et Basilisk3_Regard.png
# (le cône seul, 236 × 236, sommet au centre de l'image pour pouvoir le tourner).
POIDS_REGARD_BASILIC = 0.5         # chance relative face à son tir (poids 1) : 1 attaque sur 3
PORTEE_REGARD_BASILIC = 220        # px (centre à centre) : distance max pour le lancer
IMAGES_REGARD_BASILIC = 14         # images des deux planches
DUREE_IMAGE_REGARD = 0.09          # s par image : 1,26 s en tout
IMAGES_COUP_REGARD = (7, 8, 9, 10) # lumière tenue : le joueur qui y est (ou y entre) est pétrifié
LONGUEUR_REGARD = 230              # px à l'écran : longueur du cône (dessin 115 px × 2)
DEMI_ANGLE_REGARD = 18             # degrés : demi-ouverture du cône
OEIL_REGARD_BASILIC = (24.5, 13.2) # px du dessin : sommet du cône (devant l'œil) dans Basilisk3_AtkRegard
DECALAGE_BAS_REGARD = 4            # px du dessin : marge du halo sous l'image de marche
PETRIFICATION = 2.0                # s : durée de la pétrification (1 s avant le 28/11, 20 h)
TEINTE_PIERRE = (205, 214, 232)    # teinte gris bleuté posée sur le joueur pétrifié

# --- Fantômes (classe 2) : gris, noir, gros noir ---
STATS_FANTOME = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (9, 6, 0, 0.4, 2.5),
    2: (12, 6, 0, 0.4, 2.5),
    3: (15, 7, 0, 0.4, 2),
}
DEGATS_TIR_FANTOME = {1: 5, 2: 7, 3: 9}           # type: dégâts de son tir (laser du T3)
HITBOX_FANTOME = (12, 7)      # px du pack : base du corps (image 19 × 28)
ECHELLES_FANTOME = {1: 2, 2: 2.25, 3: 2.5}
AGRO_FANTOME = 450   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_FANTOME = {1: 550, 2: 550, 3: 825}   # type: px parcourus par son projectile (laser du T3 : 550 × 1,5)
TAILLES_TIR_FANTOME = {1: 1, 2: 1.5, 3: 2}   # type: taille du projectile (1 = naturelle : image 30 px ; laser du T3 : 2, image 60 px)
SPRITES_TIR_FANTOME = {1: 1, 2: 1, 3: 7}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_FANTOME = {1: 1.5, 2: 1.5, 3: 1180 / VITESSE_REFERENCE}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s ; laser du T3 : 1180 px/s, voir l'espacement)
# Rémanence du laser : une position gardée toutes les 3 images. À 1180 px/s et 60 images/s, ça fait
# 19,7 × 3 = 59 px entre deux sprites, pour des images de 60 px (taille 2) : ils se touchent, avec
# 1 px de recouvrement pour qu'aucun arrondi ne laisse de trou (1282 px/s laissait 4 px de vide).
ESPACEMENT_TIR_FANTOME = 3
IMMOBILISATION_TIR_FANTOME = {1: 0, 2: 0, 3: 1}   # type: s sur place après un tir
POIDS_TIR_FANTOME = {1: 1, 2: 1, 3: 0.6}          # type: chance relative du tir habituel (T3 : 60 %)
# Laser chargé du fantôme 3 (28/11) : ses trois yeux s'allument puis leurs lumières
# fusionnent (Gost3_AtkCharge, 32 images), puis il tire un laser plus épais et plus long
# (sprAtkGost3Charge + _2 à _12). La direction finale est choisie DELAI_VISEE_LASER_CHARGE s
# après le début de la charge : le joueur est prévenu, mais doit esquiver au bon moment.
POIDS_LASER_CHARGE_FANTOME = 0.4                  # 40 % (contre 0,6 pour le tir habituel)
DEGATS_LASER_CHARGE_FANTOME = 15                  # + ses dégâts propres (0 pour le fantôme 3)
IMAGES_CHARGE_FANTOME = 32
DUREES_CHARGE_FANTOME = (0.06,) * IMAGES_CHARGE_FANTOME   # 1,92 s
PORTEE_LASER_CHARGE_FANTOME = 1000                # px (825 pour le laser habituel)
SPRITES_LASER_CHARGE_FANTOME = 12                 # tête + 11 de rémanence (7 pour le laser habituel)
DUREE_IMAGE_LASER_CHARGE = 0.05                   # animation en boucle : tout le rayon crépite en même temps
IMMOBILISATION_LASER_CHARGE_FANTOME = 1           # s sur place après le tir
DELAI_VISEE_LASER_CHARGE = 1.0                    # s après le début de la charge : il vise une dernière fois

# --- Squelettes (classe 2) : petit, couronné or, couronné bleu, bleu aux yeux rouges ---
STATS_SQUELETTE = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (12, 3, 0, 0.6, 1.5),
    2: (15, 3, 0, 0.6, 1.5),
    3: (17, 4, 0, 0.6, 1.5),
    4: (19, 4, 0, 0.6, 1.5),
}
DEGATS_CONTACT_SQUELETTE = {1: 4, 2: 5, 3: 6, 4: 8}   # type: dégâts de son attaque au contact
DEGATS_TIR_SQUELETTE = {3: 6, 4: 8}                   # type: dégâts de son tir
HITBOX_SQUELETTE = (12, 7)    # px du pack : base du corps (image 19 × 20)
ECHELLES_SQUELETTE = {1: 3, 2: 3.25, 3: 3.5, 4: 3.75}   # plus grands que les autres
AGRO_SQUELETTE = 300   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_SQUELETTE = 300   # px : distance parcourue par son projectile
TAILLES_TIR_SQUELETTE = {3: 1.5, 4: 2}   # type: taille du projectile (1 = naturelle : image 20 px, hitbox 12 × 12)
SPRITES_TIR_SQUELETTE = {3: 1, 4: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_SQUELETTE = {3: 1.5, 4: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)
IMAGE_COUP_SQUELETTE = 2   # image de son attaque au contact où le coup porte (2 = lame abattue)
# Os qui jaillissent du sol : 2e attaque au contact des types 3 et 4 (Squelette<t>_AtkOs_derriere.png
# et _devant.png, 11 images de 72 × 56 ; centre des anneaux en (36, 36) = pieds du squelette).
# Type 3 : 3 arcs devant lui ; type 4 : 3 anneaux tout autour. Les anneaux sortent l'un après
# l'autre (images 4, 5, 6) : le joueur est touché (une fois) si le centre de sa hitbox est dans
# l'ellipse de l'anneau le plus large déjà sorti (ry = rx / 2), devant lui pour le type 3.
# Le squelette rejoue son attaque : images 0, 1, puis 2 (lame abattue) tenue, puis 3.
# Valeurs de la liste « Attaques des monstres » (28/11, 18 h) : 8 / 10 dégâts, portée 30 px, 0,6 s.
POIDS_CONTACT_SQUELETTE = 0.6      # coup de lame (60 %)
POIDS_OS_SQUELETTE = 0.4           # os du sol (40 %)
DEGATS_OS_SQUELETTE = {3: 8, 4: 10}
PORTEE_OS_SQUELETTE = 30           # px : il s'arrête là pour la lancer
IMAGES_OS_SQUELETTE = 11
DUREE_IMAGE_OS_SQUELETTE = 0.6 / IMAGES_OS_SQUELETTE   # s par image (0,6 s en tout), squelette et os
ORDRE_ANIM_OS_SQUELETTE = (0, 1) + (2,) * 8 + (3,)   # images de son _AtkContact, dans l'ordre joué
CENTRE_OS_SQUELETTE = (36, 36)     # px du dessin : point posé sur ses pieds
RAYONS_OS_SQUELETTE = ((4, 11), (5, 19), (6, 27), (7, 27), (8, 27))   # (image, rayon en px du dessin) ; × ECHELLE_PROJECTILES
OS_DEVANT_SEULEMENT = {3: True, 4: False}

# --- Minotaures (classe 3) : marron, bleu, rouge ---
STATS_MINOTAURE = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (17, 5, 0, 0.6, 2.5),
    2: (19, 6, 0, 0.6, 2.5),
    3: (22, 7, 0, 0.6, 2.5),
}
DEGATS_HACHE_MINOTAURE = {1: 7, 2: 10, 3: 15}     # type: dégâts du coup de hache
DEGATS_TIR_MINOTAURE = {2: 10, 3: 15}             # type: dégâts de son tir
HITBOX_MINOTAURE = (15, 8)    # px du pack : base du corps (image 31 × 24)
ECHELLES_MINOTAURE = {1: 2, 2: 2.25, 3: 2.5}
AGRO_MINOTAURE = 300   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_MINOTAURE = 300   # px : distance parcourue par son projectile
TAILLES_TIR_MINOTAURE = {2: 1.5, 3: 2}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_MINOTAURE = {2: 1, 3: 3}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_MINOTAURE = {2: 1.5, 3: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)
ESPACEMENT_TIR_MINOTAURE = 3     # rémanence : position enregistrée une image sur 3
IMAGE_COUP_MINOTAURE = 2   # image de son attaque au contact où le coup porte (2 = hache abattue)
POIDS_HACHE_MINOTAURE = 0.7   # chance de choisir le coup de hache (le 3 a aussi le tourbillon)
# Tourbillon du minotaure 3 (Minotaure3/Minotaure3_AtkTourbillon.png) : il lève sa hache,
# fait TOURS_TOURBILLON_MINOTAURE tours sur lui-même (un coup par tour), puis reste
# étourdi 1,5 s. Planche : 2 images de préparation, 4 images par tour, 12 d'étourdissement.
POIDS_TOURBILLON_MINOTAURE = 0.3     # chance de le choisir (30 %) quand il attaque au contact
PORTEE_TOURBILLON_MINOTAURE = 30     # px autour de sa hitbox (la hache tournoie tout autour)
TOURS_TOURBILLON_MINOTAURE = 6       # doit correspondre au dessin de la planche
IMAGES_TOURBILLON_MINOTAURE = 2 + 4 * TOURS_TOURBILLON_MINOTAURE + 12   # 38 images
# Durée de chaque image (s) : hache levée, hache tout en haut, les tours, l'étourdissement.
DUREES_TOURBILLON_MINOTAURE = ((0.2, 0.46) + (0.08,) * (4 * TOURS_TOURBILLON_MINOTAURE)
                               + (0.125,) * 12)
# Un coup à chaque tour, quand la hache passe à droite (images 2, 6, 10…).
IMAGES_COUP_TOURBILLON_MINOTAURE = tuple(2 + 4 * k for k in range(TOURS_TOURBILLON_MINOTAURE))
DEGATS_TOURBILLON_MINOTAURE = 5   # dégâts de chaque coup (6 coups : 30 au maximum)
POIDS_TIR_MINOTAURE = 1   # un seul tir (l'onde de choc du 3 a été retirée le 28/11, remplacée par le tourbillon)
# Onde de choc rasante du minotaure 3 : PLUS UTILISÉE depuis le 28/11 (espaces trop étroits, trop
# proche de celle du dragon) ; réglages et sprites gardés. (Minotaure3/OndeDeChoc/ : 5 directions × 10 sprites,
# 4 images de 40 × 40 chacun), sur le modèle de la traînée du dragon.
POIDS_ONDE_MINOTAURE = 0.3        # chance de la choisir (30 %) quand il tire
SPRITES_ONDE_MINOTAURE = 10       # nombre de sprites (tête + 9 segments)
TAILLE_ONDE_MINOTAURE = 1         # images 40 px × 2 (échelle des projectiles) = 80 px
HITBOX_ONDE_MINOTAURE = 2         # hitbox × 2 (24 × 24 px), image inchangée
# Les segments sont dessinés pour être posés tous les 19 px (× taille × 2 = 38 px à
# l'écran) : 570 px/s = 9,5 px par image à 60 images/s, × 4 images d'espacement = 38 px.
VITESSE_ONDE_MINOTAURE = 2.53     # × 225 px/s ≈ 570 px/s
ESPACEMENT_ONDE_MINOTAURE = 4     # une position gardée toutes les 4 images
PORTEE_ONDE_MINOTAURE = 450       # px parcourus
IMMOBILISATION_ONDE_MINOTAURE = 1 # s sur place après ce tir (comme la traînée du dragon)
DUREE_IMAGE_ONDE_MINOTAURE = 0.1  # s par image : animation en boucle, la même pour tous les segments

# --- Mages (classe 3) : gris (type 1, faible) et violet (type 3) ---
# Sprites : Mage/Mage1/ (sprMage<t>, Mage<t>_AtkContact, Mage<t>_SceauFeu, Mage<t>_LancerSceau).
# Pas de type 2 : les apparitions ne gardent que les types 1 et 3 (voir apparitions.py).
STATS_MAGE = {                # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (15, 4, 0, 0.6, 2.5),
    3: (20, 5, 0, 0.6, 2),
}
HITBOX_MAGE = (14, 6)         # px du dessin : sous l'anneau d'air (image 34 × 40)
ECHELLES_MAGE = {1: 2, 3: 2.25}
AGRO_MAGE = 450               # px de chemin : distance à laquelle il détecte le joueur
# Frappe du bâton + onde (type 3 seulement) : 11 images de 94 × 74. Le coup porte quand le
# manche touche le sol (image 5). L'image dépasse de 22 px sous les pieds de la marche (l'onde).
DEGATS_CONTACT_MAGE = {3: 10}
PORTEE_CONTACT_MAGE = 30
IMAGE_COUP_MAGE = 5
DUREES_CONTACT_MAGE = (0.15, 0.12, 0.14, 0.22, 0.06, 0.12, 0.10, 0.10, 0.10, 0.10, 0.10)   # 1,31 s
DECALAGE_BAS_CONTACT_MAGE = 22
IMAGES_CONTACT_MAGE = 11
# Sceau d'attaque : posé sous le joueur avec Etage.atk_en_un_point (dessin du sceau écarlate,
# 17 images de 48 × 96 aux couleurs du mage). Pendant ce temps le mage joue Mage<t>_LancerSceau
# (8 images : il frappe le sol de son bâton), pour qu'on voie qui attaque.
SEQUENCE_SCEAU_MAGE3 = (tuple((i, 0.06) for i in range(0, 4))      # tracé
                        + tuple((i, 0.10) for i in range(4, 8))    # charge, une seule fois
                        + ((8, 0.05),)                             # éclair
                        + tuple((i, 0.06) for i in range(9, 15))   # pilier
                        + ((15, 0.10), (16, 0.10)))                # extinction : 1,25 s
SEQUENCES_SCEAU_MAGE = {1: SEQUENCE_SCEAU_BASILIC, 3: SEQUENCE_SCEAU_MAGE3}   # 2,24 s / 1,25 s
MOMENTS_SCEAU_MAGE = {1: 1.65, 3: 0.75}   # s : début de l'image 10 (le pilier sort vraiment)
DEGATS_SCEAU_MAGE = {1: 10, 3: 15}
REPETITIONS_SCEAU_MAGE = {1: 2, 3: 3}     # nombre total de colonnes
# Intervalle entre les LANCEMENTS de deux colonnes : voir INTERVALLE_COLONNES (commun à tous).
# Le mage reste bloqué (sur place, sans attaquer) tant que ses colonnes ne sont pas finies,
# puis son rythme s'applique : voir Monstre.poser_zone.
PORTEE_SCEAU_MAGE = 2000                  # px : « illimitée » (il faut quand même voir le joueur)
IMAGES_SCEAU_MAGE = 17
DUREES_LANCER_MAGE = (0.10, 0.10, 0.14, 0.05, 0.12, 0.12, 0.10, 0.10)   # 0,83 s
# Sceau de soutien (20 % de ses sorts, à la place du sceau d'attaque) : Mage<t>_Sceau.png,
# 18 images de 232 × 124, cercle de rayon ×4 depuis le 28/11 (marche en (99, 38) : l'image
# dépasse de 46 px sous ses pieds). Ancienne version (rayon ×2) : Sprites/Archives/Mage_Sceau_x2_28-11/.
# À l'image 13 (envol d'étincelles), l'étage renforce les monstres de l'ellipse (Etage.buff_de_zone).
PROBA_SOUTIEN_MAGE = 0.3      # sceau de soutien 30 %, sceau d'attaque 70 %
IMAGES_SOUTIEN_MAGE = 18
DUREES_SOUTIEN_MAGE = (0.15, 0.12, 0.16, 0.06, 0.10, 0.08, 0.08, 0.08,
                       0.12, 0.12, 0.12, 0.12, 0.08, 0.12, 0.12, 0.12, 0.14, 0.14)   # 2,1 s
IMAGE_EFFET_SOUTIEN_MAGE = 13
RAYONS_SOUTIEN_MAGE = (112, 48)           # px du dessin (× échelle du mage) : ellipse du sceau (×2 : 56, 24)
SOIN_SOUTIEN_MAGE = 0.5                   # moitié des PV max
BONUS_SOUTIEN_MAGE = {1: 0, 3: 2}         # dégâts propres en plus, à chaque sceau de soutien reçu
BONUS_MAX_SOUTIEN_MAGE = 5                # bonus total maximal d'un monstre (plusieurs mages : vite injouable sinon)
DECALAGE_BAS_SOUTIEN_MAGE = 46            # 124 - (38 + 40) : px du dessin sous l'image de marche
IMAGES_LANCER_MAGE = 8

# --- Attaques en colonnes (Etage.atk_en_un_point : sceaux des mages, colonne du dragon) ---
INTERVALLE_COLONNES = 0.7    # s entre les LANCEMENTS de deux colonnes d'une même attaque (elles se chevauchent)

# --- Dragon (classe 4) : seul monstre du dernier étage ---
STATS_DRAGON = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (50, 7, 0, 0.6, 2),     # phase 1
    2: (50, 8, 0, 0.6, 2),     # phase 2 (« Dragon2 ») : il ne naît jamais ainsi, il le devient
}
DEGATS_ONDE_DRAGON = 15           # battement d'ailes
DEGATS_COMBUSTION_DRAGON = 15
DEGATS_TIR_DRAGON = 15            # boule de feu
DEGATS_TRAINEE_DRAGON = 15        # traînée de flammes
# Hitbox du dragon = tout son dessin (29/11) : 68 px de large (le plus large des 6
# images de marche) sur 66 de haut (du sommet de la tête aux pattes de l'image 0).
# Avant : (40, 14), la base du corps seulement, comme les autres monstres.
HITBOX_DRAGON = (68, 66)      # px du pack (image 70 × 73) ; × échelle 2 = 136 × 132 px à l'écran
ECHELLES_DRAGON = {1: 2, 2: 2.5}   # phase 2 plus grande (29/11)
AGRO_DRAGON = 1000   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_DRAGON = 450   # px : distance parcourue par son projectile
TAILLES_TIR_DRAGON = {1: 4}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_DRAGON = {1: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_DRAGON = {1: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)
POIDS_TIR_DRAGON = 0.7   # chance de choisir la boule de feu (70 %) quand il tire
# Traînée de flammes du dragon (sprAtkDragonTrainee.png, puis _2 à _10 :
# 10 sprites, tête puis rémanence), sur le modèle du laser du gros fantôme.
POIDS_TRAINEE_DRAGON = 0.3        # chance de la choisir (30 %) quand il tire
SPRITES_TRAINEE_DRAGON = 10       # nombre de sprites (tête + rémanence)
PORTEE_TRAINEE_DRAGON = 600       # px parcourus
TAILLE_TRAINEE_DRAGON = 2         # × 2 (échelle des projectiles) × 2 : images de 54 × 22 -> 216 × 88 px (diagonale 47 × 16 -> 188 × 64)
VITESSE_TRAINEE_DRAGON = 3        # × 225 px/s = 675 px/s
ESPACEMENT_TRAINEE_DRAGON = 4     # une position gardée toutes les 4 images : ≈ 45 px entre deux flammes
IMMOBILISATION_TRAINEE_DRAGON = 1 # s sur place après ce tir (comme le laser)
# Mort du dragon (Dragon_mort.png, 12 images) : durée de chaque image, en s.
# Compression (3 images), souffle de l'explosion (3, plus rapides), dissipation (6).
DUREES_MORT_DRAGON = (0.14, 0.14, 0.14, 0.07, 0.08, 0.10, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11)
# Attaques au contact du dragon : la portée est propre à chaque attaque.
# Combustion (Contact/Dragon_AtkContact.png) : flammes autour du corps.
IMAGE_COUP_COMBUSTION_DRAGON = 2    # image où le coup porte (2 = flammes au plus haut)
PORTEE_COMBUSTION_DRAGON = 40      # px depuis le bord de sa hitbox (60 avant la grande hitbox du 29/11)
POIDS_COMBUSTION_DRAGON = 0.4      # 40 % de ses attaques au contact
# Onde de choc (Contact/Dragon_AtkContact_ailes_v2.png) : battement d'ailes.
IMAGE_COUP_ONDE_DRAGON = 2         # image où le coup porte (2 = ailes rabattues, l'onde part)
PORTEE_ONDE_DRAGON = 60           # px depuis le bord de sa hitbox (90 avant la grande hitbox du 29/11)
POIDS_ONDE_DRAGON = 0.6            # 60 % de ses attaques au contact

# --- Dragon, phase 2 (Dragon2/ : couleurs « Sang ») ---
# Passage en phase 2 : quand ses PV tombent à SEUIL_PHASE2_DRAGON de ses PV
# max (0.5 = 25 PV sur 50), il joue sa transition (Dragon1/Dragon_Transition.png :
# un pilier de magma le cache, il en ressort en Dragon2). En phase 1, ses PV ne
# descendent pas sous ce seuil : un gros coup ne peut pas sauter la phase 2.
SEUIL_PHASE2_DRAGON = 0.5
SOIN_PHASE2_DRAGON = 0       # part des PV max rendue en devenant Dragon2 (1 = barre pleine)
IMAGES_TRANSITION_DRAGON = 18          # 18 images de 126 × 174
DUREES_TRANSITION_DRAGON = (0.10, 0.10, 0.10, 0.10, 0.15, 0.15, 0.15, 0.15,
                            0.06, 0.07, 0.08, 0.12, 0.12, 0.10, 0.10, 0.10, 0.15, 0.20)   # 2,10 s
DECALAGE_BAS_TRANSITION_DRAGON = 12    # px du dessin : la flaque déborde sous ses pattes
# Grand battement d'ailes (Dragon2/Contact/Dragon2_AtkContact2.png, 4 × 190 × 91)
DEGATS_ONDE_DRAGON2 = 16
PORTEE_ONDE_DRAGON2 = 60          # px depuis le bord de sa hitbox (120 avant)
IMAGE_COUP_ONDE_DRAGON2 = 2
POIDS_ONDE_DRAGON2 = 0.6               # 60 % de ses attaques au contact
# Explosion de feu (Dragon2/Contact/Dragon2_AtkContact.png, 9 × 160 × 103)
DEGATS_EXPLOSION_DRAGON2 = 18
PORTEE_EXPLOSION_DRAGON2 = 40     # px depuis le bord de sa hitbox (60 avant)
IMAGES_EXPLOSION_DRAGON2 = 9
IMAGE_COUP_EXPLOSION_DRAGON2 = 5       # la boule au maximum (0,44 s)
DUREES_EXPLOSION_DRAGON2 = (0.08, 0.08, 0.10, 0.14, 0.04, 0.08, 0.10, 0.15, 0.17)   # 0,94 s
POIDS_EXPLOSION_DRAGON2 = 0.4          # 40 % de ses attaques au contact
# Colonne de feu (Dragon2/Distance/ColonneDeMagma/Dragon_Colonne.png, 17 × 48 × 112),
# lancée comme le sceau des mages (Etage.atk_en_un_point) : 1 s de magma, puis
# la colonne. Le coup porte au début de l'image 10 : 1,13 s.
IMAGES_COLONNE_DRAGON2 = 17
SEQUENCE_COLONNE_DRAGON2 = (tuple((i, 0.08) for i in range(0, 4))      # fissures, le magma s'étale
                            + tuple((i, 0.17) for i in range(4, 8))    # bouillonnement
                            + ((8, 0.06),)                             # éruption
                            + tuple((i, 0.07) for i in range(9, 15))   # colonne
                            + ((15, 0.14), (16, 0.14)))                # refroidissement : 1,76 s
MOMENT_COLONNE_DRAGON2 = 1.13
IMAGES_DESSUS_COLONNE_DRAGON2 = tuple(range(9, 15))   # la colonne passe devant tout le monde
RAYONS_COLONNE_DRAGON2 = (40, 18)       # px à l'écran (ellipse 20 × 9 du dessin, × 2) : 80 × 36
CENTRE_COLONNE_DRAGON2 = (24, 100)      # px du dessin : centre de la flaque
DEGATS_COLONNE_DRAGON2 = 16
REPETITIONS_COLONNE_DRAGON2 = 3         # trois colonnes à la suite (intervalle : INTERVALLE_COLONNES)
PORTEE_COLONNE_DRAGON2 = 2000           # px : « illimitée » (il faut quand même voir le joueur)
POIDS_COLONNE_DRAGON2 = 0.7             # 70 % de ses attaques à distance
# Grande traînée de flammes (Dragon2/Distance/Trainée…/sprAtkDragon2Trainee…) :
# 16 sprites (tête + 15 de rémanence) : elle met plus longtemps à s'éteindre.
DEGATS_TRAINEE_DRAGON2 = 18
SPRITES_TRAINEE_DRAGON2 = 16
POIDS_TRAINEE_DRAGON2 = 0.3             # 30 % de ses attaques à distance

# --- Types de cases (ce que contient grille[ligne][colonne]) ---
MUR = 0
SOL = 1
ESCALIER = 2
LAVE = 3        # salle du dragon : on ne marche pas dessus, mais les tirs passent

# --- Salle du dragon (dernier étage, voir jeu/niveau/arene.py) : toujours la même ---
# Distances en PIXELS, converties en cases (15 px) par arene.py.
# Coins en escalier : rectangles (x, y, largeur, hauteur) de roche mesurés depuis
# le coin haut-gauche de la zone jouable, recopiés dans les 4 coins par symétrie.
COINS_ARENE = ((0, 0, 195, 180), (195, 0, 105, 105), (0, 180, 105, 105))
# Flaque de lave en losange à gradins : largeur de chaque ligne, de haut en bas
# (ligne du milieu sur l'escalier), et hauteur d'une ligne.
LIGNES_LAVE_ARENE = (90, 180, 270, 180, 90)
HAUTEUR_LIGNE_LAVE = 45
ECART_DRAGON_LAVE = 172       # px entre le haut de la lave et le centre de la hitbox du dragon
                              # (≈ 100 px entre ses pattes et la lave, avec sa grande hitbox)
DUREE_IMAGE_LAVE = 0.4        # s par image de l'animation de la lave (sprLava : 3 images)
COULEUR_FOND_LAVE = (195, 60, 64)   # entre les blocs de lave : le rouge vif des fissures
# Évaporation, quand le dragon est vaincu (et son explosion finie) : les cases de
# lave refroidissent puis disparaissent, du bord vers le centre, avec de la vapeur.
DUREE_EVAPORATION = 2.0       # s du début à la disparition de la dernière case
FONDU_CASE_LAVE = 0.6         # s pour qu'une case refroidisse (1re moitié) puis s'efface (2e)
COULEUR_LAVE_REFROIDIE = (70, 55, 65)   # teinte multipliée à la lave refroidie (assombrie)
PROBA_VAPEUR = 0.35           # chance qu'une case lâche une bouffée de vapeur en refroidissant
DUREE_VAPEUR = 1.4            # s de vie d'une bouffée
MONTEE_VAPEUR = 34            # px dont elle monte pendant sa vie
RAYONS_VAPEUR = (3, 10)       # rayon (px du dessin, × 2 à l'écran) au début et à la fin
COULEUR_VAPEUR = (20, 16, 18)        # fumée noire (comme celle de la colonne de magma)
OPACITE_VAPEUR = 200          # au début (0 à 255) ; elle s'efface jusqu'à 0

# --- Partie ---
NB_ETAGES = 6                 # 5 étages de monstres + le 6e, avec seulement le dragon ;
                              # prendre l'escalier du dernier étage termine la partie

# --- Génération ---
MARGE_BORD = 3                # cases de roche entre le bord de la fenêtre et la zone jouable
SOL_MIN = 0.70                # part de la zone jouable occupée par du sol : entre SOL_MIN…
SOL_MAX = 0.80                # … et SOL_MAX
# Massifs de roche posés dans la zone jouable :
PART_MASSIFS_BORD = 0.6       # part des massifs qui partent d'un bord (les autres = îlots)
LONGUEUR_MASSIF = (15, 60)    # nombre de pas du dessinateur d'un massif (min, max)
PERSISTANCE = 0.5             # probabilité que le dessinateur garde sa direction
# Distances en PIXELS, converties en cases par la génération :
TAILLE_MASSIF = (60, 120)     # épaisseur du pinceau d'un massif (min, max)
EPAISSEUR_MUR_MIN = 30        # mur le plus fin possible
LARGEUR_PASSAGE_MIN = 60      # couloir le plus étroit possible
DEGAGEMENT_MUR = 40           # espace libre minimal entre un monstre/décor et un mur
ECART_MIN = 80                # écart minimal entre deux monstres (ou deux décors)
DISTANCE_MIN_MONSTRES = 450   # chemin minimal départ → monstre (à garder au-delà des AGRO_…)
NB_MONSTRES_MIN = 5
NB_MONSTRES_MAX = 10
NB_DECORS_MIN = 25            # petits éléments de décor (herbes, os…), sans collision
NB_DECORS_MAX = 35

# --- Couleurs (R, V, B) ---
COULEUR_SOL = (26, 31, 46)        # sol uni, comme dans la scène du créateur du pack
PROBA_VEINE_OR = 0                # part des murs décorés d'une veine d'or (0.08 pour les remettre)
TAILLE_ESCALIER = 40              # côté de l'escalier à l'écran (sprite 20 × 20 agrandi ECHELLE fois)
# Sortie du dernier étage FERMÉE (dragon vivant) : l'escalier est teinté de
# rouge (chaque couleur est multipliée par celle-ci, / 255). Ouverte : normal.
TEINTE_SORTIE_FERMEE = (255, 90, 90)
COULEUR_VICTOIRE = (232, 190, 92)  # titre de l'écran de victoire (l'or de l'épée)
OPACITE_VOILE = 170              # voile sombre sur le jeu derrière l'écran de fin (0 à 255)
COULEUR_XP = (232, 190, 92)       # barre d'XP (l'or de la garde de l'épée)
COULEUR_ZONE_EPEE = (255, 220, 80)  # contour de la zone de frappe (AFFICHER_ZONE_EPEE)
COULEUR_PV = (195, 60, 64)        # barre de PV
COULEUR_FOND_BARRE = (43, 34, 42)
COULEUR_TEXTE = (235, 235, 235)
# Barre de vie au-dessus de chaque monstre : (longueur pleine en px, épaisseur en px,
# % de PV perdus pour 1 px de moins). 20 px × 5 % = 50 px × 2 % = 100 % : vide à 0 PV.
BARRE_VIE_MONSTRES = (20, 2, 5)
BARRE_VIE_DRAGON = (50, 4, 2)
MARGE_BARRE_VIE = 3               # px entre le haut du dessin du monstre et sa barre
COULEUR_BARRE_VIE = (220, 30, 30)
