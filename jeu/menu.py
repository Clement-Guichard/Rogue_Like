"""Fenêtre de lancement (choix du mode de jeu), choix de la difficulté, et
page des règles.

Ce fichier ne fait que DESSINER et dire où sont les boutons. C'est Jeu
(jeu.py) qui lit les clics de la souris et change d'écran : il demande la
liste des boutons (boutons_menu, bouton_retour), puis regarde lequel
contient le point cliqué (Rect.collidepoint).

Les boutons sont recalculés à chaque image d'après la taille de l'écran :
ils restent centrés si on agrandit la fenêtre ou passe en plein écran (F11).
"""

import pygame

from config import (DIFFICULTES, MODES, CONQUETE, ASCENSION, NB_ETAGES, HAUTEUR_BANDEAU,
                    LARGEUR_BOUTON, HAUTEUR_BOUTON, ECART_BOUTONS,
                    COULEUR_FOND_MENU, COULEUR_BOUTON, COULEUR_BOUTON_SURVOL, COULEUR_BORD_BOUTON,
                    COULEUR_DETAIL_BOUTON, COULEUR_TEXTE, COULEUR_VICTOIRE)
from jeu.interface import ecrire_centre, voiler


# Petite ligne sous le bouton de chaque mode (voir config.MODES).
DETAILS_MODES = {CONQUETE: f"Le boss du donjon vous attend au bout du {NB_ETAGES}e étage",
                 ASCENSION: "Étages sans fin, monstres toujours plus forts"}


def empiler(ecran, boutons):
    """Place les boutons les uns sous les autres, au milieu de l'écran. Le
    dernier (« Règles du jeu » ou « Retour ») est un peu plus bas, à part.
    Chaque bouton est un dictionnaire : "action" ("mode", "partie", "regles"
    ou "retour"), "valeur" (le mode ou la difficulté D, sinon None), "texte"
    (son nom), "detail" (petite ligne en dessous, ou "") ; on lui ajoute ici
    "rect" (sa place)."""
    largeur, hauteur = ecran.get_size()
    # Hauteur du bloc : les boutons, les écarts, et un écart de plus avant le dernier.
    nb = len(boutons)
    bloc = nb * HAUTEUR_BOUTON + nb * ECART_BOUTONS
    y = max(hauteur * 0.24, (hauteur - bloc) // 2 + 50)    # sous le titre, sinon centré
    for i, bouton in enumerate(boutons):
        if i == nb - 1:
            y += ECART_BOUTONS                              # écart en plus : il est à part
        bouton["rect"] = pygame.Rect(0, 0, LARGEUR_BOUTON, HAUTEUR_BOUTON)
        bouton["rect"].midtop = (largeur // 2, round(y))
        y += HAUTEUR_BOUTON + ECART_BOUTONS
    return boutons


def boutons_menu(ecran):
    """Les boutons de la fenêtre de lancement : un par mode de jeu, puis
    « Règles du jeu »."""
    boutons = [{"action": "mode", "valeur": m, "texte": nom, "detail": DETAILS_MODES[m]}
               for nom, m in MODES]
    boutons.append({"action": "regles", "valeur": None, "texte": "Règles du jeu", "detail": ""})
    return empiler(ecran, boutons)


def boutons_difficulte(ecran):
    """Les boutons du choix de la difficulté : un par difficulté, puis « Retour ».
    Pas de ligne de détail : le nom de la difficulté suffit."""
    boutons = [{"action": "partie", "valeur": d, "texte": nom, "detail": ""}
               for nom, d in DIFFICULTES]
    boutons.append({"action": "retour", "valeur": None, "texte": "Retour", "detail": ""})
    return empiler(ecran, boutons)


def boutons_pause(ecran):
    """Les boutons de la fenêtre de pause : « Règles du jeu » et « Accueil »
    (retour à la fenêtre de lancement, la partie est abandonnée)."""
    return empiler(ecran, [
        {"action": "regles", "valeur": None, "texte": "Règles du jeu", "detail": ""},
        {"action": "accueil", "valeur": None, "texte": "Accueil", "detail": "Abandonner la partie"}])


def dessiner_pause(ecran, polices, souris):
    """La fenêtre de pause, par-dessus le jeu figé (voilé) : titre,
    consigne, les deux boutons et le rappel des touches en bas."""
    voiler(ecran)
    hauteur = ecran.get_height()
    y_titre = HAUTEUR_BANDEAU + round(hauteur * 0.09)      # sous la bande du haut
    ecrire_centre(ecran, polices["titre"], "Pause", COULEUR_VICTOIRE, y_titre)
    ecrire_centre(ecran, polices["petit"], "Pour reprendre : bouton en haut à droite, ou Échap",
                  COULEUR_TEXTE, y_titre + 60)
    for bouton in boutons_pause(ecran):
        dessiner_bouton(ecran, polices, bouton, souris)
    ecrire_centre(ecran, polices["detail"], "Échap : reprendre        F11 : plein écran",
                  COULEUR_DETAIL_BOUTON, hauteur - 20)


def bouton_retour(ecran):
    """Le bouton « Retour » de la page des règles, en bas au milieu."""
    largeur, hauteur = ecran.get_size()
    rect = pygame.Rect(0, 0, LARGEUR_BOUTON // 2, HAUTEUR_BOUTON - 10)
    rect.midbottom = (largeur // 2, hauteur - 25)
    return {"rect": rect, "action": "retour", "valeur": None, "texte": "Retour", "detail": ""}


def dessiner_bouton(ecran, polices, bouton, souris):
    """Un bouton : rectangle arrondi (border_radius), plus clair si la souris
    est dessus (collidepoint : le point est-il dans le rectangle ?), son nom
    et, s'il y en a une, la petite ligne de détail en dessous."""
    rect = bouton["rect"]
    survol = rect.collidepoint(souris)
    pygame.draw.rect(ecran, COULEUR_BOUTON_SURVOL if survol else COULEUR_BOUTON, rect, border_radius=10)
    pygame.draw.rect(ecran, COULEUR_BORD_BOUTON, rect, 2, border_radius=10)    # 2 = contour seul
    # Avec une ligne de détail, le nom remonte un peu pour lui laisser la place.
    y_nom = rect.centery - 12 if bouton["detail"] else rect.centery
    nom = polices["texte"].render(bouton["texte"], True, COULEUR_VICTOIRE if survol else COULEUR_TEXTE)
    ecran.blit(nom, nom.get_rect(center=(rect.centerx, y_nom)))
    if bouton["detail"]:
        detail = polices["detail"].render(bouton["detail"], True, COULEUR_DETAIL_BOUTON)
        ecran.blit(detail, detail.get_rect(center=(rect.centerx, rect.centery + 18)))


def dessiner_page(ecran, polices, souris, titre, consigne, boutons, echap):
    """Une page de choix : titre, consigne, boutons, et un rappel des touches
    en bas (echap : ce que fait Échap sur cette page)."""
    ecran.fill(COULEUR_FOND_MENU)
    hauteur = ecran.get_height()
    ecrire_centre(ecran, polices["titre"], titre, COULEUR_VICTOIRE, round(hauteur * 0.11))
    ecrire_centre(ecran, polices["petit"], consigne, COULEUR_TEXTE, round(hauteur * 0.11) + 60)
    for bouton in boutons:
        dessiner_bouton(ecran, polices, bouton, souris)
    ecrire_centre(ecran, polices["detail"], f"Échap : {echap}        F11 : plein écran",
                  COULEUR_DETAIL_BOUTON, hauteur - 20)


def dessiner_menu(ecran, polices, souris):
    """La fenêtre de lancement : le choix du mode de jeu."""
    dessiner_page(ecran, polices, souris, "Rogue Like", "Choisissez un mode de jeu",
                  boutons_menu(ecran), "quitter")


def dessiner_difficulte(ecran, polices, souris, nom_mode):
    """Le choix de la difficulté, avec le nom du mode choisi en titre."""
    dessiner_page(ecran, polices, souris, nom_mode, "Pour commencer à jouer, veuillez choisir une difficulté",
                  boutons_difficulte(ecran), "retour")


# Texte de la page des règles. Chaque élément est un tuple dont le 1er
# champ dit comment l'écrire :
#   ("section", titre)                titre doré
#   ("paragraphe", nom, texte)        « nom : » souligné, puis le texte,
#                                     coupé en lignes qui tiennent dans la colonne
#   ("commandes", gauche, droite)     deux commandes côte à côte, chacune
#                                     (nom, touche) ou None
# Les commandes décrites sont celles de la config 2 (ZQSD et souris, la
# configuration par défaut, voir commandes.py).
#   ("vide",)                         ligne vide entre deux sections
REGLES = [
    ("section", "Les différents modes de jeu"),
    ("paragraphe", "Conquête du donjon",
     "Aventurez-vous dans le donjon, et gravissez les cinq étages vous séparant de la sortie."
     " Terrassez vos adversaires, trouvez les escaliers, et défiez le maître des profondeurs"
     " dans un combat mémorable. Oserez-vous tenter la difficulté maximale ?"),
    ("paragraphe", "Ascension illimitée",
     "Enfoncez-vous toujours plus profond dans les abîmes du donjon, et affrontez des monstres"
     " toujours plus puissants pour accumuler un maximum d'expérience. Parviendrez-vous"
     " à dépasser les 10 000 points ?"),
    ("vide",),
    ("section", "Commandes de base"),
    ("commandes", ("Avancer", "touches Z, Q, S, D"),
                  ("Esquiver", "deux appuis sur la direction de votre choix")),
    ("commandes", ("Potion de vie", "touche E"), ("Potion de mana", "touche R")),
    ("commandes", ("Coup d'épée", "clic gauche"), ("Lancer de couteaux", "clic droit")),
    ("commandes", ("Se protéger", "barre d'espace"), None),
    ("vide",),
    ("section", "Attaques spéciales"),
    ("paragraphe", "",
     "Le joueur dispose de 8 attaques spéciales : 4 au contact, et 4 à distance. Vous pouvez"
     " équiper une seule attaque par catégorie à la fois. Tourner la molette de la souris permet"
     " de changer d'attaque équipée. Cliquer sur la molette de la souris permet de changer de"
     " catégorie. Vous pouvez prolonger un clic gauche pour lancer une attaque spéciale de contact,"
     " et un clic droit pour lancer une attaque spéciale à distance."),
]

# Largeur de la colonne de texte des règles, au plus (px).
LARGEUR_REGLES = 1000


def couper(police, nom, texte, largeur):
    """Coupe « nom : texte » en lignes qui tiennent dans `largeur` px.
    Chaque mot est un couple (mot, souligné ?) : les mots du nom sont
    soulignés. On ajoute les mots un par un ; quand la ligne deviendrait
    trop large, on en commence une nouvelle. Renvoie la liste des lignes."""
    mots = [(mot, True) for mot in f"{nom} :".split()] if nom else []
    mots += [(mot, False) for mot in texte.split()]
    lignes, ligne = [], []
    for mot in mots:
        essai = ligne + [mot]
        largeur_essai = police.render(" ".join(m for m, _ in essai), True, COULEUR_TEXTE).get_width()
        if ligne and largeur_essai > largeur:
            lignes.append(ligne)
            ligne = [mot]
        else:
            ligne = essai
    lignes.append(ligne)
    return lignes


def ecrire_mots(ecran, police, mots, x, y):
    """Écrit une ligne de mots (mot, souligné ?) à partir de (x, y). Sous un
    mot souligné, un trait de 2 px ; il continue sous l'espace qui suit si
    le mot suivant est souligné aussi (« Coup d'épée » : un seul trait)."""
    espace = police.render(" ", True, COULEUR_TEXTE).get_width()
    for i, (mot, souligne) in enumerate(mots):
        image = police.render(mot, True, COULEUR_TEXTE)
        ecran.blit(image, (x, y))
        if souligne:
            suite = espace if i + 1 < len(mots) and mots[i + 1][1] else 0
            pygame.draw.rect(ecran, COULEUR_TEXTE,
                             (x, y + image.get_height() - 2, image.get_width() + suite, 2))
        x += image.get_width() + espace


def lignes_regles(police, largeur):
    """Transforme REGLES en lignes prêtes à écrire, chacune (style, contenu) :
    ("section", titre), ("mots", [(x, mots), …]) ou ("vide", None). x est
    le décalage depuis le bord gauche de la colonne (0, ou la moitié de la
    colonne pour la 2e commande d'une ligne)."""
    lignes = []
    for style, *contenu in REGLES:
        if style == "section":
            lignes.append(("section", contenu[0]))
        elif style == "paragraphe":
            nom, texte = contenu
            lignes += [("mots", [(0, mots)]) for mots in couper(police, nom, texte, largeur)]
        elif style == "commandes":
            morceaux = []
            for x, commande in zip((0, largeur // 2), contenu):
                if commande:
                    nom, touche = commande
                    morceaux.append((x, couper(police, nom, touche, largeur // 2)[0]))
            lignes.append(("mots", morceaux))
        else:
            lignes.append(("vide", None))
    return lignes


def dessiner_regles(ecran, polices, souris):
    """La page des règles : titre, texte (dans une colonne centrée de
    LARGEUR_REGLES px au plus), et le bouton « Retour »."""
    ecran.fill(COULEUR_FOND_MENU)
    largeur_ecran, hauteur = ecran.get_size()
    ecrire_centre(ecran, polices["texte"], "Règles du jeu", COULEUR_VICTOIRE, 40)
    largeur = min(LARGEUR_REGLES, largeur_ecran - 80)
    x0 = (largeur_ecran - largeur) // 2
    lignes = lignes_regles(polices["detail"], largeur)
    # Interligne : ce qui tient entre le titre et le bouton, sans dépasser 30 px.
    interligne = min(30, (hauteur - 80 - 100) // len(lignes))
    y = 80
    for style, contenu in lignes:
        if style == "section":
            titre = polices["petit"].render(contenu, True, COULEUR_VICTOIRE)
            ecran.blit(titre, (x0, y - 4))       # un peu plus grand : remonte un peu
        elif style == "mots":
            for x, mots in contenu:
                ecrire_mots(ecran, polices["detail"], mots, x0 + x, y)
        y += interligne
    dessiner_bouton(ecran, polices, bouton_retour(ecran), souris)
