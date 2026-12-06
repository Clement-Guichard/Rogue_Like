"""Bruitages : jouer un son à partir du nom de son fichier.

Les fiches d'attaque (AttaqueContact.son) donnent seulement un NOM de fichier
(« LameDeLumiere.wav »), comme pour les planches. Ce fichier est rangé à côté
des sprites de l'attaque : on le cherche dans tous les sous-dossiers de
Sprites/ (rglob, comme trouver_joueur dans images.py).

Chaque son n'est chargé qu'une fois : le premier appel le lit sur le disque,
les suivants réutilisent l'objet pygame.mixer.Sound gardé dans _CHARGES.

S'il n'y a pas de carte son (pygame.mixer pas démarré), si le fichier
manque ou s'il est illisible : on ne joue rien, le jeu continue."""

import random
from pathlib import Path

import pygame

from config import VOLUME_MUSIQUE, NB_CANAUX_SONS

DOSSIER_JEU = Path(__file__).resolve().parent.parent
DOSSIER_SPRITES = DOSSIER_JEU / "Sprites"
_CHARGES = {}          # nom de fichier -> pygame.mixer.Sound (ou None si impossible)
_musique_en_cours = None   # chemin de la musique qui joue (pour ne pas la relancer)
_DERNIERE_VARIANTE = {}    # tuple de variantes -> la dernière jouée (pour ne pas la répéter)


def charger(nom):
    """Le Sound du fichier `nom` (cherché dans Sprites/), ou None."""
    if nom not in _CHARGES:
        son = None
        if pygame.mixer.get_init():                 # None : pas de son sur cet ordinateur
            # Plus de canaux que les 8 prévus par pygame (sans effet si c'est déjà fait).
            if pygame.mixer.get_num_channels() < NB_CANAUX_SONS:
                pygame.mixer.set_num_channels(NB_CANAUX_SONS)
            trouves = sorted(DOSSIER_SPRITES.rglob(nom))
            if trouves:
                try:
                    son = pygame.mixer.Sound(str(trouves[0]))
                except pygame.error:
                    son = None
        _CHARGES[nom] = son
    return _CHARGES[nom]


def jouer(nom, volume=1.0):
    """Joue le son `nom` s'il existe (sinon ne fait rien), au `volume` donné
    (0 = muet, 1 = niveau du fichier). Plusieurs sons peuvent se superposer :
    pygame.mixer les mélange sur ses canaux libres.
    Renvoie le canal (pygame.mixer.Channel) qui le joue, pour pouvoir
    l'arrêter avant la fin (canal.fadeout) ; ou None.

    `nom` peut aussi être un tuple de plusieurs fichiers, des variantes du
    même son (le couteau) : on en tire une au hasard, mais jamais celle
    jouée la fois précédente (on la retire des choix possibles)."""
    if isinstance(nom, tuple):
        choix = [n for n in nom if n != _DERNIERE_VARIANTE.get(nom)] or list(nom)
        variante = random.choice(choix)
        _DERNIERE_VARIANTE[nom] = variante      # retenue sous le nom du TUPLE
        nom = variante
    if nom:
        son = charger(nom)
        if son:
            son.set_volume(volume)
            return son.play()
    return None


def arreter(canal, nom, fondu):
    """Coupe en `fondu` millisecondes le son `nom` joué sur `canal` (le canal
    renvoyé par jouer). Rien si canal vaut None, ou si ce canal joue déjà
    AUTRE CHOSE : le son a pu finir tout seul, et pygame a pu redonner son
    canal libre à un autre son (un pas, un cri…), qu'il ne faut pas couper.
    get_sound() dit quel son le canal joue en ce moment (None : aucun)."""
    if canal is not None and nom and canal.get_sound() is _CHARGES.get(nom):
        canal.fadeout(fondu)


def jouer_musique(chemin):
    """Joue en boucle la musique `chemin` (depuis le dossier du jeu).

    pygame.mixer.music est un lecteur À PART, fait pour une longue musique :
    il lit le fichier au fur et à mesure au lieu de tout charger, et n'occupe
    pas les canaux des bruitages. play(-1) = rejouer sans fin.
    Si c'est déjà la musique en cours, on ne la relance pas (elle continue
    d'un étage à l'autre). None : silence. Pas de carte son, fichier absent
    ou illisible : rien, le jeu continue."""
    global _musique_en_cours
    if chemin == _musique_en_cours or not pygame.mixer.get_init():
        return
    _musique_en_cours = chemin
    if chemin is None:
        pygame.mixer.music.stop()
        return
    try:
        pygame.mixer.music.load(str(DOSSIER_JEU / chemin))
        pygame.mixer.music.set_volume(VOLUME_MUSIQUE)
        pygame.mixer.music.play(-1)
    except pygame.error:
        pass
