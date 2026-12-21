#!/usr/bin/env python3
"""Barrière « preuve rouge puis vert » sur chaque PR (Ocyan 18/12 14:18Z : « je veux des vraies preuves »).

Méthode des skills tdd et diagnosing-bugs de Matt Pocock (mattpocock/skills, .claude/skills) : une PR qui change du
code (scripts .py ou .sh des rôles, d'outils/ ou de ci/) apporte un test pytest sous tests/ qui ÉCHOUE sur la base
(main avant la PR) et PASSE sur la tête. C'est la même preuve que FAIL_TO_PASS de SWE-bench. Sans elle, la PR est
rouge et la fusion automatique ne la prend pas.
Seule exception : une réécriture déclarée « Comportement inchangé » dans le corps de la PR ; alors les tests qui citent
les scripts changés ([R-28] : pas toute la suite, issue #697) doivent passer sur la base ET sur la tête, et la PR ne compte pas comme preuve (le SLI de skills-pocock ne la compte pas).

  preuve_rouge_vert.py pr        dans la CI d'une PR (job « 1. ansible-lint et syntaxe », ci/verifs.sh)
  preuve_rouge_vert.py --tester  canari : joue tests/test_preuve_rouge_vert.py (6 PR fabriquées, dont 3 à refuser)

Une PR acceptée avec preuve laisse l'annotation « preuve rouge-vert » sur son contrôle : c'est ce que le vérificateur
extérieur de skills-pocock lit par l'API de GitHub.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass

PYTEST = "pytest==9.2.0"  # pytest-dev/pytest, version figée
RE_CODE = re.compile(r"^(roles/[^/]+/(files|templates)/.+\.(py|sh)(\.j2)?|outils/.+\.py|ci/.+\.(py|sh))$")
RE_TEST = re.compile(r"^tests/(.+/)?test_[^/]+\.py$")
RE_INCHANGE = re.compile(r"comportement inchang[ée]", re.I)


@dataclass
class Resultat:
    ok: bool
    preuve: bool
    message: str


def git(depot, *args):
    return subprocess.run(["git", "-C", depot, *args], check=True, capture_output=True, text=True).stdout


def pytest(racine, cibles):
    """Code de sortie de pytest : 0 vert, 1 tests en échec, 2 erreur de collecte (module absent), 5 rien collecté."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *cibles],
                       cwd=racine, capture_output=True, text=True, env=env)
    return r.returncode, (r.stdout + r.stderr)[-1500:]


def tests_qui_citent(depot, code):
    """Tests existants qui nomment un des scripts changés."""
    noms = {os.path.basename(f) for f in code}
    out = []
    for f in git(depot, "ls-files", "tests").splitlines():
        if RE_TEST.match(f):
            with open(os.path.join(depot, f), encoding="utf-8") as h:
                texte = h.read()
            if any(n in texte for n in noms):
                out.append(f)
    return out


def evaluer(depot, base, tete, corps=""):
    lignes = git(depot, "diff", "--name-status", "--no-renames", base, tete).splitlines()
    presents = [l.split("\t", 1)[1] for l in lignes if not l.startswith("D")]
    code = [f for f in presents if RE_CODE.match(f)]
    tests = [f for f in presents if RE_TEST.match(f)]
    if not code:
        return Resultat(True, False, "aucun script changé : preuve rouge-vert non exigée")

    with tempfile.TemporaryDirectory() as tmp:
        b = os.path.join(tmp, "base")
        git(depot, "worktree", "add", "-q", "--detach", b, base)
        try:
            # tests/ de la tête copiés sur la base : les tests neufs lisent l'ancien code
            if os.path.isdir(os.path.join(depot, "tests")):
                shutil.copytree(os.path.join(depot, "tests"), os.path.join(b, "tests"), dirs_exist_ok=True)
            if not tests:
                if not RE_INCHANGE.search(corps or ""):
                    return Resultat(False, False,
                                    "aucun test sous tests/ pour ce changement de code (" + ", ".join(code[:5]) +
                                    "). Écris d'abord un test pytest tests/test_*.py qui échoue sur main, puis le "
                                    "correctif (skills tdd et diagnosing-bugs). Réécriture sans effet : écrire "
                                    "« Comportement inchangé » dans le corps de la PR.")
                cites = tests_qui_citent(depot, code)
                if not cites:
                    return Resultat(True, False, "comportement inchangé déclaré, mais AUCUN test ne cite " +
                                    ", ".join(code[:5]) + " : rien ne le vérifie ici")
                rb, sb = pytest(b, cites)
                rt, st = pytest(depot, cites)
                if rb in (0, 5) and rt in (0, 5):
                    return Resultat(True, False, "comportement inchangé déclaré : %d fichier(s) de tests qui citent ces "
                                    "scripts, verts sur la base et la tête" % len(cites))
                return Resultat(False, False, "comportement inchangé déclaré, mais les tests ne sont pas verts "
                                              f"partout (base {rb}, tête {rt}) :\n{sb}\n{st}")
            rb, sb = pytest(b, tests)
        finally:
            git(depot, "worktree", "remove", "--force", b)
    if rb not in (1, 2):
        return Resultat(False, False, f"pas rouge sur la base : les tests {', '.join(tests)} doivent échouer sur main "
                                      f"avant la PR ; ils donnent {rb} : ils ne prouvent pas que le défaut existait.\n{sb}")
    rt, st = pytest(depot, tests)
    if rt != 0:
        return Resultat(False, False, f"pas vert sur la tête : les tests {', '.join(tests)} échouent encore ; code {rt}.\n{st}")
    return Resultat(True, True, f"preuve rouge-vert : {', '.join(tests)} rouge sur la base {base[:9]}, "
                                f"vert sur la tête {tete[:9]}")


def assurer_pytest():
    try:
        import pytest as _  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", PYTEST], check=True)


def main(argv):
    racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if argv[1:] == ["--tester"]:
        assurer_pytest()
        rc, sortie = pytest(racine, ["tests/test_preuve_rouge_vert.py"])
        print(sortie)
        if rc != 0:
            print("::error title=preuve rouge-vert::le canari de la barrière échoue (tests/test_preuve_rouge_vert.py)")
            return 1
        print("PREUVE_ROUGE_VERT_OK")
        return 0
    if argv[1:] != ["pr"]:
        print("usage : preuve_rouge_vert.py pr|--tester", file=sys.stderr)
        return 2
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        print("pas une PR : preuve rouge-vert non jouée")
        return 0
    evt = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
    pr = evt["pull_request"]
    if pr["user"]["login"] == "renovate[bot]":
        print("PR de Renovate : versions seulement, preuve non exigée")
        return 0
    assurer_pytest()
    # Le CI teste le commit de fusion ; son 1er parent est main au moment du test (la base).
    subprocess.run(["git", "-C", racine, "fetch", "-q", "--deepen=1", "origin"], check=False)
    tete = git(racine, "rev-parse", "HEAD").strip()
    base = git(racine, "rev-parse", "HEAD^1").strip()
    r = evaluer(racine, base, tete, pr.get("body") or "")
    print(r.message)
    if not r.ok:
        print("::error title=preuve rouge-vert::" + r.message.splitlines()[0])
        return 1
    if r.preuve:
        print("::notice title=preuve rouge-vert::" + r.message)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
