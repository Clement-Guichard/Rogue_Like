"""Objets posés au sol (potions, couteaux) et le loot des monstres.

Item           un objet au sol, animé, que le joueur ramasse en marchant dessus
├── Fiole          ce qui est commun aux deux sortes de potions
│   ├── Potion     rend des PV ; petite, moyenne ou grande (fiole verte)
│   └── PotionMana rend des PM ; petite, moyenne ou grande (fiole bleue)
└── Couteaux   un tas de couteaux, ajoutés à ceux que le joueur a en poche

Chaque sorte d'objet redéfinit appliquer(joueur) : c'est du polymorphisme.
Jeu ne sait pas quel objet le joueur touche, il appelle appliquer() et
chaque objet fait son effet.
"""

from config import (COUTEAUX_MAX, DUREE_IMAGE_ANIMATION, HITBOX_POTION, PROBA_FIOLE_MANA,
                    COUTEAUX_LOOT, HITBOX_COUTEAUX,
                    CLIGNOTEMENT_LENT, CLIGNOTEMENT_RAPIDE, DUREE_VIE_ITEM,
                    DUREE_TEMPS_CLIGNOTEMENT,
                    XP_PAR_CT, CT_POTION_MOYENNE, CT_POTION_GRANDE, CT_DEUX_POTIONS)
from jeu.entites.entite import Entite


class Item(Entite):
    def __init__(self, centre, images, largeur, hauteur):
        super().__init__(centre, largeur, hauteur)   # vitesse 0 : il ne bouge pas
        self.images = images
        self.premiere_image()
        self.age = 0.0              # secondes depuis son apparition

    def appliquer(self, joueur):
        """Effet quand le joueur le touche. Renvoie True s'il est ramassé
        (il disparaît), False s'il reste au sol. Chaque sous-classe
        redéfinit cette méthode."""
        return False

    def mettre_a_jour(self, dt):
        """Vieillit, et animation en boucle (la potion « pulse »)."""
        self.age += dt
        if self.image_suivante(dt, DUREE_IMAGE_ANIMATION):
            # % (modulo) : après la dernière image, on revient à la première.
            self.image_courante %= len(self.images)

    def est_expire(self):
        """Vrai quand l'objet est resté trop longtemps au sol : il disparaît."""
        return self.age >= DUREE_VIE_ITEM

    def est_visible(self):
        """Clignotement avant de disparaître.

        On découpe le temps en « temps » de DUREE_TEMPS_CLIGNOTEMENT secondes,
        numérotés 0, 1, 2, 0, 1, 2… grâce au modulo (% 3) :
          avant CLIGNOTEMENT_LENT   : toujours visible ;
          ensuite                   : caché au temps 2 (visible 2 temps sur 3) ;
          après CLIGNOTEMENT_RAPIDE : visible seulement au temps 0 (1 sur 3).
        """
        temps = int(self.age / DUREE_TEMPS_CLIGNOTEMENT) % 3
        if self.age >= CLIGNOTEMENT_RAPIDE:
            return temps == 0
        if self.age >= CLIGNOTEMENT_LENT:
            return temps != 2
        return True

    def dessiner(self, surface):
        """L'image est centrée sur la hitbox (la zone de ramassage, plus
        grande que l'image, la déborde de tous les côtés)."""
        if not self.est_visible():
            return
        image = self.images[self.image_courante]
        surface.blit(image, image.get_rect(center=self.hitbox.center))


class Fiole(Item):
    """Une potion au sol. Les deux sortes (vie, mana) marchent pareil : seuls
    changent SORTE ("vie" ou "mana", ce que le joueur comprend) et
    CLE_IMAGES (où sont ses images). Les sous-classes ne font que choisir
    ces deux valeurs : tout le comportement est écrit une seule fois ici."""
    SORTE = None
    CLE_IMAGES = None

    def __init__(self, centre, images, taille):
        """taille : "petite", "moyenne" ou "grande"."""
        self.images_tailles = images[self.CLE_IMAGES]   # les 3 tailles, pour changer de taille
        super().__init__(centre, self.images_tailles[taille], *HITBOX_POTION)
        self.taille = taille

    def appliquer(self, joueur):
        """1) S'il manque des PV (ou des PM), le joueur la boit tout de suite.
        2) Sinon, elle va dans sa réserve s'il reste de la place.
        3) Réserve pleine : si elle est plus grande que la plus petite de la
           réserve, elles s'échangent. La fiole au sol ne disparaît pas : elle
           DEVIENT la petite que le joueur laisse tomber (même place, comme un
           nouveau loot qui recommence à vieillir).
        4) Sinon elle reste au sol, comme avant."""
        if not joueur.jauge_pleine(self.SORTE):
            joueur.boire(self.SORTE, self.taille)
            return True
        rangee, lachee = joueur.ranger_potion(self.SORTE, self.taille)
        if lachee:
            self.devenir(lachee)
            return False            # elle reste au sol, mais c'est maintenant la petite
        return rangee

    def devenir(self, taille):
        """Change de taille et repart comme un objet tout neuf (âge 0 : elle
        ne clignote plus et a de nouveau DUREE_VIE_ITEM secondes)."""
        self.taille = taille
        self.images = self.images_tailles[taille]
        self.premiere_image()
        self.age = 0.0


class Potion(Fiole):
    SORTE = "vie"
    CLE_IMAGES = "potions"


class PotionMana(Fiole):
    SORTE = "mana"
    CLE_IMAGES = "potions_mana"


def fiole(centre, images, taille, rng):
    """Une fiole au hasard : de mana avec la probabilité PROBA_FIOLE_MANA,
    sinon de vie. rng.random() donne un nombre entre 0 et 1 : il est sous 0,5
    une fois sur deux."""
    if rng.random() < PROBA_FIOLE_MANA:
        return PotionMana(centre, images, taille)
    return Potion(centre, images, taille)


class Couteaux(Item):
    def __init__(self, centre, images, nombre):
        """Un tas de `nombre` couteaux (une seule image, quel que soit le nombre)."""
        super().__init__(centre, images["couteaux"], *HITBOX_COUTEAUX)
        self.nombre = nombre

    def appliquer(self, joueur):
        """Les couteaux vont dans la poche du joueur, sans dépasser
        COUTEAUX_MAX (le surplus est perdu). Poche déjà pleine : le tas
        reste par terre (False = pas ramassé)."""
        if joueur.couteaux >= COUTEAUX_MAX:
            return False
        joueur.couteaux = min(joueur.couteaux + self.nombre, COUTEAUX_MAX)
        return True


def loot(monstre, images, rng, etage):
    """Ce que laisse un monstre mort : renvoie (xp, liste d'objets au sol).

    Tout dépend du produit C × T (classe de l'espèce × type du monstre),
    d'après le tableau du document de Clément :
      C×T     1  2  3 | 4  6 | 8  9 | 12
      potion  petite  | moy. | grande
      nombre  1 ou 2 au hasard     | 2
      couteaux 1-3    | 3-6  | 6-10 | 10
      XP = 2 × C × T (de 2 à 24 ; le dragon, 4 × 2 en phase 2, donne 16)
    Un monstre avec BUTIN = False (le dragon) ne laisse que l'XP, aucun objet.
    Chaque potion est, au hasard, une fiole de vie ou de mana (PROBA_FIOLE_MANA).
    Les potions tombent là où le monstre est mort ; s'il y en a deux, elles
    sont un peu écartées l'une de l'autre. Le tas de couteaux tombe juste
    en dessous. Un objet qui toucherait un mur est remis sous le monstre.
    """
    ct = monstre.CLASSE * monstre.puissance
    xp = XP_PAR_CT * ct
    if not monstre.BUTIN:               # le dragon : de l'XP, mais aucun objet
        return xp, []
    if ct < CT_POTION_MOYENNE:
        taille = "petite"
    elif ct < CT_POTION_GRANDE:
        taille = "moyenne"
    else:
        taille = "grande"
    nombre = 2 if ct >= CT_DEUX_POTIONS else rng.randint(1, 2)
    # randint(a, b) : entier au hasard entre a et b, b compris.
    # mini, maxi = (1, 3) range les deux valeurs du couple dans deux variables.
    mini, maxi = COUTEAUX_LOOT[taille]
    nombre_couteaux = maxi if ct >= CT_DEUX_POTIONS else rng.randint(mini, maxi)

    x, y = monstre.hitbox.center
    decalages = [0] if nombre == 1 else [-12, 12]
    objets = [fiole((x + dx, y), images, taille, rng) for dx in decalages]
    objets.append(Couteaux((x, y + 16), images, nombre_couteaux))
    for objet in objets:
        if etage.murs_autour(objet.hitbox):         # il toucherait la roche
            objet.hitbox.center = (x, y)            # on le remet sous le monstre
    return xp, objets
