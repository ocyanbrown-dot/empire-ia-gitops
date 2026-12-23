"""node_exporter de la tour et du VPS : une seule collecte par intervalle (issue 730).

Le 23/12, Prometheus lisait ces deux machines par le job node et par la découverte Nomad (nomad-services). Sur la tour,
node_exporter tenait 91 à 109 MHz pour une part dure de 100 (alerte TacheNomadAuBoutDeSaPart).
"""
import pathlib
import re

import jinja2
import yaml

ROLE = pathlib.Path(__file__).resolve().parents[1] / "roles/verite"


def _ecarte(service, adresse):
    machines = yaml.safe_load((ROLE / "defaults/main.yml").read_text(encoding="utf-8"))["verite_machines"]
    texte = (ROLE / "templates/prometheus.yml.j2").read_text(encoding="utf-8")
    bloc = re.search(r"^  - job_name: nomad-services\n.*?(?=^  - job_name:)", texte, re.M | re.S).group(0)
    env = jinja2.Environment()
    env.filters["regex_escape"] = re.escape
    rendu = env.from_string(bloc).render(verite_machines=machines, nomad_serveur_adresse="100.64.0.2")
    regles = [r for r in yaml.safe_load(rendu)[0]["relabel_configs"] if r.get("action") == "drop"]
    valeurs = {"__meta_nomad_service": service, "__address__": adresse}
    return any(re.fullmatch(r["regex"], ";".join(valeurs[s] for s in r["source_labels"])) for r in regles)


def test_machines_du_job_node_lues_une_seule_fois():
    assert _ecarte("node-exporter", "100.64.0.1:9100")
    assert _ecarte("node-exporter", "100.64.0.2:9100")


def test_portables_et_autres_services_toujours_decouverts():
    assert not _ecarte("node-exporter", "100.64.0.4:9100")
    assert not _ecarte("cadvisor", "100.64.0.2:9100")
