"""ntfy garde son allocation pendant une coupure courte du cluster Nomad (#796).

Rouge sur main : aucun bloc disconnect. Le 01/01 à 18:17Z, ntfy a été remplacé pendant que le témoin Prefect envoyait son
alerte, qui n'est jamais arrivée. Gatus et LiteLLM, qui ont ce bloc, ont gardé leurs allocations.
Ce test lit le fichier ; il ne prouve pas le comportement pendant une vraie coupure."""
import os
import re

from conftest import RACINE


def test_coupure_courte_ne_remplace_pas_ntfy():
    with open(os.path.join(RACINE, "nomad/jobs/ntfy.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    bloc = re.search(r"(?m)^    disconnect \{\n(.*?)^    \}", job, re.S)
    assert bloc, "ntfy serait remplacé au premier battement manqué du VPS"
    assert re.search(r'(?m)^\s*lost_after\s*=\s*"10m"$', bloc.group(1))
    assert re.search(r"(?m)^\s*replace\s*=\s*false$", bloc.group(1))
