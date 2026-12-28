"""Fabrique la version du jeu qui se joue dans un navigateur.

    python -m pip install pygbag==0.9.3
    python .github/web/construire.py              fabrique le site dans build/site/
    python .github/web/construire.py --tester     puis l'ouvre sur http://127.0.0.1:8000

pygbag fait tourner Python et pygame dans la page web. Il ne lit pas le WAV : on
travaille donc sur une copie du jeu, où les sons sont convertis en OGG (il faut
le logiciel ffmpeg). GitHub lance ce script à chaque push, voir
.github/workflows/site.yml.
"""

import http.server
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path

DOSSIER_WEB = Path(__file__).resolve().parent
RACINE = DOSSIER_WEB.parent.parent
COPIE = RACINE / "build" / "rogue_like"       # pygbag donne au jeu le nom de ce dossier
SITE = RACINE / "build" / "site"


def copier_jeu():
    """Copie le jeu et convertit les sons de la copie en OGG. pygbag veut main.py à la racine :
    le contenu de jeu/ y est donc copié directement, à côté de « Sprites et musiques »."""
    if COPIE.parent.exists():
        shutil.rmtree(COPIE.parent)
    shutil.copytree(RACINE / "jeu", COPIE, ignore=shutil.ignore_patterns("__pycache__", "*.txt"))
    shutil.copytree(RACINE / "Sprites et musiques", COPIE / "Sprites et musiques")
    shutil.copy(DOSSIER_WEB / "favicon.png", COPIE)
    for wav in list(COPIE.rglob("*.wav")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "5",
                        wav.with_suffix(".ogg")], check=True)
        wav.unlink()


def empaqueter():
    """Lance pygbag sur la copie, puis range la page obtenue dans build/site/."""
    subprocess.run([sys.executable, "-m", "pygbag", "--build", "--no_opt", "--PYBUILD", "3.13",
                    "--title", "Rogue Like",
                    "--template", DOSSIER_WEB / "page.tmpl", COPIE], check=True, cwd=COPIE)
    shutil.copytree(COPIE / "build" / "web", SITE)
    shutil.copy(DOSSIER_WEB / "sons.js", SITE)


def tester():
    """Sert le site sur cet ordinateur : ouvrir le fichier index.html directement ne marche pas."""
    # 127.0.0.1 et non localhost : pygbag y chercherait son moteur sur cet ordinateur.
    print("Jeu disponible sur http://127.0.0.1:8000 (Ctrl+C pour arrêter)")
    serveur = partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
    http.server.ThreadingHTTPServer(("127.0.0.1", 8000), serveur).serve_forever()


if __name__ == "__main__":
    copier_jeu()
    empaqueter()
    if "--tester" in sys.argv:
        tester()
