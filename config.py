"""Constantes du jeu, regroupées ici pour être modifiées à un seul endroit."""

# --- Fenêtre et grille ---
# En fenêtre, la fenêtre occupe PART_ECRAN_LARGEUR de la largeur de l'écran du
# joueur et PART_ECRAN_HAUTEUR de sa hauteur (calculé au lancement, dans Jeu).
# Elle ne montre qu'une partie de l'étage : la « vue », centrée sur le joueur,
# qui le suit quand il se déplace. La hauteur ne peut guère monter : il faut
# laisser la place de la barre de titre de la fenêtre et de la barre des tâches
# de Windows (sinon le bas du jeu passe dessous). Pour plus grand : plein écran.
PART_ECRAN_LARGEUR = 0.97
PART_ECRAN_HAUTEUR = 0.9
# Plein écran dès le lancement (True) ou en fenêtre (False). F11 bascule
# de l'un à l'autre pendant la partie.
PLEIN_ECRAN = False
# Bande en haut de la fenêtre pour l'interface (PV, PM, XP, couteaux, potions,
# symboles des attaques spéciales) : le jeu s'affiche EN DESSOUS, les barres
# ne cachent plus ni monstre ni escalier. Hauteur en pixels.
HAUTEUR_BANDEAU = 74
COULEUR_BANDEAU = (22, 17, 24)          # fond de la bande
COULEUR_BORD_BANDEAU = (110, 92, 70)    # trait qui la sépare du jeu
TAILLE_CASE = 15          # côté d'une case, en pixels, indépendant des sprites
# Taille RÉELLE d'un étage, en pixels (multiples de TAILLE_CASE : 150 × 83
# cases). Elle ne dépend plus de l'écran. L'étage est généré en entier dès sa
# création ; seul l'affichage se limite à la vue.
# La salle du dragon (dernier étage) garde la taille de la fenêtre : elle
# s'affiche en entier, la vue ne bouge pas.
LARGEUR_ETAGE = 2250
HAUTEUR_ETAGE = 1245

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
# Points de magie (PM) : fonctionnent comme les PV. Chaque technique coûte
# des PM (COUTS_PM_TECHNIQUES, plus bas) ; sans assez de PM, elle ne part pas.
# On en regagne avec les fioles de mana (MANA_POTIONS).
PM_JOUEUR = 100
JOUEUR_INVINCIBLE = False     # True : immortel dès le début de chaque partie (sinon : touche M pendant la partie)
DUREE_IMAGE_MORT_JOUEUR = 0.1 # s par image de la mort du joueur (16 images : 1,6 s)
COULEUR_IMMORTEL = (120, 220, 255)  # texte « IMMORTEL (test) » sous les barres
COULEUR_MORT = (200, 60, 60)  # titre de l'écran « Vous êtes mort »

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
# Son de la transformation (version KC114 « accord qui s'ouvre », 1,4 s) : le même
# pour les deux armures, joué au début de l'explosion ; calé sur elle (sommet du
# son au milieu de l'image 2). Fichier : Armure_normale/DeplacementsEtActions/.
SON_TRANSFORMATION = "TransformationArmure_KC114.wav"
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

# --- Course : après DELAI_COURSE s de marche sans s'arrêter (en combat ou non), il va plus vite ---
DELAI_COURSE = 1.0            # s de marche continue avant de courir
FACTEUR_COURSE = 1.5          # vitesse (et rythme de l'animation de marche) multipliés par ce facteur

# --- Rythme de la marche du joueur ---
# Durée (s) de chaque image de marche, par planche. De profil : 6 images de
# 0,15 s. De face et de dos il n'y a que 5 images : à 0,15 s chacune, les pas
# tombaient à 0,30 puis 0,45 s (il boitait). Les images d'appui (pied posé)
# et la suivante durent donc un peu plus : le tour dure 0,9 s partout, avec un
# pas toutes les 0,45 s dans les 4 directions (0,30 s en course).
DUREES_IMAGES_MARCHE = {
    "droite": (0.15, 0.15, 0.15, 0.15, 0.15, 0.15),
    "gauche": (0.15, 0.15, 0.15, 0.15, 0.15, 0.15),
    "face": (0.15, 0.225, 0.225, 0.15, 0.15),
    "dos": (0.225, 0.225, 0.15, 0.15, 0.15),
}
# Images où un pied touche le sol (mesurées sur les planches) : un bruit de pas y est joué.
IMAGES_APPUI_MARCHE = {"droite": (1, 4), "gauche": (1, 4), "face": (1, 3), "dos": (0, 2)}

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
# Chaque fiole qui tombe est une fiole de mana (bleue) avec cette probabilité,
# sinon une fiole de vie (verte). Le nombre et la taille des fioles ne changent pas.
PROBA_FIOLE_MANA = 0.5
MANA_POTIONS = {"petite": 10, "moyenne": 25, "grande": 50}   # PM rendus (valeurs provisoires)
# Réserve de potions (01/12) : une fiole ramassée est bue tout de suite s'il
# manque des PV (vie) ou des PM (mana), quelle que soit sa taille ; si la
# jauge est pleine, elle va dans la réserve (RESERVE_POTIONS_MAX par sorte :
# 5 de vie ET 5 de mana). Réserve pleine : une fiole plus grande que la plus
# petite de la réserve prend sa place, et la petite retombe au sol.
# On boit une fiole de la réserve avec D (vie) ou F (mana) : voir Jeu.
TAILLES_POTIONS = ("petite", "moyenne", "grande")   # de la plus petite à la plus grande
RESERVE_POTIONS_MAX = 5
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
# Réglés par Clément le 27/11 (0,08 → 0,15 s par image) ; dégâts remis à 7 le 30/11
# (document « Attaques des monstres » : le coup normal ne doit pas dépasser les techniques).
DEGATS_EPEE = 7               # dégâts de l'arme, auxquels s'ajoutent ceux du joueur
DUREE_IMAGE_ATTAQUE = 0.15    # s par image : le coup dure 4 × 0,15 = 0,6 s
IMAGES_FRAPPE = (3,)          # images du coup où l'épée est devant lui (numérotées à partir de 0) ;
                              # (3,) depuis le 05/12 : l'épée s'abat à l'image 3 (trait blanc) ; à l'image 2 elle est levée
# Zone de frappe : un rectangle devant le joueur, mesuré depuis le milieu de
# ses pieds. Les hitbox des monstres sont à leurs pieds : la zone monte donc
# bien au-dessus des pieds du joueur, là où passe l'épée (au-dessus de sa tête
# puis devant lui), pour toucher aussi un monstre placé en haut ou en bas.
PORTEE_EPEE = 45              # px : de l'axe du joueur jusqu'au bout de la zone
ZONE_EPEE_HAUT = 60           # px : la zone monte jusqu'à 60 px au-dessus de ses pieds
ZONE_EPEE_BAS = 25            # px : et descend jusqu'à 25 px en dessous

# --- Techniques au contact du joueur (A gardée ; voir jeu/entites/techniques.py) ---
# Choisies par les touches 1 à 4 (rangée du haut ou pavé numérique). Les tirs
# spéciaux : S gardée, choisis par les touches 5 à 8.
# Attaques spéciales à l'épée (sprites du 30/11, Armure_normale/AtaquesContact/AtkContactSpé1..4).
# Chacune coûte des PM (COUTS_PM_TECHNIQUES), sans recharge. Chaque COUP (instance de dégâts) inflige DEGATS_TECHNIQUES[technique] + les
# dégâts du joueur, comme l'épée ; un monstre est touché au plus une fois par coup.
# Dégâts de chaque COUP, par technique (tableau de Clément, 02/12) :
# lame de lumière 30 (1 coup), tourbillon 12 (2 coups), ruée 16 (1 coup), éclairs 10 (4 coups).
DEGATS_TECHNIQUES = {"lame": 30, "tourbillon": 12, "ruee": 16, "eclairs": 10}
# PM dépensés à chaque lancement (une valeur par technique ; 10 partout pour l'instant).
COUTS_PM_TECHNIQUES = {"lame": 30, "tourbillon": 20, "ruee": 15, "eclairs": 30}
# Dégâts reçus par le joueur PENDANT une technique au contact (A gardée), pendant
# toute l'animation : 0.5 = moitié moins (arrondi au-dessus, au moins 1 PV).
FACTEUR_DEGATS_TECHNIQUE = 0.5
# A courte = coup d'épée ; A gardée DUREE_APPUI_LONG s = l'attaque spéciale au
# contact sélectionnée (touches 1 à 4). S courte = couteau ; S gardée = le tir
# spécial sélectionné (touches 5 à 8). Symbole bleu en haut à droite = choisi.
# Le coup d'épée (ou le lancer du couteau) part dès l'appui et est REMPLACÉ par
# l'attaque spéciale s'il n'a pas encore agi. Garder cette durée SOUS 0,3 s :
# le couteau part à la fin de son lancer (2 × DUREE_IMAGE_LANCER = 0,3 s) et
# l'épée frappe à 0,45 s (début de son image 3) ; au-delà, le couteau (ou le
# coup d'épée) part d'abord et l'attaque spéciale après.
DUREE_APPUI_LONG = 0.25
# Technique sélectionnée au début de la partie.
TECHNIQUE_DE_DEPART = "lame"
# Tir spécial sélectionné au début de la partie.
TIR_DE_DEPART = "comete"
# Hauteur des symboles des attaques spéciales dans la bande du haut (px).
HAUTEUR_SYMBOLE = 62
ECART_SYMBOLES = 8                      # px entre deux symboles
# Entre le groupe des attaques au contact (à gauche) et celui des tirs (à
# droite) : un trait vertical au milieu d'un écart de ECART_GROUPES_SYMBOLES px.
ECART_GROUPES_SYMBOLES = 30
# Zones mesurées sur les planches (Claude outputs/attaques_contact_speciales/mesurer_zones.py),
# avec la règle de l'épée : la zone suit le dessin et descend ZONE_TECHNIQUE_BAS px
# sous les pieds (les hitbox des monstres sont à leurs pieds).
ZONE_TECHNIQUE_BAS = 25
# Lame de lumière (1 coup, images 13-14) : rectangle devant lui.
PORTEE_LAME = 160             # px : de son axe au bout du croissant (épée normale : 45)
# Le croissant n'est que la traînée du geste : aux images 13-14, la lame est déjà
# retombée au sol devant lui (de ses mains, ~33 px au-dessus des pieds, à la pointe,
# ~10 px dessous). La zone ne couvre que cette lame posée (175 avant le 02/12).
HAUT_LAME = 40                # px au-dessus de ses pieds
# Tourbillon (2 coups : un par tour) : ellipse au sol centrée sur ses pieds.
RAYON_TOURBILLON = (90, 40)   # px : demi-largeur (bout de la lame), demi-hauteur (cercle vu en perspective)
# Ruée offensive (1 coup, pendant la ruée) : rectangle devant lui, qui avance avec lui.
PORTEE_RUEE = 95              # px : de son axe à l'onde d'air devant la pointe (tableau de Clément, 02/12)
HAUT_RUEE = 45                # px au-dessus de ses pieds
DISTANCE_RUEE = 180           # px parcourus (arrêtée par les murs et les monstres)
VITESSES_RUEE = (1, 1, 0.9, 0.7, 0.45, 0.2)   # part de la distance pour chaque image de ruée (3 à 8)
# Déchaînement d'éclairs (4 coups : un par quart de seconde de tempête) : ellipse au sol.
RAYON_ECLAIRS = (100, 45)     # px : 100 de côté (tableau de Clément, 02/12), aplati × 0,45
# True : contour de la zone de chaque coup physique (joueur ET monstres), pour les réglages.
AFFICHER_ZONES_CONTACT = False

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

# --- Couteau-éclair (S + 3) : ricochet électrique (voir jeu/entites/ricochet.py) ---
# Après le premier monstre touché, l'éclair saute au plus proche pas encore touché.
RAYON_RICOCHET = 220          # px : distance maximale d'un saut (entre les centres des hitbox)
REBONDS_RICOCHET = 3          # nombre de sauts au plus (après le premier monstre)
INTERVALLE_RICOCHET = 0.15    # s entre deux sauts
FORCES_ARC = (1, 1, 0.6, 0.3) # opacité de l'arc à chacune de ses images (il pâlit puis disparaît)
DUREE_IMAGE_ARC = 0.05        # s par image de l'arc (4 images : 0,2 s)
DUREE_IMAGE_IMPACT_ECLAIR = 0.05  # s par image de la décharge (Eclair_Impact, 5 images)

# --- Monstres (tous types) ---
# Statistiques tirées du document « Statistiques monstres » de Clément
# (version V2 du 02/12 : plus de PV, moins de défense, rythmes revus).
# Chaque espèce a une CLASSE (1 à 4) et plusieurs TYPES (1 à 4, appelés
# « puissance » dans le code). Pour chaque type, STATS_… donne :
#   (PV, défense, dégâts propres, vitesse, rythme)
# La vitesse est relative au joueur (1). La défense est retirée de chaque
# coup reçu (voir Personnage.recevoir_degats).
# Rythme : secondes entre deux attaques du monstre (contact, tir ou sceau :
# une seule recharge pour toutes).
# Dégâts : chaque ATTAQUE a les siens (DEGATS_… dans la section de l'espèce,
# d'après la liste « Attaques des monstres ») ; les dégâts propres du monstre
# (0 pour tous, 28/11) s'y ajoutent. Ils ne servent plus qu'à être augmentés
# par un sort de renfort (le sceau de soutien du mage).
# Les probabilités d'apparition (selon la classe, le type et l'étage) sont
# dans les tableaux PROBA_… (section « Apparitions des monstres »).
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
PORTEE_MONSTRES = 20          # px : portée par défaut d'une attaque au contact d'un monstre (voir coups_autour)
# Monstres « à distance » (attribut A_DISTANCE = True de l'espèce : basilic,
# fantôme, mage) : ils ne viennent pas au contact, ils se placent à cette distance
# du joueur (de centre à centre), dans un des 8 axes de tir.
DISTANCE_TIR_MONSTRES = 200   # px
TOLERANCE_PLACEMENT = 10      # px : assez près du point visé, il ne bouge plus
DISTANCES_TIR_REPLI = (160, 120, 80)   # px : essayées dans l'ordre si aucun point à 200 px ne convient (couloir)
FACTEUR_VITESSE_RECUL = 0.5   # vitesse d'un monstre à distance quand il s'éloigne du joueur (× sa vitesse)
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
ECART_MIN_TIR = 4 * TAILLE_CASE   # px : écart minimal entre les hitbox pour tirer (2 cases)
VITESSE_TIR = 1.5             # vitesse par défaut d'un projectile, relative au joueur (337 px/s)
HITBOX_PROJECTILE = (12, 12)  # px à l'écran pour une taille de 1, au niveau du sol (comme les pieds)
DEBUT_ESTOMPE = 0.6           # part de la portée à partir de laquelle il devient transparent
ECHELLE_PROJECTILES = 2       # agrandissement des images du pack (entier : pixels nets)

# --- Tirs spéciaux du joueur (S gardée, choisis par 5 à 8 ; voir jeu/entites/tirs_speciaux.py) ---
# Ils coûtent des PM ET des couteaux (NB_LAMES_TIRS, depuis le 11/12) : sans assez
# de l'un ou de l'autre, rien ne part (son « impossible »).
# Dégâts : ceux du tir + ceux du joueur, comme pour le couteau normal.
COUTS_PM_TIRS = {"eventail": 5, "couronne": 15, "comete": 10, "eclair": 10}
NB_LAMES_TIRS = {"eventail": 5, "couronne": 5, "comete": 1, "eclair": 1}   # couteaux dépensés par tir
DEGATS_TIRS = {"eventail": 12, "couronne": 12, "comete": 17, "eclair": 10}
# Couteau météore (S + 1) : un couteau en comète, qui explose sur le premier
# monstre touché (l'explosion est seulement dessinée : un seul monstre blessé).
PORTEE_COMETE = 450                       # px
VITESSE_COMETE = VITESSE_TIR * 1.5        # 1,5 fois le couteau normal : 506 px/s
DUREE_IMAGE_EXPLOSION_COMETE = 0.075      # s par image de l'explosion (10 images : 0,75 s)
DECALAGE_COMETE = 12                      # px de l'avant de l'image au centre de la hitbox : la lame
# Tirs multiples : NB projectiles répartis sur ANGLE degrés (voir TirSpecial.directions).
# Éventail (S + 3) : 5 lames de lumière sur 90°. (PM, dégâts, portée et vitesse :
# tableau de Clément, 02/12.)
ANGLE_EVENTAIL = 90
NB_LAMES_EVENTAIL = 5
PORTEE_EVENTAIL = 300                     # px
VITESSE_EVENTAIL = VITESSE_TIR * 1.2       # 1,2 fois le couteau normal : 405 px/s
# Couronne (S + 4) : 6 lames sur 360°. Pendant leurs 2 tours autour de lui, elles
# blessent au contact (DEGATS_CONTACT_COURONNE + dégâts du joueur, à chaque lame qui
# passe : 6 coups par tour, 12 en tout, un toutes les ≈ 0,13 s ; depuis le 11/12)
# dans l'ellipse au sol RAYONS_COURONNE (rx, ry) centrée sur ses pieds.
ANGLE_COURONNE = 360
NB_LAMES_COURONNE = 6
PORTEE_COURONNE = 350                     # px
VITESSE_COURONNE = VITESSE_TIR * 1.5       # 1,5 fois le couteau normal : 506 px/s
DEGATS_CONTACT_COURONNE = 4
RAYONS_COURONNE = (66, 44)                # orbite des lames (42 × 20) + longueur d'une lame (24)
# Couteau-éclair (S + 2) : au premier monstre touché, l'éclair ricoche
# (réglages du ricochet : RAYON_RICOCHET… plus haut) ; chaque monstre touché est paralysé.
PORTEE_COUTEAU_ECLAIR = 450               # px
VITESSE_COUTEAU_ECLAIR = VITESSE_TIR * 1.5  # 1,5 fois le couteau normal : 506 px/s
PARALYSIE_COUTEAU_ECLAIR = 2.0            # s pendant lesquelles un monstre touché est figé
# Monstre paralysé : son image est mélangée avec le bleu de la magie du joueur
# (0 = image normale, 1 = tout bleu), tant que dure la paralysie.
COULEUR_PARALYSIE = (80, 160, 255)
PART_COULEUR_PARALYSIE = 0.45
# ... et de petits éclairs crépitent sur lui (dessinés comme l'arc du ricochet) :
# NB_ECLAIRS_PARALYSIE arcs de 6 à 12 px, qui changent de place toutes les
# PERIODE_ECLAIRS_PARALYSIE s.
NB_ECLAIRS_PARALYSIE = 3
PERIODE_ECLAIRS_PARALYSIE = 0.08

# --- Slimes (classe 1) : mini, moyen, gros, gros slime de feu ---
STATS_SLIME = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (20, 0, 0, 0.2, 1.5),
    2: (30, 0, 0, 0.2, 1.5),
    3: (40, 1, 0, 0.2, 1.5),
    4: (40, 1, 0, 0.4, 1.5),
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
# Brûlure : effet des DEUX attaques du slime de feu (type 4 : coup au contact et tir),
# voir jeu/entites/brulure.py. Le joueur touché perd DEGATS_BRULURE PV toutes les
# INTERVALLE_BRULURE s, COUPS_BRULURE fois (1 PV par seconde pendant 7 s). Ces dégâts
# ignorent la défense et le bouclier (le feu est déjà sur lui). Comme tout dégât, chaque perte
# le fait clignoter en rouge et crier, comme un coup (voir Joueur.reagir_au_coup).
# Un coup arrêté par le bouclier ou par l'esquive n'allume pas la brûlure. Brûlé à nouveau
# pendant qu'il brûle : le décompte repart à COUPS_BRULURE (il ne s'additionne pas).
TYPES_BRULANTS_SLIME = (4,)     # types de slime dont les attaques brûlent
DEGATS_BRULURE = 1              # PV perdus à chaque fois
INTERVALLE_BRULURE = 1.0        # s entre deux pertes (la première : 1 s après le coup)
COUPS_BRULURE = 7               # nombre de pertes (7 × 1 s = 7 s)
# Flammes dessinées SUR lui tant qu'il brûle (pas de filtre coloré) :
NB_FLAMMES_BRULURE = 4          # flammes à la fois
DUREE_FLAMME_BRULURE = 0.45     # s de vie d'une flamme (naît, monte, s'éteint, renaît ailleurs)
HAUTEUR_FLAMME_BRULURE = 13     # px, au plus haut
LARGEUR_FLAMME_BRULURE = 7      # px, au plus large
MONTEE_FLAMME_BRULURE = 8       # px parcourus vers le haut pendant sa vie
EXTINCTION_BRULURE = 0.6        # s : les flammes rapetissent pendant cette fin de brûlure
# Couches d'une flamme, du bord au cœur : (couleur, part de la largeur, part de la hauteur).
# Couleurs prises sur le slime de feu (Slime4.png).
COULEURS_FLAMMES_BRULURE = (((196, 70, 54), 1.0, 1.0),
                            ((240, 152, 62), 0.65, 0.72),
                            ((250, 226, 140), 0.32, 0.4))

# --- Basilics (classe 1) : marron, bleu, bleu aux yeux rouges ---
STATS_BASILIC = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (20, 0, 0, 0.4, 3),
    2: (25, 0, 0, 0.4, 3),
    3: (30, 1, 0, 0.6, 2.5),
}
DEGATS_TIR_BASILIC = {1: 4, 2: 5, 3: 7}           # type: dégâts de son tir
HITBOX_BASILIC = (15, 8)      # px du pack : base du corps (image 25 × 25)
ECHELLES_BASILIC = {1: 2, 2: 2.25, 3: 2.5}
AGRO_BASILIC = 450   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_BASILIC = 450   # px : distance parcourue par son projectile
TAILLES_TIR_BASILIC = {1: 1, 2: 1.5, 3: 2}   # type: taille du projectile (1 = naturelle : image 36 px, hitbox 12 × 12)
SPRITES_TIR_BASILIC = {1: 1, 2: 1, 3: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_BASILIC = {1: 400 / VITESSE_REFERENCE, 2: 400 / VITESSE_REFERENCE, 3: 1.5}   # type: vitesse du projectile (400, 400 et 337 px/s)
# Regard pétrifiant (basilic 3, 28/11) : son œil s'allume, puis un cône de lumière rouge
# translucide part de son œil vers le joueur. Le joueur dans la lumière est PÉTRIFIÉ (figé,
# en gris pierre, sans dégât), sauf s'il tourne le dos au basilic ou s'abrite derrière son
# bouclier. Planches : Basilisk3_AtkRegard.png (le basilic, 33 × 33) et Basilisk3_Regard.png
# (le cône seul, 236 × 236, sommet au centre de l'image pour pouvoir le tourner).
POIDS_REGARD_BASILIC = 0.5         # chance relative face à son tir (poids 1) : 1 attaque sur 3
IMAGES_REGARD_BASILIC = 14         # images de chaque planche
DUREE_IMAGE_REGARD = 0.09          # s par image : 1,26 s en tout
IMAGES_COUP_REGARD = (7, 8, 9, 10) # lumière tenue : le joueur qui y est (ou y entre) est pétrifié
LONGUEUR_REGARD = 230              # px à l'écran : longueur du cône (dessin 115 px × 2)
DEMI_ANGLE_REGARD = 18             # degrés : demi-ouverture du cône
# 01/12 : une planche par direction (le basilic + son cône, dessinés ensemble) :
# Basilisk3_AtkRegard_Droite, _DiagHaut, _DiagBas (gauche = miroir). Il lance celle dont le
# cône contient le joueur. Le cône qui compte part du centre de sa hitbox.
# px du dessin sous les pieds de la marche, par planche (négatif : l'image s'arrête au-dessus) :
DECALAGES_BAS_REGARD = {"droite": 13, "diag_haut": -3, "diag_bas": 67}
PETRIFICATION = 2.0                # s : durée de la pétrification (1 s avant le 28/11, 20 h)
TEINTE_PIERRE = (205, 214, 232)    # teinte gris bleuté posée sur le joueur pétrifié

# --- Fantômes (classe 2) : gris, noir, gros noir ---
STATS_FANTOME = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (20, 1, 0, 0.4, 3),
    2: (25, 1, 0, 0.4, 3),
    3: (30, 2, 0, 0.4, 2.5),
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
    1: (20, 1, 0, 0.6, 1),
    2: (25, 1, 0, 0.6, 1),
    3: (30, 2, 0, 0.6, 1),
    4: (30, 2, 0, 0.6, 1),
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
# Os qui jaillissent du sol : 2e attaque au contact des types 3 et 4. Une planche comme les
# autres (Squelette<t>_AtkOs.png, 11 images de 73 × 56, 01/12) : le squelette et ses os, ceux
# de derrière dessinés derrière lui, ceux de devant devant. Elle est agrandie comme lui.
# Type 3 : 3 arcs devant lui ; type 4 : 3 anneaux tout autour. Les anneaux sortent l'un après
# l'autre (images 4, 5, 6) : UN coup (images 4 à 8), dont la zone est l'ellipse de l'anneau le
# plus large déjà sorti (ry = rx / 2), centrée sur le centre de sa hitbox ; devant lui pour le 3.
# Valeurs de la liste « Attaques des monstres » (28/11, 18 h) : 8 / 10 dégâts, portée 30 px, 0,6 s.
POIDS_CONTACT_SQUELETTE = 0.6      # coup de lame (60 %)
POIDS_OS_SQUELETTE = 0.4           # os du sol (40 %)
DEGATS_OS_SQUELETTE = {3: 8, 4: 10}
PORTEE_OS_SQUELETTE = 30           # px : il s'arrête là pour la lancer
IMAGES_OS_SQUELETTE = 11
DUREE_IMAGE_OS_SQUELETTE = 0.6 / IMAGES_OS_SQUELETTE   # s par image (0,6 s en tout)
RAYONS_OS_SQUELETTE = ((4, 11), (5, 19), (6, 27), (7, 27), (8, 27))   # (image, rayon en px du dessin) ; × échelle du squelette
OS_DEVANT_SEULEMENT = {3: True, 4: False}
DECALAGE_BAS_OS_SQUELETTE = {3: 13, 4: 14}   # px du dessin : la planche dépasse sous les pieds de la marche

# --- Minotaures (classe 3) : marron, bleu, rouge ---
STATS_MINOTAURE = {               # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (30, 2, 0, 0.6, 2),
    2: (40, 2, 0, 0.6, 2),
    3: (50, 2, 0, 0.6, 2),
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
# (L'onde de choc du minotaure 3 a été retirée le 28/11, remplacée par le tourbillon ;
# ses sprites restent dans Minotaure3/OndeDeChoc/, ses anciens réglages dans l'historique Git.)

# --- Mages (classe 3) : gris (type 1, faible) et violet (type 3) ---
# Sprites : Mage/Mage1/ (sprMage<t>, Mage<t>_AtkContact, Mage<t>_SceauFeu, Mage<t>_LancerSceau).
# Pas de type 2 : les apparitions ne gardent que les types 1 et 3 (voir apparitions.py).
STATS_MAGE = {                # type: (PV, défense, dégâts propres, vitesse, rythme)
    1: (20, 2, 0, 0.6, 2.5),
    3: (30, 2, 0, 0.6, 2),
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
# Sceau d'attaque : posé sous le joueur avec Etage.atk_en_un_point (17 images de 48 × 96 aux
# couleurs du mage). Un cercle de runes se trace sous le joueur, se charge, puis un pilier
# d'énergie en jaillit. Pendant ce temps le mage joue Mage<t>_LancerSceau (8 images : il
# frappe le sol de son bâton), pour qu'on voie qui attaque.
# Ordre de lecture : (image de la planche, durée en s). Tracé du cercle (0-3), charge
# (4-7, jouée 2 fois), éclair (8), pilier (9-14), extinction (15-16) : 2,2 s en tout,
# dont 1,6 s avant le pilier pour sortir du cercle (le coup porte à 1,65 s).
SEQUENCE_SCEAU_MAGE1 = (tuple((i, 0.08) for i in range(0, 4))
                        + tuple((i, 0.15) for i in range(4, 8)) * 2
                        + ((8, 0.06),)
                        + tuple((i, 0.07) for i in range(9, 15))
                        + ((15, 0.12), (16, 0.12)))
IMAGES_DESSUS_SCEAU_MAGE = tuple(range(9, 15))   # pilier : dessiné devant tout le monde
RAYONS_SCEAU_MAGE = (40, 18)    # px à l'écran : demi-axes de l'ellipse (dessin 20 × 9, × 2)
CENTRE_SCEAU_MAGE = (24, 84)    # px du dessin : centre du cercle dans une image de la planche
SEQUENCE_SCEAU_MAGE3 = (tuple((i, 0.06) for i in range(0, 4))      # tracé
                        + tuple((i, 0.10) for i in range(4, 8))    # charge, une seule fois
                        + ((8, 0.05),)                             # éclair
                        + tuple((i, 0.06) for i in range(9, 15))   # pilier
                        + ((15, 0.10), (16, 0.10)))                # extinction : 1,25 s
SEQUENCES_SCEAU_MAGE = {1: SEQUENCE_SCEAU_MAGE1, 3: SEQUENCE_SCEAU_MAGE3}   # 2,24 s / 1,25 s
MOMENTS_SCEAU_MAGE = {1: 1.65, 3: 0.75}   # s : début de l'image 10 (le pilier sort vraiment)
DEGATS_SCEAU_MAGE = {1: 10, 3: 15}
REPETITIONS_SCEAU_MAGE = {1: 2, 3: 3}     # nombre total de colonnes
# Intervalle entre les LANCEMENTS de deux colonnes : voir INTERVALLE_COLONNES (commun à tous).
# Le mage reste bloqué (sur place, sans attaquer) tant que ses colonnes ne sont pas finies,
# puis son rythme s'applique : voir Monstre.poser_zone.
PORTEE_SCEAU_MAGE = 520                   # px : sceau d'attaque (entre les centres) et sceau de soutien (entre les bords des hitbox). Avant le 11/12 : 2000 (« illimitée »)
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
    1: (300, 3, 0, 0.6, 2),    # phase 1 (300 PV le 14/12 : 50 avant les attaques spéciales du joueur)
    2: (300, 4, 0, 0.6, 2),     # phase 2 (« Dragon2 ») : il ne naît jamais ainsi, il le devient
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
# Onde de choc (Contact/Dragon_AtkContact2.png) : battement d'ailes.
IMAGE_COUP_ONDE_DRAGON = 2         # image où le coup porte (2 = ailes rabattues, l'onde part)
PORTEE_ONDE_DRAGON = 60           # px depuis le bord de sa hitbox (90 avant la grande hitbox du 29/11)
POIDS_ONDE_DRAGON = 0.6            # 60 % de ses attaques au contact

# --- Dragon, phase 2 (Dragon2/ : couleurs « Sang ») ---
# Passage en phase 2 : quand ses PV tombent à SEUIL_PHASE2_DRAGON de ses PV
# max (0.5 = 150 PV sur 300), il joue sa transition (Dragon1/Dragon_Transition.png :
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
# Hauteur minimale (px) du passage laissé à mi-hauteur entre le coin du haut et
# celui du bas (côté gauche : la porte du joueur ; côté droit, par symétrie).
# Les coins ont une taille fixe : sur un petit écran, ils se rejoindraient
# presque, et le joueur apparaîtrait dans la marge de collision du mur.
PASSAGE_ARENE = 105
# Flaque de lave en losange à gradins : largeur de chaque ligne, de haut en bas
# (ligne du milieu sur l'escalier), et hauteur d'une ligne.
LIGNES_LAVE_ARENE = (90, 180, 270, 180, 90)
HAUTEUR_LIGNE_LAVE = 45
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
NB_ETAGES = 5                 # 4 étages de monstres + le 5e, avec seulement le dragon ;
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
NB_DECORS_MIN = 25            # petits éléments de décor (herbes, os…), sans collision
NB_DECORS_MAX = 35

# --- Apparitions des monstres (document « Probabilité_Aparition » de Clément) ---
# Chaque étage de monstres en a NB_MONSTRES, dont NB_MONSTRES_A_DISTANCE à
# distance et les autres au contact (proportion FIXE). Pour chacun, on tire
# sa classe (PROBA_CLASSES), ce qui donne l'espèce (une espèce à distance et
# une au contact par classe), puis son type dans le tableau qui correspond
# au nombre de types de l'espèce. Valeurs en % ; une ligne par étage.
NB_MONSTRES = 12
NB_MONSTRES_A_DISTANCE = 5    # les 7 autres sont au contact
MAX_MAGES = 3                 # mages au plus par étage : au-delà, la classe est retirée (autre monstre à distance)
PROBA_CLASSES = {             # étage: (classe 1, classe 2, classe 3)
    1: (70, 30, 0),
    2: (40, 40, 20),
    3: (20, 50, 30),
    4: (10, 50, 40),
}
PROBA_TYPES_4 = {             # slime, squelette — étage: (type 1, 2, 3, 4)
    1: (50, 20, 20, 10),
    2: (20, 30, 30, 20),
    3: (10, 25, 35, 30),
    4: (0, 20, 40, 40),
}
PROBA_TYPES_3 = {             # basilic, fantôme, minotaure — étage: (type 1, 2, 3)
    1: (50, 30, 20),
    2: (30, 40, 30),
    3: (10, 50, 40),
    4: (0, 50, 50),
}
PROBA_TYPES_2 = {             # mage — étage: (type 1, type 3)
    1: (80, 20),              # jamais utilisé : 0 % de classe 3 au 1er étage
    2: (70, 30),
    3: (50, 50),
    4: (30, 70),
}

# --- Couleurs (R, V, B) ---
COULEUR_SOL = (26, 31, 46)        # sol uni, comme dans la scène du créateur du pack
TAILLE_ESCALIER = 40              # côté de l'escalier à l'écran (sprite 20 × 20 agrandi ECHELLE fois)
# Sortie du dernier étage FERMÉE (dragon vivant) : l'escalier est teinté de
# rouge (chaque couleur est multipliée par celle-ci, / 255). Ouverte : normal.
TEINTE_SORTIE_FERMEE = (255, 90, 90)
COULEUR_VICTOIRE = (232, 190, 92)  # titre de l'écran de victoire (l'or de l'épée)
OPACITE_VOILE = 170              # voile sombre sur le jeu derrière l'écran de fin (0 à 255)
COULEUR_XP = (232, 190, 92)       # barre d'XP (l'or de la garde de l'épée)
COULEUR_ZONES_CONTACT = (255, 220, 80)  # contour des zones de frappe (AFFICHER_ZONES_CONTACT)
COULEUR_PV = (195, 60, 64)        # barre de PV
COULEUR_PM = (60, 110, 230)       # barre de PM (le bleu des fioles de mana)
COULEUR_FOND_BARRE = (43, 34, 42)
COULEUR_TEXTE = (235, 235, 235)
# Barre de vie au-dessus de chaque monstre : (longueur pleine en px, épaisseur en px,
# % de PV perdus pour 1 px de moins). 20 px × 5 % = 50 px × 2 % = 100 % : vide à 0 PV.
BARRE_VIE_MONSTRES = (20, 2, 5)
BARRE_VIE_DRAGON = (50, 4, 2)
MARGE_BARRE_VIE = 3               # px entre le haut du dessin du monstre et sa barre
COULEUR_BARRE_VIE = (220, 30, 30)

# --- Musique d'ambiance ---
# Volume de la musique des étages, de 0 (muette) à 1 (niveau du fichier).
# Les fichiers sont déjà fabriqués 3 à 4 fois moins forts que les bruitages.
VOLUME_MUSIQUE = 0.2

# --- Volumes des bruitages ---
# De 0 (muet) à 1 (niveau du fichier .wav).
VOLUME_EPEE = 0.2                 # coup d'épée (souffle, Armure_normale/AtaquesContact/AtkContact/AtaqueDroite.wav)
VOLUME_TOUCHE = 0.1               # cri du joueur quand il est touché (CriTouche.wav, voir SON_TOUCHE)
VOLUME_IMPOSSIBLE = 0.6           # action impossible : double toc (ActionImpossible.wav, voir SON_IMPOSSIBLE)
VOLUME_POTION_VIE = 0.3           # potion de vie (voir SON_POTION_VIE)
VOLUME_POTION_MANA = 0.3          # potion de mana (voir SON_POTION_MANA)
VOLUME_PAS = 0.2                  # bruits de pas du joueur (voir SON_PAS)
VOLUME_ESQUIVE = 0.2              # esquive du joueur (Esquive_DE.wav, voir SON_ESQUIVE)
VOLUME_ESCALIER = 0.4             # entrée dans l'escalier et arrivée par la porte (voir SON_ENTREE_ESCALIER) ; 0.2 = comme VOLUME_PAS
VOLUME_COUTEAU = 0.15             # lancer de couteau (LancerCouteau_DT_1..3.wav, voir SON_COUTEAU)
VOLUME_PARADE = 0.1               # parade au bouclier : coup arrêté par l'écu (Parade_EH_1..4.wav, voir SON_PARADE)
VOLUME_TRANSFORMATION = 0.3       # transformation du joueur : changement d'armure, les 2 armures (TransformationArmure_KC114.wav, voir SON_TRANSFORMATION)

VOLUME_AILES_BASILIC = 0.03       # battement d'ailes des basilics, à chaque tour d'ailes (AilesBasilic_EV_1..4.wav, voir SON_AILES_BASILIC)
VOLUME_REGARD_BASILIC = 0.2       # regard pétrifiant du basilic 3 : « scanner » (RegardBasilic_FA.wav, voir SON_REGARD_BASILIC)
VOLUME_CRACHAT_BASILIC = 0.1      # crachat acide des basilics : départ ET impact (CrachatBasilic_P16.wav / _I27.wav, voir SON_CRACHAT_BASILIC)
VOLUME_TOUCHE_BASILIC = 0.075       # cri du basilic touché par le joueur, les 3 types (ToucheBasilic_C22.wav, voir SON_TOUCHE_BASILIC)

VOLUME_MARCHE_SLIME1 = 0.1        # déplacement du slime 1 (mini) : glissement plus léger (MarcheSlime1_GF_1..4.wav, voir SONS_MARCHE_SLIME)
VOLUME_MARCHE_SLIME2 = 0.1        # déplacement du slime 2 (moyen) (MarcheSlime2_GE_1..4.wav)
VOLUME_MARCHE_SLIME3 = 0.1        # déplacement du slime 3 (gros) : glissement visqueux (MarcheSlime3_FJ_1..4.wav)
VOLUME_MARCHE_SLIME4 = 0.05        # déplacement du slime 4 (feu) : glissement + étincelles (MarcheSlime4_FU_1..4.wav)
VOLUME_VOL_SLIME3 = 0.1           # vol du tir du slime 3 : souffle sourd qui ondule (VolSlime3_P26.wav, voir SONS_VOL_SLIME)
VOLUME_VOL_SLIME4 = 0.1           # vol du tir du slime 4 : souffle + grondement de flamme (VolSlime4_P29.wav)
VOLUME_IMPACT_SLIME3 = 0.1        # impact du tir du slime 3, sur le joueur ou un mur (ImpactSlime3_I43.wav, voir SONS_IMPACT_SLIME)
VOLUME_IMPACT_SLIME4 = 0.1        # impact du tir du slime 4 : + étincelles (ImpactSlime4_I46.wav)
VOLUME_TOUCHE_SLIME = 0.1         # slimes 1, 2 et 3 touchés par le joueur : tranche collante (ToucheSlime_HD.wav, voir SONS_TOUCHE_SLIME)
VOLUME_TOUCHE_SLIME4 = 0.15        # slime 4 touché : tranche collante + étincelles (ToucheSlime4_HI.wav)
VOLUME_ATTAQUE_SLIME1 = 0.15       # coup au contact du slime 1 (AtkSlime1_GS.wav, voir SONS_ATTAQUE_SLIME)
VOLUME_ATTAQUE_SLIME2 = 0.1       # coup au contact du slime 2 (AtkSlime2_GR.wav)
VOLUME_ATTAQUE_SLIME3 = 0.1       # saut du slime 3 (AtkSlime3_GV.wav)
VOLUME_ATTAQUE_SLIME4 = 0.1       # saut du slime 4 : + grondement en mouvement, étincelles à la retombée (AtkSlime4_GY.wav)

VOLUME_MARCHE_FANTOME1 = 0.05      # déplacement du fantôme 1 (gris) : brume qui ondule (MarcheFantome1_HR_1..4.wav, voir SONS_MARCHE_FANTOME)
VOLUME_MARCHE_FANTOME2 = 0.05      # déplacement du fantôme 2 (noir) (MarcheFantome2_HN_1..4.wav)
VOLUME_MARCHE_FANTOME3 = 0.05      # déplacement du fantôme 3 (gros noir) (MarcheFantome3_HS_1..4.wav)
VOLUME_TIR_FANTOME1 = 0.1         # vol du tir du fantôme 1 : boule de brume (VolFantome1_P34.wav, voir SONS_TIR_FANTOME)
VOLUME_TIR_FANTOME2 = 0.1         # vol du tir du fantôme 2 : boule de brume (VolFantome2_P32.wav)
VOLUME_LASER_FANTOME3 = 0.1       # petit laser du fantôme 3 : air chauffé par le rayon (LaserFantome3_P35.wav)
VOLUME_CHARGE_FANTOME3 = 0.1      # charge du laser chargé du fantôme 3 : aspiration (ChargeFantome3_HV.wav, voir SON_CHARGE_FANTOME)
VOLUME_LASER_CHARGE_FANTOME3 = 0.1   # laser chargé du fantôme 3 (LaserChargeFantome3_P43.wav, voir SON_LASER_CHARGE_FANTOME)

VOLUME_MARCHE_SQUELETTE = 0.2      # pas des squelettes, les 4 types : os sur la roche (MarcheSquelette_IB_1..4.wav, voir SON_MARCHE_SQUELETTE) ; 0.2 = comme VOLUME_PAS
VOLUME_EPEE_SQUELETTE = 0.2        # coup d'épée des squelettes, les 4 types (AtkSquelette_ID.wav, voir SON_EPEE_SQUELETTE) ; 0.2 = comme VOLUME_EPEE
VOLUME_TOUCHE_SQUELETTE = 0.3      # squelette touché par le joueur, les 4 types : os qui s'entrechoquent (ToucheSquelette_IF_1..4.wav, voir SON_TOUCHE_SQUELETTE)
VOLUME_ONDE_SQUELETTE3 = 0.1       # vol de l'onde de choc du squelette 3 : souffle (OndeSquelette3_P49.wav, voir SONS_ONDE_SQUELETTE) ; 0.1 = comme le tir du fantôme 2
VOLUME_ONDE_SQUELETTE4 = 0.1       # vol de l'onde de choc du squelette 4 : souffle plus grave (OndeSquelette4_P49.wav)
VOLUME_OS_SQUELETTE3 = 0.5         # os qui sortent du sol, squelette 3 : épée plantée, terre qui éclate (OsSquelette3_II.wav, voir SONS_OS_SQUELETTE)
VOLUME_OS_SQUELETTE4 = 0.5         # os qui sortent du sol, squelette 4 : frappe plus forte (OsSquelette4_IN.wav)

VOLUME_MARCHE_MINOTAURE = 0.3      # pas des minotaures, les 3 types : sabot lourd sur la roche (MarcheMinotaure_JB_1..4.wav, voir SON_MARCHE_MINOTAURE) ; 0.2 = comme VOLUME_PAS
VOLUME_HACHE_MINOTAURE = 0.55      # coup de hache des minotaures, les 3 types : souffle de la lourde lame (AtkMinotaure_JT.wav, voir SON_HACHE_MINOTAURE)
VOLUME_TOUCHE_MINOTAURE = 0.15     # minotaure touché par le joueur, les 3 types : râle bouche fermée qui finit en souffle par les naseaux (ToucheMinotaure_JQ_1..4.wav)
VOLUME_ONDE_MINOTAURE2 = 0.1       # vol de l'onde de choc du minotaure 2 : souffle large (OndeMinotaure2_JX.wav, voir SONS_ONDE_MINOTAURE) ; 0.1 = comme les ondes des squelettes
VOLUME_ONDE_MINOTAURE3 = 0.15     # vol de l'onde de choc du minotaure 3 : plus grave (OndeMinotaure3_KB.wav ; fichier baissé de 3,4 dB pour ne pas saturer, d'où 0.148 au lieu de 0.1)
VOLUME_TOURBILLON_MINOTAURE = 0.4  # tourbillon du minotaure 3 : souffle de la hache à chaque tour (TourbillonMinotaure3_KA.wav, voir SON_TOURBILLON_MINOTAURE)

VOLUME_MARCHE_MAGE = 0.07         # déplacement des mages, les 2 types : anneau d'air, aspiration puis poussée (MarcheMage_KC10_1..4.wav, voir SON_MARCHE_MAGE) ; 0.02 ≈ fantômes à 0.05
VOLUME_SOUTIEN_MAGE = 0.5         # sceau de soutien des mages, les 2 types : cercle magique qui se charge (SoutienMage_KC20.wav, voir SON_SOUTIEN_MAGE)
VOLUME_SCEAU_MAGE = 0.9           # sceau d'attaque des mages, chaque colonne : cercle puis pilier qui jaillit (SceauMage1_KC23.wav / SceauMage3_KC23.wav, voir SONS_SCEAU_MAGE)

VOLUME_RUGISSEMENT_DRAGON = 1.0   # rugissement du dragon quand il détecte le joueur (RugissementDragon_C47.wav, voir SON_RUGISSEMENT_DRAGON)
VOLUME_RUGISSEMENT_DRAGON2 = 1.0  # rugissement de la phase 2, juste après la transition : C47 un demi-ton plus bas, voix éraillée (RugissementDragon2_C50.wav, voir SON_RUGISSEMENT_DRAGON2)
VOLUME_VOL_DRAGON = 0.2           # vol du dragon, chaque coup d'aile (VolDragon1_KC32_1..4.wav / VolDragon2_KC32_1..4.wav, voir SONS_VOL_DRAGON)
VOLUME_TRAINEE_DRAGON = 1.0       # traînée de flammes, phase 1 ET phase 2 (TraineeDragon1_KC52.wav / TraineeDragon2_KC56.wav, voir SON_TRAINEE_DRAGON)
VOLUME_BOULE_DRAGON = 0.6         # boule de feu (phase 1 seulement) : embrasement puis ronflement de petite flamme (BouleDragon1_KC58.wav, voir SON_BOULE_DRAGON)
VOLUME_COLONNE_DRAGON = 0.5       # colonnes de feu de la phase 2, chaque colonne : bouillonnement puis éruption (ColonneDragon2_KC74.wav, voir SON_COLONNE_DRAGON2)
VOLUME_AILES_DRAGON = 0.5         # battement d'ailes au contact, phase 1 ET phase 2 (AilesDragon1_KC40.wav / AilesDragon2_KC46.wav, voir SON_AILES_DRAGON)
VOLUME_TOUCHE_DRAGON = 0.2        # dragon touché par le joueur, phase 1 ET phase 2 : la lame entaille, sans impact ni cri (ToucheDragon_KC81.wav, voir SON_TOUCHE_DRAGON) ; 0.2 = comme VOLUME_EPEE
VOLUME_COMBUSTION_DRAGON = 0.6    # embrasement / combustion au contact (phase 1) : flammes qui enflent puis s'éteignent (CombustionDragon1_KC85.wav, voir SON_COMBUSTION_DRAGON)
VOLUME_EXPLOSION_DRAGON = 0.6     # explosion de feu au contact (phase 2) : charge, impact au début de l'image 7, fumée (ExplosionDragon2_KC101.wav, voir SON_EXPLOSION_DRAGON2)
VOLUME_TRANSITION_DRAGON = 0.5    # transition phase 1 -> 2 : bouillonnement, éruption à 1,00 s, pilier de feu (TransitionDragon_KC105.wav, voir SON_TRANSITION_DRAGON) ; 0.5 = comme VOLUME_COLONNE_DRAGON (le fichier est ≈ +3 dB au-dessus d'une colonne)
VOLUME_MORT_DRAGON = 1.0          # mort du dragon : condensation, explosion à 0,49 s, boule de feu, grondement et échos de la salle (MortDragon2_KC111.wav, voir SON_MORT_DRAGON)


# Techniques au contact (A + 1 à 4), une valeur par technique :
#   lame = LameDeLumiere.wav, tourbillon = Tourbillon.wav,
#   ruee = RueeOffensive.wav, eclairs = DechainementEclairs.wav
VOLUMES_TECHNIQUES = {"lame": 0.6, "tourbillon": 0.8, "ruee": 0.6, "eclairs": 0.9}
# Tirs spéciaux (S + 1, 2, 3, 5), UNE valeur par tir, pour ses trois sons
# (chargement, vol, impact : voir SONS_TIRS). À 1, ils sonnent un peu plus
# fort que les techniques ; 0.8 = au niveau des techniques.
VOLUMES_TIRS = {"comete": 0.6, "eclair": 0.6, "eventail": 0.6, "couronne": 0.8}
# Sons des MONSTRES : leur volume (ci-dessus) est multiplié par un poids qui dépend
# de leur distance au joueur (en ligne droite, centre à centre) : 1 jusqu'à
# DISTANCE_SON_PLEIN px, puis il baisse en ligne droite jusqu'à POIDS_SON_BORD à
# DISTANCE_SON_BORD px (le bord de la vue), et continue de baisser au-delà
# (0 à 2 × 860 − 50 = 1 670 px). Voir Monstre.volume_son.
DISTANCE_SON_PLEIN = 50           # px : en dessous, volume entier
DISTANCE_SON_BORD = 860           # px : bord de la vue (demi-largeur de la fenêtre sur un écran 1920 × 1080)
POIDS_SON_BORD = 0.5              # poids du volume au bord de la vue

# Nombre de sons qui peuvent jouer en même temps (pygame en prévoit 8) : les
# pas durent ≈ 1 s avec leur écho et se chevauchent, surtout en course.
NB_CANAUX_SONS = 16

# --- Pas du joueur (version DA : botte sur roche, écho de caverne moyen) ---
# Le DÉBUT du nom des fichiers : Armure_normale/DeplacementsEtActions/Pas/
# Pas_DA_1.wav à Pas_DA_<NB_SONS_PAS>.wav, 4 variantes du même pas, tirées au
# hasard (jamais deux fois la même de suite) pour que la marche ne sonne pas
# « mécanique ». Le pas est joué aux images de IMAGES_APPUI_MARCHE.
SON_PAS = "Pas_DA"
NB_SONS_PAS = 4

# --- Esquive du joueur (version DE : « petite ruée ») ---
# Appui du pied au sol, puis souffle qui monte et retombe sur un grondement
# grave, avec l'écho des pas. Joué au début de chaque esquive.
# Fichier : Armure_normale/DeplacementsEtActions/Esquives/Esquive_DE.wav
SON_ESQUIVE = "Esquive_DE.wav"

# --- Escalier et porte (versions DR / DS) ---
# Des pas DA de plus en plus lointains (plus faibles, étouffés, un peu plus
# d'écho) : à l'entrée ils s'éloignent (le joueur s'enfonce), à l'arrivée ils
# se rapprochent jusqu'à un pas DA normal. Calés sur DUREES_DISPARITION et
# DUREES_APPARITION (0,96 s). Joués par Etage.commencer_disparition / _apparition.
# Fichiers : Armure_normale/DeplacementsEtActions/Escalier/
SON_ENTREE_ESCALIER = "EntreeEscalier_DR.wav"
SON_ARRIVEE_PORTE = "ArriveePorte_DS.wav"

# --- Lancer de couteau (version DT : « souffle sec ») ---
# Souffle bref qui monte (300 -> 1 200 Hz en 0,12 s) sans redescendre : le
# couteau s'en va. Écho des pas. Joué quand le couteau part (fin de
# l'animation de lancer). Un tuple de plusieurs fichiers = des variantes :
# sons.jouer en tire une au hasard, jamais deux fois la même de suite (S
# maintenue : un couteau toutes les 0,3 s, sans effet « mitraillette »).
# Fichiers : Armure_normale/AtaquesDistance/AtkDistance/ (communs aux 3 armures)
SON_COUTEAU = ("LancerCouteau_DT_1.wav", "LancerCouteau_DT_2.wav", "LancerCouteau_DT_3.wav")

# --- Parade au bouclier (version EH : choc métallique bref, 03/12) ---
# Joué quand le bouclier (touche E) arrête un coup venu d'en face (épée,
# hache, morsure, projectile…). Choc sourd + courte résonance métallique
# (≈ 0,08 s), registre médium (centre du spectre ≈ 340 Hz) : il convient
# aussi bien au slime qu'à la hache du minotaure. 4 variantes qui ne sont pas
# le même son transposé (sinon une suite de parades ferait une mélodie) :
# sons.jouer en tire une au hasard, jamais deux fois la même de suite.
# Fichiers : Armure_normale/DeplacementsEtActions/Parade/ (communs aux 3 armures)
SON_PARADE = ("Parade_EH_1.wav", "Parade_EH_2.wav", "Parade_EH_3.wav", "Parade_EH_4.wav")

# --- Basilics (03/12) : battement d'ailes (version EV) et regard pétrifiant (version FA) ---
# Ailes : souffle étouffé + petit « fwomp » grave, 9 demi-tons sous la proposition EK.
# Joué quand l'animation de marche ARRIVE sur l'image IMAGE_AILES_BASILIC (ailes
# rabattues : le coup d'aile), donc une fois par tour de 0,6 s, tant que le basilic
# s'anime (il poursuit le joueur). Le même pour les 3 types. 4 variantes, tirées au
# hasard (jamais deux fois la même de suite). Fichiers : Monstres/Basilisk/
SON_AILES_BASILIC = ("AilesBasilic_EV_1.wav", "AilesBasilic_EV_2.wav", "AilesBasilic_EV_3.wav", "AilesBasilic_EV_4.wav")
IMAGE_AILES_BASILIC = 2            # image de la marche (0 à 3) où tombe le coup d'aile
# Regard : souffle + bourdon qui s'éclaircissent pendant que l'œil s'allume, « whoomp »
# quand le cône se déploie (0,36 s), « wah » rapide pendant la lumière tenue, puis
# extinction (calé sur les 14 images × 0,09 s de la planche). 9 demi-tons au-dessus de
# la proposition ES. Joué au début du regard. Fichier : Monstres/Basilisk/Basilisk3/
SON_REGARD_BASILIC = "RegardBasilic_FA.wav"
# Crachat acide (tir des 3 types, 04/12) : départ P16 = chuintement « kshh » qui
# monte (0,1 s), « ptt » du crachat et jet bref (0,25 s) ; le crachat vole ensuite
# en silence. Impact I27 = splat + chuintement acide qui s'éteint (0,45 s), joué
# quand il touche le joueur (pas contre un mur). Un seul volume pour les deux.
# Fichiers : Monstres/Basilisk/
SON_CRACHAT_BASILIC = "CrachatBasilic_P16.wav"
SON_IMPACT_CRACHAT_BASILIC = "CrachatBasilic_I27.wav"
# Cri quand le joueur le touche (05/12, C22) : vrai cri de 0,82 s (hauteur ≈ 1 000 Hz qui
# saute de registre en registre, passages irréguliers : sous-harmonique, deux voix, chaos
# croissant ; arrêt net), petit « tic » sur les écailles 40 ms avant (−18 dB), et un léger
# grondement DANS la voix (elle bat ≈ 70 fois par seconde). Même son pour les 3 types.
# Joué à chaque coup reçu (Monstre.recevoir_degats). Fichier : Monstres/Basilisk/
SON_TOUCHE_BASILIC = "ToucheBasilic_C22.wav"

# --- Slimes (04/12) : bruit de déplacement, un par type ---
# Une masse gélatineuse fait du bruit en glissant sur le sol (succion), pas en se
# contractant : glissement visqueux long (0,65 s) et doux, qui se fond dans le
# suivant (un toutes les 0,6 s), plus fort quand le corps avance (images 2-3).
#   slime 3 : FJ, « pâte molle qui glisse » (rien au-dessus de ≈ 800 Hz, pas de grain) ;
#   slimes 2 et 1 : FJ pour une masse plus petite (≈ 0,4 et 0,13 fois) : moins fort
#     (-4 / -8 dB), compression moins marquée, moins de matière qui bouge, un peu plus
#     clair (+2 / +4 demi-tons) : GE et GF ;
#   slime 4 (feu) : FJ + des étincelles (-12 dB ; -21 dB = FY ne s'entendait plus en jeu) : FU.
# Joué quand l'animation de marche ARRIVE sur l'image IMAGE_SON_MARCHE_SLIME (le slime
# écrasé), donc une fois par tour de 0,6 s. 4 variantes par type, tirées au hasard.
# Fichiers : Monstres/Slime/Slime<type>/ ; volumes : VOLUME_MARCHE_SLIME1 à 4.
SONS_MARCHE_SLIME = {t: tuple(f"MarcheSlime{t}_{v}_{k}.wav" for k in range(1, 5))
                     for t, v in ((1, "GF"), (2, "GE"), (3, "FJ"), (4, "FU"))}
VOLUMES_MARCHE_SLIME = {1: VOLUME_MARCHE_SLIME1, 2: VOLUME_MARCHE_SLIME2,
                        3: VOLUME_MARCHE_SLIME3, 4: VOLUME_MARCHE_SLIME4}
IMAGE_SON_MARCHE_SLIME = 1         # image de la marche (0 à 3) : le slime écrasé

# --- Fantômes (05/12) : bruit de déplacement, un par type ---
# Un fantôme est un corps de BROUILLARD qui ondule en flottant (un cycle = un tour
# de marche de 0,6 s). La brume qui glisse contre l'air fait un souffle doux, sans
# hauteur ni attaque ; un remous qui roule dans la brume en change la COULEUR une
# fois par cycle : plus clair quand le corps descend (image 2), plus sourd quand il
# remonte (image 0), à volume presque constant. Chaque fichier = un cycle (0,6 s)
# + 0,1 s de fondu : enchaînés toutes les 0,6 s, ils ne laissent aucun trou.
#   fantôme 2 : HN (centre ≈ 760 Hz) ; fantôme 1 : HR, plus petit, plus clair
#   (≈ 850 Hz) ; fantôme 3 : HS, plus gros, plus sourd (≈ 690 Hz).
# Joué quand l'animation ARRIVE sur l'image IMAGE_SON_MARCHE_FANTOME (corps au plus
# haut), donc une fois par tour. 4 variantes par type, tirées au hasard.
# Fichiers : Monstres/Fantomes/Gost<type>/ ; volumes : VOLUME_MARCHE_FANTOME1 à 3.
SONS_MARCHE_FANTOME = {t: tuple(f"MarcheFantome{t}_{v}_{k}.wav" for k in range(1, 5))
                       for t, v in ((1, "HR"), (2, "HN"), (3, "HS"))}
VOLUMES_MARCHE_FANTOME = {1: VOLUME_MARCHE_FANTOME1, 2: VOLUME_MARCHE_FANTOME2,
                          3: VOLUME_MARCHE_FANTOME3}
IMAGE_SON_MARCHE_FANTOME = 1       # image de la marche (0 à 3) : le corps au plus haut

# --- Fantômes (05/12) : sons des tirs ---
# Fichiers : Monstres/Fantomes/Gost<type>/ ; un volume par son (bloc « Volumes des bruitages »).
# Pas de son d'impact (les boules de brume sont immatérielles ; le laser n'en a pas non plus).
#   vol du tir : joué au départ ; coupé en fondu (FONDUS_TIR_FANTOME, en ms) s'il touche le
#     joueur ou un mur ; s'éteint seul au bout de la course. Laser : le fondu dure autant que
#     l'extinction de sa traînée (6 morceaux toutes les 3 images = 0,3 s ; laser chargé : 11 = 0,55 s).
#   charge (fantôme 3) : jouée au DÉBUT de l'animation des yeux (le fichier est calé dessus et
#     déborde de 80 ms sur le tir) ; coupée en fondu (FONDU_SON_CHARGE) si le fantôme meurt pendant la charge.
SONS_TIR_FANTOME = {1: "VolFantome1_P34.wav", 2: "VolFantome2_P32.wav", 3: "LaserFantome3_P35.wav"}
VOLUMES_TIR_FANTOME = {1: VOLUME_TIR_FANTOME1, 2: VOLUME_TIR_FANTOME2, 3: VOLUME_LASER_FANTOME3}
FONDUS_TIR_FANTOME = {1: 30, 2: 30, 3: 300}       # ms
SON_LASER_CHARGE_FANTOME = "LaserChargeFantome3_P43.wav"
FONDU_LASER_CHARGE_FANTOME = 550                  # ms
SON_CHARGE_FANTOME = "ChargeFantome3_HV.wav"
FONDU_SON_CHARGE = 100                            # ms : charge coupée si le monstre meurt pendant la charge

# --- Squelettes (05/12) : sons ---
# Fichiers : Monstres/Squelettes/ (communs aux 4 types) et Monstres/Squelettes/Skeleton<type>/
# (onde de choc et os du sol) ; un volume par son (bloc « Volumes des bruitages »).
#   pas : un os qui frappe la roche (bruit bref, sans note) + 2 petits chocs d'os ; joué quand
#     l'animation de marche ARRIVE sur l'une des images IMAGES_SON_MARCHE_SQUELETTE (deux appuis
#     par tour : toutes les 0,30 s) ; 4 variantes tirées au hasard ;
#   épée : souffle de la lame, joué au DÉBUT de l'animation de contact ;
#   touché : choc de l'arme sur un os + cascade d'os qui s'entrechoquent, à chaque coup reçu ;
#   onde de choc (types 3 et 4) : souffle seul, AUCUN impact ; coupé en fondu (FONDU_ONDE_SQUELETTE)
#     s'il touche le joueur ou un mur, s'éteint seul au bout de la course ;
#   os du sol (types 3 et 4) : joué au DÉBUT de l'animation, le fichier est calé dessus (épée
#     plantée à l'image 2, trois anneaux d'os aux images 4, 5, 6, retrait, épée retirée).
SON_MARCHE_SQUELETTE = tuple(f"MarcheSquelette_IB_{k}.wav" for k in range(1, 5))
IMAGES_SON_MARCHE_SQUELETTE = (0, 2)    # images de la marche (0 à 3) où un pied se pose
SON_EPEE_SQUELETTE = "AtkSquelette_ID.wav"
SON_TOUCHE_SQUELETTE = tuple(f"ToucheSquelette_IF_{k}.wav" for k in range(1, 5))
SONS_ONDE_SQUELETTE = {3: "OndeSquelette3_P49.wav", 4: "OndeSquelette4_P49.wav"}
VOLUMES_ONDE_SQUELETTE = {3: VOLUME_ONDE_SQUELETTE3, 4: VOLUME_ONDE_SQUELETTE4}
FONDU_ONDE_SQUELETTE = 80               # ms : l'air de l'onde se disperse (pas de coupure sèche)
SONS_OS_SQUELETTE = {3: "OsSquelette3_II.wav", 4: "OsSquelette4_IN.wav"}
VOLUMES_OS_SQUELETTE = {3: VOLUME_OS_SQUELETTE3, 4: VOLUME_OS_SQUELETTE4}

# --- Minotaures (10/12) : sons ---
# Fichiers : Monstres/Minotaure/ (communs aux 3 types) et Monstres/Minotaure/Minotaure<type>/
# (onde de choc, tourbillon) ; un volume par son (bloc « Volumes des bruitages »).
#   pas : sabot lourd sur la roche, sans claquement ; joué quand l'animation de marche ARRIVE
#     sur l'image IMAGE_SON_MARCHE_MINOTAURE (un pas toutes les 0,6 s) ; 4 variantes au hasard ;
#   hache : souffle de la lame, AUCUN impact ; joué au DÉBUT de l'animation (le fichier est calé
#     dessus : hache abattue à l'image 2, 0,30 s) ;
#   touché : râle bouche fermée qui finit en souffle par les naseaux, à chaque coup reçu ;
#   onde de choc (types 2 et 3) : souffle seul, AUCUN impact ; coupé en fondu (FONDU_ONDE_MINOTAURE)
#     s'il touche le joueur ou un mur, s'éteint seul au bout de la course ;
#   tourbillon (type 3) : joué au DÉBUT de l'animation, le fichier est calé dessus (hache levée,
#     tenue, 6 passages de la hache aux images de coup, arrêt net, rien pendant l'étourdissement).
SON_MARCHE_MINOTAURE = tuple(f"MarcheMinotaure_JB_{k}.wav" for k in range(1, 5))
IMAGE_SON_MARCHE_MINOTAURE = 1          # image de la marche (0 à 3) où le sabot se pose
SON_HACHE_MINOTAURE = "AtkMinotaure_JT.wav"
SON_TOUCHE_MINOTAURE = tuple(f"ToucheMinotaure_JQ_{k}.wav" for k in range(1, 5))
SONS_ONDE_MINOTAURE = {2: "OndeMinotaure2_JX.wav", 3: "OndeMinotaure3_KB.wav"}
VOLUMES_ONDE_MINOTAURE = {2: VOLUME_ONDE_MINOTAURE2, 3: VOLUME_ONDE_MINOTAURE3}
FONDU_ONDE_MINOTAURE = 80               # ms : l'air de l'onde se disperse (pas de coupure sèche)
SON_TOURBILLON_MINOTAURE = "TourbillonMinotaure3_KA.wav"

# --- Mages (11/12) : sons ---
# Fichiers : Monstres/Mage/ ; un volume par son (bloc « Volumes des bruitages »). Pas de son quand
# ils sont touchés (comme les fantômes). Rien ne frappe : aucun impact, aucun écho.
#   déplacement : l'anneau d'air sous lui, aspiration pendant qu'il monte puis poussée ; joué quand
#     l'animation de marche ARRIVE sur l'image IMAGE_SON_MARCHE_MAGE ; 4 variantes ; même son pour les 2 types ;
#   sceau de soutien : joué au DÉBUT de l'animation (le fichier est calé dessus : silence pendant
#     la frappe du bâton, tracé, charge, éclair, extinction) ; même son pour les 2 types ;
#   sceau d'attaque : joué quand CHAQUE colonne apparaît sous le joueur (le fichier est calé sur
#     l'animation de la colonne, un par type : leurs durées diffèrent) ; volume sans baisse avec la
#     distance (la colonne est sous le joueur) ; coupé en fondu (FONDU_SON_SCEAU_MAGE) si le mage
#     meurt avant la fin (la colonne disparaît avec lui).
SON_MARCHE_MAGE = tuple(f"MarcheMage_KC10_{k}.wav" for k in range(1, 5))
IMAGE_SON_MARCHE_MAGE = 1               # image de la marche (0 à 3) où l'anneau d'air apparaît
SON_SOUTIEN_MAGE = "SoutienMage_KC20.wav"
SONS_SCEAU_MAGE = {1: "SceauMage1_KC23.wav", 3: "SceauMage3_KC23.wav"}
FONDU_SON_SCEAU_MAGE = 100              # ms

# --- Dragon (12/12) : vol et rugissement ---
# Fichiers : Monstres/Dragon/Dragon1/ (phase 1), Dragon2/ (phase 2), Dragon1/Rugissement/.
# - vol : un son par coup d'aile, joué quand la marche ARRIVE sur l'image IMAGE_SON_VOL_DRAGON
#   (ailes rabattues) ; 4 variantes au hasard ; un jeu de sons par phase (phase 2 plus grave).
# - rugissement : la première fois qu'il détecte le joueur (AGRO_DRAGON), il s'arrête et joue
#   l'animation Dragon_Rugissement.png avec ce son (une seule fois, en phase 1).
SONS_VOL_DRAGON = {phase: tuple(f"VolDragon{phase}_KC32_{k}.wav" for k in range(1, 5)) for phase in (1, 2)}
IMAGE_SON_VOL_DRAGON = 4                # image de la marche (0 à 5) où les ailes se rabattent
SON_RUGISSEMENT_DRAGON = "RugissementDragon_C47.wav"
# Phase 2 (17/12) : juste après la transition, il rugit encore (Dragon2/Rugissement/Dragon2_Rugissement.png,
# mêmes poses, même SEQUENCE_RUGISSEMENT_DRAGON) avec ce son (3,14 s, le cri éclate toujours à 0,68 s).
SON_RUGISSEMENT_DRAGON2 = "RugissementDragon2_C50.wav"
# Transition phase 1 -> 2 (17/12) : joué au début de la transition (recette de la colonne KC74, à la taille du pilier).
SON_TRANSITION_DRAGON = "TransitionDragon_KC105.wav"
# Mort (17/12) : joué quand il meurt (début de Dragon_mort.png) ; KC108 + les échos de la salle
# (murs, sol, voûte ; méthode des sources images, joueur supposé à 10 m), ≈ 4,5 s.
SON_MORT_DRAGON = "MortDragon2_KC111.wav"
# Battement d'ailes au contact (14/12), joué au début de l'attaque (le coup tombe à 0,30 s, image 2),
# un son par phase. Les deux fichiers gardent leur écart de volume (phase 2 ≈ +5 dB : plus d'air,
# plus long, avec les braises attisées) : un seul réglage, VOLUME_AILES_DRAGON.
SON_AILES_DRAGON = {1: "AilesDragon1_KC40.wav", 2: "AilesDragon2_KC46.wav"}
# Traînée de flammes (14/12) : ronflement de flammes joué au départ du tir, calé sur la quantité de
# feu dessinée (la phase 2 s'éteint plus tard : 16 morceaux). Les deux fichiers gardent leur écart
# de volume (phase 2 ≈ +5 dB) : un seul réglage, VOLUME_TRAINEE_DRAGON. Si la tête touche le joueur
# ou un mur, le son s'éteint en fondu, aussi long que l'extinction de la traînée (ms).
SON_TRAINEE_DRAGON = {1: "TraineeDragon1_KC52.wav", 2: "TraineeDragon2_KC56.wav"}
FONDU_TRAINEE_DRAGON = {1: 600, 2: 1000}
# Colonnes de feu (15/12) : joué quand CHAQUE colonne apparaît (3 colonnes, les sons se chevauchent).
# 1,76 s calées sur la planche : bouillonnement (vraie lave : « lava-loop » d'Audionautics, CC-BY 3.0),
# éruption à 1,00 s, la colonne tient jusqu'à 1,48 s puis s'éteint (silence à 1,73 s).
SON_COLONNE_DRAGON2 = "ColonneDragon2_KC74.wav"
# Boule de feu (15/12, phase 1 seulement) : joué au départ du tir ; volume calé sur l'opacité dessinée
# (elle s'estompe dès 60 % de sa course, silence à 1,34 s). Si elle touche le joueur ou un mur, elle
# disparaît d'un coup : le son s'éteint en fondu (ms). Pas de son d'impact.
SON_BOULE_DRAGON = "BouleDragon1_KC58.wav"
FONDU_BOULE_DRAGON = 100
# Dragon touché (15/12) : joué à CHAQUE coup reçu (toutes les attaques du joueur), phase 1 et 2.
# Frottement de la lame qui enfle (montée ≈ 70 ms) : pas d'impact, pas de cri.
SON_TOUCHE_DRAGON = "ToucheDragon_KC81.wav"
# Combustion (15/12, contact phase 1) : joué au lancement ; suit les flammes dessinées (5 images,
# 0,75 s), puis la descente continue après la dernière image (-40 dB à 0,97 s).
SON_COMBUSTION_DRAGON = "CombustionDragon1_KC85.wav"
# Explosion de feu (15/12, contact phase 2) : joué au lancement ; flammes qui s'accumulent (images 3-6),
# impact au début de l'image 7 (0,52 s ; dégâts à l'image 6), fumée qui se dissipe (-40 dB à 1,03 s).
SON_EXPLOSION_DRAGON2 = "ExplosionDragon2_KC101.wav"
IMAGES_RUGISSEMENT_DRAGON = 9           # 9 images de 160 × 103 (Dragon_Rugissement.png)
# Ordre de lecture de la planche : (image, durée en s). Le son dure 2,98 s, l'animation est
# allongée pour le suivre : il replie ses ailes (images 0 à 3), les rouvre à l'image 4 au moment
# où le cri éclate (palier du son à 0,68 s), puis les ondes (images 5, 6, 7) repartent tant que le
# cri dure, et s'effacent (image 8).
SEQUENCE_RUGISSEMENT_DRAGON = ((0, 0.12), (1, 0.12), (2, 0.18), (3, 0.24), (4, 0.05),
                               *((i, d) for _ in range(5) for i, d in ((5, 0.10), (6, 0.12), (7, 0.14))),
                               (8, 0.22))                           # 2,73 s

# --- Slimes (04/12) : sons des attaques et quand ils sont touchés, un par type ---
# Fichiers : Monstres/Slime/Slime<type>/ (ToucheSlime_HD.wav : Monstres/Slime/, commun
# aux slimes 1 à 3) ; un volume par son (bloc « Volumes des bruitages »).
#   vol du tir (types 3 et 4) : joué au départ, coupé en fondu (FONDU_SON_VOL) s'il
#     touche le joueur ou un mur, s'éteint seul au bout de la course ;
#   impact du tir : sur le joueur ou un mur (pas au bout de la course) ;
#   touché : à chaque coup du joueur (épée, couteau, techniques, tirs spéciaux) ;
#   attaque au contact : jouée au DÉBUT de l'animation (le fichier est calé dessus) ;
#     types 1 et 2 : coup « collant », types 3 et 4 : le saut.
SONS_VOL_SLIME = {3: "VolSlime3_P26.wav", 4: "VolSlime4_P29.wav"}
VOLUMES_VOL_SLIME = {3: VOLUME_VOL_SLIME3, 4: VOLUME_VOL_SLIME4}
SONS_IMPACT_SLIME = {3: "ImpactSlime3_I43.wav", 4: "ImpactSlime4_I46.wav"}
VOLUMES_IMPACT_SLIME = {3: VOLUME_IMPACT_SLIME3, 4: VOLUME_IMPACT_SLIME4}
SONS_TOUCHE_SLIME = {1: "ToucheSlime_HD.wav", 2: "ToucheSlime_HD.wav", 3: "ToucheSlime_HD.wav",
                     4: "ToucheSlime4_HI.wav"}   # GH / GM 10 demi-tons plus graves (GH / GM trop aigus en jeu, 04/12)
VOLUMES_TOUCHE_SLIME = {1: VOLUME_TOUCHE_SLIME, 2: VOLUME_TOUCHE_SLIME, 3: VOLUME_TOUCHE_SLIME,
                        4: VOLUME_TOUCHE_SLIME4}
SONS_ATTAQUE_SLIME = {1: "AtkSlime1_GS.wav", 2: "AtkSlime2_GR.wav", 3: "AtkSlime3_GV.wav", 4: "AtkSlime4_GY.wav"}
VOLUMES_ATTAQUE_SLIME = {1: VOLUME_ATTAQUE_SLIME1, 2: VOLUME_ATTAQUE_SLIME2,
                         3: VOLUME_ATTAQUE_SLIME3, 4: VOLUME_ATTAQUE_SLIME4}

# --- Tirs spéciaux : un TRIO de sons par tir (02/12) ---
# (chargement T, vol du projectile P, impact I), qui s'enchaînent comme un
# seul son : T au début du lancer (pendant que le chevalier charge), P quand
# le projectile part, I là où il touche un monstre.
#   comète, éclair : P est coupé en fondu (FONDU_SON_VOL) quand le couteau
#     touche un monstre ou un mur. L'éclair rejoue I à chaque saut du ricochet.
#   éventail, couronne : P est joué UNE fois pour toute la volée (le son est
#     déjà fait de plusieurs lames) et jamais coupé ; I à chaque lame qui touche.
# Fichiers : Armure_normale/AtaquesDistance/AtkDistanceSpé1 à 4/ (communs aux 3 armures)
SONS_TIRS = {
    "comete":   ("Comete_T1.wav",    "Comete_P1.wav",    "Comete_I9.wav"),
    "eclair":   ("Eclair_T6.wav",    "Eclair_P6.wav",    "Eclair_I15.wav"),
    "eventail": ("Eventail_T1.wav",  "Eventail_P10.wav", "Eventail_I18.wav"),
    "couronne": ("Couronne_T12.wav", "Couronne_P10.wav", "Couronne_I18.wav"),
}
FONDU_SON_VOL = 30                # ms : durée du fondu qui coupe le son du vol

# --- Cri du joueur quand il est touché ---
# Fichier rangé dans Sprites/ (cherché par son nom, comme les bruitages) :
# Armure_normale/DeplacementsEtActions/CriTouche.wav ("01. damage grunt male"
# de VoiceBosch, CC-BY-SA 4.0, 1 demi-ton plus grave et raccourci à 0,3 s : version AZ).
SON_TOUCHE = "CriTouche.wav"
# Écart minimal entre deux cris (s) : plusieurs coups rapprochés (monstres
# groupés, colonnes) ne donnent qu'un cri, au lieu d'un cri haché.
ECART_CRIS_TOUCHE = 0.4

# --- Action impossible (version BJ : double toc sourd, 0,23 s) ---
# Joué quand une action ne peut pas se faire : S sans couteau, technique sans
# assez de PM, D / F alors que la jauge est pleine, la réserve vide ou qu'il
# est pétrifié. Fichier : Armure_normale/DeplacementsEtActions/ActionImpossible.wav
SON_IMPOSSIBLE = "ActionImpossible.wav"
# Écart minimal entre deux « toc » (s) : touche S ou A + chiffre gardée
# enfoncée = un toc toutes les ECART_IMPOSSIBLE s, pas un à chaque image.
ECART_IMPOSSIBLE = 0.5

# --- Potions : soin PROGRESSIF ---
# La barre remonte de VITESSE_SOIN points par seconde (une grande potion de
# 50 PV : 50 / 30 = 1,67 s). Le joueur clignote pendant tout le soin.
VITESSE_SOIN = 30
# Son des potions : le DÉBUT du nom de ses fichiers. Une série de fichiers
# par son, dans Armure_normale/DeplacementsEtActions/Potions/<nom>/ :
# <nom>_01.wav à <nom>_12.wav, le n° = nombre de notes de la mélodie (une
# note toutes les DUREE_NOTE_POTION s), donc la durée du soin.
#   vie  : "SoinVie_CG"  (mélodie nette)  ou "SoinVie_CU"  (mélodie plus fondue)
#   mana : "SoinMana_CH" (mélodie nette)  ou "SoinMana_CV" (mélodie plus fondue)
SON_POTION_VIE = "SoinVie_CG"
SON_POTION_MANA = "SoinMana_CH"
NB_SONS_POTION = 12               # fichiers par son (12 notes = 1,8 s = 54 points à 30 /s)
DUREE_NOTE_POTION = 0.15          # s entre deux notes (= une phase du clignotement)
# Clignotement pendant le soin : phases de PERIODE_CLIGNOTEMENT_SOIN s,
# une sur deux colorée ; couleur mélangée à PART_COULEUR_SOIN (0 à 1) au dessin.
COULEUR_SOIN = {"vie": (80, 255, 110), "mana": (80, 160, 255)}
PART_COULEUR_SOIN = 0.55
PERIODE_CLIGNOTEMENT_SOIN = 0.15
