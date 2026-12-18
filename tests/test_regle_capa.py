"""[R-20] (Ocyan 18/12 22:24Z) : une correction n'est jamais du cas par cas. Chaque erreur entre dans docs/CAPA.md avec
sa classe et la garde qui bloque toute la classe (un test de ci/regles/regles.py qui existe). Et la classe « code jamais
essayé pour de vrai » est gardée par Molecule (ansible/molecule, séquence complète) : tout rôle est couvert par
Molecule, sauf ceux de la liste figée ci/regles/molecule_a_couvrir.txt, qui ne peut que descendre. Rouge sur main :
la règle, le registre et la liste n'existent pas."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "roles", "ci", "molecule"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def test_capa(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["capa_classe"](RACINE) == []
    assert regles.TESTS["molecule_couverture"](RACINE) == []

    copie = _copie(tmp_path / "a")
    p = copie / "docs/CAPA.md"
    p.write_text(p.read_text(encoding="utf-8") + "| 2026-12-19 | x | classe x | garde_inexistante | #0 |\n",
                 encoding="utf-8")
    assert any("garde_inexistante" in x for x in regles.TESTS["capa_classe"](str(copie)))

    copie = _copie(tmp_path / "b")
    (copie / "roles/role_neuf_sans_molecule/tasks").mkdir(parents=True)
    (copie / "roles/role_neuf_sans_molecule/tasks/main.yml").write_text("---\n[]\n", encoding="utf-8")
    assert any("role_neuf_sans_molecule" in x for x in regles.TESTS["molecule_couverture"](str(copie)))

    copie = _copie(tmp_path / "c")
    p = copie / "ci/regles/molecule_a_couvrir.txt"
    p.write_text(p.read_text(encoding="utf-8") + "role_ajoute_a_la_liste\n", encoding="utf-8")
    assert any("ne peut que descendre" in x for x in regles.TESTS["molecule_couverture"](str(copie)))
