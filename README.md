# Rogue Like

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![pygame-ce 2.5.8](https://img.shields.io/badge/pygame--ce-2.5.8-2b6e3f)](https://pyga.me/)

Un roguelike en vue du dessus et en temps réel, développé avec l'IA Claude, pour apprendre à l'utiliser efficacement.

[![Extraits de combats et arrivée dans la salle du dragon](.github/apercu.gif)](Presentation_Rogue_Like.mp4)

🎮 **[Jouer dans le navigateur](https://clement-guichard.github.io/Rogue_Like/)** (sur ordinateur, sans rien installer)

▶ [Voir la vidéo de présentation complète (1 min)](Presentation_Rogue_Like.mp4)

## Sommaire

- [Pourquoi ce projet](#pourquoi-ce-projet)
- [Travailler avec l'IA](#travailler-avec-lia)
- [Le jeu](#le-jeu)
- [Installation](#installation)
- [Commandes](#commandes)
- [Organisation du code](#organisation-du-code)
- [Crédits](#crédits)
- [Licence](#licence)

## Pourquoi ce projet

<div align="justify">

En tant qu'étudiant en électronique et systèmes embarqués, je débutais avec l'IA. Je voulais apprendre à m'en servir sur un vrai projet, suffisamment long pour en rencontrer les limites. Créer un jeu m'a semblé la meilleure façon d'y parvenir.

</div>

## Travailler avec l'IA

| Domaine | Rôle de l'IA | Mon rôle |
|---|---|---|
| Code | Claude écrit la première version du code et des commentaires | Définir les règles du jeu, relire, tester, demander les corrections et refactoriser le code |
| Images | Gemini fournit les images du héros, et seulement du héros ; Claude écrit les scripts qui les convertissent en sprites, et ceux qui animent ou modifient les sprites du pack utilisé pour les monstres et le décor | Choisir, retoucher, dessiner certains éléments |
| Sons | Claude écrit les scripts Python qui synthétisent les bruitages et les musiques | Écouter, comparer les versions, choisir, régler les volumes, chercher des banques de sons à utiliser comme modèles pour les plus complexes |

Ce que j'en ai retenu :

<div align="justify">

- **Donner un cadre écrit.** L'IA ne garde pas tout d'une conversation à l'autre. Les décisions, les règles et les erreurs passées sont donc notées dans des fichiers « .md » dédiés, qu'elle relit au début de chaque séance.

- **Avancer par petites étapes.** Une version simple qui fonctionne d'abord, puis une fonctionnalité à la fois, afin de pouvoir identifier et supprimer les bugs progressivement.

- **Gérer ses tokens.** À chaque nouveau prompt, l'IA relit toute la conversation. La même tâche coûte beaucoup plus cher au 10e prompt qu'au 1er. Il faut donc conserver un contexte le plus réduit possible pour éviter les surcoûts.

- **Vérifier plutôt que croire.** Une réponse convaincante peut être fausse. Avant et après chaque nettoyage du code, des parties automatiques sont rejouées pour contrôler que le jeu se comporte à l'identique.

- **Connaître ses limites.** Claude n'a pas de modèle de génération d'images, comme Nano Banana de Gemini : il ne peut donc en créer qu'avec du code, ce qui est limité. Il a aussi tendance à réutiliser ce qui existe, même si c'est hors sujet, quand on ne le lui interdit pas explicitement. De plus, il écrit trop, que ce soit pour le code ou pour les commentaires : l'étape de simplification est incontournable.

</div>

## Le jeu

<div align="justify">

- **Deux modes** : la *Conquête du donjon*, cinq étages avec un dragon au bout, et l'*Ascension illimitée*, où les monstres se renforcent d'étage en étage.

- **Quatre difficultés**, de Facile à Cauchemar.

- **Des étages générés aléatoirement**, dont l'escalier est toujours accessible.

- **Six familles de monstres et 19 variantes**, qui poursuivent le joueur en contournant les murs. Certaines brûlent, pétrifient ou soutiennent leurs alliés.

- **Un dragon en deux phases**, dans sa propre salle.

- **Huit attaques spéciales pour le joueur**, quatre au contact et quatre à distance. Elles sont au centre du gameplay.

- **Trois armures**, débloquées avec l'expérience.

</div>

## Installation

Le jeu se joue directement [dans le navigateur](https://clement-guichard.github.io/Rogue_Like/). Pour l'installer sur son ordinateur :

Il faut [Python](https://www.python.org/downloads/) 3.10 ou plus récent, et [Git](https://git-scm.com/).

```bash
git clone https://github.com/Clement-Guichard/Rogue_Like.git
cd Rogue_Like
python -m pip install -r jeu/requirements.txt
python jeu/main.py
```

## Commandes

| Action | Commande |
|---|---|
| Se déplacer | <kbd>Z</kbd> <kbd>Q</kbd> <kbd>S</kbd> <kbd>D</kbd> |
| Esquiver (en combat) | Deux appuis rapides sur une direction |
| Coup d'épée | Clic gauche |
| Lancer un couteau | Clic droit |
| Attaque spéciale au contact | Clic gauche maintenu |
| Attaque spéciale à distance | Clic droit maintenu |
| Changer d'attaque spéciale | Tourner la molette |
| Passer du contact à la distance | Cliquer sur la molette |
| Se protéger | <kbd>Espace</kbd> |
| Potion de vie / de mana | <kbd>E</kbd> / <kbd>R</kbd> |
| Plein écran | <kbd>F11</kbd> |
| Quitter, ou revenir en arrière dans les menus | <kbd>Échap</kbd> |

Le bouton en haut à droite de l'écran met la partie en pause.

## Organisation du code

```text
jeu/
├── main.py              point d'entrée
├── config.py            tous les réglages : joueur, monstres, étages, sons
├── requirements.txt     bibliothèque à installer (pygame-ce)
├── jeu.py               fenêtre et boucle principale
├── commandes.py         touches et boutons de souris
├── menu.py              menus, pause et règles du jeu
├── interface.py         affichage pendant la partie, écrans de fin
├── images.py, sons.py   chargement des ressources
├── niveau/              génération des étages, salle du dragon, apparitions
└── entites/             joueur, attaques, projectiles, objets
    └── monstres/        une classe de base, puis un fichier par famille
Sprites et musiques/     images et sons
.github/                 GIF de présentation
├── web/                 fabrication de la version navigateur
└── workflows/           publication automatique de cette version
LICENSE                  licence du code (MIT)
```

Deux points d'entrée pour lire le code :

- [`generation.py`](jeu/niveau/generation.py) crée un étage : il pose des massifs de roche, retire les murs trop fins et les zones isolées, puis place l'escalier et les monstres.
- [`monstre.py`](jeu/entites/monstres/monstre.py) contient le comportement commun à tous les monstres. Chaque famille n'y ajoute que ses statistiques et ses attaques.

## Crédits

### Images

- **[Debts in the Depths](https://reaktori.itch.io/debts-in-the-depths-asset-pack)**, de Reaktori ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)) : décor et monstres d'origine. Une partie des sprites a été modifiée ou animée pour ce projet.
- **Héros** : seul élément du jeu réalisé à partir d'images générées avec Gemini, ensuite converties en sprites.

### Sons

Les enregistrements suivants ont été modifiés (hauteur, durée, timbre ou mixage). Les autres sons et les musiques ont été synthétisés pour le projet.

| Utilisation | Enregistrement d'origine | Auteur | Licence |
|---|---|---|---|
| Cri du héros touché | [DAMAGE SOUNDS (Male)](https://opengameart.org/content/damage-sounds-male-audio-pack) | VoiceBosch | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Mort du héros | [GRUNT_002.wav](https://freesound.org/people/joelaudio/sounds/135854/) | JoelAudio | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Lave, colonnes de feu et transformation du dragon | [Lava loop.wav](https://freesound.org/people/Audionautics/sounds/133901/) | Audionautics | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Évaporation de la lave | [in_sauna_1.wav](https://freesound.org/s/21065) | elonen | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Rugissements du dragon | [Loud echoing velociraptor victory screech](https://sfxengine.com/sound-effects/dinosaur) | SFX Engine | [Conditions de SFX Engine](https://sfxengine.com/terms-of-service) (pas de redistribution du son seul) |

### Outils et police

- [pygame-ce](https://pyga.me/), la bibliothèque du jeu (LGPL 2.1).
- [pygbag](https://github.com/pygame-web/pygbag), qui fait tourner le jeu dans le navigateur.
- [Claude](https://claude.ai) (Anthropic) et [Gemini](https://gemini.google.com) (Google).
- [Cinzel](https://fonts.google.com/specimen/Cinzel), de Natanael Gama (SIL Open Font License 1.1), pour les textes de la vidéo.

## Licence

- **Code** : [MIT](LICENSE)
- **Sons et sprites** : [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr), sauf :
  - les ressources d'autres auteurs, qui gardent la licence indiquée dans les [crédits](#crédits) ;
  - `CriTouche.wav` : [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.fr) ;
  - `RugissementDragon_C47.wav` et `RugissementDragon2_C50.wav` : [conditions de SFX Engine](https://sfxengine.com/terms-of-service).
