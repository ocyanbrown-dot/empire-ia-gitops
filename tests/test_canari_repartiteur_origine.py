"""Canari du répartiteur (module 589, issue #779) : il doit prouver la route par Nomad, pas la route de secours.

Le 29/12, placé sur l'EliteBook (aucun job session-commande à son nom), il a pris la route de secours à chaque passage et
écrit canari_ok = 1. Rouge sur main : verdict 1 malgré le secours, et aucune contrainte sur la machine d'origine.
"""
import os
import re
import subprocess

import pytest

from conftest import RACINE

JETON = "canari-1"
REUSSI = JETON + "\nrc=7 dossier=/home/godadmin"
SECOURS = "route-nomad: Nomad injoignable (HTTP Error 404: Not Found), commande lancée sur place\n" + REUSSI


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _verdict(sortie):
    """Joue les vraies lignes du job, de « ok=0 » à l'écriture de la mesure."""
    job = _lire("nomad/jobs/canari-repartiteur.nomad.hcl")
    lignes = re.search(r"^ *ok=0\n.*?(?=^ *printf )", job, re.S | re.M).group(0)
    fin = subprocess.run(["bash", "-c", lignes + '\nprintf %s "$ok"'], capture_output=True, text=True, check=True,
                         env=dict(os.environ, sortie=sortie, jeton=JETON))
    return fin.stdout


@pytest.mark.parametrize("sortie, attendu", [(REUSSI, "1"), (SECOURS, "0"), ("rc=1 dossier=/tmp", "0")])
def test_verdict_du_canari(sortie, attendu):
    assert _verdict(sortie) == attendu


def test_message_de_secours_reconnu():
    """Le texte cherché par le canari est bien celui que route-nomad écrit."""
    assert "route-nomad: Nomad injoignable" in _lire("roles/repartiteur/files/route_nomad.py")


def test_canari_sur_la_machine_qui_a_son_job():
    origine = re.search(r'default\s*=\s*"([^"]+)"', _lire("nomad/jobs/session-commande.nomad.hcl")).group(1)
    job = _lire("nomad/jobs/canari-repartiteur.nomad.hcl")
    assert re.search(r'attribute = "\$\{attr\.unique\.hostname\}"\s+value\s*=\s*"' + re.escape(origine) + '"', job)
