import os
"""Ocyan 19/12 00:57 ET « Je dis oui pour BPF Tune » (issue #121) : sonde preuve-bpftune-vps jamais verte, Ubuntu 24.04
n'a pas le paquet. Le rôle installe le build officiel rangé sur le VPS, seulement avec son empreinte figée. Rouge sur main."""
import yaml

from conftest import RACINE


def test_bpftune_build_officiel_avec_empreinte():
    d = yaml.safe_load(open(RACINE + "/roles/bpftune/defaults/main.yml", encoding="utf-8"))
    assert d["bpftune_archive"].endswith("bpftune-d5d9f60-noble.tgz")
    t = yaml.safe_load(open(RACINE + "/roles/bpftune/tasks/main.yml", encoding="utf-8"))
    inst = [x for x in t if "ansible.builtin.unarchive" in x][0]
    assert any("bpftune_archive_sha256" in c for c in inst["when"])
    assert inst["ansible.builtin.unarchive"]["creates"] == "/usr/sbin/bpftune"


def test_somme_de_l_archive_figee():
    """2e étape de la PR 275 : la somme lue sur le VPS (etat/bpftune_archive.txt, 19/12 06:38Z) est figée, sans quoi
    l'installation ne se fait jamais. Rouge sur main (somme vide)."""
    import re

    import yaml

    d = yaml.safe_load(open(os.path.join(RACINE, "roles/bpftune/defaults/main.yml"), encoding="utf-8"))
    assert re.fullmatch(r"[0-9a-f]{64}", d["bpftune_archive_sha256"])
