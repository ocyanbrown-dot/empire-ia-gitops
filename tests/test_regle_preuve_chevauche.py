"""[F-21] (Ocyan 18/12 21:24Z, décision 1 du plan) : « OUI JE DIS OUI » à « Le module suivant peut-il commencer pendant
que le précédent se prouve ? ». Un seul module en travail ; dès que son travail est fini et qu'il est en train de se
prouver, le suivant commence ; si sa preuve échoue, il repasse en tête. Le test statique preuve_chevauche de
ci/regles/regles.py existe, passe sur le dépôt, et refuse un FOCUS.md sans les mots d'Ocyan ou un plan qui laisse la
décision 1 ouverte. Rouge sur main : ni le test, ni la règle n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    return copie


def test_preuve_chevauche(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "preuve_chevauche" in regles.TESTS
    assert regles.TESTS["preuve_chevauche"](RACINE) == []

    copie = _copie(tmp_path)
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("OUI JE DIS OUI", "oui"), encoding="utf-8")
    assert any("mots d'Ocyan" in x for x in regles.TESTS["preuve_chevauche"](str(copie)))

    copie = _copie(tmp_path / "b")
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("il repasse en tête", "il attend"), encoding="utf-8")
    assert any("repasse en tête" in x for x in regles.TESTS["preuve_chevauche"](str(copie)))

    copie = _copie(tmp_path / "c")
    p = copie / "docs/PLAN_MISE_EN_SERVICE.md"
    p.write_text(p.read_text(encoding="utf-8").replace("Tranchée par Ocyan le 18/12 21:24Z", "Recommandation"),
                 encoding="utf-8")
    assert any("décision 1" in x for x in regles.TESTS["preuve_chevauche"](str(copie)))
