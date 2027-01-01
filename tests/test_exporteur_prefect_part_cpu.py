"""Part de CPU de l'exporteur Prefect (module 362) réglée sur sa mesure, [F-25] point 6.
Le 01/01, sur portable4, 100 MHz = 0,05 cœur : 67 % des périodes bridées, une lecture de Prometheus sur douze dépassait
10 s et était perdue (8,3 % d'erreur pour 1 % permis)."""
import os
import re

from conftest import RACINE


def test_part_cpu_suffit_pour_repondre_a_prometheus():
    """Rouge sur main : cpu = 100."""
    with open(os.path.join(RACINE, "nomad", "jobs", "prometheus-prefect-exporter.nomad.hcl"), encoding="utf-8") as f:
        parts = re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)\s*$", f.read())
    assert len(parts) == 1, parts
    assert 300 <= int(parts[0]) <= 500, parts
