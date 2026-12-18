"""[R-16] (Ocyan 18/12 21:37Z) : chaque module a sa carte des fonctionnalités, lue avant de chercher un nouveau module
ou de déclarer un trou. Le test statique carte_fonctionnalites de ci/regles/regles.py existe, passe sur le dépôt, et
refuse une carte manquante, une carte sans version figée ou un rappel retiré.
Rouge sur main : ni le test, ni le dossier docs/fonctionnalites, ni le rappel n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    return copie


def test_carte_fonctionnalites(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "carte_fonctionnalites" in regles.TESTS
    assert regles.TESTS["carte_fonctionnalites"](RACINE) == []

    copie = _copie(tmp_path / "a")
    (copie / "docs/fonctionnalites/mediapipe.md").unlink()
    assert any("mediapipe.md" in x for x in regles.TESTS["carte_fonctionnalites"](str(copie)))

    copie = _copie(tmp_path / "b")
    (copie / "docs/fonctionnalites/nouveau.md").write_text("# Carte : nouveau\n", encoding="utf-8")
    assert any("nouveau.md" in x for x in regles.TESTS["carte_fonctionnalites"](str(copie)))

    copie = _copie(tmp_path / "c")
    r = copie / "docs/RAPPELS.md"
    r.write_text(r.read_text(encoding="utf-8").replace("[R-16]", "[R-99]"), encoding="utf-8")
    assert any("[R-16]" in x for x in regles.TESTS["carte_fonctionnalites"](str(copie)))
