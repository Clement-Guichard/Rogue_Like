"""Objets posés au sol (potions, couteaux) et loot des monstres.

Item               un objet animé, ramassé en marchant dessus
├── Fiole          ce qui est commun aux deux sortes de potions
│   ├── Potion     rend des PV (fiole verte)
│   └── PotionMana rend des PM (fiole bleue)
└── Couteaux       un tas de couteaux

Chaque sorte d'objet redéfinit appliquer(joueur), que Jeu appelle sans avoir à
savoir de quel objet il s'agit.
"""

from config import (COUTEAUX_MAX, DUREE_IMAGE_ANIMATION, HITBOX_POTION, PROBA_FIOLE_MANA,
                    COUTEAUX_LOOT, HITBOX_COUTEAUX,
                    CLIGNOTEMENT_LENT, CLIGNOTEMENT_RAPIDE, DUREE_VIE_ITEM,
                    DUREE_TEMPS_CLIGNOTEMENT,
                    XP_PAR_CT, CT_POTION_MOYENNE, CT_POTION_GRANDE)
from entites.entite import Entite


class Item(Entite):
    def __init__(self, centre, images, largeur, hauteur):
        super().__init__(centre, largeur, hauteur)
        self.images = images
        self.premiere_image()
        self.age = 0.0              # s depuis son apparition

    def appliquer(self, joueur):
        """Effet quand le joueur le touche. Renvoie True s'il est ramassé, False
        s'il reste au sol. Redéfinie par chaque sous-classe."""
        return False

    def mettre_a_jour(self, dt):
        """Vieillit et avance son animation, en boucle."""
        self.age += dt
        if self.image_suivante(dt, DUREE_IMAGE_ANIMATION):
            self.image_courante %= len(self.images)

    def est_expire(self):
        """Vrai quand l'objet est resté trop longtemps au sol."""
        return self.age >= DUREE_VIE_ITEM

    def est_visible(self):
        """Clignotement avant de disparaître : 2 temps sur 3 visibles à partir de
        CLIGNOTEMENT_LENT, puis 1 sur 3 à partir de CLIGNOTEMENT_RAPIDE."""
        temps = int(self.age / DUREE_TEMPS_CLIGNOTEMENT) % 3
        if self.age >= CLIGNOTEMENT_RAPIDE:
            return temps == 0
        if self.age >= CLIGNOTEMENT_LENT:
            return temps != 2
        return True

    def dessiner(self, surface):
        """L'image est centrée sur la hitbox (la zone de ramassage), plus grande qu'elle."""
        if not self.est_visible():
            return
        image = self.images[self.image_courante]
        surface.blit(image, image.get_rect(center=self.hitbox.center))


class Fiole(Item):
    """Une potion au sol. Les sous-classes ne choisissent que la SORTE ("vie" ou
    "mana") et la clé de ses images."""
    SORTE = None
    CLE_IMAGES = None

    def __init__(self, centre, images, taille):
        """taille : "petite", "moyenne" ou "grande"."""
        self.images_tailles = images[self.CLE_IMAGES]   # les 3 tailles
        super().__init__(centre, self.images_tailles[taille], *HITBOX_POTION)
        self.taille = taille

    def appliquer(self, joueur):
        """Le joueur la boit tout de suite si sa jauge n'est pas pleine. Sinon, elle
        va dans sa réserve. Si la réserve est pleine mais contient une fiole plus
        petite, elles s'échangent : la fiole au sol devient la petite."""
        if not joueur.jauge_pleine(self.SORTE):
            joueur.boire(self.SORTE, self.taille)
            return True
        rangee, lachee = joueur.ranger_potion(self.SORTE, self.taille)
        if lachee:
            self.devenir(lachee)
            return False
        return rangee

    def devenir(self, taille):
        """Change de taille et repart comme un objet neuf."""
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
    """Une fiole au hasard, de mana avec la probabilité PROBA_FIOLE_MANA, sinon de vie."""
    if rng.random() < PROBA_FIOLE_MANA:
        return PotionMana(centre, images, taille)
    return Potion(centre, images, taille)


class Couteaux(Item):
    def __init__(self, centre, images, nombre):
        """Un tas de `nombre` couteaux."""
        super().__init__(centre, images["couteaux"], *HITBOX_COUTEAUX)
        self.nombre = nombre

    def appliquer(self, joueur):
        """Les couteaux vont dans la poche du joueur, jusqu'à COUTEAUX_MAX (le
        surplus est perdu). Si elle est déjà pleine, le tas reste au sol."""
        if joueur.couteaux >= COUTEAUX_MAX:
            return False
        joueur.couteaux = min(joueur.couteaux + self.nombre, COUTEAUX_MAX)
        return True


def loot(monstre, images, rng, etage):
    """Ce que laisse un monstre mort : (xp, liste d'objets au sol).

    Tout dépend du produit C × T (classe de l'espèce × type du monstre) :
      C × T      1 à 3          | 4 à 6          | 8 à 9
      potions    1 ou 2 petites | 1 ou 2 moy.    | 1 ou 2 grandes
      couteaux   1 à 3          | 3 à 6          | 6 à 10
    Le dragon (BUTIN = False) ne donne que de l'XP."""
    ct = monstre.CLASSE * monstre.puissance
    xp = XP_PAR_CT * ct
    if not monstre.BUTIN:
        return xp, []
    if ct < CT_POTION_MOYENNE:
        taille = "petite"
    elif ct < CT_POTION_GRANDE:
        taille = "moyenne"
    else:
        taille = "grande"
    nombre = rng.randint(1, 2)
    nombre_couteaux = rng.randint(*COUTEAUX_LOOT[taille])

    x, y = monstre.hitbox.center
    decalages = [0] if nombre == 1 else [-12, 12]
    objets = [fiole((x + dx, y), images, taille, rng) for dx in decalages]
    objets.append(Couteaux((x, y + 16), images, nombre_couteaux))
    for objet in objets:
        if etage.murs_autour(objet.hitbox):         # il toucherait la roche :
            objet.hitbox.center = (x, y)            # on le remet sous le monstre
    return xp, objets
