"""Part de CPU de la passerelle agentgateway (module 169) réglée sur sa mesure, [F-25] point 6.
Le 01/01 à 12:54Z, ses 600 MHz ont laissé 5 MHz libres sur le VPS : le worker Prefect du VPS (100 MHz), la copie VPS de
canari-falco (100 MHz) et veilleur-unites (150 MHz) sont restés en file. Pic mesuré de la passerelle sur 7 jours :
environ 2 MHz."""
import os
import re

from conftest import RACINE


def test_part_cpu_reglee_sur_la_mesure():
    """Rouge sur main : cpu = 600."""
    with open(os.path.join(RACINE, "nomad", "jobs", "agentgateway.nomad.hcl"), encoding="utf-8") as f:
        parts = re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)\s*$", f.read())
    assert len(parts) == 1, parts
    assert 50 <= int(parts[0]) <= 150, parts
