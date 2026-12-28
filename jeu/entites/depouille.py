"""Dépouille d'un monstre ou du joueur : son animation de mort, jouée une fois à sa place.

Quand un personnage meurt, Jeu pose une Depouille là où il était et ne l'affiche
plus. Avoir un objet à part évite un état « mourant » dans tout leur code.
"""

from entites.entite import Entite


class Depouille(Entite):
    def __init__(self, hitbox, images, durees, decalage_pieds, espece):
        """hitbox : celle du personnage au moment de sa mort.
        images : l'animation, déjà agrandie et tournée (voir Monstre.mourir et Joueur.mourir).
        durees : durée de chaque image, en s.
        espece : la classe du personnage (la sortie de la salle du dragon attend la
        fin de l'explosion du dragon)."""
        super().__init__(hitbox.center, hitbox.width, hitbox.height)
        self.images = images
        self.durees = durees
        self.decalage_pieds = decalage_pieds
        self.espece = espece
        self.premiere_image()

    @property
    def fini(self):
        """Vrai quand la dernière image a été jouée, ou s'il n'y en avait pas."""
        return self.image_courante >= len(self.images)

    def mettre_a_jour(self, dt):
        """Avance l'animation. « while » : après un ralentissement, il peut y avoir
        plusieurs images à sauter."""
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
