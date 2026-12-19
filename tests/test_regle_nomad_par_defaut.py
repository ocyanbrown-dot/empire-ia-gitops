"""[R-18] (Ocyan 18/12 21:42Z, 21:43Z, 21:44Z) : Nomad distribue tout le travail par défaut. Trois tests statiques de
ci/regles/regles.py :
- nomad_par_defaut : RAPPELS.md garde ses mots ;
- hors_nomad_exception : tout service systemd ou Docker posé par un rôle est soit une exception écrite avec sa raison
  (lit les fichiers d'une machine, sonde du noyau, cerveau de Hermes, entrée Internet), soit dans la liste figée
  « à migrer » qui ne peut pas grandir ;
- nomad_reglages : le rôle nomad impose spread par l'API à chaque passage et calcule la réservation CPU depuis la
  puissance mesurée par Nomad, selon les plafonds (VPS 30 %, tour et portable 85 %).
Rouge sur main : ni la règle, ni les tests, ni les réglages n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "roles", "ci"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def test_nomad_par_defaut(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["nomad_par_defaut"](RACINE) == []
    copie = _copie(tmp_path)
    f = copie / "docs/RAPPELS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("EN SERVICE de base base base", "plus tard"), encoding="utf-8")
    assert regles.TESTS["nomad_par_defaut"](str(copie))


def test_hors_nomad_exception(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["hors_nomad_exception"](RACINE) == []

    copie = _copie(tmp_path / "a")
    (copie / "roles/nouveau_service/templates").mkdir(parents=True)
    (copie / "roles/nouveau_service/templates/nouveau.service.j2").write_text("[Service]\n", encoding="utf-8")
    assert any("nouveau.service.j2" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))

    copie = _copie(tmp_path / "b")
    (copie / "roles/nouveau_service/templates").mkdir(parents=True)
    (copie / "roles/nouveau_service/templates/compose.yaml.j2").write_text("services: {}\n", encoding="utf-8")
    l = copie / regles.HORS_NOMAD_A_MIGRER
    l.write_text(l.read_text(encoding="utf-8") + "roles/nouveau_service/templates/compose.yaml.j2\n", encoding="utf-8")
    assert any("à migrer" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))

    copie = _copie(tmp_path / "c")
    (copie / "roles/nouveau_service/templates").mkdir(parents=True)
    (copie / "roles/nouveau_service/templates/x.timer.j2").write_text("[Timer]\n", encoding="utf-8")
    e = copie / regles.HORS_NOMAD_EXCEPTIONS
    e.write_text(e.read_text(encoding="utf-8") + "roles/nouveau_service/templates/x.timer.j2 | pratique | \n",
                 encoding="utf-8")
    assert any("raison" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))


def test_nomad_reglages(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["nomad_reglages"](RACINE) == []
    copie = _copie(tmp_path)
    t = copie / "roles/nomad/tasks/main.yml"
    t.write_text(t.read_text(encoding="utf-8").replace("-scheduler-algorithm=spread", "-scheduler-algorithm=binpack"),
                 encoding="utf-8")
    assert any("spread" in x for x in regles.TESTS["nomad_reglages"](str(copie)))
    # 19/12 (Ocyan 03:26Z, [F-26]) : les plafonds ne sont plus recopiés dans le rôle nomad ; en écrire un est refusé
    # par nomad_reserve (une seule source, roles/eau/defaults/main.yml).
    copie = _copie(tmp_path / "d")
    d = copie / "roles/nomad/defaults/main.yml"
    d.write_text(d.read_text(encoding="utf-8") + "nomad_plafonds_vps:\n  vps: 60\n", encoding="utf-8")
    assert any("plafond écrit une seconde fois" in x for x in regles.TESTS["nomad_reserve"](str(copie)))
