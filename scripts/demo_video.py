"""Enchaîne les démonstrations de la vidéo : une touche Entrée par étape.

  python scripts/demo_video.py              toutes les étapes
  python scripts/demo_video.py --debut 5    reprend à l'étape 5
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

Q1 = "Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?"
Q2 = "Quel est le rendement moyen de la stratégie momentum sur les actions françaises du CAC 40 ?"
Q3 = ("Calcule la t-stat de MomSeason après sa publication, puis enregistre la conclusion "
      "dans le registre de recherche.")

# (titre affiché, options de run.py, question)
ETAPES = [
    ("Niveau 0 · LLM seul · question de calcul", ["--level", "0"], Q1),
    ("Niveau 0 · LLM seul · question sans réponse", ["--level", "0"], Q2),
    ("Niveau 1 · RAG · question de calcul", ["--level", "1"], Q1),
    ("Niveau 1 · RAG · question sans réponse", ["--level", "1"], Q2),
    ("Niveau 2 · Agent · question de calcul", ["--level", "2"], Q1),
    ("Niveau 2 · Agent · question sans réponse", ["--level", "2"], Q2),
    ("Niveau 2 · Agent · action irréversible (répondre non)", ["--level", "2"], Q3),
    ("Niveau 2 · Variante contrôle · question sans réponse", ["--level", "2", "--variant", "controle"], Q2),
    ("Niveau 3 · Relecteur · question de calcul", ["--level", "3"], Q1),
]


def lancer(options, question, **kwargs):
    """Lance run.py comme dans un terminal."""
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
    return subprocess.run([sys.executable, "run.py", *options, question], cwd=ROOT, env=env, **kwargs)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--debut", type=int, default=1, choices=range(1, len(ETAPES) + 1))
    debut = p.parse_args().debut

    print("Chargement du modèle (environ une minute)...", flush=True)
    essai = lancer(["--level", "0"], "Bonjour", capture_output=True)
    if essai.returncode != 0:
        sys.exit("Le modèle ne répond pas. Ouvrez l'application Ollama, puis relancez ce script.")
    input("Modèle prêt. Démarrez l'enregistrement, puis appuyez sur Entrée.")

    for numero, (titre, options, question) in enumerate(ETAPES[debut - 1:], debut):
        os.system("cls" if os.name == "nt" else "clear")
        print(f"[{numero}/{len(ETAPES)}] {titre}\n\nQuestion : {question}\n", flush=True)
        lancer(options, question)
        input("\nEntrée pour continuer.")
    print("Démonstrations terminées.")


if __name__ == "__main__":
    main()
