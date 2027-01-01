"""Module 585, serveur MCP du projet Prometheus (prometheus/prometheus-mcp), oui d'Ocyan 19/12 16:01Z (« je dis oui aux
deux ») : Hermes lit Prometheus en direct par MCP (écart 2 de son alignement), job Nomad sur le maillage, outils
dangereux éteints, objectif de Sloth sur le CANARI de travail, fiche avec comparaison du marché ([R-25]).
Rouge sur main : job, fiche, branchement de Hermes et sonde absents."""
import json
import os
import re

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def job():
    return lire("nomad", "jobs", "prometheus-mcp.nomad.hcl")


def test_job_nomad():
    t = job()
    assert re.search(r"# renovate: datasource=docker depName=ghcr\.io/tjhop/prometheus-mcp-server\n"
                     r'\s*prometheus_mcp_image = "[0-9.]+@sha256:[0-9a-f]{64}"', t)
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true\s*$", t)
    assert '"--mcp.transport=http"' in t
    # Écoute sur le maillage seulement (panne connue 10), Prometheus local de la tour.
    assert '"--web.listen-address=100.64.0.2:${NOMAD_PORT_mcp}"' in t
    assert '"--prometheus.url=http://127.0.0.1:9095"' in t
    assert re.search(r"static = 8021", t)
    assert 'tags     = ["prometheus"]' in t  # /metrics lu par Prometheus (nomad_sd_configs)
    assert "check {" not in t  # hashicorp/nomad #28813


def test_outils_dangereux_eteints():
    t = job()
    outils = re.findall(r'"--mcp\.tools=([a-z_]+)"', t)
    assert outils, "liste d'outils absente : le défaut « all » chargerait quit"
    for o in ("quit", "snapshot", "delete_series", "clean_tombstones", "all"):
        assert o not in outils, o
    assert "dangerous.enable-tsdb-admin-tools" not in t.split("args = [")[1]
    for o in ("list_rules", "list_alerts", "list_targets", "tsdb_stats"):
        assert o in outils, o


def test_hermes_branche_sans_barre_finale():
    d = yaml.safe_load(lire("roles", "hermes_config", "defaults", "main.yml"))
    url = d["hermes_mcp_http"]["prometheus"]["url"]
    assert url == "http://{{ prometheus_mcp_hote }}:{{ prometheus_mcp_port }}/mcp"  # panne connue 3
    assert d["hermes_mcp_http_sondes"]["prometheus"].endswith("/metrics")
    g = yaml.safe_load(lire("group_vars", "all.yml"))
    assert g["prometheus_mcp_hote"] == "100.64.0.2" and g["prometheus_mcp_port"] == 8021


def test_sonde_gatus_repond():
    t = lire("roles", "gatus_preuves", "templates", "56-modules.yaml.j2")
    i = t.find("- name: prometheus-mcp\n")
    assert i >= 0
    bloc = t[i:i + 400]
    assert "/metrics" in bloc and "prom_mcp_server_ready 1" in bloc


def test_objectif_sloth():
    s = yaml.safe_load(lire("slo", "prometheus-mcp.yaml"))
    assert s["service"] == "prometheus-mcp"
    o = s["slos"][0]
    assert o["name"] == "prometheus-mcp-outils-reussis"
    # Le travail se lit sur le CANARI de travail (battement Gatus), jamais sur les compteurs d'appels globaux : une
    # requête cliente mal formée, rejetée À RAISON par le serveur, ne doit pas compter comme une panne du serveur.
    sli = o["sli"]["raw"]["error_ratio_query"]
    assert 'gatus_results_endpoint_success{name=~"canari-prometheus-mcp"}' in sli
    assert "prom_mcp_tool_calls_failed_total" not in sli
    assert "events" not in o["sli"]
    assert o["alerting"]["page_alert"]["labels"]["severity"] == "page"


def test_fiche_585():
    fiches = {m["numero"]: m for m in json.loads(lire("docs", "SLO_MODULES.json"))["modules"]}
    f = fiches[585]
    assert f["preuve"]["installe"] == {"nomad": "prometheus-mcp"}
    assert f["preuve"]["travail"] == {"sloth": [["prometheus-mcp", "prometheus-mcp-outils-reussis"]]}
    # Canari de travail : battement Gatus canari-prometheus-mcp (vraie requête par le chemin MCP), plus de build_info.
    assert 'name="canari-prometheus-mcp"' in f["preuve"]["canari"]["promql"]
    assert "build_info" not in json.dumps(f["preuve"])
    c = f["comparaison_marche"]
    assert len(c["concurrents"]) >= 2
    assert "16:01Z" in f["decide_par"]
    assert "| 585 |" in lire("docs", "REGISTRE_MODULES.md")
    assert "prometheus/prometheus-mcp" in lire("docs", "fonctionnalites", "prometheus_mcp.md")
