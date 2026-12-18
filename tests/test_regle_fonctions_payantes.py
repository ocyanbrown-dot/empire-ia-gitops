"""[R-19] (Ocyan 18/12 21:56Z, issue #187) : savoir, pour chaque module, quelles fonctions sont réservées à une version
payante, et le module officiel libre qui la remplace. Le test statique fonctions_payantes de ci/regles/regles.py passe
sur le dépôt et refuse la règle brisée : section du registre retirée, module du socle sans ligne, ligne sans source.
Rouge sur main : ni la règle, ni la section, ni le test n'existent."""
import os
import shutil

import pytest

from conftest import RACINE

CAS = [
    ("docs/RAPPELS.md", "enshittification", "simplification"),
    ("docs/REGISTRE_MODULES.md", "## Fonctions payantes (open core)", "## Autre chose"),
    ("docs/REGISTRE_MODULES.md", "| HashiCorp Nomad | 42 |", "| Autre | 42 |"),
    ("docs/REGISTRE_MODULES.md", "| Netdata | 29 | netdata/netdata | Netdata Cloud",
     "| Netdata | 29 | netdata/netdata | |"),
]


def test_regle_dans_le_tableau(charger):
    regles = charger("ci/regles/regles.py")
    assert "fonctions_payantes" in regles.TESTS
    assert regles.TESTS["fonctions_payantes"](RACINE) == []


@pytest.mark.parametrize("fichier,avant,apres", CAS)
def test_regle_brisee_refusee(charger, tmp_path, fichier, avant, apres):
    regles = charger("ci/regles/regles.py")
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    f = copie / fichier
    texte = f.read_text(encoding="utf-8")
    assert avant in texte
    f.write_text(texte.replace(avant, apres, 1), encoding="utf-8")
    assert regles.TESTS["fonctions_payantes"](str(copie)), "règle brisée non vue : %s" % avant
