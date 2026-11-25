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
HITBOX_JOUEUR = (10, 6)       # px du pack : base du corps (images de marche 20 × 24)
ECHELLE_JOUEUR = 2            # entier conseillé (pixels nets) : 40 × 48 px à l'écran
VITESSE_JOUEUR = 1            # la référence
PV_JOUEUR = 100
JOUEUR_INVINCIBLE = True      # en développement : les PV baissent mais le joueur ne meurt pas

XP_MAX = 200                  # l'XP du joueur ne dépasse pas cette valeur
# Statistique de dégâts du joueur (comme celle des monstres), indépendante de
# l'arme : DEGATS_BASE_JOUEUR, + 1 tous les XP_PAR_DEGAT points d'XP.
# Un coup inflige : dégâts de l'arme + dégâts du joueur (puis − défense du monstre).
DEGATS_BASE_JOUEUR = 0
XP_PAR_DEGAT = 50             # 0 XP : +0 ; 50 : +1 ; 100 : +2 ; 150 : +3 ; 200 : +4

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

# --- Coup d'épée du joueur (touche A) ---
DEGATS_EPEE = 7               # dégâts de l'arme, auxquels s'ajoutent ceux du joueur
DUREE_IMAGE_ATTAQUE = 0.08    # s par image : le coup dure 4 × 0,08 = 0,32 s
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
CADENCE_COUTEAU = 0.3         # s entre deux couteaux quand on garde S enfoncée

# --- Monstres (tous types) ---
# Statistiques tirées du document « Statistiques monstres » de Clément.
# Chaque espèce a une CLASSE (1 à 4) et plusieurs TYPES (1 à 4, appelés
# « puissance » dans le code). Pour chaque type, STATS_… donne :
#   (PV, défense, dégâts, vitesse)
# La vitesse est relative au joueur (1). La défense est enregistrée mais ne
# sert pas encore : elle sera utilisée par le combat (étape 4).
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
RECHARGE_MONSTRES = 3.0       # s entre deux attaques au contact (provisoire, tous les monstres)
PORTEE_MONSTRES = 20          # px : écart max avec le joueur pour l'attaquer au contact
# Monstres « à distance » (qui n'ont QUE des attaques à distance : basilic,
# fantôme) : ils ne viennent pas au contact, ils se placent à cette distance
# du joueur (de centre à centre), dans un des 8 axes de tir.
DISTANCE_TIR_MONSTRES = 200   # px
TOLERANCE_PLACEMENT = 10      # px : assez près du point visé, il ne bouge plus
DISTANCES_TIR_REPLI = (160, 120, 80)   # px : essayées dans l'ordre si aucun point à 200 px ne convient (couloir)
FACTEUR_VITESSE_RECUL = 0.5   # vitesse d'un monstre à distance quand il s'éloigne du joueur (× sa vitesse)
PROPORTION_A_DISTANCE = 0.4   # part des monstres à distance dans le tirage (4 pour 6 au contact)
IMMOBILISATION_TOUCHE = 0.2   # s : un monstre touché ne se déplace plus (il continue de s'animer)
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
# Un monstre tire au même rythme que son attaque au contact (RECHARGE_MONSTRES,
# recharge commune aux deux attaques), dans une des 8 directions, si le joueur
# est dans l'axe, sans mur entre eux, et à au moins ECART_MIN_TIR.
ECART_MIN_TIR = 2 * TAILLE_CASE   # px : écart minimal entre les hitbox pour tirer (2 cases)
VITESSE_TIR = 1.5             # vitesse par défaut d'un projectile, relative au joueur (337 px/s)
HITBOX_PROJECTILE = (12, 12)  # px à l'écran pour une taille de 1, au niveau du sol (comme les pieds)
DEBUT_ESTOMPE = 0.6           # part de la portée à partir de laquelle il devient transparent
ECHELLE_PROJECTILES = 2       # agrandissement des images du pack (entier : pixels nets)

# --- Slimes (classe 1) : mini, moyen, gros, gros slime de feu ---
STATS_SLIME = {               # type: (PV, défense, dégâts, vitesse)
    1: (3, 3, 2, 0.2),
    2: (5, 3, 3, 0.2),
    3: (7, 3, 4, 0.2),
    4: (10, 3, 5, 0.4),
}
HITBOX_SLIME = (18, 9)        # px du pack : base du corps (image 39 × 26)
ECHELLES_SLIME = {1: 2, 2: 2.25, 3: 2.5, 4: 2.75}
AGRO_SLIME = 200   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_SLIME = 200   # px : distance parcourue par son projectile
# Attaque de contact : Slime<t>/Slime<t>_AtkContact.png (4 images). Le coup porte à
# l'image IMAGE_COUP_SLIME (numérotées à partir de 0 : 2 = la 3e, la détente / le poing tendu).
IMAGE_COUP_SLIME = 2
# Seuls les types 3 et 4 tirent : les types absents de ces tables n'ont pas d'attaque à distance.
TAILLES_TIR_SLIME = {3: 1, 4: 2}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_SLIME = {3: 1, 4: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_SLIME = {3: 1.5, 4: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)

# --- Basilics (classe 1) : marron, bleu, bleu aux yeux rouges ---
STATS_BASILIC = {
    1: (5, 3, 3, 0.4),
    2: (8, 3, 4, 0.4),
    3: (12, 3, 7, 0.6),
}
HITBOX_BASILIC = (15, 8)      # px du pack : base du corps (image 25 × 25)
ECHELLES_BASILIC = {1: 2, 2: 2.25, 3: 2.5}
AGRO_BASILIC = 450   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_BASILIC = 450   # px : distance parcourue par son projectile
TAILLES_TIR_BASILIC = {1: 1, 2: 1, 3: 1}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_BASILIC = {1: 1, 2: 1, 3: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_BASILIC = {1: 1.5, 2: 1.5, 3: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)

# --- Fantômes (classe 2) : gris, noir, gros noir ---
STATS_FANTOME = {
    1: (6, 6, 3, 0.4),
    2: (12, 6, 5, 0.4),
    3: (15, 7, 7, 0.4),
}
HITBOX_FANTOME = (12, 7)      # px du pack : base du corps (image 19 × 28)
ECHELLES_FANTOME = {1: 2, 2: 2.25, 3: 2.5}
AGRO_FANTOME = 450   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_FANTOME = {1: 550, 2: 550, 3: 825}   # type: px parcourus par son projectile (laser du T3 : 550 × 1,5)
TAILLES_TIR_FANTOME = {1: 1, 2: 1, 3: 1.5}   # type: taille du projectile (1 = naturelle ; laser du T3 : 1,5)
SPRITES_TIR_FANTOME = {1: 1, 2: 1, 3: 7}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_FANTOME = {1: 1.5, 2: 1.5, 3: 5.7}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s ; laser du T3 : 1282 px/s, ralenti pour rapprocher sa traînée (≈ 43 px))
ESPACEMENT_TIR_FANTOME = 2     # rémanence : position enregistrée une image sur 2 (laser 2 fois plus rapide)
IMMOBILISATION_TIR_FANTOME = {1: 0, 2: 0, 3: 1}   # type: s sur place après un tir

# --- Squelettes (classe 2) : petit, couronné or, couronné bleu, bleu aux yeux rouges ---
STATS_SQUELETTE = {
    1: (10, 3, 3, 0.6),
    2: (12, 3, 4, 0.6),
    3: (13, 4, 5, 0.6),
    4: (15, 4, 8, 0.6),
}
HITBOX_SQUELETTE = (12, 7)    # px du pack : base du corps (image 19 × 20)
ECHELLES_SQUELETTE = {1: 3, 2: 3.25, 3: 3.5, 4: 3.75}   # plus grands que les autres
AGRO_SQUELETTE = 300   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_SQUELETTE = 300   # px : distance parcourue par son projectile
TAILLES_TIR_SQUELETTE = {3: 1.66, 4: 2}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_SQUELETTE = {3: 1, 4: 1}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_SQUELETTE = {3: 1.5, 4: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)
IMAGE_COUP_SQUELETTE = 2   # image de son attaque au contact où le coup porte (2 = lame abattue)

# --- Minotaures (classe 3) : marron, bleu, rouge ---
STATS_MINOTAURE = {
    1: (15, 5, 7, 0.6),
    2: (17, 6, 10, 0.6),
    3: (20, 7, 15, 0.6),
}
HITBOX_MINOTAURE = (15, 8)    # px du pack : base du corps (image 31 × 24)
ECHELLES_MINOTAURE = {1: 2, 2: 2.25, 3: 2.5}
AGRO_MINOTAURE = 300   # px de chemin : distance à laquelle il détecte le joueur
PORTEE_TIR_MINOTAURE = 300   # px : distance parcourue par son projectile
TAILLES_TIR_MINOTAURE = {2: 1.5, 3: 2}   # type: taille du projectile (1 = naturelle)
SPRITES_TIR_MINOTAURE = {2: 1, 3: 3}   # type: nombre de sprites (tête + rémanence)
VITESSES_TIR_MINOTAURE = {2: 1.5, 3: 1.5}   # type: vitesse du projectile (× 225 px/s ; 1,5 = 337 px/s)
ESPACEMENT_TIR_MINOTAURE = 3     # rémanence : position enregistrée une image sur 3
IMAGE_COUP_MINOTAURE = 2   # image de son attaque au contact où le coup porte (2 = hache abattue)

# --- Dragon (classe 4) : seul monstre du dernier étage ---
STATS_DRAGON = {
    1: (50, 10, 15, 0.6),
}
HITBOX_DRAGON = (40, 14)      # px du pack : base du corps (image 70 × 73)
ECHELLES_DRAGON = {1: 2}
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
TAILLE_TRAINEE_DRAGON = 2         # flammes de 16 px × 2 (échelle des projectiles) × 2 = 64 px
VITESSE_TRAINEE_DRAGON = 3        # × 225 px/s = 675 px/s
ESPACEMENT_TRAINEE_DRAGON = 4     # une position gardée toutes les 4 images : ≈ 45 px entre deux flammes
IMMOBILISATION_TRAINEE_DRAGON = 1 # s sur place après ce tir (comme le laser)
# Mort du dragon (Dragon_mort.png, 12 images) : durée de chaque image, en s.
# Compression (3 images), souffle de l'explosion (3, plus rapides), dissipation (6).
DUREES_MORT_DRAGON = (0.14, 0.14, 0.14, 0.07, 0.08, 0.10, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11)
IMAGE_COUP_DRAGON = 2   # image de son attaque au contact où le coup porte (2 = flammes au plus haut)
PORTEE_CONTACT_DRAGON = 60   # px : ses flammes (30 px × échelle 2) débordent, il frappe plus loin que les autres

# --- Types de cases (ce que contient grille[ligne][colonne]) ---
MUR = 0
SOL = 1
ESCALIER = 2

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
TAILLE_ESCALIER = 28              # côté du carré d'escalier, en pixels
COULEUR_ESCALIER = (230, 190, 60) # provisoire, pas encore de sprite
COULEUR_SORTIE = (200, 40, 40)    # sortie du dernier étage, fermée (dragon vivant)
COULEUR_SORTIE_OUVERTE = (60, 190, 80)  # sortie du dernier étage, ouverte (dragon mort)
COULEUR_VICTOIRE = (232, 190, 92)  # titre de l'écran de victoire (l'or de l'épée)
OPACITE_VOILE = 170              # voile sombre sur le jeu derrière l'écran de fin (0 à 255)
COULEUR_XP = (232, 190, 92)       # barre d'XP (l'or de la garde de l'épée)
COULEUR_ZONE_EPEE = (255, 220, 80)  # contour de la zone de frappe (AFFICHER_ZONE_EPEE)
COULEUR_PV = (195, 60, 64)        # barre de PV
COULEUR_FOND_BARRE = (43, 34, 42)
COULEUR_TEXTE = (235, 235, 235)
