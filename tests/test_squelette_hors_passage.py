"""Issue #876 (30/12) : le passage GitOps attendait squelette.py (lecture de 7 jours de Langfuse, 484 s mesurées le 29/12).

Hermes refait déjà ce compte chaque heure (tâche squelette-compte). Le passage ne le refait que s'il manque ou s'il est vieux.
"""
import os

import yaml
from conftest import RACINE

ROLE = os.path.join(RACINE, "roles/production_flux")


def _lire(chemin):
    with open(os.path.join(ROLE, chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _taches(liste):
    for t in liste:
        yield t
        yield from _taches(t.get("block", []))


def test_le_passage_ne_refait_pas_un_compte_recent():
    taches = list(_taches(_lire("tasks/main.yml")))
    compte = [i for i, t in enumerate(taches) if "squelette.py\"]" in str(t.get("ansible.builtin.command", "")).replace("'", '"')
              and "--tester" not in str(t)]
    assert len(compte) == 1
    condition = str(taches[compte[0]].get("when"))
    assert "production_flux_squelette.stat.exists" in condition
    assert "production_flux_squelette_age_max_s" in condition
    lecture = [i for i, t in enumerate(taches) if t.get("register") == "production_flux_squelette"]
    assert lecture and lecture[0] < compte[0]


def test_l_age_permis_depasse_la_cadence_de_hermes():
    # Tâche horaire de Hermes : un compte toutes les 70 min environ (mesuré le 29/12).
    assert _lire("defaults/main.yml")["production_flux_squelette_age_max_s"] >= 2 * 70 * 60
