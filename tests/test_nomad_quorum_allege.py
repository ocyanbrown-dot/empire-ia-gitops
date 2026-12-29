"""L'objectif nomad-quorum lit la présence d'un chef sur un seul job. Issue #836 : il comptait les résumés de tous les
jobs, minute par minute, sur chaque fenêtre ; c'était le groupe de règles le plus lent de Prometheus.
Rouge sur main : le résumé des jobs est lu sans filtre."""
import os

import yaml

from conftest import RACINE


def test_chef_lu_sur_un_seul_job_qui_existe():
    with open(os.path.join(RACINE, "slo", "nomad.yaml"), encoding="utf-8") as f:
        slos = {o["name"]: o for o in yaml.safe_load(f)["slos"]}
    q = slos["nomad-quorum"]["sli"]["raw"]["error_ratio_query"]
    assert 'nomad_nomad_job_summary_running{exported_job="verite-prometheus"}' in q
    with open(os.path.join(RACINE, "nomad", "jobs", "verite-prometheus.nomad.hcl"), encoding="utf-8") as f:
        assert 'job "verite-prometheus"' in f.read()
