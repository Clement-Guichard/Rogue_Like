"""Slime (classe 1), 4 types : mini, moyen, gros, gros slime de feu
(Slime1 à 4 ; le slime de feu a été redessiné le 24/11).

Attaques : types 1 et 2 au contact seulement, types 3 et 4 au contact et
à distance. Tous ont une attaque de contact : IA « contact ».
Le slime de feu (type 4) brûle le joueur avec ses deux attaques
(voir jeu/entites/brulure.py)."""

from config import (STATS_SLIME, DEGATS_CONTACT_SLIME, DEGATS_TIR_SLIME, HITBOX_SLIME, ECHELLES_SLIME, IMAGE_COUP_SLIME, AGRO_SLIME,
                    PORTEE_TIR_SLIME, TAILLES_TIR_SLIME, SPRITES_TIR_SLIME, VITESSES_TIR_SLIME,
                    SONS_MARCHE_SLIME, VOLUMES_MARCHE_SLIME, IMAGE_SON_MARCHE_SLIME,
                    SONS_VOL_SLIME, VOLUMES_VOL_SLIME, SONS_IMPACT_SLIME, VOLUMES_IMPACT_SLIME,
                    SONS_TOUCHE_SLIME, VOLUMES_TOUCHE_SLIME, SONS_ATTAQUE_SLIME, VOLUMES_ATTAQUE_SLIME,
                    TYPES_BRULANTS_SLIME)
from jeu.entites.brulure import bruler, bruler_au_tir
from jeu.entites.monstres.monstre import (Monstre, assembler_attaques, contacts_par_type,
                                          tirs_par_type)


class Slime(Monstre):
    NOM = "slime"
    CLASSE = 1
    A_DISTANCE = False
    STATS = STATS_SLIME
    HITBOX = HITBOX_SLIME
    ECHELLES = ECHELLES_SLIME
    AGRO = AGRO_SLIME
    # Bruit de déplacement : à l'arrivée sur l'image du slime écrasé (voir Monstre.animer).
    # Le son et son volume dépendent du TYPE : ils sont choisis dans __init__.
    IMAGE_SON_MARCHE = IMAGE_SON_MARCHE_SLIME

    def __init__(self, centre, images, puissance):
        super().__init__(centre, images, puissance)
        # Ces deux attributs, posés sur CE slime, cachent ceux de la classe
        # (Monstre.SON_MARCHE = None) : Monstre.animer lit self.SON_MARCHE et
        # trouve donc le son de son type.
        self.SON_MARCHE = SONS_MARCHE_SLIME[puissance]
        self.VOLUME_MARCHE = VOLUMES_MARCHE_SLIME[puissance]
        # De même pour le son quand il est touché (voir Monstre.recevoir_degats).
        self.SON_TOUCHE = SONS_TOUCHE_SLIME[puissance]
        self.VOLUME_TOUCHE = VOLUMES_TOUCHE_SLIME[puissance]

    # Tir : seulement les types 3 et 4 (les clés de SPRITES_TIR_SLIME).
    TIRS = tirs_par_type("slime", SPRITES_TIR_SLIME, nombre_sprites=SPRITES_TIR_SLIME,
                         portee=PORTEE_TIR_SLIME, taille=TAILLES_TIR_SLIME,
                         vitesse=VITESSES_TIR_SLIME, degats=DEGATS_TIR_SLIME,
                         # sons : vol (coupé s'il touche le joueur ou un mur) et impact,
                         # un par type (dictionnaires {type: valeur}, voir par_type)
                         son=SONS_VOL_SLIME, volume=VOLUMES_VOL_SLIME, couper_son=True,
                         son_impact=SONS_IMPACT_SLIME, volume_impact=VOLUMES_IMPACT_SLIME,
                         # brûlure (slime de feu) : {3: None, 4: bruler_au_tir}
                         quand_touche={t: (bruler_au_tir if t in TYPES_BRULANTS_SLIME else None)
                                       for t in SPRITES_TIR_SLIME})

    # Tous les types : leur attaque de contact (coup à l'image IMAGE_COUP_SLIME),
    # puis leur tir s'ils en ont un.
    ATTAQUES = assembler_attaques(contacts_par_type("slime", STATS, image_coup=IMAGE_COUP_SLIME,
                                                    degats=DEGATS_CONTACT_SLIME,
                                                    son=SONS_ATTAQUE_SLIME, volume=VOLUMES_ATTAQUE_SLIME,
                                                    # brûlure (slime de feu) : {1: None, …, 4: bruler}
                                                    effet={t: (bruler if t in TYPES_BRULANTS_SLIME else None)
                                                           for t in STATS_SLIME}),
                                  TIRS)
