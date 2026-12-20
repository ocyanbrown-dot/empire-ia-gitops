"""Chaque module se revérifie lui-même, une seule fois (Ocyan 20/12 18:39Z, docs/RAPPELS.md [R-28]).

« Je veux plus de module qui revérifie l'intégralité à chaque fois. À partir de maintenant, le module se revérifie
lui-même une seule fois et c'est terminé. » Avant : Conftest repassait tout le registre et toutes les tâches, regles.py
jouait ses 47 tests, promtool rendait et testait toutes les règles, Molecule rejouait tous les lots à chaque fusion sur
main, lychee vérifiait les liens de tous les rôles. Rouge sur main (ci/a_verifier.py n'existe pas, ces outils
travaillent sur tout), vert sur la tête.
"""
import json
import os
import subprocess

import yaml

from conftest import RACINE

WF = os.path.join(RACINE, ".github/workflows/barrieres.yml")


def _a(tmp_path, fichiers, *args, complet="false", base=""):
    t = tmp_path / "touches.txt"
    t.write_text("".join(f + "\n" for f in fichiers), encoding="utf-8")
    env = dict(os.environ, TOUCHES=str(t), COMPLET=complet, BASE=base)
    return subprocess.run(["python3", "ci/a_verifier.py", *args], cwd=RACINE, env=env, capture_output=True, text=True)


def test_un_role_ne_declenche_ni_registre_ni_slo(tmp_path):
    assert _a(tmp_path, ["roles/nomad/tasks/main.yml"], "doit", "docs/SLO_MODULES.json", "policy/registre/*").returncode == 1
    assert _a(tmp_path, ["roles/nomad/tasks/main.yml"], "cibles", "slo/*.yaml", "--", "policy/slo/*").stdout.strip() == ""
    o = _a(tmp_path, ["roles/nomad/tasks/main.yml"], "cibles", "roles/*/tasks/*.yml", "site.yml", "--", "policy/eau/*")
    assert o.stdout.split() == ["roles/nomad/tasks/main.yml"]


def test_politique_changee_toutes_ses_cibles(tmp_path):
    o = _a(tmp_path, ["policy/slo/x.rego"], "cibles", "slo/*.yaml", "--", "policy/slo/*").stdout.split()
    assert len(o) > 20 and "slo/eau.yaml" in o


def test_grosse_verification_et_barriere_rejouent_tout(tmp_path):
    for fichiers, complet in ((["README.md"], "true"), (["ci/verifs.sh"], "false"), (["ci/a_verifier.py"], "false")):
        assert _a(tmp_path, fichiers, "doit", "policy/registre/*", complet=complet).returncode == 0


def test_seulement_les_fiches_changees(tmp_path):
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=RACINE, capture_output=True, text=True).stdout.strip()
    sortie = tmp_path / "f.json"
    _a(tmp_path, ["docs/SLO_MODULES.json"], "fiches", str(sortie), base=base)
    assert json.loads(sortie.read_text(encoding="utf-8"))["modules"] == []  # rien n'a changé depuis HEAD


def test_promtool_seulement_l_objectif_change_et_son_test(tmp_path):
    o = _a(tmp_path, ["slo/eau.yaml"], "promtool").stdout
    plan = dict(l.split("=", 1) for l in o.splitlines())
    assert plan["P_SLOTH"] == "'slo/eau.yaml'" and plan["P_NIVEAUX"] == "0"
    assert plan["P_TESTS"] == "'outils/tests_prometheus/sloth_eau.yml'" and plan["P_VERITE"] == "1"
    rien = dict(l.split("=", 1) for l in _a(tmp_path, ["roles/nomad/tasks/main.yml"], "promtool").stdout.splitlines())
    assert rien == {"P_VERITE": "0", "P_NIVEAUX": "0", "P_SLOTH": "''", "P_TESTS": "''"}


def test_regles_py_saute_les_tests_dont_rien_n_a_change(tmp_path):
    t = tmp_path / "t.txt"
    t.write_text("roles/nomad/defaults/main.yml\n", encoding="utf-8")
    o = subprocess.run(["python3", "ci/regles/regles.py", "verifier"], cwd=RACINE, capture_output=True, text=True,
                       env=dict(os.environ, TOUCHES=str(t), COMPLET="false")).stdout
    assert o.count("sauté") > 20 and "nomad_reserve" in o and "nomad_reserve                sauté" not in o


def test_liens_et_maillage_sur_les_fichiers_touches():
    env = dict(os.environ, LIENS_ROLES="nomad")
    peu = subprocess.run(["python3", "outils/liens_roles.py"], cwd=RACINE, env=env, capture_output=True, text=True)
    tous = subprocess.run(["python3", "outils/liens_roles.py"], cwd=RACINE, capture_output=True, text=True)
    assert len(peu.stdout.split()) < len(tous.stdout.split())
    o = subprocess.run(["python3", "ci/maillage_adresses.py", "--sortie", os.devnull, "site.yml"], cwd=RACINE,
                       capture_output=True, text=True).stdout
    assert o.startswith("ADRESSES") and int(o.split()[1]) < 50


def test_verifs_sh_ne_repasse_plus_tout():
    v = open(os.path.join(RACINE, "ci/verifs.sh"), encoding="utf-8").read()
    for avant in ("--policy policy/eau roles/*/tasks/*.yml", "--policy policy/slo slo/*.yaml",
                  "--policy policy/registre docs/SLO_MODULES.json", "promtool\" test rules outils/tests_prometheus/*.yml"):
        assert avant not in v


def test_molecule_sur_main_seulement_les_lots_touches():
    wf = yaml.safe_load(open(WF, encoding="utf-8"))
    run = wf["jobs"]["lots"]["steps"][-1]["run"]
    assert "COMPLET_DEMANDE" in run and "chapitre" in run and "fichiers <" in run
    assert 'if [ "${{ github.event_name }}" = pull_request ]' not in run
    assert "skipped" in wf["jobs"]["valide"]["if"]
    assert wf["jobs"]["lint"]["name"] == "1. ansible-lint et syntaxe"
