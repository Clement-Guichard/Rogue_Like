"""Dragon (classe 4), un seul type : le boss, seul monstre du dernier étage.

Il n'apparaît jamais dans les autres étages (voir apparitions.py). Sa
planche contient 6 images d'animation au lieu de 4 : Monstre.animer
s'adapte tout seul, il compte les images avec len(self.images).

Attaques : au contact (flammes autour du corps), et à distance : boule de
feu (70 %) ou traînée de flammes (30 %). Il garde l'IA « contact »."""

from config import (STATS_DRAGON, HITBOX_DRAGON, ECHELLES_DRAGON, AGRO_DRAGON,
                    PORTEE_TIR_DRAGON, TAILLES_TIR_DRAGON, SPRITES_TIR_DRAGON, VITESSES_TIR_DRAGON,
                    IMAGE_COUP_DRAGON, PORTEE_CONTACT_DRAGON, POIDS_TIR_DRAGON,
                    POIDS_TRAINEE_DRAGON, SPRITES_TRAINEE_DRAGON, PORTEE_TRAINEE_DRAGON,
                    TAILLE_TRAINEE_DRAGON, VITESSE_TRAINEE_DRAGON, ESPACEMENT_TRAINEE_DRAGON,
                    IMMOBILISATION_TRAINEE_DRAGON, DUREES_MORT_DRAGON)
from jeu.entites.attaques import AttaqueContact
from jeu.entites.monstres.monstre import Monstre, assembler_attaques, ajouter_attaque
from jeu.entites.projectile import AttaqueDistance, sprites


class Dragon(Monstre):
    NOM = "dragon"
    CLASSE = 4
    STATS = STATS_DRAGON
    HITBOX = HITBOX_DRAGON
    ECHELLES = ECHELLES_DRAGON
    AGRO = AGRO_DRAGON
    # Sa mort (compression, explosion, dissipation) n'a pas des images de
    # même durée : l'explosion va plus vite.
    DUREES_MORT = DUREES_MORT_DRAGON

    # Attaque à distance : une par type. Pour chaque type t de STATS (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "dragon1", "dragon2"… (f"dragon{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_DRAGON) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_DRAGON, VITESSES_TIR_DRAGON).
    TIRS = {t: AttaqueDistance(sprites(f"dragon{t}", SPRITES_TIR_DRAGON[t]),
                               portee=PORTEE_TIR_DRAGON, taille=TAILLES_TIR_DRAGON[t],
                               vitesse=VITESSES_TIR_DRAGON[t], poids=POIDS_TIR_DRAGON)
            for t in STATS}

    # Deuxième attaque à distance : la traînée de flammes, sur le modèle du
    # laser du gros fantôme. La tête ("dragon_trainee1") est suivie de 9
    # sprites de rémanence ("dragon_trainee1_2"… "_10") : des flammes de
    # plus en plus petites, posées à intervalles réguliers derrière elle.
    # orientable=False : les flammes restent debout, quel que soit l'axe.
    TRAINEE = AttaqueDistance(sprites("dragon_trainee1", SPRITES_TRAINEE_DRAGON),
                              portee=PORTEE_TRAINEE_DRAGON, taille=TAILLE_TRAINEE_DRAGON,
                              vitesse=VITESSE_TRAINEE_DRAGON,
                              espacement=ESPACEMENT_TRAINEE_DRAGON,
                              immobilisation=IMMOBILISATION_TRAINEE_DRAGON,
                              poids=POIDS_TRAINEE_DRAGON, orientable=False)

    # Liste des attaques (voir assembler_attaques) : son attaque de contact,
    # avec SA propre animation ("dragon1" : Dragon_AtkContact.png), qui porte
    # plus loin que celle des autres (PORTEE_CONTACT_DRAGON, l'aura déborde)
    # et frappe à l'image IMAGE_COUP_DRAGON ; puis sa boule de feu ; et
    # enfin (+ met deux tuples bout à bout) la traînée de flammes.
    ATTAQUES = assembler_attaques(
        {t: AttaqueContact(f"dragon{t}", portee=PORTEE_CONTACT_DRAGON, image_coup=IMAGE_COUP_DRAGON)
         for t in STATS},
        TIRS)
    ATTAQUES = ajouter_attaque(ATTAQUES, TRAINEE)
