"""Disque : les montages d'une allocation Nomad ne sont pas des disques (issue 826).

Le 28/12, 9 alertes DisqueVaManquer visaient l'allocation 11151ff4, disparue depuis 3 h : predict_linear prolongeait ses
séries mortes. Ces montages répètent le disque de la machine, déjà mesuré par « / ».
"""
import pathlib
import re

import jinja2
import pytest
import yaml

ROLE = pathlib.Path(__file__).resolve().parents[1] / "roles/verite"
ALLOC = "/opt/nomad/data/alloc/11151ff4-8f20-fe87-08ee-50ab6b8e3bde/claude-rc/alloc"


def _ecarte(job, mesure, montage):
    machines = yaml.safe_load((ROLE / "defaults/main.yml").read_text(encoding="utf-8"))["verite_machines"]
    texte = (ROLE / "templates/prometheus.yml.j2").read_text(encoding="utf-8")
    bloc = re.search(r"^  - job_name: " + job + r"\n.*?(?=^  - job_name:)", texte, re.M | re.S).group(0)
    env = jinja2.Environment(trim_blocks=True)
    env.filters["regex_escape"] = re.escape
    rendu = env.from_string(bloc).render(verite_machines=machines, nomad_serveur_adresse="100.64.0.2")
    regles = yaml.safe_load(rendu)[0].get("metric_relabel_configs", [])
    valeurs = {"__name__": mesure, "mountpoint": montage}
    return any(r["action"] == "drop" and re.fullmatch(r["regex"], ";".join(valeurs[s] for s in r["source_labels"]))
               for r in regles)


@pytest.mark.parametrize("job", ["node", "nomad-services"])
def test_montages_d_allocation_ecartes(job):
    assert _ecarte(job, "node_filesystem_avail_bytes", ALLOC)
    assert _ecarte(job, "node_filesystem_size_bytes", ALLOC)


@pytest.mark.parametrize("job", ["node", "nomad-services"])
def test_vrais_disques_et_autres_mesures_gardes(job):
    assert not _ecarte(job, "node_filesystem_avail_bytes", "/")
    assert not _ecarte(job, "node_filesystem_avail_bytes", "/mnt/hdd")
    assert not _ecarte(job, "node_cpu_seconds_total", "")
