"""Les monstres : une classe de base (monstre.py), puis un fichier par espèce.

Monstre        monstre.py     ce que TOUS les monstres savent faire
├── Slime      slime.py       classe 1, 4 types
├── Basilic    basilic.py     classe 1, 3 types
├── Fantome    fantome.py     classe 2, 3 types
├── Squelette  squelette.py   classe 2, 4 types
├── Minotaure  minotaure.py   classe 3, 3 types
├── Mage       mage.py        classe 3, 2 types (1 et 3)
└── Dragon     dragon.py      classe 4, 2 phases (salle du dragon seulement)

Pour ajouter une espèce : écrire sa classe sur le modèle des autres (constantes
dans config.py, images dans images.py), puis l'ajouter à ESPECES ci-dessous.
"""

from entites.monstres.basilic import Basilic
from entites.monstres.dragon import Dragon
from entites.monstres.fantome import Fantome
from entites.monstres.mage import Mage
from entites.monstres.minotaure import Minotaure
from entites.monstres.slime import Slime
from entites.monstres.squelette import Squelette

# Les espèces que les apparitions (apparitions.py) répartissent selon leur CLASSE
ESPECES = (Slime, Basilic, Fantome, Squelette, Minotaure, Mage, Dragon)
