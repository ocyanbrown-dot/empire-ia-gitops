"""Plus aucune relecture complète automatique, sauf en fin de chapitre (issue #697, docs/RAPPELS.md [R-28]).

Ocyan 21/12 : « je veux plus de relecture complète de rien » ; « la relecture complète à la fin d'un chapitre, c'est
normal. Mais c'est la seule longue et complète qui devrait y avoir ». Mesuré avant : une fiche changée dans
docs/SLO_MODULES.json (donc chaque module) rendait les règles des 589 fiches et rejouait tout le test des niveaux dessus
(439 s médiane, 755 s au plus). Rouge sur main, vert sur la tête.
"""
import json
import os
import re
import subprocess

import pytest

from conftest import RACINE


def _git(d, *a):
    return subprocess.run(["git", "-C", str(d), "-c", "user.name=ci", "-c", "user.email=ci@exemple.invalid", *a],
                          check=True, capture_output=True, text=True).stdout.strip()


def _env(tmp_path, touches, **plus):
    t = tmp_path / "touches.txt"
    t.write_text("".join(f + "\n" for f in touches), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("BASE", "COMPLET", "TOUCHES")}
    return dict(env, TOUCHES=str(t), COMPLET="false", **plus)


def _a(cwd, env, *args):
    return subprocess.run(["python3", os.path.join(RACINE, "ci/a_verifier.py"), *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True)


def _plan(cwd, env):
    o = _a(cwd, env, "promtool")
    assert o.returncode == 0, o.stderr
    return {k: v.strip("'").split() if k in ("P_SLOTH", "P_TESTS") else v
            for k, v in (l.split("=", 1) for l in o.stdout.splitlines())}


@pytest.fixture
def depot(tmp_path):
    """Petite copie fixe : 3 fiches (20 et 290 citées par le test des niveaux, 1 non), le vrai gabarit et les vrais tests."""
    d = tmp_path / "depot"
    d.mkdir()
    for f in ("roles/verite/templates", "roles/verite/defaults", "outils/tests_prometheus", "slo"):
        (d / f).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-r", os.path.join(RACINE, f), str(d / f)], check=True)
    (d / "docs").mkdir()
    ms = json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]
    _ecrire(d, [m for m in ms if m["numero"] in (1, 20, 290)])
    _git(d, "init", "-q", "-b", "main")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "base")
    return d


def _ecrire(d, modules):
    (d / "docs/SLO_MODULES.json").write_text(json.dumps({"modules": modules}, ensure_ascii=False), encoding="utf-8")


def _changer(d, numero):
    ms = json.loads((d / "docs/SLO_MODULES.json").read_text(encoding="utf-8"))["modules"]
    assert numero in {m["numero"] for m in ms}
    for m in ms:
        if m["numero"] == numero:
            m["mission"] += " (changée)"
    _ecrire(d, ms)


def test_une_fiche_changee_ne_rend_qu_elle_et_ne_rejoue_pas_le_test_des_niveaux(depot, tmp_path):
    _changer(depot, 1)
    env = _env(tmp_path, ["docs/SLO_MODULES.json"], BASE="HEAD")
    assert _plan(depot, env) == {"P_VERITE": "0", "P_NIVEAUX": "1", "P_SLOTH": [], "P_TESTS": []}
    s = tmp_path / "n.json"
    assert _a(depot, env, "fiches_niveaux", str(s)).returncode == 0
    assert [m["numero"] for m in json.loads(s.read_text(encoding="utf-8"))["modules"]] == [1]


def test_fiche_citee_ou_calcul_change_rejoue_le_test_sur_ses_fiches(depot, tmp_path):
    s = tmp_path / "n.json"
    for touche in ("roles/verite/templates/regles_niveaux.yml.j2", "outils/tests_prometheus/niveaux.yml",
                   "docs/SLO_MODULES.json"):
        if touche.startswith("docs/"):
            _changer(depot, 20)
        env = _env(tmp_path, [touche], BASE="HEAD")
        p = _plan(depot, env)
        assert p["P_NIVEAUX"] == "1" and p["P_TESTS"] == ["outils/tests_prometheus/niveaux.yml"], touche
        _a(depot, env, "fiches_niveaux", str(s))
        assert {m["numero"] for m in json.loads(s.read_text(encoding="utf-8"))["modules"]} == {20, 290}, touche


BARRIERE = ("ci/verifs.sh", "ci/a_verifier.py", ".github/workflows/barrieres.yml")


def test_la_barriere_changee_ne_joue_que_ses_temoins(tmp_path):
    for f in BARRIERE:
        env = _env(tmp_path, [f], BASE="HEAD")
        p = _plan(RACINE, env)
        assert p["P_SLOTH"] == ["slo/eau.yaml"] and p["P_NIVEAUX"] == "0" and len(p["P_TESTS"]) == 1, f
        assert _a(RACINE, env, "cibles", "roles/*/tasks/*.yml", "slo/*.yaml").stdout.split() == [], f
        assert _a(RACINE, env, "roles").stdout.split() == ["falco", "onwatch"], f


def test_regles_py_ne_rejoue_pas_ses_regles_quand_la_barriere_change(tmp_path):
    o = subprocess.run(["python3", "ci/regles/regles.py", "verifier"], cwd=RACINE, capture_output=True, text=True,
                       env=_env(tmp_path, ["ci/a_verifier.py", "ci/regles/regles.py"])).stdout
    assert o.count("sauté") > 30


def test_base_illisible_est_rouge_jamais_tout(tmp_path):
    env = _env(tmp_path, ["docs/SLO_MODULES.json"], BASE="0" * 39 + "1")
    r = _a(RACINE, env, "fiches", str(tmp_path / "f.json"))
    assert r.returncode == 1 and "illisible" in r.stderr
    wf = open(os.path.join(RACINE, ".github/workflows/barrieres.yml"), encoding="utf-8").read()
    assert not re.search(r"\|\| (complet|tous)=true", wf)


def test_liste_absente_en_ci_est_rouge_jamais_tout(tmp_path):
    env = {k: v for k, v in _env(tmp_path, []).items() if k != "TOUCHES"}
    assert _a(RACINE, dict(env, GITHUB_ACTIONS="true"), "doit", "slo/*").returncode not in (0, 3)
    r = subprocess.run(["bash", "ci/verifs.sh", "promtool"], cwd=RACINE, env=dict(env, GITHUB_ACTIONS="true"),
                       capture_output=True, text=True)
    assert r.returncode != 0 and "rien à vérifier" not in r.stdout


def test_variable_partagee_seulement_les_roles_qui_la_citent(tmp_path):
    d = tmp_path / "d"
    for f, t in (("group_vars/all.yml", "version_x: 1\nautre: 1\n"), ("roles/a/tasks/main.yml", "- u: '{{ version_x }}'\n"),
                 ("roles/b/tasks/main.yml", "- u: '{{ autre }}'\n")):
        (d / f).parent.mkdir(parents=True, exist_ok=True)
        (d / f).write_text(t, encoding="utf-8")
    _git(d, "init", "-q", "-b", "main")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "base")
    (d / "group_vars/all.yml").write_text("version_x: 2\nautre: 1\n", encoding="utf-8")
    assert _a(d, _env(tmp_path, ["group_vars/all.yml"], BASE="HEAD"), "roles").stdout.split() == ["a"]


def test_options_off_seulement_celles_du_fichier_change(charger):
    o = charger("outils/options_off.py")
    f = "roles/claude_code_router/defaults/main.yml"
    e = o.entree({f})
    assert {x["source"] for x in e["options_off"]} == {f} and e["dette"] and all(c.startswith(f) for c in e["dette"])
    assert o.entree(set())["options_off"] == [] and o.entree(set())["dette"] == []
    assert len(o.entree()["options_off"]) > len(e["options_off"])


def test_tache_du_scenario_changee_joue_son_lot_et_le_temoin(tmp_path):
    d = tmp_path / "d"
    for f in ("ci", "molecule"):
        subprocess.run(["cp", "-r", os.path.join(RACINE, f), str(d / f)] if d.exists() else
                       ["sh", "-c", 'mkdir -p "$2" && cp -r "$1" "$2/"', "_", os.path.join(RACINE, f), str(d)], check=True)
    _git(d, "init", "-q", "-b", "main")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "base")
    v = d / "molecule/default/verify.yml"
    v.write_text(v.read_text(encoding="utf-8") + "    - name: Preuve de plus\n      ansible.builtin.debug:\n        msg: x\n"
                 "      when: \"'etat' in lots_essai\"\n", encoding="utf-8")
    r = subprocess.run(["bash", "ci/molecule_lots.sh", "fichiers"], cwd=str(d), input="molecule/default/verify.yml\n",
                       capture_output=True, text=True, env=dict(os.environ, BASE="HEAD"))
    assert r.returncode == 0, r.stderr
    assert [x["nom"] for x in json.loads(r.stdout)] == ["etat", "glm"]


def test_chaque_politique_a_un_bon_et_un_fautif():
    for p in sorted(os.listdir(os.path.join(RACINE, "policy"))):
        t = open(os.path.join(RACINE, "policy", p, p + "_test.rego"), encoding="utf-8").read()
        assert re.search(r"(?m)^test_\w+_admise?s? if", t) and re.search(r"(?m)^test_\w+_refuse\w* if", t), p


def test_comportement_inchange_ne_joue_que_les_tests_qui_citent_le_script(charger, tmp_path):
    d = tmp_path / "d"
    for f, t in (("ci/x.py", "A = 1\n"), ("tests/test_x.py", "# ci/x.py\n"), ("tests/test_y.py", "\n")):
        (d / f).parent.mkdir(parents=True, exist_ok=True)
        (d / f).write_text(t, encoding="utf-8")
    _git(d, "init", "-q", "-b", "main")
    _git(d, "add", "-A")
    assert charger("ci/preuve_rouge_vert.py").tests_qui_citent(str(d), ["ci/x.py"]) == ["tests/test_x.py"]
