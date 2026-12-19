"""Passage root du VPS du 19/12 08:07Z en échec (etat/resume_gitops_racine_vps.txt) : « Unable to enable service
bpftune.service: Synchronizing state of bpftune.service with SysV service script [...] update-rc.d: error ». Cause lue dans
le code officiel (oracle/bpftune, src/Makefile, cible install) : l'archive du build pose /etc/init.d/bpftune, un script
OpenRC (src/bpftune.initd, « #!/sbin/openrc-run », sans en-tête LSB). Sur Ubuntu, systemctl enable voit ce script et
appelle update-rc.d, qui le refuse. Ce script ne sert qu'à OpenRC : le rôle ne l'extrait pas et retire celui déjà posé,
avant d'activer l'unité systemd de l'archive.
Rouge sur main : aucune tâche ne l'écarte."""
import os

import yaml

from conftest import RACINE


def _taches():
    return yaml.safe_load(open(os.path.join(RACINE, "roles", "bpftune", "tasks", "main.yml"), encoding="utf-8"))


def test_script_openrc_jamais_extrait():
    t = {x["name"]: x for x in _taches()}["Bpftune installé depuis le build officiel (empreinte figée vérifiée)"]
    assert "etc/init.d/bpftune" in t["ansible.builtin.unarchive"].get("exclude", [])


def test_script_openrc_retire_avant_activation():
    noms = [x["name"] for x in _taches()]
    retrait = "Script OpenRC de l'archive retiré (systemd seul démarre bpftune sur Ubuntu)"
    assert retrait in noms
    t = {x["name"]: x for x in _taches()}[retrait]
    assert t["ansible.builtin.file"] == {"path": "/etc/init.d/bpftune", "state": "absent"}
    assert noms.index(retrait) < noms.index("Bpftune du build officiel actif et lancé au démarrage")


def test_garde_de_classe():
    import importlib.util
    spec = importlib.util.spec_from_file_location("regles", os.path.join(RACINE, "ci", "regles", "regles.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.TESTS["archive_racine_sans_initd"](RACINE) == []
