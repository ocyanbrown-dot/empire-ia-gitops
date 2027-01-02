"""Canaris de bout en bout des modules 334 (2e vérification de Gatus) et 585 (serveur MCP de Prometheus), charte niveau 5
condition d (issue #238). 585 : le canari de travail est un battement Gatus (canari-prometheus-mcp) poussé par une VRAIE
requête PromQL passée par le chemin MCP du serveur, comme les frères événementiels — plus les compteurs d'appels globaux
(qui comptaient les requêtes clientes mal formées rejetées à raison comme des pannes du serveur)."""
import json
import os

from conftest import RACINE


def _fiches():
    return {m["numero"]: m for m in json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]}


def test_334_canari_battement_jamais_pointe():
    c = _fiches()[334]["preuve"]["canari"]
    assert "a_poser" not in c
    assert 'name="preuve-canari",success="false"' in c["promql"]
    gatus = open(os.path.join(RACINE, "roles/gatus_preuves/templates/50-lot9b.yaml.j2"), encoding="utf-8").read()
    ligne = [l for l in gatus.splitlines() if "name: preuve-canari," in l]
    assert ligne and "heartbeat: {interval: 30m}" in ligne[0] and "alerts" not in ligne[0]


def test_585_canari_vraie_requete_et_battement():
    c = _fiches()[585]["preuve"]["canari"]
    assert "a_poser" not in c
    # Canari de travail : battement Gatus canari-prometheus-mcp (même mécanisme que les frères), plus de compteur build_info.
    assert 'gatus_results_endpoint_success{name="canari-prometheus-mcp"}' in c["promql"]
    assert "build_info" not in c["promql"]
    job = open(os.path.join(RACINE, "nomad/jobs/prometheus-mcp-canari.nomad.hcl"), encoding="utf-8").read()
    # Une VRAIE requête PromQL (count(up)) passée par le chemin MCP du serveur, poussée par la sonde Python raw_exec.
    assert "http://100.64.0.2:8021/mcp" in job
    assert "prometheus_mcp_canari.py" in job
    assert "count(up)" in job
    assert 'driver = "raw_exec"' in job
    assert "build_info" not in job
    # Endpoint Gatus du battement déclaré (dead-man).
    modules = open(os.path.join(RACINE, "roles/gatus_preuves/templates/56-modules.yaml.j2"), encoding="utf-8").read()
    assert "name: canari-prometheus-mcp," in modules
