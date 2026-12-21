"""Quels monstres apparaissent à un étage (document « Probabilité_Aparition »
de Clément ; les tableaux sont dans config.py, section « Apparitions des
monstres »).

Chaque étage de monstres en a NB_MONSTRES (12), dont NB_MONSTRES_A_DISTANCE
(5) à distance et les autres (7) au contact : cette proportion est FIXE.
Pour chaque monstre :
  1. sa catégorie (à distance ou au contact) est donnée par la liste ;
  2. sa CLASSE est tirée selon PROBA_CLASSES, à la ligne de l'étage ;
  3. son ESPÈCE s'en déduit : chaque classe a une seule espèce à distance
     et une seule au contact (attribut A_DISTANCE de l'espèce) ;
  4. son TYPE est tiré dans le tableau qui correspond au nombre de types de
     l'espèce : PROBA_TYPES_4, PROBA_TYPES_3 ou PROBA_TYPES_2 (le mage).
Le dragon (classe 4) n'est pas tiré : il est seul dans sa salle (Etage).
En Ascension illimitée, au-delà du dernier étage des tableaux (le 4e), on
prend la ligne de ce dernier étage (voir ligne_tableau).
"""

from config import (NB_MONSTRES, NB_MONSTRES_A_DISTANCE, MAX_MAGES, PROBA_CLASSES,
                    PROBA_TYPES_4, PROBA_TYPES_3, PROBA_TYPES_2)
from jeu.entites.monstres import ESPECES

# Le tableau des types à utiliser, selon le nombre de types de l'espèce.
PROBA_TYPES = {4: PROBA_TYPES_4, 3: PROBA_TYPES_3, 2: PROBA_TYPES_2}


def ligne_tableau(numero):
    """Ligne des tableaux d'apparition pour l'étage `numero` : la sienne, ou
    celle du dernier étage des tableaux (4) s'il est plus loin (Ascension).
    max(PROBA_CLASSES) : la plus grande clé du dictionnaire, 4."""
    return min(numero, max(PROBA_CLASSES))


def tirer_monstres(numero, rng):
    """Liste de NB_MONSTRES couples (espèce, type) pour l'étage `numero`.

    [True] * 5 + [False] * 7 donne une liste de 5 True (à distance) puis 7
    False (au contact). rng.shuffle la mélange : si l'étage n'a pas la place
    pour tous les monstres, ceux qui manquent sont pris au hasard dans les
    deux catégories, et pas toujours parmi les derniers de la liste.

    Compteur de mages (11/12) : au-delà de MAX_MAGES (3) mages, ils rendent
    l'étage injouable. Une fois le compteur à 3, un nouveau tirage qui
    donne un mage est refait (voir tirer_monstre) jusqu'à tomber sur un
    autre monstre à distance."""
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
    """Un couple (espèce, type) de la catégorie demandée, pour l'étage `numero`.
    Si mage_interdit est vrai, la classe est retirée tant qu'elle donne un
    mage (boucle while) : on tombe sur un basilic ou un fantôme. Ces classes
    ont toujours une chance non nulle à partir du 2e étage, la boucle finit.

    rng.choices(valeurs, weights=poids) choisit une valeur avec une chance
    proportionnelle à son poids (ici les % du tableau) ; il renvoie une
    liste d'un élément, d'où le [0].
    next(...) prend la première (et seule) espèce qui convient.
    sorted(espece.STATS) : les types de l'espèce dans l'ordre, par exemple
    [1, 3] pour le mage ; ils correspondent aux colonnes de son tableau."""
    while True:
        classe = rng.choices((1, 2, 3), weights=PROBA_CLASSES[numero])[0]
        espece = next(e for e in ESPECES
                      if e.CLASSE == classe and e.A_DISTANCE == a_distance)
        if not (mage_interdit and espece.NOM == "mage"):
            break
    types = sorted(espece.STATS)
    puissance = rng.choices(types, weights=PROBA_TYPES[len(types)][numero])[0]
    return espece, puissance
