"""healthchecks garde son allocation quand la tour rate un battement Nomad (#654).

Rouge sur main : aucun bloc disconnect. Le 01/01 vers 22:20Z, la tour saturée a raté un battement ; Nomad a remplacé
healthchecks pendant le cycle du canari, qui a échoué (slo-healthchecks rouge jusqu'au cycle suivant).
Ce test lit le fichier ; il ne prouve pas le comportement pendant une vraie coupure."""
import os
import re

from conftest import RACINE


def test_battement_rate_ne_remplace_pas_healthchecks():
    with open(os.path.join(RACINE, "nomad/jobs/healthchecks.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    bloc = re.search(r"(?m)^    disconnect \{\n(.*?)^    \}", job, re.S)
    assert bloc, "healthchecks serait remplacé au premier battement manqué de la tour"
    assert re.search(r'(?m)^\s*lost_after\s*=\s*"10m"$', bloc.group(1))
    assert re.search(r"(?m)^\s*replace\s*=\s*false$", bloc.group(1))
