"""Tirage des monstres d'un étage, d'après les tableaux de la section « apparitions des
monstres » de config.py.

Le nombre de monstres à distance et au contact est fixe. Pour chaque monstre :
  1. sa CLASSE est tirée selon PROBA_CLASSES, à la ligne de l'étage ;
  2. son ESPÈCE s'en déduit : chaque classe en a une à distance et une au contact ;
  3. son TYPE est tiré dans le tableau qui correspond au nombre de types de l'espèce.
Le dragon n'est pas tiré : il est seul dans sa salle.
"""

from config import (NB_MONSTRES, NB_MONSTRES_A_DISTANCE, MAX_MAGES, PROBA_CLASSES,
                    PROBA_TYPES_4, PROBA_TYPES_3, PROBA_TYPES_2)
from entites.monstres import ESPECES

# Tableau des types à utiliser, selon le nombre de types de l'espèce
PROBA_TYPES = {4: PROBA_TYPES_4, 3: PROBA_TYPES_3, 2: PROBA_TYPES_2}


def ligne_tableau(numero):
    """Ligne des tableaux pour l'étage `numero` : la sienne, ou la dernière s'il est
    plus loin (mode Ascension)."""
    return min(numero, max(PROBA_CLASSES))


def tirer_monstres(numero, rng):
    """Liste de NB_MONSTRES couples (espèce, type) pour l'étage `numero`, avec au plus
    MAX_MAGES mages.

    Les catégories sont mélangées : si l'étage n'a pas la place pour tous les monstres,
    ceux qui manquent sont ainsi pris au hasard."""
    numero = ligne_tableau(numero)
    categories = ([True] * NB_MONSTRES_A_DISTANCE
                  + [False] * (NB_MONSTRES - NB_MONSTRES_A_DISTANCE))
    rng.shuffle(categories)
    monstres = []
    nb_mages = 0
    for a_distance in categories:
        espece, puissance = tirer_monstre(numero, a_distance, rng,
                                          mage_interdit=nb_mages >= MAX_MAGES)
        if espece.NOM == "mage":
            nb_mages += 1
        monstres.append((espece, puissance))
    return monstres


def tirer_monstre(numero, a_distance, rng, mage_interdit=False):
    """Un couple (espèce, type) de la catégorie demandée. Si les mages sont interdits, on
    retire la classe jusqu'à obtenir une autre espèce."""
    while True:
        classe = rng.choices((1, 2, 3), weights=PROBA_CLASSES[numero])[0]
        espece = next(e for e in ESPECES
                      if e.CLASSE == classe and e.A_DISTANCE == a_distance)
        if not (mage_interdit and espece.NOM == "mage"):
            break
    types = sorted(espece.STATS)
    puissance = rng.choices(types, weights=PROBA_TYPES[len(types)][numero])[0]
    return espece, puissance
