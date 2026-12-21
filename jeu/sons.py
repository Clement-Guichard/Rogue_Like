"""Bruitages : jouer un son décrit par un Son(fichier, volume) de config.py.

Les fiches d'attaque (AttaqueContact.son) donnent un Son : le NOM de son fichier
(« LameDeLumiere.wav ») et son volume. Ce fichier est rangé à côté
des sprites de l'attaque : on le cherche dans tous les sous-dossiers de
« Sprites et musiques » (rglob, comme chemin_joueur dans images.py).
Les musiques aussi (Etage/Musiques/).

Chaque son n'est chargé qu'une fois : le premier appel le lit sur le disque,
les suivants réutilisent l'objet pygame.mixer.Sound gardé dans _CHARGES.

S'il n'y a pas de carte son (pygame.mixer pas démarré), si le fichier
manque ou s'il est illisible : on ne joue rien, le jeu continue."""

import random
from pathlib import Path

import pygame

from config import NB_CANAUX_SONS, DISTANCE_SON_PLEIN, DISTANCE_SON_BORD, POIDS_SON_BORD

DOSSIER_RESSOURCES = Path(__file__).resolve().parent.parent / "Sprites et musiques"
_CHARGES = {}          # nom de fichier -> pygame.mixer.Sound (ou None si impossible)
_musique_en_cours = None   # Son de la musique qui joue (pour ne pas la relancer)
_DERNIERE_VARIANTE = {}    # tuple de variantes -> la dernière jouée (pour ne pas la répéter)


def trouver(nom):
    """Chemin du fichier `nom`, cherché dans tous les sous-dossiers de
    « Sprites et musiques », ou None. Un son commun à plusieurs monstres est
    copié dans le dossier de chacun : on prend le premier dans l'ordre
    alphabétique (sorted), les copies sont identiques."""
    trouves = sorted(DOSSIER_RESSOURCES.rglob(nom))
    return trouves[0] if trouves else None


def charger(nom):
    """Le Sound du fichier `nom` (voir trouver), ou None."""
    if nom not in _CHARGES:
        son = None
        if pygame.mixer.get_init():                 # None : pas de son sur cet ordinateur
            # Plus de canaux que les 8 prévus par pygame (sans effet si c'est déjà fait).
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
    """Joue le Son `son` (voir config.py) s'il existe (sinon ne fait rien),
    à son volume multiplié par `poids` : 1 pour le joueur ; pour un monstre,
    un poids qui baisse avec sa distance au joueur (Monstre.poids_son).
    son=None (attaque muette) : rien. Plusieurs sons peuvent se superposer :
    pygame.mixer les mélange sur ses canaux libres.
    Renvoie le canal (pygame.mixer.Channel) qui le joue, pour pouvoir
    l'arrêter avant la fin (arreter) ; ou None.

    Le fichier peut aussi être un tuple de plusieurs fichiers, des variantes
    du même son (le couteau) : on en tire une au hasard, mais jamais celle
    jouée la fois précédente (on la retire des choix possibles).

    boucle=True : le son recommence sans fin (play(-1)), jusqu'à ce qu'on
    l'arrête (arreter) : le bouillonnement de la lave."""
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
    DISTANCE_SON_PLEIN, puis une baisse régulière qui vaut POIDS_SON_BORD à
    DISTANCE_SON_BORD (le bord de la vue), et continue au-delà sans descendre
    sous 0 (max). Exemple : à mi-chemin entre 50 et 860 px (455 px), 0,75.
    Sert aux monstres (Monstre.poids_son) et à la lave (Etage)."""
    trajet = (distance - DISTANCE_SON_PLEIN) / (DISTANCE_SON_BORD - DISTANCE_SON_PLEIN)
    return 1.0 if trajet <= 0 else max(0.0, 1 - (1 - POIDS_SON_BORD) * trajet)


def arreter(canal, son, fondu):
    """Coupe en `fondu` millisecondes le Son `son` joué sur `canal` (le canal
    renvoyé par jouer). Rien si canal vaut None, ou si ce canal joue déjà
    AUTRE CHOSE : le son a pu finir tout seul, et pygame a pu redonner son
    canal libre à un autre son (un pas, un cri…), qu'il ne faut pas couper.
    get_sound() dit quel son le canal joue en ce moment (None : aucun)."""
    if canal is not None and son and canal.get_sound() is _CHARGES.get(son.fichier):
        canal.fadeout(fondu)


def jouer_musique(musique, boucle=True):
    """Joue en boucle la musique `musique` (un Son de config.py : fichier et
    volume) ; boucle=False : une seule fois (la musique de mort du joueur).

    pygame.mixer.music est un lecteur À PART, fait pour une longue musique :
    il lit le fichier au fur et à mesure au lieu de tout charger, et n'occupe
    pas les canaux des bruitages. play(-1) = rejouer sans fin.
    Si c'est déjà la musique en cours, on ne la relance pas (elle continue
    d'un étage à l'autre). None : silence. Pas de carte son, fichier absent
    ou illisible : rien, le jeu continue."""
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
    """Volume de la musique en cours = `part` (de 0 à 1) de son volume
    habituel : la musique de l'étage s'éteint peu à peu au début de la mort
    du joueur (un son ne doit pas disparaître d'un coup)."""
    if pygame.mixer.get_init() and _musique_en_cours:
        pygame.mixer.music.set_volume(_musique_en_cours.volume * max(0.0, part))


def musique_finie():
    """Vrai quand la musique ne joue plus (jouée une fois et arrivée au bout).
    Sans carte son : toujours vrai (on n'attend pas une musique qu'on n'entend pas)."""
    return not pygame.mixer.get_init() or not pygame.mixer.music.get_busy()
