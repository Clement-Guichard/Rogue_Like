"""Objets posés au sol (pour l'instant les potions) et le loot des monstres.

Item           un objet au sol, animé, que le joueur ramasse en marchant dessus
└── Potion     rend des PV ; petite, moyenne ou grande

Chaque sorte d'objet redéfinit appliquer(joueur) : c'est du polymorphisme.
Jeu ne sait pas quel objet le joueur touche, il appelle appliquer() et
chaque objet fait son effet.
"""

from config import (DUREE_IMAGE_ANIMATION, SOIN_POTIONS, HITBOX_POTION,
                    CLIGNOTEMENT_LENT, CLIGNOTEMENT_RAPIDE, DUREE_VIE_ITEM,
                    DUREE_TEMPS_CLIGNOTEMENT,
                    XP_PAR_CT, CT_POTION_MOYENNE, CT_POTION_GRANDE, CT_DEUX_POTIONS)
from jeu.entites.entite import Entite


class Item(Entite):
    def __init__(self, centre, images, largeur, hauteur):
        super().__init__(centre, largeur, hauteur)   # vitesse 0 : il ne bouge pas
        self.images = images
        self.image_courante = 0
        self.temps_image = 0.0
        self.age = 0.0              # secondes depuis son apparition

    def appliquer(self, joueur):
        """Effet quand le joueur le touche. Renvoie True s'il est ramassé
        (il disparaît), False s'il reste au sol. Chaque sous-classe
        redéfinit cette méthode."""
        return False

    def mettre_a_jour(self, dt):
        """Vieillit, et animation en boucle (la potion « pulse »)."""
        self.age += dt
        self.temps_image += dt
        if self.temps_image >= DUREE_IMAGE_ANIMATION:
            self.temps_image -= DUREE_IMAGE_ANIMATION
            self.image_courante = (self.image_courante + 1) % len(self.images)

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


class Potion(Item):
    def __init__(self, centre, images, taille):
        """taille : "petite", "moyenne" ou "grande"."""
        super().__init__(centre, images["potions"][taille], *HITBOX_POTION)
        self.taille = taille
        self.soin = SOIN_POTIONS[taille]

    def appliquer(self, joueur):
        """Rend des PV au joueur. S'il a déjà tous ses PV, la potion reste
        au sol : il pourra revenir la prendre plus tard."""
        if joueur.pv >= joueur.pv_max:
            return False
        joueur.soigner(self.soin)
        return True


def loot(monstre, images, rng, etage):
    """Ce que laisse un monstre mort : renvoie (xp, liste de potions).

    Tout dépend du produit C × T (classe de l'espèce × type du monstre),
    d'après le tableau du document de Clément :
      C×T     1  2  3 | 4  6 | 8  9 | 12
      potion  petite  | moy. | grande
      nombre  1 ou 2 au hasard     | 2
      XP = 2 × C × T (de 2 à 24 ; le dragon, 4 × 1, donne 8)
    Les potions tombent là où le monstre est mort ; s'il y en a deux, elles
    sont un peu écartées l'une de l'autre (sauf si l'une toucherait un mur).
    """
    ct = monstre.CLASSE * monstre.puissance
    xp = XP_PAR_CT * ct
    if ct < CT_POTION_MOYENNE:
        taille = "petite"
    elif ct < CT_POTION_GRANDE:
        taille = "moyenne"
    else:
        taille = "grande"
    nombre = 2 if ct >= CT_DEUX_POTIONS else rng.randint(1, 2)

    x, y = monstre.hitbox.center
    decalages = [0] if nombre == 1 else [-12, 12]
    potions = []
    for dx in decalages:
        potion = Potion((x + dx, y), images, taille)
        if etage.murs_autour(potion.hitbox):        # elle toucherait la roche
            potion.hitbox.center = (x, y)           # on la remet sous le monstre
        potions.append(potion)
    return xp, potions
