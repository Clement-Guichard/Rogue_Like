"""Bruitages et musiques : jouer un Son (fichier, volume) décrit dans config.py.

Un fichier est cherché par son nom dans tous les sous-dossiers de « Sprites et
musiques », et n'est chargé qu'une fois. S'il manque, ou si l'ordinateur n'a pas
de carte son, rien n'est joué et le jeu continue.
"""

import random

import pygame

from config import (DOSSIER_RESSOURCES, NAVIGATEUR, NB_CANAUX_SONS, DISTANCE_SON_PLEIN,
                    DISTANCE_SON_BORD, POIDS_SON_BORD)

_CHARGES = {}          # nom de fichier -> pygame.mixer.Sound (ou None si impossible)
_musique_en_cours = None   # Son de la musique qui joue (pour ne pas la relancer)
_DERNIERE_VARIANTE = {}    # tuple de variantes -> la dernière jouée (pour ne pas la répéter)


def trouver(nom):
    """Chemin du fichier `nom`, ou None. Un son commun à plusieurs types de
    monstres est rangé dans le dossier du premier.

    La version navigateur ne lit pas le WAV : ses sons sont convertis en OGG."""
    if NAVIGATEUR:
        nom = nom.replace(".wav", ".ogg")
    trouves = sorted(DOSSIER_RESSOURCES.rglob(nom))
    return trouves[0] if trouves else None


def charger(nom):
    """Le Sound du fichier `nom` (voir trouver), ou None."""
    if nom not in _CHARGES:
        son = None
        if pygame.mixer.get_init():                 # None : pas de son sur cet ordinateur
            if pygame.mixer.get_num_channels() < NB_CANAUX_SONS:
                pygame.mixer.set_num_channels(NB_CANAUX_SONS)
            chemin = trouver(nom)
            if chemin:
                try:
                    son = pygame.mixer.Sound(str(chemin))
                except pygame.error:
                    son = None
        _CHARGES[nom] = son
    return _CHARGES[nom]


def jouer(son, poids=1.0, boucle=False):
    """Joue `son` à son volume multiplié par `poids` (voir poids_distance).
    None : attaque muette, rien n'est joué.

    Si le fichier est un tuple de variantes, on en tire une au hasard, mais
    jamais deux fois la même de suite. boucle=True : le son recommence jusqu'à
    ce qu'on l'arrête. Renvoie le canal qui le joue (pour arreter), ou None."""
    if son is None:
        return None
    nom, volume = son.fichier, son.volume * poids
    if isinstance(nom, tuple):
        choix = [n for n in nom if n != _DERNIERE_VARIANTE.get(nom)] or list(nom)
        variante = random.choice(choix)
        _DERNIERE_VARIANTE[nom] = variante      # retenue sous le nom du TUPLE
        nom = variante
    if nom:
        son = charger(nom)
        if son:
            son.set_volume(volume)
            return son.play(-1 if boucle else 0)
    return None


def poids_distance(distance):
    """Poids du volume d'un son selon sa distance au joueur (px) : 1 jusqu'à
    DISTANCE_SON_PLEIN, puis une baisse régulière, qui atteint POIDS_SON_BORD à
    DISTANCE_SON_BORD et continue au-delà jusqu'à 0."""
    trajet = (distance - DISTANCE_SON_PLEIN) / (DISTANCE_SON_BORD - DISTANCE_SON_PLEIN)
    return 1.0 if trajet <= 0 else max(0.0, 1 - (1 - POIDS_SON_BORD) * trajet)


def arreter(canal, son, fondu):
    """Coupe en `fondu` ms le Son `son` joué sur `canal` (renvoyé par jouer).
    Si le son est déjà fini, pygame a pu donner son canal à un autre : on
    vérifie donc avec get_sound() que c'est bien lui qui joue encore."""
    if canal is not None and son and canal.get_sound() is _CHARGES.get(son.fichier):
        canal.fadeout(fondu)


def jouer_musique(musique, boucle=True):
    """Joue la musique `musique` (un Son, ou None pour le silence), en boucle ou
    une seule fois. Si elle est déjà en cours, elle continue sans être relancée.

    pygame.mixer.music lit le fichier au fur et à mesure et n'occupe pas les
    canaux des bruitages."""
    global _musique_en_cours
    if musique == _musique_en_cours or not pygame.mixer.get_init():
        return
    _musique_en_cours = musique
    chemin = trouver(musique.fichier) if musique else None
    if chemin is None:
        pygame.mixer.music.stop()
        return
    try:
        pygame.mixer.music.load(str(chemin))
        pygame.mixer.music.set_volume(musique.volume)
        pygame.mixer.music.play(-1 if boucle else 0)
    except pygame.error:
        pass


def baisser_musique(part):
    """Règle la musique en cours à `part` (de 0 à 1) de son volume habituel,
    pour l'éteindre peu à peu."""
    if pygame.mixer.get_init() and _musique_en_cours:
        pygame.mixer.music.set_volume(_musique_en_cours.volume * max(0.0, part))


def musique_finie():
    """Vrai quand la musique jouée une seule fois est terminée. Sans carte son,
    toujours vrai : il n'y a rien à attendre."""
    return not pygame.mixer.get_init() or not pygame.mixer.music.get_busy()
