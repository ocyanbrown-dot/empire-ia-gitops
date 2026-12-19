"""Ocyan 19/12 16:22Z, après le oui à Docker dans l'Ubuntu de WSL2 : « non mais voir qu'est-ce qui prend bcq de place
pour que docker le plus confortable possible ». Pas de bride sur le disque d'Ubuntu (aucun wsl --manage --resize), pas
de mode sparse (désactivé par Microsoft pour risque de corruption, microsoft/WSL#13075) ; un inventaire en lecture seule
de la place du portable, du plus gros au plus petit, écrit dans etat/portable_place.txt. Rien n'est supprimé sans le oui
d'Ocyan."""
import re

import yaml

from conftest import RACINE


def _texte(p):
    return open(RACINE + "/" + p, encoding="utf-8").read()


def test_aucune_bride_ni_sparse():
    wsl = _texte("roles/portable_windows/tasks/wsl.yml")
    assert "--resize" not in wsl and "--set-sparse" not in wsl
    assert "portable_wsl_disque_max_go" not in _texte("roles/portable_windows/defaults/main.yml")
    assert "disque_ok" not in _texte("roles/nomad/tasks/docker.yml")


def test_inventaire_de_la_place_en_lecture_seule():
    taches = yaml.safe_load(_texte("roles/portable_windows/tasks/wsl.yml"))
    assert any("place.yml" in str(t.get("ansible.builtin.import_tasks", "")) for t in taches)
    place = _texte("roles/portable_windows/tasks/place.yml")
    assert "robocopy" in place and "/L " in place and "/XJ" in place and "AnalyzeComponentStore" in place
    assert "portable_place_etat" in place and "Sort-Object Go -Descending" in place
    assert not re.search(r"(?i)\b(Remove-Item|del |rmdir|cleanmgr|/StartComponentCleanup|/ResetBase)", place)


def test_releve_wsl_dit_la_place():
    releve = [t for t in yaml.safe_load(_texte("roles/portable_windows/tasks/wsl.yml"))
              if t["name"].startswith("État de WSL2 relevé")][0]
    s = str(releve)
    assert "ext4.vhdx" in s and re.search(r"df\b", s) and "Docker" in s
