"""19/12 19:09Z, etat/garde_derive.txt : 357 Prometheus, 356, 358, 359, 582, 583 et 585 tombent à DÉCIDÉ, preuve
INSTALLÉ fausse. Leur preuve est {"nomad": job} : nomad_nomad_job_summary_running, que seul le chef (leader) de Nomad
publie (nomad/leader.go, publishJobSummaryMetrics). Depuis les trois serveurs (PR 554), le troisième serveur est
l'Ubuntu WSL du portable, qui écoute sur 4656 (host_vars/portable_linux.yml) ; le job nomad de Prometheus ne lit que le
port 4646 de chaque machine (l'agent Windows du portable, client seulement). Quand ce serveur est chef, le résumé des
jobs n'est lu nulle part. Classe gardée : chaque serveur de nomad_serveurs est lu par le job nomad, sur son vrai port."""
import os
import re

import yaml

from conftest import RACINE


def _yaml(*chemin):
    p = os.path.join(RACINE, *chemin)
    return yaml.safe_load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def cibles_nomad():
    d = _yaml("roles", "verite", "defaults", "main.yml")
    port = str(d["verite_nomad_port"])
    machines = dict(d["verite_machines"], **d["verite_machines_windows"])
    cibles = {re.sub(r":[0-9]+$", ":" + port, c) for c in machines.values()}
    cibles |= set((d.get("verite_nomad_serveurs_a_part") or {}).values())
    return cibles


def serveurs_attendus():
    inv = _yaml("inventory", "hosts.yml")

    def trouver(noeud):
        if isinstance(noeud, dict):
            if "nomad_serveurs" in noeud:
                return list((noeud["nomad_serveurs"].get("hosts") or {}).keys())
            for v in noeud.values():
                r = trouver(v)
                if r:
                    return r
        return None

    attendus = {}
    for h in trouver(inv):
        hv = _yaml("host_vars", h + ".yml")
        attendus[h] = "%s:%s" % (hv.get("maillage_ip") or hv.get("ansible_host"), hv.get("nomad_port_http", 4646))
    return attendus


def test_chaque_serveur_nomad_est_lu_par_prometheus():
    cibles = cibles_nomad()
    manquants = {h: a for h, a in serveurs_attendus().items() if a not in cibles}
    assert manquants == {}
