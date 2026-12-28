"""Remplace pygame.mixer dans la version navigateur (voir sons.py).

Dans une page web, pygame.mixer calcule le son dans le même fil que le jeu : dès qu'une
image est un peu longue à dessiner, le son grésille. Ici, on confie les sons au moteur
audio du navigateur, qui tourne à part (.github/web/sons.js). Ce fichier reprend les noms
de pygame.mixer utilisés par le jeu, pour que le reste du code soit le même partout.
"""

import os
from pathlib import Path

from platform import window          # la page web, fournie par pygbag

os.environ["SDL_AUDIODRIVER"] = "dummy"     # empêche pygame.init() d'ouvrir son propre mixeur

_moteur = window.moteur_audio        # l'objet défini dans sons.js


def get_init():
    return True


def get_num_channels():
    return 1000                      # le navigateur n'a pas de limite à régler


def pause():
    _moteur.pause()


def unpause():
    _moteur.reprendre()


def stop():
    _moteur.arreter_tout()


class Canal:
    """Un son en train d'être joué, repéré par le numéro que lui a donné la page."""

    def __init__(self, numero, son):
        self.numero = numero
        self.son = son

    def get_sound(self):
        """Le son joué, ou None s'il est fini."""
        return self.son if _moteur.joue_encore(self.numero) else None

    def set_volume(self, volume):
        """Comme dans pygame, ce volume multiplie celui du son."""
        _moteur.regler(self.numero, self.son.volume * volume)

    def fadeout(self, duree):
        _moteur.eteindre(self.numero, duree)


class Sound:
    def __init__(self, chemin):
        self.nom = Path(chemin).name
        self.volume = 1.0

    def set_volume(self, volume):
        self.volume = volume

    def play(self, repetitions=0):
        """repetitions : -1 pour une boucle sans fin, 0 pour jouer une seule fois."""
        return Canal(_moteur.jouer(self.nom, self.volume, repetitions), self)


class music:
    """La musique : un seul morceau à la fois, que la pause n'arrête pas."""
    _nom = ""
    _volume = 1.0

    @classmethod
    def load(cls, chemin):
        cls._nom = Path(chemin).name

    @classmethod
    def set_volume(cls, volume):
        cls._volume = volume
        _moteur.regler_musique(volume)

    @classmethod
    def play(cls, repetitions=0):
        _moteur.jouer_musique(cls._nom, cls._volume, repetitions)

    @staticmethod
    def stop():
        _moteur.arreter_musique()

    @staticmethod
    def get_busy():
        return bool(_moteur.musique_joue())
