"""La relecture de Prometheus (55 à 58 s, synchrone) ne part que si une règle ou une configuration a changé."""
from pathlib import Path

import jinja2
import pytest
import yaml

TACHES = yaml.safe_load((Path(__file__).parents[1] / "roles/verite/tasks/main.yml").read_text(encoding="utf-8"))
RELECTURE = next(t for t in TACHES if "/-/reload" in str(t) and "prometheus_port" in str(t))
SOURCES = ["verite_sloth_bin", "verite_slo_copie", "verite_slo_retires", "verite_confs"]


def part(changes):
    conditions = RELECTURE["when"] if isinstance(RELECTURE["when"], list) else [RELECTURE["when"]]
    contexte = {s: {"changed": s in changes} for s in SOURCES} | {"ansible_check_mode": False}
    return all(jinja2.Environment().compile_expression(c, undefined_to_none=False)(**contexte) for c in conditions)


def test_rien_change_pas_de_relecture():
    assert not part([])


@pytest.mark.parametrize("source", SOURCES)
def test_un_changement_relit(source):
    assert part([source])


def test_chaque_source_est_enregistree():
    assert set(SOURCES) <= {t.get("register") for t in TACHES}
