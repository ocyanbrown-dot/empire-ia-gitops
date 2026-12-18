"""Barrière « preuve rouge puis vert » (Ocyan 18/12 14:18Z, skills tdd et diagnosing-bugs de Matt Pocock).

Chaque cas fabrique un vrai petit dépôt git (base + tête) et joue la barrière dessus, de bout en bout.
"""
import os
import subprocess
import textwrap

import pytest

FONCTION_BUGGEE = "def double(x):\n    return x + x + 1\n"
FONCTION_REPAREE = "def double(x):\n    return x + x\n"
TEST_ROUGE_VERT = textwrap.dedent('''
    def test_double(charger):
        assert charger("roles/demo/files/calcul.py").double(2) == 4
''')
TEST_TOUJOURS_VERT = textwrap.dedent('''
    def test_existe(charger):
        assert charger("roles/demo/files/calcul.py").double is not None
''')


def git(depot, *args):
    return subprocess.run(["git", "-C", depot, *args], check=True, capture_output=True, text=True).stdout.strip()


def ecrire(depot, chemin, texte):
    p = os.path.join(depot, chemin)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(texte)


@pytest.fixture
def depot(tmp_path):
    d = str(tmp_path / "depot")
    os.makedirs(d)
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "ci@exemple.invalid")
    git(d, "config", "user.name", "ci")
    racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ecrire(d, "tests/conftest.py", open(os.path.join(racine, "tests/conftest.py"), encoding="utf-8").read())
    ecrire(d, "roles/demo/files/calcul.py", FONCTION_BUGGEE)
    ecrire(d, "docs/LISEZ.md", "avant\n")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "base")
    return d


def tete(depot, fichiers):
    base = git(depot, "rev-parse", "HEAD")
    for chemin, texte in fichiers.items():
        ecrire(depot, chemin, texte)
    git(depot, "add", "-A")
    git(depot, "commit", "-qm", "tete")
    return base, git(depot, "rev-parse", "HEAD")


def test_correctif_sans_test_refuse(charger, depot):
    prv = charger("ci/preuve_rouge_vert.py")
    base, t = tete(depot, {"roles/demo/files/calcul.py": FONCTION_REPAREE})
    r = prv.evaluer(depot, base, t, corps="")
    assert not r.ok and "aucun test" in r.message


def test_test_deja_vert_sur_la_base_refuse(charger, depot):
    prv = charger("ci/preuve_rouge_vert.py")
    base, t = tete(depot, {"roles/demo/files/calcul.py": FONCTION_REPAREE, "tests/test_calcul.py": TEST_TOUJOURS_VERT})
    r = prv.evaluer(depot, base, t, corps="")
    assert not r.ok and "rouge sur la base" in r.message


def test_test_rouge_puis_vert_accepte(charger, depot):
    prv = charger("ci/preuve_rouge_vert.py")
    base, t = tete(depot, {"roles/demo/files/calcul.py": FONCTION_REPAREE, "tests/test_calcul.py": TEST_ROUGE_VERT})
    r = prv.evaluer(depot, base, t, corps="")
    assert r.ok and r.preuve, r.message


def test_correctif_qui_ne_repare_pas_refuse(charger, depot):
    prv = charger("ci/preuve_rouge_vert.py")
    base, t = tete(depot, {"roles/demo/files/calcul.py": FONCTION_BUGGEE + "# rien\n",
                           "tests/test_calcul.py": TEST_ROUGE_VERT})
    r = prv.evaluer(depot, base, t, corps="")
    assert not r.ok and "vert sur la tête" in r.message


def test_docs_seulement_accepte_sans_preuve(charger, depot):
    prv = charger("ci/preuve_rouge_vert.py")
    base, t = tete(depot, {"docs/LISEZ.md": "après\n"})
    r = prv.evaluer(depot, base, t, corps="")
    assert r.ok and not r.preuve


def test_comportement_inchange_declare_accepte_sans_preuve(charger, depot):
    prv = charger("ci/preuve_rouge_vert.py")
    ecrire(depot, "tests/test_calcul.py", TEST_TOUJOURS_VERT)
    git(depot, "add", "-A")
    git(depot, "commit", "-qm", "test existant")
    base, t = tete(depot, {"roles/demo/files/calcul.py": FONCTION_BUGGEE.replace("x + x + 1", "1 + x + x")})
    r = prv.evaluer(depot, base, t, corps="Comportement inchangé : réécriture sans effet.")
    assert r.ok and not r.preuve, r.message
