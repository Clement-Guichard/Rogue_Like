"""Quels monstres apparaissent, selon l'étage (document « Statistiques
monstres » de Clément).

Un monstre est tiré en trois temps :
  1. sa CLASSE, selon l'étage :
       classe 1 : (12 - 2N) / 20      classe 2 : (6 + N) / 20
       classe 3 : (2 + N) / 20
     où N = numéro de l'étage - 1 (de 0 au 1er étage à 4 au 5e).
     La classe 4 (le dragon) ne fait pas partie du tirage : il est seul au
     dernier étage (voir Etage).
  2. son ESPÈCE : les espèces d'une même classe ont autant de chances.
  3. son TYPE (sa « puissance »), selon l'étage, avec k = N // 2 (N divisé
     par 2, arrondi à l'inférieur) :
       type 1 : (8 - 3k) / 20    type 2 : (6 + k) / 20
       type 3 : (4 + k) / 20     type 4 : (2 + k) / 20
     Si l'espèce n'a pas tous les types (le fantôme n'a que les types 1 et
     2), on garde seulement les siens, en conservant leurs proportions :
     c'est une « renormalisation » (on divise par la somme des poids gardés).

Probabilité d'un monstre = P(classe) × P(espèce dans sa classe) × P(type
dans son espèce). On calcule toutes ces probabilités, puis rng.choices
tire un monstre en en tenant compte.

Avant tout ça, on tire s'il sera « à distance » (basilic, fantôme) ou « au
contact » (tous les autres) : PROPORTION_A_DISTANCE (4 sur 10). Puis on
tire le monstre parmi ceux de cette sorte seulement, avec les mêmes
proportions entre eux que ci-dessus (renormalisées comme pour les types).
"""

from config import PROPORTION_A_DISTANCE
from jeu.entites.monstres import ESPECES

DERNIER_N = 4       # les formules sont prévues pour N de 0 à 4 (5 étages)


def poids_classes(n):
    """Poids (sur 20) de chaque classe à l'étage d'indice n."""
    return {1: 12 - 2 * n, 2: 6 + n, 3: 2 + n}


def poids_types(n):
    """Poids (sur 20) de chaque type à l'étage d'indice n."""
    k = n // 2      # // : division entière, arrondie à l'inférieur
    return {1: 8 - 3 * k, 2: 6 + k, 3: 4 + k, 4: 2 + k}


def probabilites(numero):
    """Liste de ((espèce, type), probabilité) pour l'étage `numero` (1 à 5).
    La somme des probabilités vaut 1."""
    # min() : au-delà du 5e étage, on garde les probabilités du 5e (les
    # formules donneraient des poids négatifs).
    n = min(numero - 1, DERNIER_N)
    classes = poids_classes(n)
    types = poids_types(n)
    resultat = []
    for classe, poids_classe in classes.items():
        especes = [e for e in ESPECES if e.CLASSE == classe]
        for espece in especes:
            # Seulement les types qui existent pour cette espèce.
            total_types = sum(types[t] for t in espece.STATS)
            for t in espece.STATS:
                p = (poids_classe / 20) / len(especes) * types[t] / total_types
                resultat.append(((espece, t), p))
    return resultat


def tirer_monstre(numero, rng):
    """Tire au hasard un couple (espèce, type) pour l'étage `numero`.

    1. À distance ou au contact ? rng.random() donne un nombre entre 0 et 1 :
       il est sous 0,4 quatre fois sur dix.
    2. On ne garde que les monstres de cette sorte (espece.est_a_distance(t)).
       S'il n'y en a aucun (cela ne devrait pas arriver), on les garde tous.
    3. rng.choices(possibles, weights=poids) choisit un élément de `possibles`
       avec une probabilité proportionnelle à son poids : pas besoin que les
       poids fassent 1 au total, la renormalisation est faite pour nous. Il
       renvoie une liste (de longueur 1 ici), d'où le [0].
    """
    a_distance = rng.random() < PROPORTION_A_DISTANCE
    tirage = [((espece, t), p) for (espece, t), p in probabilites(numero)
              if espece.est_a_distance(t) == a_distance]
    if not tirage:
        tirage = probabilites(numero)
    possibles = [monstre for monstre, _ in tirage]
    poids = [p for _, p in tirage]
    return rng.choices(possibles, weights=poids)[0]
