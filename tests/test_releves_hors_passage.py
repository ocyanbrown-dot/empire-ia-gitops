"""Issue #686 (31/12) : le passage de #1015 a duré 322 s pour 300 s permises, dont environ 100 s de relevés d'état.

Les battements de la tour (toutes les 20 min, play de début « always ») écrivent déjà ces mêmes relevés. Le passage rapide
lancé par la tour ne les refait pas ; les battements, qui ne posent pas gitops_passage, les gardent.
"""
import os

import pytest
import yaml
from conftest import RACINE
from jinja2 import Environment

RELEVES = [
    "Serveur Nomad lu (nœuds et job prefect-worker)",
    "Agent Nomad du portable lu",
    "Lecture de Nomad recopiée sur le VPS",
    "Niveaux de l'eau lus dans Prometheus à chaque passage",
]


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _joue(tache, **variables):
    conditions = tache.get("when", True)
    conditions = conditions if isinstance(conditions, list) else [conditions]
    env = Environment()
    return all(env.compile_expression(str(c))(ansible_check_mode=False, **variables) for c in conditions)


def _tache(nom):
    trouvees = [t for t in _lire("site.yml")[0]["tasks"] if t["name"].startswith(nom)]
    assert len(trouvees) == 1, nom
    return trouvees[0]


def _tache_gatus():
    trouvees = [t for t in _lire("roles/verite/tasks/gatus.yml") if t.get("ansible.builtin.import_tasks") == "garde_derive.yml"]
    assert len(trouvees) == 1
    return trouvees[0]


@pytest.mark.parametrize("nom", RELEVES)
def test_le_passage_rapide_de_la_tour_ne_refait_pas_le_releve(nom):
    assert not _joue(_tache(nom), gitops_controleur="tour", gitops_passage="rapide")


@pytest.mark.parametrize("nom", RELEVES)
def test_les_battements_gardent_le_releve(nom):
    assert _joue(_tache(nom), gitops_controleur="tour")


def test_le_role_verite_ne_refait_pas_le_releve_dans_le_passage():
    assert not _joue(_tache_gatus(), gitops_controleur="tour", gitops_passage="rapide")
    assert _joue(_tache_gatus(), gitops_controleur="vps", gitops_passage="rapide")


def test_les_battements_jouent_le_play_de_debut_sans_poser_le_passage():
    assert "always" in _lire("site.yml")[0]["tags"]
    with open(os.path.join(RACINE, "roles/ansible_pull_tour/templates/empire-battements-tour.service.j2"), encoding="utf-8") as f:
        lance = [li for li in f if "site.yml" in li and not li.lstrip().startswith("#")]
    assert lance and all("--tags battements" in li and "gitops_passage" not in li for li in lance)
