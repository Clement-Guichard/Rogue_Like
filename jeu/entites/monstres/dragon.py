"""Dragon (classe 4), le boss : seul dans sa salle, en deux phases.

Ses phases sont ses deux « types » : chacune a ses statistiques, son apparence et ses
attaques. Il apparaît en phase 1. Quand ses PV tombent au seuil, il devient invincible
le temps d'une transition, puis passe en phase 2 (voir recevoir_degats et devenir_phase2).

             au contact                                 à distance
  phase 1    battement d'ailes, combustion              boule de feu, traînée de flammes
  phase 2    grand battement d'ailes, explosion         colonnes de feu, grande traînée

Toutes les attaques de la phase 2 brûlent le joueur (voir brulure.py)."""

from dataclasses import replace

from config import (STATS_DRAGON, HITBOX_DRAGON, ECHELLES_DRAGON, AGRO_DRAGON, PORTEE_TIR_DRAGON,
                    TAILLES_TIR_DRAGON, SPRITES_TIR_DRAGON, VITESSES_TIR_DRAGON,
                    IMAGE_COUP_COMBUSTION_DRAGON, PORTEE_COMBUSTION_DRAGON, POIDS_COMBUSTION_DRAGON,
                    IMAGE_COUP_ONDE_DRAGON, PORTEE_ONDE_DRAGON, POIDS_ONDE_DRAGON, POIDS_TIR_DRAGON,
                    POIDS_TRAINEE_DRAGON, SPRITES_TRAINEE_DRAGON, PORTEE_TRAINEE_DRAGON,
                    TAILLE_TRAINEE_DRAGON, VITESSE_TRAINEE_DRAGON, ESPACEMENT_TRAINEE_DRAGON,
                    IMMOBILISATION_TRAINEE_DRAGON, DUREES_MORT_DRAGON, BARRE_VIE_DRAGON,
                    DEGATS_ONDE_DRAGON, DEGATS_COMBUSTION_DRAGON, DEGATS_TIR_DRAGON,
                    DEGATS_TRAINEE_DRAGON, SEUIL_PHASE2_DRAGON, SOIN_PHASE2_DRAGON,
                    DUREES_TRANSITION_DRAGON, DECALAGE_BAS_TRANSITION_DRAGON, DEGATS_ONDE_DRAGON2,
                    PORTEE_ONDE_DRAGON2, IMAGE_COUP_ONDE_DRAGON2, POIDS_ONDE_DRAGON2,
                    DEGATS_EXPLOSION_DRAGON2, PORTEE_EXPLOSION_DRAGON2,
                    IMAGE_COUP_EXPLOSION_DRAGON2, DUREES_EXPLOSION_DRAGON2, POIDS_EXPLOSION_DRAGON2,
                    SEQUENCE_COLONNE_DRAGON2, MOMENT_COLONNE_DRAGON2, IMAGES_DESSUS_COLONNE_DRAGON2,
                    RAYONS_COLONNE_DRAGON2, CENTRE_COLONNE_DRAGON2, DEGATS_COLONNE_DRAGON2,
                    REPETITIONS_COLONNE_DRAGON2, PORTEE_COLONNE_DRAGON2, POIDS_COLONNE_DRAGON2,
                    DEGATS_TRAINEE_DRAGON2, SPRITES_TRAINEE_DRAGON2, POIDS_TRAINEE_DRAGON2,
                    SONS_VOL_DRAGON, IMAGE_SON_VOL_DRAGON, SON_RUGISSEMENT_DRAGON,
                    SEQUENCE_RUGISSEMENT_DRAGON, SONS_AILES_DRAGON, SONS_TRAINEE_DRAGON,
                    FONDU_TRAINEE_DRAGON, SON_COLONNE_DRAGON2, SON_BOULE_DRAGON, FONDU_BOULE_DRAGON,
                    SON_TOUCHE_DRAGON, SON_COMBUSTION_DRAGON, SON_EXPLOSION_DRAGON2,
                    SON_TRANSITION_DRAGON, SON_RUGISSEMENT_DRAGON2, SON_MORT_DRAGON)
from entites.attaques import AttaqueContact, AttaqueZone, coups_autour
from entites.brulure import bruler, bruler_au_tir
from entites.monstres.monstre import Monstre, tirs_par_type
from entites.projectile import AttaqueDistance, sprites


class Dragon(Monstre):
    NOM = "dragon"
    CLASSE = 4
    A_DISTANCE = False
    BUTIN = False       # il ne donne que de l'XP
    STATS = STATS_DRAGON
    HITBOX = HITBOX_DRAGON
    ECHELLES = ECHELLES_DRAGON
    AGRO = AGRO_DRAGON
    VOLE = True         # la lave ne l'arrête pas
    DUREES_MORT = DUREES_MORT_DRAGON
    BARRE_VIE = BARRE_VIE_DRAGON
    SON_MARCHE = SONS_VOL_DRAGON
    SON_TOUCHE = SON_TOUCHE_DRAGON
    SON_MORT = SON_MORT_DRAGON
    IMAGE_SON_MARCHE = IMAGE_SON_VOL_DRAGON

    # --- Phase 1 ---

    # Boule de feu : le type 1 seul
    TIRS = tirs_par_type("dragon", (1,), nombre_sprites=SPRITES_TIR_DRAGON,
                         portee=PORTEE_TIR_DRAGON, taille=TAILLES_TIR_DRAGON,
                         vitesse=VITESSES_TIR_DRAGON, poids=POIDS_TIR_DRAGON,
                         degats=DEGATS_TIR_DRAGON,
                         son=SON_BOULE_DRAGON,
                         couper_son=True, fondu_son=FONDU_BOULE_DRAGON)

    # Traînée de flammes : l'image ne pivote pas (orientable=False), il y a un dessin
    # horizontal et un en diagonale. À la verticale, la boule de feu la remplace.
    TRAINEE = AttaqueDistance(sprites("dragon_trainee1", SPRITES_TRAINEE_DRAGON),
                              sprites_diag_haut=sprites("dragon_trainee_diag1", SPRITES_TRAINEE_DRAGON),
                              en_verticale=TIRS[1],
                              portee=PORTEE_TRAINEE_DRAGON, taille=TAILLE_TRAINEE_DRAGON,
                              vitesse=VITESSE_TRAINEE_DRAGON,
                              espacement=ESPACEMENT_TRAINEE_DRAGON,
                              immobilisation=IMMOBILISATION_TRAINEE_DRAGON,
                              poids=POIDS_TRAINEE_DRAGON, orientable=False,
                              degats=DEGATS_TRAINEE_DRAGON,
                              son=SONS_TRAINEE_DRAGON[1],
                              couper_son=True, fondu_son=FONDU_TRAINEE_DRAGON[1])

    COMBUSTION = AttaqueContact("dragon1", coups=coups_autour((IMAGE_COUP_COMBUSTION_DRAGON,),
                                                              PORTEE_COMBUSTION_DRAGON),
                                poids=POIDS_COMBUSTION_DRAGON, degats=DEGATS_COMBUSTION_DRAGON,
                                son=SON_COMBUSTION_DRAGON)
    ONDE = AttaqueContact("dragon_onde1", coups=coups_autour((IMAGE_COUP_ONDE_DRAGON,), PORTEE_ONDE_DRAGON),
                          poids=POIDS_ONDE_DRAGON, degats=DEGATS_ONDE_DRAGON,
                          son=SONS_AILES_DRAGON[1])

    # Transition vers la phase 2 : une animation sans coup, lancée par recevoir_degats et
    # absente de ATTAQUES. En faire une attaque réutilise le code qui le tient sur place et
    # joue sa planche.
    TRANSITION = AttaqueContact("dragon_transition1", durees=DUREES_TRANSITION_DRAGON,
                                decalage_bas=DECALAGE_BAS_TRANSITION_DRAGON,
                                son=SON_TRANSITION_DRAGON)

    # Rugissements : même principe. Le premier est lancé par attaquer quand il détecte le
    # joueur, le second par devenir_phase2.
    RUGISSEMENT = AttaqueContact("dragon_rugissement1",
                                 durees=tuple(duree for _, duree in SEQUENCE_RUGISSEMENT_DRAGON),
                                 son=SON_RUGISSEMENT_DRAGON)
    RUGISSEMENT2 = replace(RUGISSEMENT, animation="dragon_rugissement2",
                           son=SON_RUGISSEMENT_DRAGON2)

    # --- Phase 2 ---

    COLONNE = AttaqueZone("dragon_colonne2", sequence=SEQUENCE_COLONNE_DRAGON2,
                          moment=MOMENT_COLONNE_DRAGON2, images_dessus=IMAGES_DESSUS_COLONNE_DRAGON2,
                          rayons=RAYONS_COLONNE_DRAGON2, centre=CENTRE_COLONNE_DRAGON2,
                          portee=PORTEE_COLONNE_DRAGON2, poids=POIDS_COLONNE_DRAGON2,
                          degats=DEGATS_COLONNE_DRAGON2, repetitions=REPETITIONS_COLONNE_DRAGON2,
                          son=SON_COLONNE_DRAGON2,
                          quand_touche=bruler_au_tir)

    # replace : une copie de TRAINEE où seuls les réglages nommés changent. À la verticale,
    # ce sont ses colonnes de feu qui la remplacent.
    GRANDE_TRAINEE = replace(TRAINEE, sprites=sprites("dragon_trainee2", SPRITES_TRAINEE_DRAGON2),
                             sprites_diag_haut=sprites("dragon_trainee_diag2", SPRITES_TRAINEE_DRAGON2),
                             en_verticale=COLONNE,
                             poids=POIDS_TRAINEE_DRAGON2, degats=DEGATS_TRAINEE_DRAGON2,
                             son=SONS_TRAINEE_DRAGON[2], fondu_son=FONDU_TRAINEE_DRAGON[2],
                             quand_touche=bruler_au_tir)

    EXPLOSION = AttaqueContact("dragon2", coups=coups_autour((IMAGE_COUP_EXPLOSION_DRAGON2,),
                                                             PORTEE_EXPLOSION_DRAGON2),
                               durees=DUREES_EXPLOSION_DRAGON2,
                               poids=POIDS_EXPLOSION_DRAGON2, degats=DEGATS_EXPLOSION_DRAGON2,
                               son=SON_EXPLOSION_DRAGON2, effet=bruler)
    GRAND_BATTEMENT = AttaqueContact("dragon_onde2",
                                     coups=coups_autour((IMAGE_COUP_ONDE_DRAGON2,), PORTEE_ONDE_DRAGON2),
                                     poids=POIDS_ONDE_DRAGON2, degats=DEGATS_ONDE_DRAGON2,
                                     son=SONS_AILES_DRAGON[2], effet=bruler)

    # Attaques par phase
    ATTAQUES = {1: (ONDE, COMBUSTION, TIRS[1], TRAINEE),
                2: (GRAND_BATTEMENT, EXPLOSION, COLONNE, GRANDE_TRAINEE)}

    def __init__(self, centre, images, puissance=1):
        super().__init__(centre, images, puissance)
        self.toutes_images = images     # il en aura besoin pour passer en phase 2
        self.en_transition = False
        self.a_rugi = False
        # Ces animations ne sont pas dans ATTAQUES : Monstre n'a pas préparé leurs planches.
        if puissance == 1:
            self.planches_contact[self.TRANSITION] = self.deux_sens(images["contacts"][self.TRANSITION.animation])
            self.preparer_rugissement(self.RUGISSEMENT)

    def preparer_rugissement(self, rugissement):
        """Prépare la planche d'un rugissement, remise dans l'ordre de lecture (une même
        image peut revenir plusieurs fois)."""
        planche = self.toutes_images["contacts"][rugissement.animation]
        ordre = [planche[image] for image, _ in SEQUENCE_RUGISSEMENT_DRAGON]
        self.planches_contact[rugissement] = self.deux_sens(ordre)

    @property
    def invulnerable(self):
        """Invincible pendant la transition et ses rugissements."""
        return self.en_transition or self.attaque_en_cours in (self.RUGISSEMENT, self.RUGISSEMENT2)

    @property
    def pv_seuil(self):
        """PV auxquels il passe en phase 2."""
        return round(self.pv_max * SEUIL_PHASE2_DRAGON)

    def recevoir_degats(self, degats, source=None):
        """Comme tout monstre, sauf s'il est invincible. En phase 1, ses PV ne descendent
        pas sous le seuil : un gros coup ne peut pas sauter la phase 2."""
        if self.invulnerable:
            return
        super().recevoir_degats(degats, source)
        if self.puissance == 1 and self.pv <= self.pv_seuil:
            self.pv = self.pv_seuil
            self.commencer_transition()

    def attaquer(self, joueur, etage):
        """La première fois qu'il poursuit le joueur, il rugit au lieu d'attaquer."""
        if self.en_chasse and not self.a_rugi and self.puissance == 1:
            if not self.attaque_en_cours:
                self.a_rugi = True
                self.commencer_contact(self.RUGISSEMENT, joueur)
            return
        super().attaquer(joueur, etage)

    def paralyser(self, duree):
        """Pas de paralysie quand il est invincible."""
        if not self.invulnerable:
            super().paralyser(duree)

    def commencer_transition(self):
        """Il interrompt son attaque et commence la transition vers la phase 2."""
        self.en_transition = True
        self.commencer_attaque(self.TRANSITION)
        self.clignotement = 0.0

    def avancer_contact(self, dt, joueur, etage):
        """Comme tout monstre, mais il passe en phase 2 à la fin de la transition."""
        super().avancer_contact(dt, joueur, etage)
        if self.en_transition and self.attaque_en_cours is None:
            self.devenir_phase2(etage)

    def dessiner_barre_vie(self, surface):
        """Pas de barre de vie pendant la transition : le pilier de magma le cache."""
        if not self.en_transition:
            super().dessiner_barre_vie(surface)

    def devenir_phase2(self, etage):
        """Il passe en phase 2, sur place. On rappelle Monstre.__init__ avec le type 2,
        qui refait tout ce qui dépend du type. C'est le même objet : l'étage et la liste
        des monstres n'ont rien à changer. On remet ensuite ce que cette préparation a
        réinitialisé : PV, sens, distance au joueur, poursuite."""
        ancienne, pv, vers_gauche = self.hitbox, self.pv, self.vers_gauche
        distance = self.distance_joueur
        super().__init__(ancienne.center, self.toutes_images, 2)
        # Sa hitbox a grandi : près d'un mur, elle mord dessus, et bouger() le téléporterait
        # de l'autre côté. On la décale vers la position libre la plus proche.
        dx = (self.hitbox.width - ancienne.width) / 2
        dy = (self.hitbox.height - ancienne.height) / 2
        decalages = sorted(((x, y) for x in (0, dx, -dx) for y in (0, dy, -dy)),
                           key=lambda d: abs(d[0]) + abs(d[1]))
        for x, y in decalages:
            if self.sans_mur(self.hitbox.move(x, y), etage):
                self.hitbox = self.hitbox.move(x, y)
                break
        self.distance_joueur = distance
        self.pv = min(self.pv_max, pv + round(self.pv_max * SOIN_PHASE2_DRAGON))
        self.vers_gauche = vers_gauche
        self.en_chasse = True
        self.en_transition = False
        self.recharge = self.rythme     # un temps de répit avant sa première attaque
        self.a_rugi = True
        self.preparer_rugissement(self.RUGISSEMENT2)
        self.commencer_attaque(self.RUGISSEMENT2)
