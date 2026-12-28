"""Ocyan 19/12 18:04Z : « Répare!!! je ne veux plus de problème!! [...] Je veux du concret MAINTENANT. » Preuve de
niveau 5 (charte, conditions b, c et d) des fiches 42 (Nomad) et 290 (trois serveurs), écrite dans
docs/SLO_MODULES.json. Rouge sur main : travail « a_poser » (aucun objectif Sloth) et canari « a_poser »."""
import json
import os

import yaml

from conftest import RACINE


def _fiches():
    d = json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))
    return {m["numero"]: m for m in d["modules"]}


def _slo_nomad():
    s = yaml.safe_load(open(os.path.join(RACINE, "slo/nomad.yaml"), encoding="utf-8"))
    return s["service"], {o["name"]: o for o in s["slos"]}


def test_travail_de_42_et_290_est_un_objectif_sloth_qui_existe():
    service, slos = _slo_nomad()
    m = _fiches()
    for n, nom in ((42, "nomad-placement"), (290, "nomad-quorum")):
        assert m[n]["preuve"]["travail"] == {"sloth": [[service, nom]]}
        assert nom in slos


def test_sli_lus_dans_les_mesures_du_chef_de_nomad():
    _, slos = _slo_nomad()
    assert "nomad_nomad_job_summary_queued" in slos["nomad-placement"]["sli"]["raw"]["error_ratio_query"]
    # 290 : signal fiable du quorum (la jauge autopilot clignote à 0 à chaque réélection)
    q = slos["nomad-quorum"]["sli"]["raw"]["error_ratio_query"]
    assert "nomad_raft_appliedIndex" in q and "nomad_nomad_job_summary_running" in q


def test_canari_de_42_est_un_job_nomad_periodique_mesure():
    m = _fiches()
    assert 'parent_id="canari-nomad"' in m[42]["preuve"]["canari"]["promql"]
    job = open(os.path.join(RACINE, "nomad/jobs/canari-nomad.nomad.hcl"), encoding="utf-8").read()
    assert 'job "canari-nomad"' in job and "periodic {" in job and "cpu_hard_limit = true" in job


def test_canari_de_290_lit_le_compte_des_votants_raft():
    m = _fiches()
    assert "a_poser" not in m[290]["preuve"]["canari"]
    assert "nomad_raft_appliedIndex" in m[290]["preuve"]["canari"]["promql"]


def test_gatus_lit_le_slo_nomad():
    d = yaml.safe_load(open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8"))
    assert "nomad" in d["verite_slo"]


def test_116_travail_sloth_et_canari_relance():
    """19/12 19:05Z (socle fondateur d'abord) : fiche 116 (check_restart). Rouge avant : travail « a_poser » et preuves
    lues sur une sonde Gatus canari-nomad-relance qui n'existe pas (DÉCIDÉ pour toujours)."""
    service, slos = _slo_nomad()
    m = _fiches()[116]
    assert m["preuve"]["travail"] == {"sloth": [[service, "nomad-relance"]]} and "nomad-relance" in slos
    assert slos["nomad-relance"]["sli"]["events"]["total_query"].strip().endswith("> 0")
    assert 'exported_job="canari-relance"' in m["preuve"]["canari"]["promql"]
    assert "gatus_results_endpoint_success" not in json.dumps(m["preuve"])
    job = open(os.path.join(RACINE, "nomad/jobs/canari-relance.nomad.hcl"), encoding="utf-8").read()
    assert "check_restart {" in job and 'port     = "sonde"' in job and "cpu_hard_limit = true" in job


def test_228_travail_sloth_et_canari_de_charge():
    """19/12 19:05Z : fiche 228 (Nomad Autoscaler). Rouge avant : travail « a_poser », preuves sur une sonde Gatus
    canari-autoscaler qui n'existe pas, aucun job canari ni bloc scaling."""
    service, slos = _slo_nomad()
    m = _fiches()[228]
    assert m["preuve"]["travail"] == {"sloth": [[service, "nomad-autoscaler-reaction"]]}
    assert "nomad-autoscaler-reaction" in slos
    assert 'exported_job=\\"canari-autoscaler\\"' in json.dumps(m["preuve"]["canari"])
    assert "gatus_results_endpoint_success" not in json.dumps(m["preuve"])
    job = open(os.path.join(RACINE, "nomad/jobs/canari-autoscaler.nomad.hcl"), encoding="utf-8").read()
    assert "scaling {" in job and 'source = "prometheus"' in job and "cpu_hard_limit = true" in job
