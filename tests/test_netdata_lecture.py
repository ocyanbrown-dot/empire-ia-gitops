"""Lot B de docs/NOMAD_PARTOUT.md (Ocyan 19/12 03:38Z, « pourquoi TOUT TOUT TOUT n'est pas un job nomad? ») : Netdata
devient un job Nomad system en image Docker officielle, comme node-exporter. Sa config a été posée à la main, hors du
dépôt, et le connecteur ne lit pas /etc : le rôle netdata la lit d'abord sur chaque machine et l'écrit dans
etat/netdata_config.txt, valeurs secrètes et clés d'API (UUID de stream.conf) retirées, pour la recopier ensuite dans
le rôle. Rouge sur main : le rôle n'existe pas."""
import json
import os
import re

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def taches():
    return yaml.safe_load(lire("roles", "netdata", "tasks", "main.yml"))


def test_role_joue_sur_les_machines_de_netdata():
    site = yaml.safe_load(lire("site.yml"))
    play = [p for p in site if p.get("name", "").startswith("Garde et mesure du noyau")][0]
    assert "netdata" in play["roles"]


def test_lecture_ecrite_sans_secrets():
    t = taches()
    lecture = [x for x in t if "ansible.builtin.shell" in x][0]
    sh = lecture["ansible.builtin.shell"]
    assert "/etc/netdata" in sh
    # valeurs secrètes retirées par clé, et toute UUID (clé d'API d'un parent dans stream.conf)
    assert re.search(r"key\|token\|pass", sh, re.I)
    assert "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" in sh
    ecrit = [x for x in t if "ansible.builtin.copy" in x][0]["ansible.builtin.copy"]
    assert ecrit["dest"].endswith("/etat/netdata_config.txt")
    assert ecrit["mode"] == "0640"


def test_rien_ne_change_netdata():
    # la config posée à la main est lue, jamais réécrite : aucun paquet ni fichier de /etc/netdata modifié par ce rôle
    # (l'unité, elle, passe au job Nomad : tests/test_netdata_nomad.py)
    texte = lire("roles", "netdata", "tasks", "main.yml")
    for interdit in ("ansible.builtin.apt", "dest: /etc/netdata", "lineinfile"):
        assert interdit not in texte, interdit


def test_essaye_par_molecule_et_pannes_connues():
    lots = json.loads(lire("molecule", "default", "lots.json"))["lots"]
    assert "netdata" in lots["noyau"]["roles"]
    assert "role: netdata" in lire("molecule", "default", "converge.yml")
    assert "netdata_config.txt" in lire("molecule", "default", "verify.yml")
    assert os.path.isfile(os.path.join(RACINE, "docs", "erreurs_connues", "netdata.md"))
