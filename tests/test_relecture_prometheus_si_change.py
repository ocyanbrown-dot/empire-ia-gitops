"""Prometheus relit ses règles une seule fois (auto-reload) et le passage GitOps ne l'attend jamais."""
from pathlib import Path

import jinja2
import yaml

RACINE = Path(__file__).parents[1]
TACHES = yaml.safe_load((RACINE / "roles/verite/tasks/main.yml").read_text(encoding="utf-8"))
CONTROLE = next(t for t in TACHES if t["name"].startswith("Les règles de Sloth sont chargées"))


def appels_prometheus():
    return [t["ansible.builtin.uri"]["url"] for t in TACHES if "prometheus_port" in str(t.get("ansible.builtin.uri", ""))]


def test_aucune_seconde_relecture():
    assert not [u for u in appels_prometheus() if u.endswith("/-/reload")]
    job = (RACINE / "nomad/jobs/verite-prometheus.nomad.hcl").read_text(encoding="utf-8")
    assert '"--config.auto-reload"' in job


def test_aucune_lecture_bloquee_par_la_relecture():
    assert not [u for u in appels_prometheus() if "/api/v1/rules" in u]
    assert "/api/v1/query" in CONTROLE["ansible.builtin.uri"]["url"]


def verdict(resultat, objectifs=("a", "b")):
    env = jinja2.Environment()
    vu = {"json": {"data": {"result": resultat}}} if resultat is not None else {"status": -1}
    return bool(env.compile_expression(CONTROLE["until"])(verite_regles=vu, verite_slo=list(objectifs)))


def test_controle_des_groupes_de_sloth():
    assert verdict([{"value": [0, "2"]}])
    assert not verdict([{"value": [0, "1"]}])
    assert not verdict([])
    assert not verdict(None)
