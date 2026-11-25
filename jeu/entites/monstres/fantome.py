"""Fantôme (classe 2), 3 types : gris, noir, gros noir (sprGhost1 à 3).
Le gros noir lance un rayon rouge (sprAtkGost3).
Il flotte : le décalage des pieds, calculé automatiquement par Monstre, le
fait planer au-dessus de sa hitbox.

Il n'a QUE des attaques à distance : il utilise donc l'IA « à distance »
(il se tient à DISTANCE_TIR_MONSTRES du joueur et tire, sans venir au
contact). Monstre le déduit tout seul de sa liste d'attaques (a_distance)."""

from config import (STATS_FANTOME, HITBOX_FANTOME, ECHELLES_FANTOME, AGRO_FANTOME,
                    PORTEE_TIR_FANTOME, TAILLES_TIR_FANTOME, SPRITES_TIR_FANTOME, VITESSES_TIR_FANTOME,
                    ESPACEMENT_TIR_FANTOME, IMMOBILISATION_TIR_FANTOME)
from jeu.entites.monstres.monstre import Monstre, assembler_attaques
from jeu.entites.projectile import AttaqueDistance, sprites


class Fantome(Monstre):
    NOM = "fantome"
    CLASSE = 2
    STATS = STATS_FANTOME
    HITBOX = HITBOX_FANTOME
    ECHELLES = ECHELLES_FANTOME
    AGRO = AGRO_FANTOME

    # Attaque à distance : une par type. Pour chaque type t de STATS (c'est
    # une compréhension de dictionnaire), une AttaqueDistance avec :
    #   - ses sprites : "fantome1", "fantome2"… (f"fantome{t}" colle le nom et le
    #     numéro), suivis de ses images de rémanence s'il en a (SPRITES_TIR_FANTOME) ;
    #   - la portée de l'espèce, la taille et la vitesse du type
    #     (TAILLES_TIR_FANTOME, VITESSES_TIR_FANTOME) ;
    #   - l'espacement de la rémanence (une image sur ESPACEMENT_TIR_FANTOME) ;
    #   - le temps où il reste sur place après un tir (IMMOBILISATION_TIR_FANTOME) :
    #     le gros fantôme s'arrête 1 s pour ne pas avancer dans son laser.
    TIRS = {t: AttaqueDistance(sprites(f"fantome{t}", SPRITES_TIR_FANTOME[t]),
                               portee=PORTEE_TIR_FANTOME[t], taille=TAILLES_TIR_FANTOME[t],
                               vitesse=VITESSES_TIR_FANTOME[t],
                               espacement=ESPACEMENT_TIR_FANTOME,
                               immobilisation=IMMOBILISATION_TIR_FANTOME[t])
            for t in STATS}

    # Liste des attaques de chaque type : son tir, et rien d'autre (aucune
    # attaque de contact : le dictionnaire vide {}). Voir assembler_attaques.
    ATTAQUES = assembler_attaques({}, TIRS)
