"""Fenêtre de lancement, choix de la difficulté, pause et page des règles.

Ce fichier dessine les pages et donne la place des boutons ; c'est Jeu qui lit les clics
et change de page. Les boutons sont recalculés à chaque image d'après la taille de la
fenêtre.
"""

import pygame

from config import (NAVIGATEUR, DIFFICULTES, MODES, CONQUETE, ASCENSION, NB_ETAGES, HAUTEUR_BANDEAU,
                    LARGEUR_BOUTON, HAUTEUR_BOUTON, ECART_BOUTONS,
                    COULEUR_FOND_MENU, COULEUR_BOUTON, COULEUR_BOUTON_SURVOL, COULEUR_BORD_BOUTON,
                    COULEUR_DETAIL_BOUTON, COULEUR_TEXTE, COULEUR_VICTOIRE)
from interface import ecrire_centre, voiler


# Petite ligne sous le bouton de chaque mode
DETAILS_MODES = {CONQUETE: f"Le boss du donjon vous attend au bout du {NB_ETAGES}e étage",
                 ASCENSION: "Étages sans fin, monstres toujours plus forts"}


def creer_bouton(action, texte, valeur=None, detail=""):
    """Un bouton. action : ce que fait un clic (voir Jeu.cliquer) ; valeur : le mode ou la
    difficulté choisie ; detail : petite ligne sous son nom. Sa place ("rect") est
    ajoutée par empiler."""
    return {"action": action, "texte": texte, "valeur": valeur, "detail": detail}


def empiler(ecran, boutons):
    """Place les boutons les uns sous les autres, au milieu de l'écran, le dernier un peu à
    part."""
    largeur, hauteur = ecran.get_size()
    nb = len(boutons)
    bloc = nb * HAUTEUR_BOUTON + nb * ECART_BOUTONS
    y = max(hauteur * 0.24, (hauteur - bloc) // 2 + 50)    # toujours sous le titre
    for i, bouton in enumerate(boutons):
        if i == nb - 1:
            y += ECART_BOUTONS
        bouton["rect"] = pygame.Rect(0, 0, LARGEUR_BOUTON, HAUTEUR_BOUTON)
        bouton["rect"].midtop = (largeur // 2, round(y))
        y += HAUTEUR_BOUTON + ECART_BOUTONS
    return boutons


def boutons_menu(ecran):
    """Un bouton par mode de jeu, puis « Règles du jeu »."""
    boutons = [creer_bouton("mode", nom, m, DETAILS_MODES[m]) for nom, m in MODES]
    return empiler(ecran, boutons + [creer_bouton("regles", "Règles du jeu")])


def boutons_difficulte(ecran):
    """Un bouton par difficulté, puis « Retour »."""
    boutons = [creer_bouton("partie", nom, d) for nom, d in DIFFICULTES]
    return empiler(ecran, boutons + [creer_bouton("retour", "Retour")])


def boutons_pause(ecran):
    """« Règles du jeu » et « Accueil »."""
    return empiler(ecran, [creer_bouton("regles", "Règles du jeu"),
                           creer_bouton("accueil", "Accueil", detail="Abandonner la partie")])


def dessiner_pause(ecran, polices, souris):
    """La fenêtre de pause, par-dessus le jeu voilé."""
    voiler(ecran)
    y_titre = HAUTEUR_BANDEAU + round(ecran.get_height() * 0.09)
    dessiner_choix(ecran, polices, souris, "Pause", "Pour reprendre : bouton en haut à droite, ou Échap",
                   boutons_pause(ecran), "reprendre", y_titre)


def bouton_retour(ecran):
    """Le bouton « Retour » de la page des règles, en bas."""
    largeur, hauteur = ecran.get_size()
    rect = pygame.Rect(0, 0, LARGEUR_BOUTON // 2, HAUTEUR_BOUTON - 10)
    rect.midbottom = (largeur // 2, hauteur - 25)
    return {**creer_bouton("retour", "Retour"), "rect": rect}


def dessiner_bouton(ecran, polices, bouton, souris):
    """Un bouton, plus clair si la souris est dessus : son nom et sa ligne de détail."""
    rect = bouton["rect"]
    survol = rect.collidepoint(souris)
    pygame.draw.rect(ecran, COULEUR_BOUTON_SURVOL if survol else COULEUR_BOUTON, rect, border_radius=10)
    pygame.draw.rect(ecran, COULEUR_BORD_BOUTON, rect, 2, border_radius=10)
    # Avec une ligne de détail, le nom remonte pour lui laisser la place.
    y_nom = rect.centery - 12 if bouton["detail"] else rect.centery
    nom = polices["texte"].render(bouton["texte"], True, COULEUR_VICTOIRE if survol else COULEUR_TEXTE)
    ecran.blit(nom, nom.get_rect(center=(rect.centerx, y_nom)))
    if bouton["detail"]:
        detail = polices["detail"].render(bouton["detail"], True, COULEUR_DETAIL_BOUTON)
        ecran.blit(detail, detail.get_rect(center=(rect.centerx, rect.centery + 18)))


def dessiner_choix(ecran, polices, souris, titre, consigne, boutons, echap, y_titre):
    """Titre, consigne, boutons, et rappel des touches en bas. echap : ce que fait Échap
    dans cette page (None : rien)."""
    ecrire_centre(ecran, polices["titre"], titre, COULEUR_VICTOIRE, y_titre)
    ecrire_centre(ecran, polices["petit"], consigne, COULEUR_TEXTE, y_titre + 60)
    for bouton in boutons:
        dessiner_bouton(ecran, polices, bouton, souris)
    aide = f"Échap : {echap}        F11 : plein écran" if echap else "F11 : plein écran"
    ecrire_centre(ecran, polices["detail"], aide,
                  COULEUR_DETAIL_BOUTON, ecran.get_height() - 20)


def dessiner_page(ecran, polices, souris, titre, consigne, boutons, echap):
    """Une page de choix, sur un fond uni."""
    ecran.fill(COULEUR_FOND_MENU)
    dessiner_choix(ecran, polices, souris, titre, consigne, boutons, echap,
                   round(ecran.get_height() * 0.11))


def dessiner_menu(ecran, polices, souris):
    """La fenêtre de lancement."""
    dessiner_page(ecran, polices, souris, "Rogue Like", "Choisissez un mode de jeu",
                  boutons_menu(ecran), None if NAVIGATEUR else "quitter")


def dessiner_difficulte(ecran, polices, souris, nom_mode):
    """Le choix de la difficulté, avec le nom du mode choisi en titre."""
    dessiner_page(ecran, polices, souris, nom_mode, "Pour commencer à jouer, veuillez choisir une difficulté",
                  boutons_difficulte(ecran), "retour")


# Texte de la page des règles. Le 1er champ de chaque élément dit comment l'écrire :
#   ("section", titre)
#   ("paragraphe", nom, texte)        le nom est souligné
#   ("commandes", gauche, droite)     deux commandes (nom, touche) côte à côte
#   ("vide",)
# Les commandes doivent correspondre à celles de commandes.py.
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

# Largeur maximale de la colonne de texte des règles, en px
LARGEUR_REGLES = 1000


def couper(police, nom, texte, largeur):
    """Coupe « nom : texte » en lignes d'au plus `largeur` px. Chaque ligne est une liste
    de couples (mot, souligné ?) ; seuls les mots du nom sont soulignés."""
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
    """Écrit une ligne de couples (mot, souligné ?) à partir de (x, y). Le trait continue
    sous l'espace entre deux mots soulignés."""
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
    """Transforme REGLES en lignes (style, contenu) : ("section", titre), ("mots",
    [(x, mots), …]) ou ("vide", None), où x est un décalage depuis le bord gauche."""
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
    """La page des règles : titre, texte et bouton « Retour »."""
    ecran.fill(COULEUR_FOND_MENU)
    largeur_ecran, hauteur = ecran.get_size()
    ecrire_centre(ecran, polices["texte"], "Règles du jeu", COULEUR_VICTOIRE, 40)
    largeur = min(LARGEUR_REGLES, largeur_ecran - 80)
    x0 = (largeur_ecran - largeur) // 2
    lignes = lignes_regles(polices["detail"], largeur)
    # L'interligne se resserre si la fenêtre est petite.
    interligne = min(30, (hauteur - 80 - 100) // len(lignes))
    y = 80
    for style, contenu in lignes:
        if style == "section":
            titre = polices["petit"].render(contenu, True, COULEUR_VICTOIRE)
            ecran.blit(titre, (x0, y - 4))
        elif style == "mots":
            for x, mots in contenu:
                ecrire_mots(ecran, polices["detail"], mots, x0 + x, y)
        y += interligne
    dessiner_bouton(ecran, polices, bouton_retour(ecran), souris)
