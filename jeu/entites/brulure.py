"""La brûlure infligée par le slime de feu et par le dragon en phase 2.

La règle (décompte, dégâts, parade) est dans Joueur.bruler et
Joueur.avancer_brulure. Ce fichier contient les fonctions à brancher sur les
fiches d'attaque, et le dessin des flammes sur la cible.
"""

import math
import random

import pygame

from config import (COUPS_BRULURE, NB_FLAMMES_BRULURE, DUREE_FLAMME_BRULURE, HAUTEUR_FLAMME_BRULURE,
                    LARGEUR_FLAMME_BRULURE, MONTEE_FLAMME_BRULURE, COULEURS_FLAMMES_BRULURE,
                    EXTINCTION_BRULURE)


# --- Fonctions branchées sur les fiches d'attaque ---

def bruler(attaquant, cible):
    """Champ `effet` d'une attaque au contact. Elle ne renvoie jamais False : le coup
    serait sinon réessayé à chaque image (voir Personnage.frapper)."""
    if hasattr(cible, "bruler"):
        cible.bruler(COUPS_BRULURE, attaquant)


def bruler_au_tir(projectile, cible, etage):
    """Champ `quand_touche` d'un tir ou d'une colonne."""
    bruler(projectile, cible)


# --- Dessin des flammes ---

def dessiner_flamme(surface, x, bas, hauteur, largeur, penche):
    """Une flamme en pixels, son pied en (x, bas), en trois couches de plus en plus
    petites et chaudes. Chaque couche est tracée ligne par ligne, f allant de 0 (le
    pied) à 1 (la pointe) : elle s'élargit vite au-dessus du pied, puis rétrécit
    jusqu'à la pointe, décalée de `penche` px."""
    for couleur, part_largeur, part_hauteur in COULEURS_FLAMMES_BRULURE:
        h = round(hauteur * part_hauteur)
        demi_max = largeur * part_largeur / 2
        for rang in range(h):
            f = rang / h
            demi = demi_max * min(1.0, 0.55 + 1.8 * f) * (1 - f) ** 0.8
            if demi < 0.3:
                continue
            centre = x + penche * f * f
            gauche = round(centre - demi)
            droite = max(gauche + 1, round(centre + demi))
            pygame.draw.rect(surface, couleur, (gauche, round(bas) - rang, droite - gauche, 1))


def dessiner_flammes(surface, corps, temps, graine, force=1.0):
    """Les flammes sur `corps` (rectangle des pixels visibles de la cible).

    Chaque flamme naît, monte et s'éteint en DUREE_FLAMME_BRULURE s (phase de 0 à
    1), puis renaît ailleurs ; elles sont décalées pour ne pas être synchrones.
    Sa place est tirée au hasard à partir de `graine` et du numéro de sa vie : elle
    reste donc la même d'une image à l'autre.
    force : de 0 à 1, taille des flammes."""
    if force <= 0:
        return
    for k in range(NB_FLAMMES_BRULURE):
        cycle = temps / DUREE_FLAMME_BRULURE + k / NB_FLAMMES_BRULURE
        vie = int(cycle)
        phase = cycle - vie
        rng = random.Random(graine * 7919 + k * 104729 + vie)
        x = corps.left + corps.width * rng.uniform(0.3, 0.7)      # au milieu, pas sur l'épée
        pied = corps.top + corps.height * rng.uniform(0.35, 0.9)
        taille = rng.uniform(0.7, 1.0) * force
        vacille = 1 + 0.15 * math.sin(temps * 25 + k * 1.7)
        hauteur = HAUTEUR_FLAMME_BRULURE * taille * vacille * math.sin(math.pi * phase) ** 0.6
        largeur = LARGEUR_FLAMME_BRULURE * taille * (1 - 0.4 * phase)
        penche = 1.5 * math.sin(temps * 11 + k * 2.3)
        if hauteur >= 2:
            dessiner_flamme(surface, x, pied - MONTEE_FLAMME_BRULURE * phase, hauteur, largeur, penche)


def force_flammes(reste):
    """Taille des flammes selon le temps de brûlure restant : elles rapetissent
    pendant les EXTINCTION_BRULURE dernières secondes."""
    return max(0.0, min(1.0, reste / EXTINCTION_BRULURE))
