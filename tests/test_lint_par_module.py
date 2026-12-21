"""Chaque module se vérifie lui-même (Ocyan 20/12 17:45Z, issue #668).

« Maintenant, chaque module fait sa propre vérification et c'est tout. Aucune grosse vérification, sauf à la fin
d'un gros chapitre. » Le job « 1. ansible-lint et syntaxe » ne joue que les vérifications des fichiers changés ;
le contrôle complet reste sur workflow_dispatch (case « complet ») et sur une PR étiquetée « chapitre ».

Le test joue le vrai script de l'étape « Vérifications à jouer » de .github/workflows/barrieres.yml sur des listes
de fichiers fabriquées. Rouge sur main (l'étape n'existe pas), vert sur la tête.
"""
import os
import subprocess

import yaml

from conftest import RACINE

WF = os.path.join(RACINE, ".github/workflows/barrieres.yml")


def _wf():
    return yaml.safe_load(open(WF, encoding="utf-8"))


def _etape(nom):
    for e in _wf()["jobs"]["lint"]["steps"]:
        if e.get("name", "").startswith(nom):
            return e
    raise AssertionError("étape absente du job lint : " + nom)


def _jouer(tmp_path, fichiers, complet="false"):
    touches = tmp_path / "touches.txt"
    touches.write_text("".join(f + "\n" for f in fichiers), encoding="utf-8")
    sortie = tmp_path / "sortie.txt"
    sortie.write_text("", encoding="utf-8")
    env = dict(os.environ, TOUCHES=str(touches), COMPLET=complet, BASE="HEAD", GITHUB_OUTPUT=str(sortie),
               GITHUB_STEP_SUMMARY=os.devnull)
    subprocess.run(["bash", "-c", _etape("Vérifications à jouer")["run"]], cwd=RACINE, env=env, check=True)
    return dict(l.split("=", 1) for l in sortie.read_text(encoding="utf-8").splitlines())


def test_nom_du_job_inchange():
    # Vérification exigée par la protection de main : le nom ne bouge pas.
    assert _wf()["jobs"]["lint"]["name"] == "1. ansible-lint et syntaxe"


def test_rien_d_ansible_rien_de_lourd(tmp_path):
    o = _jouer(tmp_path, ["docs/RAPPELS.md"])
    assert o == {"ansible": "false", "syntaxe": "false", "promtool": "false", "budget": "false", "liens": "false",
                 "roles_liens": "", "lint": "rien", "cibles": "", "echantillons": "false", "barriere": "false"}


def test_un_role_touche_seulement_ce_role(tmp_path):
    o = _jouer(tmp_path, ["roles/nomad/tasks/main.yml", "roles/nomad/defaults/main.yml"])
    assert o["ansible"] == "true" and o["liens"] == "true"
    assert o["promtool"] == "false" and o["budget"] == "false"
    assert o["lint"] == "cibles" and o["cibles"] == "roles/nomad"
    assert o["syntaxe"] == "false" and o["roles_liens"] == "nomad"


def test_promtool_seulement_pour_ses_regles(tmp_path):
    assert _jouer(tmp_path, ["docs/SLO_MODULES.json"])["promtool"] == "true"
    assert _jouer(tmp_path, ["roles/verite/templates/regles_niveaux.yml.j2"])["promtool"] == "true"
    assert _jouer(tmp_path, ["slo/eau.yaml"])["promtool"] == "true"


def test_budget_seulement_pour_bascule_glm(tmp_path):
    assert _jouer(tmp_path, ["roles/bascule_glm/defaults/main.yml"])["budget"] == "true"
    assert _jouer(tmp_path, ["roles/nomad/defaults/main.yml"])["budget"] == "false"


def test_fichier_supprime_pas_dans_les_cibles(tmp_path):
    o = _jouer(tmp_path, ["roles/role_qui_n_existe_plus/tasks/main.yml"])
    assert o["ansible"] == "true" and o["lint"] == "rien" and o["cibles"] == ""


def test_grosse_verification_sur_demande(tmp_path):
    o = _jouer(tmp_path, ["docs/RAPPELS.md"], complet="true")
    assert o["lint"] == "tout"
    assert all(o[k] == "true" for k in ("ansible", "promtool", "budget", "liens"))


def test_changer_la_barriere_ne_relit_pas_le_depot(tmp_path):
    # Ocyan 21/12 (issue #697) : « je veux plus de relecture complète de rien ».
    for f in (".github/workflows/barrieres.yml", ".ansible-lint", "requirements.yml", "ansible.cfg", "ci/verifs.sh",
              "ci/a_verifier.py", "policy/slo/charte.rego", "outils/liens_roles.py"):
        o = _jouer(tmp_path, [f])
        assert o["lint"] == "rien" and o["syntaxe"] == "false" and "*" not in o["roles_liens"], f
        assert o["echantillons"] == ("false" if f.startswith("outils/") else "true"), f


def test_declencheurs_complets():
    wf = _wf()
    on = wf.get("on", wf.get(True))
    assert on["workflow_dispatch"]["inputs"]["complet"]["type"] == "boolean"
    run = _etape("Fichiers touchés")["run"]
    assert "chapitre" in run
    # La relance sur main après une fusion automatique ne rejoue pas tout.
    fusion = open(os.path.join(RACINE, ".github/workflows/fusion_auto.yml"), encoding="utf-8").read()
    assert "inputs[complet]=false" in fusion
