"""Attaques « en un point » : une colonne (sceau, pilier…) qui sort du sol
sous le joueur : les sceaux des mages, la colonne de magma du dragon.

C'est l'étage qui les crée (Etage.atk_en_un_point) : le monstre lui donne
seulement ses réglages, l'étage s'occupe du reste, car c'est lui qui connaît
la position du joueur à chaque instant.

Déroulement d'une colonne :
  1. son animation (SpriteAuSol) apparaît sous les pieds du joueur ;
  2. `moment` secondes plus tard, si le centre de la hitbox du joueur est
     encore dans l'ellipse dangereuse (`rayons`), il prend les dégâts ;
     sinon il l'a évitée. Un seul essai par colonne ;
  3. l'animation se termine.
Plusieurs colonnes à la suite : chacune est un objet Colonne à part. La
k-ième apparaît k × INTERVALLE_COLONNES secondes après la première (compté
d'un LANCEMENT au suivant), là où se trouve le joueur à ce moment-là : s'il
fuit, de nouvelles colonnes sortent derrière lui pendant que les
précédentes jouent encore leur animation.

Une colonne ne suit pas le joueur : elle reste là où elle est apparue.

Jeu la traite comme un projectile (elle est rangée dans etage.projectiles) :
elle a les mêmes attributs et méthodes (source, fini, mettre_a_jour,
dessiner). C'est le « duck typing » de Python : Jeu n'a pas besoin de savoir
de quelle classe est l'objet, il lui suffit qu'il sache faire ces choses.
"""

from dataclasses import dataclass

from config import FONDU_SON_SCEAU_MAGE
from jeu import sons
from jeu.entites.entite import Entite, dans_ellipse


@dataclass(frozen=True)
class SpriteAuSol:
    """Ce qu'il faut pour dessiner une colonne : le paramètre « sprite »
    d'Etage.atk_en_un_point."""
    images: tuple                   # images de la planche, déjà agrandies
    sequence: tuple                 # ((image de la planche, durée en s), …) : ordre de lecture
    ancre: tuple                    # px de l'image (agrandie) qui tombe sur le centre du cercle
    images_dessus: tuple = ()       # images dessinées devant tout le monde (le pilier)


class Colonne(Entite):
    # Le bouclier du joueur ne protège pas d'un pilier qui sort du sol
    # (voir Joueur.recevoir_degats).
    imparable = True
    lie_a_la_source = True     # disparaît si son lanceur meurt (voir Jeu.deplacer_projectiles)

    def __init__(self, etage, source, sprite, degats, moment, rayons, delai=0.0, son=None, volume=1.0,
                 quand_touche=None):
        """UNE colonne. etage : l'étage (pour retrouver le joueur au moment où
        elle apparaît). source : le monstre qui l'a lancée. delai : secondes
        d'attente, invisible, avant d'apparaître ; elle se pose alors sous le
        joueur, là où il est à ce moment-là. Les autres paramètres : voir
        Etage.atk_en_un_point. La hitbox est le rectangle autour de l'ellipse.
        son, volume : bruitage joué quand elle apparaît (None : muette).
        quand_touche : fonction (colonne, cible, étage) appelée si elle touche (None : rien)."""
        rx, ry = rayons
        super().__init__(etage.joueur.hitbox.center, 2 * rx, 2 * ry)
        self.etage = etage
        self.source = source
        self.sprite = sprite
        self.degats = degats
        self.moment = moment
        self.rayons = rayons
        self.attente = delai        # s avant d'apparaître (0 : tout de suite)
        self.etape = 0              # rang dans sprite.sequence
        self.temps_etape = 0.0      # temps passé sur l'étape en cours
        self.temps = 0.0            # temps depuis l'apparition de la colonne
        self.coup_tente = False     # les dégâts ne sont tentés qu'une fois
        self.son = son
        self.volume = volume
        self.quand_touche = quand_touche
        self.son_canal = (None, None)   # (canal, nom) du son en cours : voir couper_son
        if delai <= 0:
            self.apparaitre()

    def apparaitre(self):
        """Elle se pose sous le joueur tel qu'il est maintenant."""
        self.attente = 0.0
        self.hitbox.center = self.etage.joueur.hitbox.center
        # Son calé sur l'animation : il part au moment où elle apparaît.
        self.son_canal = (sons.jouer(self.son, self.volume), self.son)

    def couper_son(self):
        """Son coupé en fondu quand la colonne disparaît avant la fin (son
        lanceur est mort) : voir Jeu.deplacer_projectiles."""
        sons.arreter(*self.son_canal, FONDU_SON_SCEAU_MAGE)

    @property
    def visible(self):
        """Apparue et pas encore finie."""
        return self.attente == 0 and not self.fini

    @property
    def fini(self):
        """Vrai quand son animation est finie : Jeu la retire de l'étage."""
        return self.etape >= len(self.sprite.sequence)

    @property
    def image(self):
        """Numéro, dans la planche, de l'image à montrer maintenant."""
        return self.sprite.sequence[self.etape][0]

    def mettre_a_jour(self, dt, etage, cibles):
        """Fait avancer l'attente ou l'animation ; au bon moment, tente le coup."""
        if self.fini:
            return
        if self.attente > 0:
            self.attente -= dt
            if self.attente > 0:
                return
            # Le temps qui dépasse l'attente compte déjà pour l'animation :
            # -self.attente est ce dépassement (l'attente est passée sous 0).
            dt = -self.attente
            self.apparaitre()
        self.temps += dt
        self.temps_etape += dt
        # « while » et pas « if » : si une image du jeu dure plus longtemps
        # qu'une étape (ordinateur lent), on saute plusieurs étapes d'un coup.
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
        """Vrai si `point` est dans l'ellipse dangereuse (voir dans_ellipse)."""
        return dans_ellipse(point[0] - self.hitbox.centerx, point[1] - self.hitbox.centery,
                            *self.rayons)

    @property
    def ordre_dessin(self):
        """Clé de tri pour l'ordre de dessin (voir Jeu.dessiner) : le cercle
        est au sol, sous tout le monde (-inf, « moins l'infini », passe avant
        tout le reste) ; le pilier passe devant tout le monde (+inf)."""
        if self.visible and self.image in self.sprite.images_dessus:
            return float("inf")
        return float("-inf")

    def dessiner(self, surface):
        if not self.visible:
            return
        image = self.sprite.images[self.image]
        surface.blit(image, (self.hitbox.centerx - self.sprite.ancre[0],
                             self.hitbox.centery - self.sprite.ancre[1]))
