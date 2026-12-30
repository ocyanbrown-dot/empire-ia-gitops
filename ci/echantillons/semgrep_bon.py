# Échantillon BON de la barrière Semgrep (module 53) : aucun motif dangereux. Semgrep DOIT le laisser passer.
import subprocess


def lance(arguments):
    return subprocess.run(arguments, check=True)
