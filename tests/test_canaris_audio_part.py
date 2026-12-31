"""Réveil du 31/12 19:10Z (issue 706) : slo-librosa et slo-auto-subtitle sans mesure.

Leurs canaris réservaient 500 MHz ; la tour, seule machine permise, en a eu 138 à 488 de libres de 16:43Z à 19:13Z :
leurs passages de 17:41Z et 17:17Z restaient en file. Rouge sur main : 500 MHz.
"""
import os
import re

import pytest
from conftest import RACINE


@pytest.mark.parametrize("job", ["canari-librosa", "canari-autosub"])
def test_le_canari_tient_dans_la_place_libre_de_la_tour(job):
    with open(os.path.join(RACINE, "nomad/jobs", job + ".nomad.hcl"), encoding="utf-8") as f:
        parts = [int(c) for c in re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)\s*$", f.read())]
    assert len(parts) == 1 and parts[0] <= 138, parts
