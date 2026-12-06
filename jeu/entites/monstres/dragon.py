"""Dragon (classe 4), le boss : seul monstre du dernier étage, en deux phases.

Il n'apparaît jamais dans les autres étages (voir apparitions.py). Sa
planche contient 6 images d'animation au lieu de 4 : Monstre.animer
s'adapte tout seul, il compte les images avec len(self.images).

Ses deux phases sont ses deux « types » (puissance 1 et 2, comme les types
des autres monstres), avec chacun ses statistiques, son apparence et ses
attaques. Il apparaît toujours en phase 1 ; il ne passe en phase 2 qu'en
combat (voir recevoir_degats et devenir_phase2).

Phase 1 (Dragon1/) : au contact, battement d'ailes (60 %, portée 90 px) ou
combustion (40 %, flammes autour du corps, portée 60 px) ; à distance,
boule de feu (70 %) ou traînée de flammes (30 %).

Transition : quand ses PV tombent à la moitié, il s'arrête, devient
invincible et joue Dragon_Transition.png (un pilier de magma sort du sol et
le cache) ; quand le pilier se dissipe, c'est le Dragon2 (couleurs « Sang »).

Phase 2 (Dragon2/) : au contact, grand battement d'ailes (60 %, portée
120 px) ou explosion de feu (40 %, portée 60 px) ; à distance, colonne de
feu sous le joueur (70 %, comme le sceau des mages : Etage.atk_en_un_point)
ou grande traînée de flammes (30 %, 16 sprites). Il garde l'IA « contact »."""

from dataclasses import replace

from config import (STATS_DRAGON, HITBOX_DRAGON, ECHELLES_DRAGON, AGRO_DRAGON,
                    PORTEE_TIR_DRAGON, TAILLES_TIR_DRAGON, SPRITES_TIR_DRAGON, VITESSES_TIR_DRAGON,
                    IMAGE_COUP_COMBUSTION_DRAGON, PORTEE_COMBUSTION_DRAGON, POIDS_COMBUSTION_DRAGON,
                    IMAGE_COUP_ONDE_DRAGON, PORTEE_ONDE_DRAGON, POIDS_ONDE_DRAGON, POIDS_TIR_DRAGON,
                    POIDS_TRAINEE_DRAGON, SPRITES_TRAINEE_DRAGON, PORTEE_TRAINEE_DRAGON,
                    TAILLE_TRAINEE_DRAGON, VITESSE_TRAINEE_DRAGON, ESPACEMENT_TRAINEE_DRAGON,
                    IMMOBILISATION_TRAINEE_DRAGON, DUREES_MORT_DRAGON, BARRE_VIE_DRAGON,
                    DEGATS_ONDE_DRAGON, DEGATS_COMBUSTION_DRAGON, DEGATS_TIR_DRAGON,
                    DEGATS_TRAINEE_DRAGON,
                    SEUIL_PHASE2_DRAGON, SOIN_PHASE2_DRAGON, DUREES_TRANSITION_DRAGON,
                    DECALAGE_BAS_TRANSITION_DRAGON,
                    DEGATS_ONDE_DRAGON2, PORTEE_ONDE_DRAGON2, IMAGE_COUP_ONDE_DRAGON2, POIDS_ONDE_DRAGON2,
                    DEGATS_EXPLOSION_DRAGON2, PORTEE_EXPLOSION_DRAGON2, IMAGE_COUP_EXPLOSION_DRAGON2,
                    DUREES_EXPLOSION_DRAGON2, POIDS_EXPLOSION_DRAGON2,
                    SEQUENCE_COLONNE_DRAGON2, MOMENT_COLONNE_DRAGON2, IMAGES_DESSUS_COLONNE_DRAGON2,
                    RAYONS_COLONNE_DRAGON2, CENTRE_COLONNE_DRAGON2, DEGATS_COLONNE_DRAGON2,
                    REPETITIONS_COLONNE_DRAGON2, PORTEE_COLONNE_DRAGON2,
                    POIDS_COLONNE_DRAGON2,
                    DEGATS_TRAINEE_DRAGON2, SPRITES_TRAINEE_DRAGON2, POIDS_TRAINEE_DRAGON2)
from jeu.entites.attaques import AttaqueContact, AttaqueZone, coups_autour
from jeu.entites.monstres.monstre import Monstre, tirs_par_type
from jeu.entites.projectile import AttaqueDistance, sprites


class Dragon(Monstre):
    NOM = "dragon"
    CLASSE = 4
    A_DISTANCE = False
    BUTIN = False       # seulement de l'XP : la récompense, c'est la fin du donjon
    STATS = STATS_DRAGON
    HITBOX = HITBOX_DRAGON
    ECHELLES = ECHELLES_DRAGON
    AGRO = AGRO_DRAGON
    # Il vole : la lave de sa salle ne l'arrête pas (collisions : Entite.bouger ;
    # chemin : Jeu.calculer_carte, qui lui fait une carte où la lave est du sol).
    VOLE = True
    # Sa mort (compression, explosion, dissipation) n'a pas des images de
    # même durée : l'explosion va plus vite.
    DUREES_MORT = DUREES_MORT_DRAGON
    # Barre de vie du boss : 50 × 4 px, 1 px de moins tous les 2 % de PV perdus.
    BARRE_VIE = BARRE_VIE_DRAGON

    # ------------------------------------------------------------ phase 1

    # Boule de feu, choisie 70 % du temps (poids). Seulement en phase 1 :
    # (1,) = le type 1 seul. En phase 2, elle ne sert plus qu'à remplacer la
    # traînée vers le haut ou le bas (en_verticale, plus bas).
    TIRS = tirs_par_type("dragon", (1,), nombre_sprites=SPRITES_TIR_DRAGON,
                         portee=PORTEE_TIR_DRAGON, taille=TAILLES_TIR_DRAGON,
                         vitesse=VITESSES_TIR_DRAGON, poids=POIDS_TIR_DRAGON,
                         degats=DEGATS_TIR_DRAGON)

    # Traînée de flammes, sur le modèle du laser du gros fantôme. La tête
    # ("dragon_trainee1") est suivie de 9 sprites de rémanence
    # ("dragon_trainee1_2"… "_10") : des flammes de plus en plus petites,
    # posées à intervalles réguliers derrière elle.
    # orientable=False : l'image ne pivote pas librement, elle est seulement
    # retournée vers la gauche. Deux dessins : à l'horizontale, et en
    # diagonale montante ; la diagonale descendante est la même tournée de
    # 90° (voir AttaqueDistance.preparer_images). Pas de traînée verticale :
    # vers le haut ou le bas, il lance sa boule de feu à la place
    # (en_verticale). Une seule attaque : les probabilités ne changent pas.
    TRAINEE = AttaqueDistance(sprites("dragon_trainee1", SPRITES_TRAINEE_DRAGON),
                              sprites_diag_haut=sprites("dragon_trainee_diag1", SPRITES_TRAINEE_DRAGON),
                              en_verticale=TIRS[1],
                              portee=PORTEE_TRAINEE_DRAGON, taille=TAILLE_TRAINEE_DRAGON,
                              vitesse=VITESSE_TRAINEE_DRAGON,
                              espacement=ESPACEMENT_TRAINEE_DRAGON,
                              immobilisation=IMMOBILISATION_TRAINEE_DRAGON,
                              poids=POIDS_TRAINEE_DRAGON, orientable=False,
                              degats=DEGATS_TRAINEE_DRAGON)

    # Ses deux attaques au contact, chacune avec SA portée (c'est aussi la
    # distance où il s'arrête pour la lancer) et son poids :
    # - combustion : les flammes autour de son corps (animation "dragon1") ;
    # - battement d'ailes : l'onde part tout autour de lui ("dragon_onde1").
    COMBUSTION = AttaqueContact("dragon1", coups=coups_autour((IMAGE_COUP_COMBUSTION_DRAGON,),
                                                              PORTEE_COMBUSTION_DRAGON),
                                poids=POIDS_COMBUSTION_DRAGON, degats=DEGATS_COMBUSTION_DRAGON)
    ONDE = AttaqueContact("dragon_onde1", coups=coups_autour((IMAGE_COUP_ONDE_DRAGON,), PORTEE_ONDE_DRAGON),
                          poids=POIDS_ONDE_DRAGON, degats=DEGATS_ONDE_DRAGON)

    # Transition vers la phase 2 : une AttaqueContact sans coup (animation
    # seule), qu'il ne choisit jamais lui-même (elle n'est pas dans
    # ATTAQUES) : c'est recevoir_degats qui la lance. On réutilise ainsi tout
    # ce que Monstre sait déjà faire pendant une attaque : rester sur place,
    # jouer la planche avec ses durées, la dessiner à la place de la marche.
    # La flaque déborde sous ses pattes : l'image descend de decalage_bas px.
    TRANSITION = AttaqueContact("dragon_transition1", durees=DUREES_TRANSITION_DRAGON,
                                decalage_bas=DECALAGE_BAS_TRANSITION_DRAGON)

    # ------------------------------------------------------------ phase 2

    # Grande traînée : 16 sprites au lieu de 10, le reste comme en phase 1
    # (portée, vitesse, espacement, immobilisation, boule de feu à la verticale).
    # replace() (module dataclasses) : une copie de TRAINEE où seuls les
    # réglages nommés changent.
    GRANDE_TRAINEE = replace(TRAINEE, sprites=sprites("dragon_trainee2", SPRITES_TRAINEE_DRAGON2),
                             sprites_diag_haut=sprites("dragon_trainee_diag2", SPRITES_TRAINEE_DRAGON2),
                             poids=POIDS_TRAINEE_DRAGON2, degats=DEGATS_TRAINEE_DRAGON2)

    # Colonne de feu : une AttaqueZone, exactement comme le sceau des mages.
    # Le dragon ne donne que ses réglages ; c'est l'étage qui la pose sous le
    # joueur (Etage.atk_en_un_point), trois fois de suite.
    COLONNE = AttaqueZone("dragon_colonne2", sequence=SEQUENCE_COLONNE_DRAGON2,
                          moment=MOMENT_COLONNE_DRAGON2, images_dessus=IMAGES_DESSUS_COLONNE_DRAGON2,
                          rayons=RAYONS_COLONNE_DRAGON2, centre=CENTRE_COLONNE_DRAGON2,
                          portee=PORTEE_COLONNE_DRAGON2, poids=POIDS_COLONNE_DRAGON2,
                          degats=DEGATS_COLONNE_DRAGON2, repetitions=REPETITIONS_COLONNE_DRAGON2)

    # Au contact : explosion de feu (9 images de durées différentes, le coup
    # à l'image 5) et grand battement d'ailes.
    EXPLOSION = AttaqueContact("dragon2", coups=coups_autour((IMAGE_COUP_EXPLOSION_DRAGON2,),
                                                             PORTEE_EXPLOSION_DRAGON2),
                               durees=DUREES_EXPLOSION_DRAGON2,
                               poids=POIDS_EXPLOSION_DRAGON2, degats=DEGATS_EXPLOSION_DRAGON2)
    GRAND_BATTEMENT = AttaqueContact("dragon_onde2",
                                     coups=coups_autour((IMAGE_COUP_ONDE_DRAGON2,), PORTEE_ONDE_DRAGON2),
                                     poids=POIDS_ONDE_DRAGON2, degats=DEGATS_ONDE_DRAGON2)

    # Toutes ses attaques, par phase (= par type). On écrit la table
    # directement, sans passer par assembler_attaques.
    ATTAQUES = {1: (ONDE, COMBUSTION, TIRS[1], TRAINEE),
                2: (GRAND_BATTEMENT, EXPLOSION, COLONNE, GRANDE_TRAINEE)}

    def __init__(self, centre, images, puissance=1):
        super().__init__(centre, images, puissance)
        # Il garde toutes les images du jeu : il en aura besoin pour se
        # transformer, bien après sa création (voir devenir_phase2).
        self.toutes_images = images
        self.en_transition = False
        # La planche de la transition, préparée comme celle d'une attaque
        # (agrandie à son échelle, et son miroir pour quand il regarde à gauche).
        if puissance == 1:
            self.planches_contact[self.TRANSITION] = self.deux_sens(images["contacts"][self.TRANSITION.animation])

    @property
    def pv_seuil(self):
        """PV où il passe en phase 2 (25 sur 50)."""
        return round(self.pv_max * SEUIL_PHASE2_DRAGON)

    def recevoir_degats(self, degats, source=None):
        """Pendant la transition, il est invincible : le coup n'a aucun effet
        (pas de PV perdus, pas de clignotement). Sinon, comme tout monstre
        (super()). En phase 1, s'il tombe au seuil ou plus bas, ses PV sont
        remis au seuil (un gros coup ne peut pas sauter la phase 2) et la
        transition commence."""
        if self.en_transition:
            return
        super().recevoir_degats(degats, source)
        if self.puissance == 1 and self.pv <= self.pv_seuil:
            self.pv = self.pv_seuil
            self.commencer_transition()

    def paralyser(self, duree):
        """Pendant la transition, il est invincible : pas de paralysie non plus."""
        if not self.en_transition:
            super().paralyser(duree)

    def commencer_transition(self):
        """Il abandonne ce qu'il faisait (attaque interrompue : son coup ne
        portera pas) et commence la transition, depuis la première image.
        Pas de clignotement rouge sur le pilier de magma."""
        self.en_transition = True
        self.commencer_attaque(self.TRANSITION)
        self.clignotement = 0.0

    def avancer_contact(self, dt, joueur, etage=None):
        """Comme pour tout monstre ; mais si l'animation qui vient de finir
        est la transition, il devient le Dragon2."""
        super().avancer_contact(dt, joueur, etage)
        if self.en_transition and self.attaque_en_cours is None:
            self.devenir_phase2()

    def dessiner_barre_vie(self, surface):
        """Pas de barre de vie pendant la transition : elle flotterait au
        milieu du pilier de magma."""
        if not self.en_transition:
            super().dessiner_barre_vie(surface)

    def devenir_phase2(self):
        """Il devient le Dragon2, sur place. On relance la préparation de
        Monstre (Monstre.__init__) avec le type 2 : elle refait tout ce qui
        dépend du type (statistiques, images de marche, attaques, images des
        projectiles et de la colonne…). C'est le même objet : l'étage, la
        liste des monstres et la sortie fermée le voient toujours.
        Ce que la préparation remettrait à zéro, on le garde avant et on le
        remet après : sa position, ses PV (plus un soin éventuel, sans
        dépasser le maximum), le sens où il regarde, la poursuite."""
        centre, pv, vers_gauche = self.hitbox.center, self.pv, self.vers_gauche
        super().__init__(centre, self.toutes_images, 2)
        self.pv = min(self.pv_max, pv + round(self.pv_max * SOIN_PHASE2_DRAGON))
        self.vers_gauche = vers_gauche
        self.en_chasse = True
        self.en_transition = False
        self.recharge = self.rythme     # un temps de répit avant sa première attaque
