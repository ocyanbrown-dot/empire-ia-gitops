"""L'archive de bpftune, extraite dans / par root, ne donne pas les dossiers système à un autre compte (issue #706).

Défaut : l'archive contient ./, ./etc/, ./usr/ et ./var/ au nom de godadmin. tar, lancé par root, reprend ces
propriétaires : / du VPS est passé à godadmin, systemd-tmpfiles a refusé de recréer /run/aide, aide a échoué le 30/12.
"""
import os

import yaml

from conftest import RACINE


def test_extraction_a_la_racine_sans_proprietaire_de_l_archive():
    with open(os.path.join(RACINE, "roles/bpftune/tasks/main.yml"), encoding="utf-8") as f:
        taches = yaml.safe_load(f)
    extractions = [t["ansible.builtin.unarchive"] for t in taches if "ansible.builtin.unarchive" in t]
    a_la_racine = [e for e in extractions if e["dest"] == "/"]
    assert a_la_racine, "plus aucune extraction à la racine : ce test est à revoir"
    for e in a_la_racine:
        assert "--no-same-owner" in e.get("extra_opts", [])
