"""[R-16] (Ocyan 18/12 21:31Z, issue #181) : exterminer le cycle « annoncer, puis corriger ». Trois tests statiques de
ci/regles/regles.py, un par point vérifiable (niveau mesuré seulement, cause vérifiée seulement, trou au plan ; le point 4
renvoie à [R-15]), passent sur le dépôt et refusent chacun la règle brisée. Rouge sur main : ni la règle ni ses tests n'existent."""
import os
import shutil

import pytest

from conftest import RACINE

CAS = [
    ("niveau_mesure_seulement", "docs/RAPPELS.md", "le chiffre se lit dans Prometheus (empire:module:niveau)",
     "le chiffre se lit ailleurs"),
    ("cause_verifiee_seulement", "docs/RAPPELS.md", "Vérifier d'abord (skill", "Supposer (skill"),
    ("trou_au_plan", "docs/PLAN_MISE_EN_SERVICE.md", "## 12. Trous trouvés", "## 12. Autre chose"),
    ("trou_au_plan", "docs/RAPPELS.md", "selon [R-15]", "selon personne"),
]


@pytest.mark.parametrize("test,fichier,avant,apres", CAS)
def test_point_de_r16(charger, tmp_path, test, fichier, avant, apres):
    regles = charger("ci/regles/regles.py")
    assert test in regles.TESTS
    assert regles.TESTS[test](RACINE) == []
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    f = copie / fichier
    texte = f.read_text(encoding="utf-8")
    assert avant in texte
    f.write_text(texte.replace(avant, apres), encoding="utf-8")
    assert regles.TESTS[test](str(copie)), "%s n'a pas vu la règle brisée" % test
