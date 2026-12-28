"""ntfy et gatus portent les alertes : aucun job du dépôt ne doit pouvoir les évincer. Issue #845 : le 28/12 à 19:09Z,
porte-embeddings (priorité 70) a pris leur place sur le VPS (priorité 60) ; 86 envois d'Alertmanager vers ntfy ratés.
Nomad n'évince un job que si sa priorité est inférieure d'au moins 10 (doc « Allocation Preemption » de HashiCorp).
Rouge sur main : 80 - 60 = 20."""
import glob
import os
import re

import pytest
from conftest import RACINE

ECART_PREEMPTION = 10


def priorites():
    trouvees = {}
    for chemin in glob.glob(os.path.join(RACINE, "nomad", "jobs", "*.nomad.hcl")):
        with open(chemin, encoding="utf-8") as f:
            m = re.search(r"(?m)^  priority\s*=\s*(\d+)\s*$", f.read())
        if m:
            trouvees[os.path.basename(chemin)[: -len(".nomad.hcl")]] = int(m.group(1))
    return trouvees


@pytest.mark.parametrize("job", ["ntfy", "gatus"])
def test_aucun_job_n_evince_les_alertes(job):
    p = priorites()
    assert {j: v for j, v in p.items() if v - p[job] >= ECART_PREEMPTION} == {}
