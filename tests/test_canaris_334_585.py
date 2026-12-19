"""Canaris de bout en bout des modules 334 (2e vérification de Gatus) et 585 (serveur MCP de Prometheus), charte niveau 5
condition d (issue #238, liste « manque_niveau5 » du 19/12 18:05Z : canari seul manquant). Rouge sur main : les deux
fiches portent « a_poser » au lieu d'une preuve canari lue par Prometheus."""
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


def test_585_canari_appel_build_info():
    c = _fiches()[585]["preuve"]["canari"]
    assert "a_poser" not in c
    assert 'tool_name="build_info"' in c["promql"]
    job = open(os.path.join(RACINE, "nomad/jobs/prometheus-mcp-canari.nomad.hcl"), encoding="utf-8").read()
    assert '"--tool-name", "build_info"' in job and "http://100.64.0.2:8021/mcp" in job
    assert 'crons            = ["*/10 * * * *"]' in job
