"""Le 01/01 à 12:40Z et 12:41Z, deux commandes de session (session-commande-*, priorité 60) ont évincé Backstage
(priorité 50) de la tour (issue #838). Nomad n'évince que les jobs d'une priorité inférieure d'au moins 10."""
import os
import re

import pytest

JOBS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "nomad", "jobs")
ECART_EVICTION = 10


def priorite(job):
    with open(os.path.join(JOBS, job + ".nomad.hcl"), encoding="utf-8") as f:
        return int(re.search(r"(?m)^  priority\s*=\s*(\d+)\s*$", f.read()).group(1))


@pytest.mark.parametrize("job", ["session-commande", "session-commande-origine"])
def test_une_commande_de_session_n_evince_pas_backstage(job):
    assert priorite(job) - priorite("backstage") < ECART_EVICTION
