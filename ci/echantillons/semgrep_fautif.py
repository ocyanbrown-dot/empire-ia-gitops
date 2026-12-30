# Échantillon FAUTIF de la barrière Semgrep (module 53). NE PAS « corriger » : il sert de témoin.
# Le workflow Barrières et le canari canari-semgrep EXIGENT que Semgrep le refuse (motif shell=True).
import subprocess


def lance(commande):
    return subprocess.call(commande, shell=True)
