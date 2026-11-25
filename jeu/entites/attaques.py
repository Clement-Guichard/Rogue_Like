"""Attaques au contact (corps à corps) des monstres.

Un monstre a une LISTE d'attaques (ATTAQUES dans la fiche de son espèce),
qui peut mélanger deux sortes d'objets :
  AttaqueContact   (ce fichier)       il frappe le joueur tout près de lui ;
  AttaqueDistance  (projectile.py)    il lance un projectile.
Une espèce peut en avoir plusieurs de chaque sorte, ou une seule.

Comme AttaqueDistance, une AttaqueContact est une dataclass figée : elle
est partagée par tous les monstres qui l'utilisent, aucun ne doit pouvoir
la modifier. Figée, elle peut aussi servir de clé de dictionnaire (voir
Monstre.planches_contact).
"""

from dataclasses import dataclass

from config import PORTEE_MONSTRES


@dataclass(frozen=True)
class AttaqueContact:
    animation: str | None = None    # clé de son animation dans images["contacts"] ;
                                    # None = l'animation classique du monstre
    portee: float = PORTEE_MONSTRES # px : écart max entre les hitbox pour frapper
    image_coup: int = -1            # image de l'animation où le coup porte ; -1 = la
                                    # dernière (comme dans une liste Python : liste[-1])


# L'attaque de contact de tous les monstres qui n'ont pas encore d'animation
# d'attaque : ils jouent une fois leur animation classique, le coup porte à
# la dernière image.
CONTACT_CLASSIQUE = AttaqueContact()
