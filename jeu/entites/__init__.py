"""Les entités : tout ce qui a une position et se dessine par-dessus le décor.

Entite                 entite.py       hitbox, animation
├── Personnage         entite.py       PV, attaques, déplacement avec collisions
│   ├── Joueur         joueur.py
│   └── Monstre        monstres/       un fichier par espèce
├── Item               items.py        potions et couteaux au sol
├── Projectile         projectile.py
├── Colonne            zone.py         attaques qui sortent du sol
└── Depouille          depouille.py    animation de mort d'un monstre ou du joueur

Les attaques :
  attaques.py        fiches des attaques au contact et des colonnes
  techniques.py      coup d'épée et techniques du joueur
  tirs_speciaux.py   tirs spéciaux du joueur
  ricochet.py        éclair qui saute d'un monstre à l'autre
  brulure.py         brûlure infligée au joueur
"""
