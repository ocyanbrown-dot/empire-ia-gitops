"""Les sondes exigées par les fiches 124 (Docker) et 112 (osquery) sont dans le modèle de Gatus.

Posées à la main seulement, elles ont été effacées par le déploiement du 29/12 04:07Z.
"""
import pathlib
import re

import pytest

MODELE = pathlib.Path(__file__).parent.parent / "roles/gatus_preuves/templates/56-modules.yaml.j2"


@pytest.mark.parametrize(
    "sonde, section", [("docker-conteneurs-attendus", 0), ("osquery-canari", 1)]
)
def test_sonde_dans_le_modele(sonde, section):
    parties = re.split(r"(?m)^external-endpoints:", MODELE.read_text(encoding="utf-8"))
    assert len(parties) == 2
    assert re.search(rf"name: {re.escape(sonde)}\b", parties[section])
