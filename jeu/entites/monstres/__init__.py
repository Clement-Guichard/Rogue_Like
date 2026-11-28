"""Les monstres : une classe de base (monstre.py), puis un fichier par type.

Monstre        monstre.py     ce que TOUS les monstres savent faire
├── Slime      slime.py       classe 1, 4 types
├── Basilic    basilic.py     classe 1, 3 types
├── Fantome    fantome.py     classe 2, 3 types
├── Squelette  squelette.py   classe 2, 4 types
├── Minotaure  minotaure.py   classe 3, 3 types
├── Mage       mage.py        classe 3, 2 types (1 et 3)
└── Dragon     dragon.py      classe 4, 1 type (dernier étage seulement)

Ajouter une espèce : copier un de ces fichiers, remplir la fiche (constantes
dans config.py, images dans images.py), puis l'ajouter à ESPECES ci-dessous.
Les apparitions (apparitions.py) la prendront en compte d'après sa CLASSE.
"""

from jeu.entites.monstres.basilic import Basilic
from jeu.entites.monstres.dragon import Dragon
from jeu.entites.monstres.fantome import Fantome
from jeu.entites.monstres.mage import Mage
from jeu.entites.monstres.minotaure import Minotaure
from jeu.entites.monstres.monstre import Monstre, separer_monstres
from jeu.entites.monstres.slime import Slime
from jeu.entites.monstres.squelette import Squelette

# Toutes les espèces de monstres. Les apparitions les répartissent selon
# leur attribut CLASSE.
ESPECES = (Slime, Basilic, Fantome, Squelette, Minotaure, Mage, Dragon)
