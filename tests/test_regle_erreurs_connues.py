"""[R-15] (Ocyan 18/12 21:21Z) : les pannes connues d'un module sont lues avant de l'installer. Le test statique
erreurs_connues de ci/regles/regles.py existe, passe sur le dépôt, refuse un nouveau rôle sans son fichier
docs/erreurs_connues/<rôle>.md, et refuse un plan ou des rappels qui ne disent plus la méthode.
Rouge sur main : ni le test, ni le modèle, ni le rappel n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "ci", "roles"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def test_erreurs_connues(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "erreurs_connues" in regles.TESTS
    assert regles.TESTS["erreurs_connues"](RACINE) == []

    copie = _copie(tmp_path / "a")
    (copie / "roles/role_neuf/tasks").mkdir(parents=True)
    (copie / "roles/role_neuf/tasks/main.yml").write_text("- name: rien\n  ansible.builtin.debug:\n", encoding="utf-8")
    assert any("role_neuf" in x for x in regles.TESTS["erreurs_connues"](str(copie)))
    (copie / "docs/erreurs_connues/role_neuf.md").write_text("# Erreurs connues : role_neuf\n", encoding="utf-8")
    assert regles.TESTS["erreurs_connues"](str(copie)) == []

    copie = _copie(tmp_path / "b")
    r = copie / "docs/RAPPELS.md"
    r.write_text(r.read_text(encoding="utf-8").replace("[R-15]", "[R-99]"), encoding="utf-8")
    assert any("[R-15]" in x for x in regles.TESTS["erreurs_connues"](str(copie)))
