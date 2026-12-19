"""[R-20] 19/12 04:59Z : le passage de la tour est sorti en code 2 sur le commit e2aa41c (PR 247) : dans la boucle
« Configurations » du rôle verite, prometheus.yml était validé par promtool check config avant que regles/niveaux.yml,
qu'il charge, soit posé (« does not point to an existing file »). Rouge sur main : l'ordre est fautif et la garde de
classe n'existe pas."""
from conftest import RACINE


def test_regles_posees_avant_la_config_qui_les_lit(charger):
    regles = charger("ci/regles/regles.py")
    assert "fichiers_avant_validation" in regles.TESTS
    assert regles.TESTS["fichiers_avant_validation"](RACINE) == []


def test_garde_attrape_l_ordre_fautif(charger, tmp_path):
    import shutil
    regles = charger("ci/regles/regles.py")
    shutil.copytree(RACINE + "/roles", tmp_path / "roles")
    p = tmp_path / "roles/verite/tasks/main.yml"
    t = p.read_text(encoding="utf-8")
    ligne = next(l for l in t.splitlines() if "dest: prometheus.yml," in l)
    t = t.replace(ligne + "\n", "")
    t = t.replace("    - {src: regles_verite.yml.j2", ligne + "\n    - {src: regles_verite.yml.j2", 1)
    p.write_text(t, encoding="utf-8")
    assert regles.TESTS["fichiers_avant_validation"](str(tmp_path))
