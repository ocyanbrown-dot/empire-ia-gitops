"""19/12 19:00Z (etat/nomad_lecture.txt) : « nomad server members » montre 3 serveurs vivants, chef = portable_linux
(Ubuntu WSL2 du portable, port HTTP 4656). Prometheus ne lit Nomad que sur le port 4646 de chaque machine : l'agent de
portable_linux n'est pas lu, donc les mesures que seul le chef publie (nomad_nomad_autopilot_*,
nomad_nomad_job_summary_*, nomad_raft_peers) manquent, et la sonde Gatus slo-nomad est rouge à 19:05Z.
Rouge sur main : aucune cible du job nomad sur le port de portable_linux."""
import os

import jinja2
import yaml

from conftest import RACINE


def _rendu():
    d = yaml.safe_load(open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8"))
    hv = yaml.safe_load(open(os.path.join(RACINE, "host_vars/portable_linux.yml"), encoding="utf-8"))
    env = jinja2.Environment(undefined=jinja2.ChainableUndefined)
    env.filters["regex_replace"] = lambda s, a, b: __import__("re").sub(a, b, s)
    env.filters["combine"] = lambda a, b: {**a, **b}
    ctx = {"hostvars": {"portable_linux": hv}}
    ctx["verite_nomad_agents_ports_propres"] = {
        k: env.from_string(v).render(**ctx) for k, v in (d.get("verite_nomad_agents_ports_propres") or {}).items()}
    for k in ("verite_machines", "verite_machines_windows", "verite_nomad_port"):
        ctx[k] = d[k]
    texte = open(os.path.join(RACINE, "roles/verite/templates/prometheus.yml.j2"), encoding="utf-8").read()
    bloc = texte.split("  - job_name: nomad\n", 1)[1].split("  - job_name:", 1)[0]
    return env.from_string(bloc).render(**ctx)


def test_prometheus_lit_l_agent_nomad_de_portable_linux():
    hv = yaml.safe_load(open(os.path.join(RACINE, "host_vars/portable_linux.yml"), encoding="utf-8"))
    cible = "%s:%s" % (hv["maillage_ip"], hv["nomad_port_http"])
    rendu = _rendu()
    assert cible in rendu and 'machine: "portable_linux"' in rendu
    assert "100.64.0.3:4646" in rendu  # l'agent Windows reste lu
