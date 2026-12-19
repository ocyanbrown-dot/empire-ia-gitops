"""Ocyan 18/12 17:42Z : toutes les fonctions de Prometheus, Alertmanager, blackbox et Sloth allumées, sauf celles
éteintes exprès avec une raison écrite (verite_fonctions_eteintes). Inventaire fait sur la doc officielle de chaque
version figée (Prometheus 3.17.0, Alertmanager 0.35.1, blackbox_exporter 0.30.0, Sloth v0.16.0)."""
import os

import yaml

from conftest import RACINE

ROLE = os.path.join(RACINE, "roles", "verite")


def lire(*chemin):
    with open(os.path.join(ROLE, *chemin), encoding="utf-8") as f:
        return f.read()


def defaults():
    return yaml.safe_load(lire("defaults", "main.yml"))


def job(nom):
    """19/12 : les drapeaux de Prometheus et d'Alertmanager vivent dans leurs jobs Nomad (nomad/jobs/verite-*.nomad.hcl)."""
    with open(os.path.join(RACINE, "nomad", "jobs", "verite-%s.nomad.hcl" % nom), encoding="utf-8") as f:
        return f.read()


def test_prometheus_fonctions_allumees():
    cmd = job("prometheus").replace('",\n', '" ').replace('"', "")
    for drapeau in ("concurrent-rule-eval", "memory-snapshot-on-shutdown", "exemplar-storage"):
        assert drapeau in cmd, drapeau
    for option in ("--web.external-url=", "--web.enable-remote-write-receiver", "--web.enable-otlp-receiver",
                   "--config.auto-reload ", "--config.auto-reload-interval="):
        assert option in cmd, option
    conf = lire("templates", "prometheus.yml.j2")
    assert "scrape_native_histograms: true" in conf and "extra_scrape_metrics: true" in conf


def test_alertmanager_fonctions_allumees():
    cmd = job("alertmanager")
    assert "receiver-name-in-metrics" in cmd and "alert-names-in-metrics" in cmd and "group-key-in-metrics" in cmd and "--web.external-url=" in cmd
    assert "inhibit_rules:" in lire("templates", "alertmanager.yml.j2")


def test_blackbox_icmp_vers_le_vps():
    assert "prober: icmp" in lire("templates", "blackbox.yml.j2")
    assert "icmp_maillage" in lire("templates", "prometheus.yml.j2")


def test_sloth_valide_et_interface():
    # 19/12 : l'interface de Sloth (sloth server) est le job Nomad verite-sloth (tests/test_verite_nomad.py).
    taches = lire("tasks", "main.yml")
    assert "validate" in taches and "systemd/user/verite-" not in taches
    assert os.path.exists(os.path.join(RACINE, "nomad", "jobs", "verite-sloth.nomad.hcl"))


def test_configurations_validees_avant_d_etre_posees():
    """Une configuration refusée par promtool ou amtool ne remplace jamais celle qui tourne (validate)."""
    taches = lire("tasks", "main.yml")
    assert "promtool check config %s" in taches and "amtool check-config %s" in taches


def test_fonctions_eteintes_ont_une_raison():
    eteintes = defaults()["verite_fonctions_eteintes"]
    assert eteintes, "liste attendue"
    for f in eteintes:
        assert f.get("module") and f.get("fonction") and len(f.get("raison", "")) > 20, f
