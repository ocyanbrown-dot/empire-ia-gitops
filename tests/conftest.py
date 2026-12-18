"""Outils communs des tests pytest du dépôt (pytest-dev/pytest).

charger(chemin) importe un script du dépôt par son chemin (les scripts de roles/*/files ne sont pas des paquets).
RACINE est la racine du dépôt où tourne pytest : sur la base d'une PR, c'est la copie de la base, donc le test
lit l'ancien code (preuve rouge), puis le nouveau sur la tête (preuve verte). Voir ci/preuve_rouge_vert.py.
"""
import importlib.util
import os

import pytest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _charger(chemin):
    chemin_abs = os.path.join(RACINE, chemin)
    nom = "mod_" + chemin.replace("/", "_").replace(".", "_").replace("-", "_")
    spec = importlib.util.spec_from_file_location(nom, chemin_abs)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def charger():
    return _charger
