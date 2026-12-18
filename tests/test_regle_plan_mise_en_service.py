"""[F-20] (Ocyan 18/12 20:40Z et 20:46Z) : le plan de mise en service de tous les modules est docs/PLAN_MISE_EN_SERVICE.md,
cité par FOCUS.md (chargé dans SOUL.md de Hermes). Le test statique plan_mise_en_service de ci/regles/regles.py existe,
passe sur le dépôt, et refuse un FOCUS.md qui ne cite plus le plan ou un plan qui perd un compteur maison.
Rouge sur main : ni le test, ni la règle, ni le plan n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    return copie


def test_plan_mise_en_service(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "plan_mise_en_service" in regles.TESTS
    assert regles.TESTS["plan_mise_en_service"](RACINE) == []

    copie = _copie(tmp_path)
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("docs/PLAN_MISE_EN_SERVICE.md", "docs/AUTRE.md"), encoding="utf-8")
    assert any("ne cite pas le plan" in x for x in regles.TESTS["plan_mise_en_service"](str(copie)))

    copie = _copie(tmp_path / "b")
    p = copie / "docs/PLAN_MISE_EN_SERVICE.md"
    p.write_text(p.read_text(encoding="utf-8").replace("| D. lignes", "| lignes"), encoding="utf-8")
    assert any("compteur maison D" in x for x in regles.TESTS["plan_mise_en_service"](str(copie)))
