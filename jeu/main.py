"""Point d'entrée du jeu.

Les commandes sont décrites dans la page « Règles du jeu » (menu.py) et
définies dans commandes.py. F11 : plein écran ; Échap : quitter, ou revenir en
arrière dans les menus et la pause.
"""

import asyncio

import pygame    # sert à pygbag (version navigateur), qui cherche ici les bibliothèques à charger

from jeu import Jeu

if __name__ == "__main__":
    asyncio.run(Jeu(avec_menu=True).lancer())
