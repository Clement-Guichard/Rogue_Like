"""La brûlure : l'effet des attaques du slime de feu (type 4).

Une cible brûlée perd DEGATS_BRULURE PV toutes les INTERVALLE_BRULURE s,
COUPS_BRULURE fois (1 PV par seconde pendant 7 s). La règle elle-même
(décompte, dégâts, parade) est dans Joueur.bruler / Joueur.avancer_brulure ;
ce fichier contient :
  - les deux petites fonctions branchées sur les fiches d'attaque du slime
    (une pour le coup au contact, une pour le tir : elles ne reçoivent pas
    les mêmes arguments) ;
  - le dessin des flammes sur le corps de la cible brûlée.

Les flammes sont dessinées par le code (comme les petits éclairs de la
paralysie), pas avec une planche : de petites gouttes de feu en pixels,
aux couleurs du slime de feu, qui naissent sur le corps, montent en
grandissant puis s'éteignent, et renaissent ailleurs.
"""

import math
import random

import pygame

from config import (COUPS_BRULURE, NB_FLAMMES_BRULURE, DUREE_FLAMME_BRULURE, HAUTEUR_FLAMME_BRULURE,
                    LARGEUR_FLAMME_BRULURE, MONTEE_FLAMME_BRULURE, COULEURS_FLAMMES_BRULURE,
                    EXTINCTION_BRULURE)


# --- Les deux fonctions branchées sur les fiches du slime de feu ---

def bruler(attaquant, cible):
    """Champ `effet` de son coup au contact : appelée pour chaque cible
    touchée, avec (attaquant, cible). hasattr : seules les cibles qui savent
    brûler (le joueur) sont concernées. Elle ne renvoie rien (None) : le coup
    compte toujours comme « porté » ; renvoyer False ferait réessayer le coup
    à chaque image (voir Personnage.frapper), donc rejouer la parade."""
    if hasattr(cible, "bruler"):
        cible.bruler(COUPS_BRULURE, attaquant)


def bruler_au_tir(projectile, cible, etage):
    """Champ `quand_touche` de son tir : appelée quand le projectile touche,
    avec (projectile, cible, étage). La source est le projectile lui-même,
    comme pour ses dégâts : le bouclier regarde d'où vient le projectile."""
    if hasattr(cible, "bruler"):
        cible.bruler(COUPS_BRULURE, projectile)


# --- Dessin des flammes ---

def dessiner_flamme(surface, x, bas, hauteur, largeur, penche):
    """Une flamme en pixels : une goutte la pointe en haut, pied en (x, bas).
    Trois couches de la même forme, de plus en plus petites et chaudes :
    rouge sombre (le bord), orange, puis jaune (le cœur, près du pied).
    Chaque couche est dessinée ligne par ligne (rectangles de 1 px de haut) :
      - f va de 0 (le pied) à 1 (la pointe) ;
      - la demi-largeur s'élargit vite au-dessus du pied (pied arrondi),
        puis rétrécit jusqu'à la pointe ((1 - f) ** 0.8) ;
      - la pointe penche de `penche` px (penche * f² : seul le haut bouge,
        comme une flamme qui vacille)."""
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
    """Les NB_FLAMMES_BRULURE flammes sur `corps` (rectangle des pixels
    visibles de la cible, à l'écran).
    Chaque flamme vit DUREE_FLAMME_BRULURE s : phase va de 0 (elle naît) à
    1 (elle s'éteint). Sa taille suit sin(π × phase) (0 → maximum → 0) et
    elle monte de MONTEE_FLAMME_BRULURE px pendant sa vie. Les flammes sont
    décalées d'une fraction de vie (k / NB) : il y en a toujours qui naissent
    pendant que d'autres s'éteignent.
    Sa place est tirée au hasard sur le corps à chaque nouvelle vie (numéro
    `vie`) : random.Random(graine…) refait le même tirage tant que la vie
    dure, donc la flamme ne saute pas d'une image du jeu à l'autre. `graine`
    sépare deux cibles brûlées en même temps.
    force (0 à 1) : la taille de toutes les flammes, pour qu'elles
    s'éteignent progressivement à la fin de la brûlure."""
    if force <= 0:
        return
    for k in range(NB_FLAMMES_BRULURE):
        cycle = temps / DUREE_FLAMME_BRULURE + k / NB_FLAMMES_BRULURE
        vie = int(cycle)
        phase = cycle - vie
        rng = random.Random(graine * 7919 + k * 104729 + vie)
        x = corps.left + corps.width * rng.uniform(0.3, 0.7)      # au milieu : pas sur le bout de l'épée
        pied = corps.top + corps.height * rng.uniform(0.35, 0.9)
        taille = rng.uniform(0.7, 1.0) * force
        vacille = 1 + 0.15 * math.sin(temps * 25 + k * 1.7)     # petite variation rapide de hauteur
        hauteur = HAUTEUR_FLAMME_BRULURE * taille * vacille * math.sin(math.pi * phase) ** 0.6
        largeur = LARGEUR_FLAMME_BRULURE * taille * (1 - 0.4 * phase)
        penche = 1.5 * math.sin(temps * 11 + k * 2.3)
        if hauteur >= 2:
            dessiner_flamme(surface, x, pied - MONTEE_FLAMME_BRULURE * phase, hauteur, largeur, penche)


def force_flammes(reste):
    """Taille des flammes selon le temps de brûlure restant (s) : 1, puis
    elles rapetissent pendant les EXTINCTION_BRULURE dernières secondes."""
    return max(0.0, min(1.0, reste / EXTINCTION_BRULURE))
