"""Dépouille d'un monstre : son animation de mort, jouée une fois à sa place.

Quand un monstre meurt, Jeu le retire tout de suite de la liste des
monstres (il ne bouge plus, n'attaque plus, ne bloque plus le passage et ne
peut plus être touché) et pose à sa place une Depouille. Elle ne fait que
dérouler ses images, puis disparaît. Ce n'est donc pas le monstre qui
« joue sa mort » : c'est un objet à part, beaucoup plus simple, ce qui
évite d'ajouter un état « mourant » partout dans le code des monstres.

Images : planche <Espèce><type>_mort.png (9, 10 ou 12 images selon
l'espèce), dessinée à l'échelle 1 et tournée vers la droite. Le monstre
l'agrandit à SON échelle et la retourne s'il regardait à gauche (voir
Monstre.mourir). Le sol de ces planches est à la même hauteur que dans la
marche : on la pose donc exactement comme la marche (même décalage des pieds).
"""

from jeu.entites.entite import Entite


class Depouille(Entite):
    def __init__(self, hitbox, images, durees, decalage_pieds, espece):
        """hitbox : celle du monstre au moment de sa mort (copiée : sert à
        placer l'image et à trier l'affichage avec les autres entités).
        images : les images de la mort, déjà agrandies et tournées.
        durees : durée de chaque image, en secondes (une liste aussi longue
        que `images` : le dragon a des images plus courtes pour son explosion).
        espece : la classe du monstre (Slime, Dragon…), pour savoir plus tard
        de qui c'est la dépouille (la sortie du dernier étage attend la fin
        de l'explosion du dragon)."""
        super().__init__(hitbox.center, hitbox.width, hitbox.height)
        self.images = images
        self.durees = durees
        self.decalage_pieds = decalage_pieds
        self.espece = espece
        self.image_courante = 0
        self.temps_image = 0.0

    @property
    def fini(self):
        """Vrai quand la dernière image a été jouée (ou s'il n'y avait pas
        d'images du tout : fichier de mort absent)."""
        return self.image_courante >= len(self.images)

    def mettre_a_jour(self, dt):
        """Passe à l'image suivante quand la durée de l'image courante est
        écoulée. Un « while » plutôt qu'un « if » : après un gros
        ralentissement (dt long), on peut avoir à sauter plusieurs images."""
        self.temps_image += dt
        while not self.fini and self.temps_image >= self.durees[self.image_courante]:
            self.temps_image -= self.durees[self.image_courante]
            self.image_courante += 1

    def dessiner(self, surface):
        if self.fini:
            return
        image = self.images[self.image_courante]
        position = image.get_rect(midbottom=(self.hitbox.centerx,
                                             self.hitbox.bottom + self.decalage_pieds))
        surface.blit(image, position)
