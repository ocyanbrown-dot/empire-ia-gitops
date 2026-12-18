"""18/12 18:11 ET : une seule tâche (lecture du portable sous Mitogen) a figé tout le passage de la tour jusqu'à son
arrêt à la main à 18:40. Garde de catégorie : le réglage officiel d'Ansible task_timeout (DEFAULT_TASK_TIMEOUT, section
[defaults] d'ansible.cfg) borne chaque tâche, sur toutes les machines, sous la limite du passage rapide. Le réglage est
prouvé par un vrai ansible-playbook : une tâche qui dort plus longtemps que le délai échoue au délai."""
import configparser
import os
import shutil
import subprocess
import tempfile

import pytest
import yaml

from conftest import RACINE


def _delai():
    c = configparser.ConfigParser(interpolation=None)
    c.read(os.path.join(RACINE, "ansible.cfg"), encoding="utf-8")
    return c.getint("defaults", "task_timeout", fallback=0)


def test_delai_par_tache_sous_la_limite_du_passage():
    rapide = yaml.safe_load(open(os.path.join(RACINE, "roles/ansible_pull/defaults/main.yml"), encoding="utf-8"))
    tour = yaml.safe_load(open(os.path.join(RACINE, "roles/ansible_pull_tour/defaults/main.yml"), encoding="utf-8"))
    limite = min(int(rapide["gitops_passage_duree_max"]), int(tour["ansible_pull_tour_duree_max"]))
    # Au-dessus de l'attente du verrou du VPS (10 min), au-dessous de la limite du passage.
    assert 600 < _delai() < limite


def _ansible_playbook():
    for c in (shutil.which("ansible-playbook"), "/tmp/ansvenv/bin/ansible-playbook"):
        if c and os.path.exists(c):
            return c
    pytest.skip("ansible-playbook absent")


def test_une_tache_trop_longue_echoue_au_delai():
    ap = _ansible_playbook()
    d = tempfile.mkdtemp()
    cfg = open(os.path.join(RACINE, "ansible.cfg"), encoding="utf-8").read()
    # Même fichier, même clé, délai ramené à 2 s pour l'essai ; journal hors du dossier d'état.
    cfg = "\n".join("task_timeout = 2" if l.startswith("task_timeout") else l for l in cfg.splitlines()
                    if not l.startswith(("log_path", "inventory", "fact_caching_connection")))
    open(os.path.join(d, "ansible.cfg"), "w").write(cfg)
    open(os.path.join(d, "p.yml"), "w").write(
        "- hosts: localhost\n  gather_facts: false\n  tasks:\n    - ansible.builtin.command: sleep 8\n")
    env = dict(os.environ, ANSIBLE_CONFIG=os.path.join(d, "ansible.cfg"), ANSIBLE_LOCAL_TEMP=d)
    r = subprocess.run([ap, "-i", "localhost,", "-c", "local", os.path.join(d, "p.yml")], capture_output=True,
                       text=True, env=env, timeout=60)
    shutil.rmtree(d, ignore_errors=True)
    assert r.returncode != 0 and "timed out" in (r.stdout + r.stderr).lower(), r.stdout[-500:]
