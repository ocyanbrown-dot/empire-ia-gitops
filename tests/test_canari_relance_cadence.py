"""Module 116 (#820) : le canari de check_restart relance sa tâche au moins une fois par fenêtre de 1 h.

La preuve de travail lit slo:sli_error:ratio_rate1h de nomad-relance, qui n'existe que s'il y a eu une relance dans
l'heure. Un canari toutes les 6 h la laissait vide, et son retour faisait descendre le module de 5 à 4.5 sans panne.
"""
import os
import re

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECONDES = {"s": 1, "m": 60, "h": 3600}


def test_canari_relance_au_moins_deux_fois_par_fenetre_de_preuve():
    with open(os.path.join(RACINE, "nomad/jobs/canari-relance.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    bloc = re.search(r"\n    restart \{(.*?)\n    \}", job, re.S).group(1)
    valeur, unite = re.search(r'interval\s*=\s*"(\d+)([smh])"', bloc).groups()
    assert re.search(r'mode\s*=\s*"delay"', bloc)
    assert int(valeur) * SECONDES[unite] <= 1800
