"""[F-22] (Ocyan 18/12 21:34Z) : pendant la construction, rien de ce qu'on a écrit nous-mêmes ne fait de travail. Le
test statique rien_de_maison de ci/regles/regles.py existe, passe sur le dépôt, et refuse un FOCUS sans la décision ou
un plan qui perd le remplaçant d'une des 4 extensions.
Rouge sur main : ni le test, ni [F-22], ni la section 6.5 n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    return copie


def test_rien_de_maison(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "rien_de_maison" in regles.TESTS
    assert regles.TESTS["rien_de_maison"](RACINE) == []

    copie = _copie(tmp_path / "a")
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("mature et compétent", "prêt"), encoding="utf-8")
    assert any("[F-22]" in x for x in regles.TESTS["rien_de_maison"](str(copie)))

    copie = _copie(tmp_path / "b")
    p = copie / "docs/PLAN_MISE_EN_SERVICE.md"
    p.write_text(p.read_text(encoding="utf-8").replace("controle_visages.py", "controle.py"), encoding="utf-8")
    assert any("controle_visages.py" in x for x in regles.TESTS["rien_de_maison"](str(copie)))
