"""Ocyan 20/12 00:23Z : « Quand je dis tout sur Nomad, c'est tout. Parce que sinon, il peut pas y avoir un équilibre
entre les machines. [...] Convertis [...] l'exporteur prefect en job nomade. »

Rouge sur main : l'exporteur officiel de Prefect tourne en unité systemd utilisateur de la tour (docker run hors de
Nomad, listé dans ci/regles/hors_nomad_a_migrer.txt) et Prometheus le lit à l'adresse fixe 127.0.0.1:9394 : Nomad ne
le voit pas et ne peut pas le placer ailleurs. Vert : un job Nomad sans machine imposée, lu par la découverte de Nomad
sous le même job="prefect" (preuves des fiches 19, 329, 348, 362), l'ancienne unité arrêtée seulement une fois le job
servi.
"""
import os
import re

import yaml

from conftest import RACINE

JOB = "nomad/jobs/prometheus-prefect-exporter.nomad.hcl"


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_job_nomad_sans_machine_imposee():
    assert os.path.isfile(os.path.join(RACINE, JOB)), "pas de job Nomad pour l'exporteur de Prefect"
    job = _texte(JOB)
    service = job[job.index("service {"):job.index("update {")]
    assert re.search(r'name\s*=\s*"prefect"', service) and re.search(r'tags\s*=\s*\["prometheus"\]', service)
    assert "node.unique.name" not in job, "l'exporteur ne doit être attaché à aucune machine"
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true", job)
    assert "http://100.64.0.2:4200/api" in job  # serveur Prefect lu par le maillage, où que Nomad le place
    assert 'METRICS_ADDR    = "${meta.maillage_ip}"' in job


def test_prometheus_lit_l_exporteur_par_la_decouverte_de_nomad():
    conf = _texte("roles/verite/templates/prometheus.yml.j2")
    assert "job_name: prefect\n" not in conf, "cible fixe 127.0.0.1:9394 encore lue"
    assert "verite_prefect_exporteur" not in conf
    assert "job_name: nomad-services" in conf and "{source_labels: [__meta_nomad_service], target_label: job}" in conf


def test_ancienne_unite_retiree_seulement_quand_le_job_sert():
    assert not os.path.exists(os.path.join(RACINE, "roles/prefect_serveur/templates/prometheus-prefect-exporter.service.j2"))
    assert "prometheus-prefect-exporter" not in _texte("ci/regles/hors_nomad_a_migrer.txt")
    taches = yaml.safe_load(_texte("roles/prefect_serveur/tasks/main.yml"))
    arret = [t for t in taches if "ancienne unité de l'exporteur arrêtée" in t.get("name", "")]
    assert arret, "l'ancienne unité de l'exporteur n'est jamais arrêtée"
    quand = " ".join(arret[0]["when"])
    assert "prefect_exporteur_metriques.status" in quand and "prefect_exporter_stream_connected" in quand
    assert not any("prometheus-prefect-exporter.service.j2" in str(t) for t in taches)
