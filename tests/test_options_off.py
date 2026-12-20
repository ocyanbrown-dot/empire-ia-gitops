"""Module 158, Conftest en PROBATION EN SERVICE : options éteintes sans décision d'Ocyan refusées en CI.

Ocyan 16/12 21:45 « Je veux tout en service avec toutes les fonctionnalités en service », précisé 19/12 19:28 (heure de
Toronto) « tout est activé sauf les fonctionnalités que j'ai vraiment dit qu'on gardait à off ». Cliquet choisi par
Ocyan le 19/12 : les OFF trouvés à la pose sont dans policy/options/dette_off.yaml, liste qui ne peut que rétrécir.
Rouge sur main : outils/options_off.py, policy/options et le canari canari-conftest n'existent pas ; la fiche 158 n'a pas
de preuve travail (objectif de Sloth) ni de preuve canari.
"""
import json
import os
import shutil
import subprocess

import pytest

from conftest import RACINE


def _lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def test_decide_off_tire_de_la_colonne(charger):
    o = charger("outils/options_off.py")
    decide = o.colonne(_lire("docs/REGISTRE_MODULES.md"))
    assert "anti-robot" in decide["278"]  # exemple connu d'Ocyan : Scrapling, mode anti-robot OFF
    assert _lire("policy/options/decide_off.yaml") == o.yaml_decide(decide)


def test_option_off_non_decidee_refusee_sauf_dette(charger):
    o = charger("outils/options_off.py")
    decide = {"278": "mode anti-robot (`stealth`) éteint"}
    assert o.decidee({"ligne": "278", "noms": ["stealth"]}, decide)
    assert not o.decidee({"ligne": "278", "noms": ["proxy"]}, decide)
    assert not o.decidee({"ligne": "171", "noms": ["ccr_actif"]}, decide)
    e = o.entree()
    non = {x["cle"] for x in e["options_off"] if not o.decidee(x, e["decide_off"])}
    assert set(e["dette"]) == non  # toute OFF non décidée est dans la dette, et la dette n'a rien de périmé
    assert "roles/claude_code_router/defaults/main.yml:ccr_actif" in non


def test_cliquet_ne_fait_que_retrecir(charger):
    o = charger("outils/options_off.py")
    base = o.yaml_dette(["a:x", "b:y"])
    assert o.cliquet(o.yaml_dette(["a:x"]), base) == []
    assert o.cliquet(o.yaml_dette(["a:x", "c:z"]), base) == ["c:z"]


@pytest.mark.skipif(not shutil.which("conftest"), reason="conftest absent (la CI le lance dans ci/verifs.sh)")
def test_conftest_refuse_le_temoin(charger, tmp_path):
    o = charger("outils/options_off.py")
    t = tmp_path / "t.json"
    o.main(["--temoin", str(t)])
    r = subprocess.run(["conftest", "test", "--no-color", "--policy", os.path.join(RACINE, "policy/options"), str(t)],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "sans décision d'Ocyan" in r.stdout


def test_regle_et_canari_branches():
    v = _lire("ci/verifs.sh")
    assert '"$d/conftest" test --policy policy/options "$d/options.json"' in v
    assert "options_off.py --cliquet" in v and "options_off.py --verifier" in v
    job = _lire("nomad/jobs/canari-conftest.nomad.hcl")
    assert "openpolicyagent/conftest:" in job and "modules_conftest-temoin" in job
    assert "policy/options" in job and "policy/registre" in job and "sans décision d'Ocyan" in job
    gatus = _lire("roles/gatus_preuves/templates/56-modules.yaml.j2")
    assert "name: conftest-temoin, group: modules" in gatus and "heartbeat: {interval: 7h}" in gatus


def test_fiche_158_preuves_travail_et_canari():
    f = [m for m in json.loads(_lire("docs/SLO_MODULES.json"))["modules"] if m["numero"] == 158][0]
    assert f["preuve"]["travail"] == {"sloth": [["conftest", "conftest-travail"]]}
    assert 'name="conftest-temoin"' in f["preuve"]["canari"]["promql"]
    assert "service: conftest" in _lire("slo/conftest.yaml") and "conftest-travail" in _lire("slo/conftest.yaml")
