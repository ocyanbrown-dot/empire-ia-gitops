"""[R-11] (Ocyan 18/12 18:54Z) : mise en service complète de tous les modules, zéro maison. Le test statique
mise_en_service_complete de ci/regles/regles.py existe, passe sur le dépôt et refuse un FOCUS.md sans la consigne.
Rouge sur main : ni le test ni la consigne n'existent."""
import os
import shutil

from conftest import RACINE


def test_mise_en_service_complete(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "mise_en_service_complete" in regles.TESTS
    assert regles.TESTS["mise_en_service_complete"](RACINE) == []
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("[F-17]", "[F-99]"), encoding="utf-8")
    fautes = regles.TESTS["mise_en_service_complete"](str(copie))
    assert any("[F-17] remplace" in x for x in fautes)
