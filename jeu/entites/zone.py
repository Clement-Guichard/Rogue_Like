"""Colonnes qui sortent du sol sous le joueur : sceaux des mages, colonnes de feu du dragon.

Elles sont créées par Etage.atk_en_un_point, à partir des réglages du monstre (une
AttaqueZone). Chaque colonne :
  1. apparaît sous les pieds du joueur, et y reste même s'il bouge ;
  2. `moment` secondes plus tard, blesse le joueur s'il est encore dans son ellipse ;
  3. termine son animation.
Dans une série, chaque colonne apparaît INTERVALLE_COLONNES s après la précédente,
à la nouvelle position du joueur.

Une Colonne est rangée avec les projectiles de l'étage, dont elle a les attributs et
les méthodes utiles à Jeu (source, fini, mettre_a_jour, dessiner).
"""

from dataclasses import dataclass

from config import FONDU_SON_COLONNE
import sons
from entites.entite import Entite, dans_ellipse


@dataclass(frozen=True)
class SpriteAuSol:
    """Ce qu'il faut pour dessiner une colonne."""
    images: tuple                   # images de la planche, déjà agrandies
    sequence: tuple                 # ((image de la planche, durée en s), …)
    ancre: tuple                    # point de l'image à poser sur le centre du cercle
    images_dessus: tuple = ()       # images dessinées devant tout le monde


class Colonne(Entite):
    imparable = True           # le bouclier ne protège pas (voir Joueur.recevoir_degats)
    lie_a_la_source = True     # disparaît si son lanceur meurt (voir Jeu.deplacer_projectiles)

    def __init__(self, etage, source, sprite, degats, moment, rayons, delai=0.0, son=None,
                 quand_touche=None):
        """source : le monstre qui l'a lancée.
        delai : s d'attente avant qu'elle apparaisse.
        son : joué quand elle apparaît.
        quand_touche : quand_touche(colonne, cible, étage), appelé si elle touche.
        Les autres paramètres sont ceux d'Etage.atk_en_un_point."""
        rx, ry = rayons
        super().__init__(etage.joueur.hitbox.center, 2 * rx, 2 * ry)
        self.etage = etage
        self.source = source
        self.sprite = sprite
        self.degats = degats
        self.moment = moment
        self.rayons = rayons
        self.attente = delai        # s avant d'apparaître
        self.etape = 0              # rang dans sprite.sequence
        self.temps_etape = 0.0      # s passées sur l'étape en cours
        self.temps = 0.0            # s depuis son apparition
        self.coup_tente = False     # les dégâts ne sont tentés qu'une fois
        self.son = son
        self.quand_touche = quand_touche
        self.son_canal = (None, None)   # (canal, son) en cours, voir couper_son
        if delai <= 0:
            self.apparaitre()

    def apparaitre(self):
        """Elle se pose là où est le joueur à ce moment-là."""
        self.attente = 0.0
        self.hitbox.center = self.etage.joueur.hitbox.center
        self.son_canal = (sons.jouer(self.son), self.son)

    def couper_son(self):
        """Coupe son bruitage quand elle disparaît avant la fin."""
        sons.arreter(*self.son_canal, FONDU_SON_COLONNE)

    @property
    def visible(self):
        """Apparue et pas encore finie."""
        return self.attente == 0 and not self.fini

    @property
    def fini(self):
        """Vrai quand son animation est finie."""
        return self.etape >= len(self.sprite.sequence)

    @property
    def image(self):
        """Numéro, dans la planche, de l'image à montrer."""
        return self.sprite.sequence[self.etape][0]

    def mettre_a_jour(self, dt, etage, cibles):
        """Fait avancer l'attente ou l'animation ; au bon moment, tente le coup."""
        if self.fini:
            return
        if self.attente > 0:
            self.attente -= dt
            if self.attente > 0:
                return
            # Le temps qui dépasse l'attente compte déjà pour l'animation.
            dt = -self.attente
            self.apparaitre()
        self.temps += dt
        self.temps_etape += dt
        # « while » : après un ralentissement, il peut y avoir plusieurs étapes à sauter.
        while not self.fini and self.temps_etape >= self.sprite.sequence[self.etape][1]:
            self.temps_etape -= self.sprite.sequence[self.etape][1]
            self.etape += 1
        if not self.coup_tente and self.temps >= self.moment:
            self.coup_tente = True
            for cible in cibles:
                if self.contient(cible.hitbox.center):
                    cible.recevoir_degats(self.degats, self)
                    if self.quand_touche:
                        self.quand_touche(self, cible, etage)

    def contient(self, point):
        """Vrai si `point` est dans l'ellipse dangereuse."""
        return dans_ellipse(point[0] - self.hitbox.centerx, point[1] - self.hitbox.centery,
                            *self.rayons)

    @property
    def ordre_dessin(self):
        """Clé de tri du dessin : le cercle passe sous tout le monde, le pilier devant."""
        if self.visible and self.image in self.sprite.images_dessus:
            return float("inf")
        return float("-inf")

    def dessiner(self, surface):
        if not self.visible:
            return
        image = self.sprite.images[self.image]
        surface.blit(image, (self.hitbox.centerx - self.sprite.ancre[0],
                             self.hitbox.centery - self.sprite.ancre[1]))
