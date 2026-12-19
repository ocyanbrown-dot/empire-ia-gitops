"""Passage de la tour du 19/12 06:54Z en code 2 : 1er passage root d'Ubuntu WSL2 du portable arrêté sur le dépôt apt
de HashiCorp (« python3-debian is not installed, and install_python_debian is False »). Classe entière : chaque
deb822_repository du dépôt installe lui-même la bibliothèque (option officielle du module). Rouge sur main."""
import glob
import os

import yaml

from conftest import RACINE


def _taches(noeud):
    if isinstance(noeud, list):
        for x in noeud:
            yield from _taches(x)
    elif isinstance(noeud, dict):
        yield noeud
        for cle in ("block", "rescue", "always", "tasks"):
            if cle in noeud:
                yield from _taches(noeud[cle])


def test_chaque_depot_deb822_installe_python_debian():
    trouves = []
    for f in glob.glob(os.path.join(RACINE, "roles", "*", "tasks", "*.yml")) + [os.path.join(RACINE, "site.yml")]:
        for t in _taches(yaml.safe_load(open(f, encoding="utf-8")) or []):
            for cle in ("ansible.builtin.deb822_repository", "deb822_repository"):
                if cle in t:
                    trouves.append(f)
                    assert t[cle].get("install_python_debian") is True, f"{f} : {t.get('name')}"
    assert trouves, "aucun deb822_repository trouvé : le test ne garde plus rien"
