"""Ocyan 19/12 16:01Z, oui à Docker Engine dans l'Ubuntu de WSL2 : « En autant que docker ne prennent pas toute la place
de mon stockage de portable ». Disque du portable occupé à 87,2 % (Prometheus, garde_derive 16:02Z). Le disque virtuel
d'Ubuntu (ext4.vhdx) peut grandir jusqu'à 1 To par défaut et ne rend jamais la place de lui-même ; le mode « sparse »
qui la rendrait est désactivé par Microsoft pour risque de corruption (microsoft/WSL#13075). La limite écrite est donc
la taille maximale du disque, posée par la commande officielle wsl --manage --resize (WSL 2.5+), et relevée."""
import re

import yaml

from conftest import RACINE


def _taches():
    return yaml.safe_load(open(RACINE + "/roles/portable_windows/tasks/wsl.yml", encoding="utf-8"))


def _defauts():
    return yaml.safe_load(open(RACINE + "/roles/portable_windows/defaults/main.yml", encoding="utf-8"))


def test_taille_max_ecrite():
    go = _defauts()["portable_wsl_disque_max_go"]
    assert isinstance(go, int) and 5 <= go <= 40


def test_redimensionnement_officiel_avant_le_demarrage():
    taches = _taches()
    noms = [t["name"] for t in taches]
    i = [k for k, t in enumerate(taches) if "--resize" in str(t)]
    assert i, "aucune tâche wsl --manage --resize"
    t = str(taches[i[0]])
    assert "--manage" in t and "portable_wsl_disque_max_go" in t and "--shutdown" in t
    demarre = noms.index("Distro démarré tout de suite")
    assert i[0] < demarre
    assert "--set-sparse" not in open(RACINE + "/roles/portable_windows/tasks/wsl.yml", encoding="utf-8").read()


def test_releve_dit_la_place():
    releve = [t for t in _taches() if t["name"].startswith("État de WSL2 relevé")][0]
    s = str(releve)
    assert "ext4.vhdx" in s and re.search(r"df\b", s) and "Docker" in s
