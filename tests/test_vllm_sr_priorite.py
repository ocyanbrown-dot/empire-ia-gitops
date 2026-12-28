"""vllm-sr (module 306, pas encore appelé par la porte) ne doit jamais évincer Backstage (module 110, fondateur). Issue
#838 : le 28/12 à 11:11Z, vllm-sr (priorité 60) est arrivé sur la tour, Backstage (priorité 50) y a perdu sa place 62 min.
Nomad n'évince un job que si sa priorité est inférieure d'au moins 10 (doc « Allocation Preemption » de HashiCorp).
Rouge sur main : 60 - 50 = 10."""
import os
import re

from conftest import RACINE

ECART_PREEMPTION = 10


def priorite(job):
    with open(os.path.join(RACINE, "nomad", "jobs", job + ".nomad.hcl"), encoding="utf-8") as f:
        m = re.search(r"(?m)^  priority\s*=\s*(\d+)\s*$", f.read())
    assert m, "priorité absente du job " + job
    return int(m.group(1))


def test_vllm_sr_n_evince_pas_backstage():
    assert priorite("vllm-sr") - priorite("backstage") < ECART_PREEMPTION
