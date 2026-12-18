"""Eau, point 3 (coordination 18/12 17:19Z) : le CPU du portable doit être dans Prometheus de la tour, vérificateur
indépendant. windows_exporter du portable s'ouvre aussi à la tour (maillage) et Prometheus le lit (job windows)."""
import os

import yaml

from conftest import RACINE


def test_prometheus_lit_le_portable():
    d = yaml.safe_load(open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8"))
    assert d["verite_machines_windows"] == {"portable": "100.64.0.3:9182"}
    conf = open(os.path.join(RACINE, "roles/verite/templates/prometheus.yml.j2"), encoding="utf-8").read()
    assert "job_name: windows" in conf and "verite_machines_windows" in conf


def test_pare_feu_du_portable_ouvert_a_la_tour():
    d = yaml.safe_load(open(os.path.join(RACINE, "roles/portable_windows/defaults/main.yml"), encoding="utf-8"))
    assert d["windows_exporter_prometheus"] == "100.64.0.2"
    taches = open(os.path.join(RACINE, "roles/portable_windows/tasks/main.yml"), encoding="utf-8").read()
    assert "community.windows.win_firewall_rule" in taches and "windows_exporter_prometheus" in taches
