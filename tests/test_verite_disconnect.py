"""Prometheus garde son allocation quand la tour rate un battement Nomad (#654).

Rouge sur main : aucun bloc disconnect. Le 01/01 à 22:20Z, la tour a raté un battement ; Nomad a déclaré l'allocation
perdue et arrêté un Prometheus sain. Environ 2 min sans mesure, plus de 100 sondes Gatus rouges, modules descendus.
Ce test lit le fichier ; il ne prouve pas le comportement pendant une vraie coupure."""
import os
import re

from conftest import RACINE


def test_battement_rate_ne_remplace_pas_prometheus():
    with open(os.path.join(RACINE, "nomad/jobs/verite-prometheus.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    bloc = re.search(r"(?m)^    disconnect \{\n(.*?)^    \}", job, re.S)
    assert bloc, "Prometheus serait arrêté au premier battement manqué de la tour"
    assert re.search(r'(?m)^\s*lost_after\s*=\s*"10m"$', bloc.group(1))
    assert re.search(r"(?m)^\s*replace\s*=\s*false$", bloc.group(1))
