"""Chantier zéro maison (issue #19) : le CPU de chaque unité systemd, travail de la pièce maison eau_cause.py
(2,69 % du VPS au relevé du 19/12 00:55, la 1re pièce maison du VPS), lu par Prometheus dans Netdata, déjà en marche.

Vérifié dans le code de Netdata le 19/12 (master) : le plugin cgroups crée pour chaque service systemd le contexte
systemd.service.cpu.utilization (unité « percentage », 100 % = 1 cœur, src/collectors/cgroups.plugin/cgroup-charts.c)
avec l'étiquette service_name (cgroup-discovery.c) ; /api/v1/allmetrics?format=prometheus_all_hosts l'expose en
netdata_systemd_service_cpu_utilization_percentage_average{instance="<hôte>"} (src/exporting/prometheus/prometheus.c,
suffixe « _average », étiquettes du graphe recopiées). Le parent de la tour (10.77.0.5:19999) reçoit l'enfant du VPS.
systemd_exporter écarté : unit_cpu_seconds_total décrit mais plus collecté depuis 0.6.0 (#105).

Rouge sur main : ni cible netdata dans Prometheus, ni règle du CPU par unité, ni test promtool.
"""
import os
import re

import jinja2
import yaml

from conftest import RACINE


def _lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def _defauts():
    return yaml.safe_load(_lire("roles", "verite", "defaults", "main.yml"))


def _prometheus():
    d = _defauts()
    env = jinja2.Environment(undefined=jinja2.ChainableUndefined)
    rendu = env.from_string(_lire("roles", "verite", "templates", "prometheus.yml.j2")).render(**d)
    return yaml.safe_load(rendu)


def test_netdata_lu_par_prometheus_sur_le_parent_de_la_tour():
    d = _defauts()
    assert d["verite_netdata_parent"] == "10.77.0.5:19999"
    assert d["verite_netdata_hotes"] == {"srv1928513": "vps", "empire-ia-tour": "tour"}
    job = [j for j in _prometheus()["scrape_configs"] if j["job_name"] == "netdata"]
    assert len(job) == 1
    j = job[0]
    assert j["metrics_path"] == "/api/v1/allmetrics"
    assert j["params"]["format"] == ["prometheus_all_hosts"]
    assert j["static_configs"][0]["targets"] == ["10.77.0.5:19999"]
    garde = [r for r in j["metric_relabel_configs"] if r.get("action") == "keep"]
    assert garde and garde[0]["regex"] == "netdata_systemd_service_cpu_utilization_percentage_average"
    machines = {r["regex"]: r["replacement"] for r in j["metric_relabel_configs"]
                if r.get("target_label") == "machine"}
    assert machines == {"srv1928513": "vps", "empire-ia-tour": "tour"}


def test_regle_du_cpu_par_unite_en_part_de_capacite():
    regles = yaml.safe_load(jinja2.Template(_lire("roles", "verite", "templates", "regles_verite.yml.j2")).render())
    toutes = [r for g in regles["groups"] for r in g["rules"]]
    r = [x for x in toutes if x.get("record") == "unite:cpu:pourcent_capacite"]
    assert len(r) == 1
    expr = re.sub(r"\s+", " ", r[0]["expr"])
    assert "netdata_systemd_service_cpu_utilization_percentage_average" in expr
    assert "by (machine, service_name)" in expr
    assert 'count by (machine) (node_cpu_seconds_total{mode="idle"})' in expr


def test_essai_promtool_du_cpu_par_unite():
    t = yaml.safe_load(_lire("outils", "tests_prometheus", "unites_cpu.yml"))
    assert any("unite:cpu:pourcent_capacite" in str(c) for c in t["tests"])
