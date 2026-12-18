"""[R-17] (Ocyan 18/12 21:51Z : « possible de juste mettre sur pause + reprise automatique dès qu'il est re sur
secteur? ») : le portable est dans le groupe de machines « default » (un travail sans machine imposée peut y aller),
sa réservation CPU suit le plafond de 85 % mesuré par Nomad, et le Planificateur de tâches de Windows le met en pause
au débranchement (nomad node drain -enable : plus rien de neuf, le travail en cours finit dans le délai) puis le reprend
au rebranchement (nomad node drain -disable), filtré sur l'événement 105 de Kernel-Power (AcOnline). L'agent Nomad
n'est plus tué sur batterie. Rouge sur main : le portable est dans un groupe à part et son agent s'arrête sur batterie."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "roles", "ci"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def test_portable_pause(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["portable_pause"](RACINE) == []

    copie = _copie(tmp_path / "a")
    t = copie / "roles/portable_windows/templates/nomad.hcl.j2"
    t.write_text(t.read_text(encoding="utf-8").replace('node_pool  = "default"', 'node_pool  = "portable"'),
                 encoding="utf-8")
    assert any("default" in x for x in regles.TESTS["portable_pause"](str(copie)))

    copie = _copie(tmp_path / "b")
    t = copie / "roles/portable_windows/tasks/main.yml"
    t.write_text(t.read_text(encoding="utf-8").replace("node drain -self -disable", "node eligibility -self"),
                 encoding="utf-8")
    assert any("reprise" in x for x in regles.TESTS["portable_pause"](str(copie)))
