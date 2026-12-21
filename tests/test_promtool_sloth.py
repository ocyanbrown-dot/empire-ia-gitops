"""[R-28] incident 20/12 : promtool regénérait et retestait les 51 SLO dès qu'une PR touchait
roles/verite/defaults/main.yml (477 s sur la PR 647), alors que seule sa valeur sloth_version compte pour Sloth.
Rouge sur main (tout est rendu), vert sur la tête (rien à rendre si sloth_version ne change pas).
"""
import os
import subprocess

from conftest import RACINE


def _plan(tmp_path, base):
    t = tmp_path / "touches.txt"
    t.write_text("roles/verite/defaults/main.yml\n", encoding="utf-8")
    env = dict(os.environ, TOUCHES=str(t), COMPLET="false", BASE=base)
    o = subprocess.run(["python3", "ci/a_verifier.py", "promtool"], cwd=RACINE, env=env, capture_output=True, text=True)
    return dict(l.split("=", 1) for l in o.stdout.strip().splitlines())


def test_liste_de_modules_ne_rend_aucun_slo(tmp_path):
    assert _plan(tmp_path, "HEAD")["P_SLOTH"] == "''"


def test_doute_sur_la_base_rend_un_seul_temoin(tmp_path):
    # 21/12 (issue #697) : version de Sloth changée ou doute = un objectif témoin et son test, plus jamais les 51.
    assert _plan(tmp_path, "base-introuvable")["P_SLOTH"] == "'slo/eau.yaml'"
