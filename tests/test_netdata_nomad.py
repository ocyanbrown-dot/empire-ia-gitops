"""Lot B de docs/NOMAD_PARTOUT.md (Ocyan 19/12 03:38Z, « pourquoi TOUT TOUT TOUT n'est pas un job nomad? ») : Netdata
devient un job Nomad system en image Docker officielle, tenu par cpu_hard_limit, comme node-exporter et falcosidekick.
Sa config est celle lue sur le VPS le 19/12 13:52Z (etat/netdata_config.txt, rôle netdata) : enfant qui pousse ses
mesures vers son parent, sans tableau de bord, sans alarmes ni ML, base en mémoire. La clé d'API du parent passe par la
variable Nomad du job, jamais par Git. Le rôle garde l'unité netdata tant que le job ne sert pas sur la machine.
Rouge sur main : le job n'existe pas et le rôle ne fait que lire."""
import os
import re

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def job():
    return lire("nomad", "jobs", "netdata.nomad.hcl")


def par_nom():
    return {x["name"]: x for x in yaml.safe_load(lire("roles", "netdata", "tasks", "main.yml"))}


def test_job_system_docker_tenu_a_sa_part():
    t = job()
    assert re.search(r'(?m)^job "netdata"', t)
    assert 'type        = "system"' in t
    assert re.search(r'attribute = "\$\{meta\.netdata\}"\s*\n\s*value\s*=\s*"enfant"', t)
    assert re.search(r'attribute = "\$\{attr\.driver\.docker\}"\s*\n\s*value\s*=\s*"1"', t)
    assert "cpu_hard_limit = true" in t
    assert re.search(r'image\s+= "netdata/netdata:\$\{local.netdata_image\}"', t)
    assert re.search(r'# renovate: datasource=docker depName=netdata/netdata\n\s*netdata_image\s+= "v[0-9.]+@sha256:[0-9a-f]{64}"', t)
    assert 'network_mode = "host"' in t and 'pid_mode     = "host"' in t
    assert 'security_opt = ["apparmor=unconfined"]' in t
    assert re.search(r"(?m)^# vps : \S", t)
    assert "node.unique.name}" not in t  # aucune machine nommée dans une contrainte


def test_config_lue_recopiee_et_cle_par_la_variable():
    t = job()
    for ligne in ("mode = ram", "retention = 120", "[ml]", "[health]", "apps = no", "ebpf = no", "go.d = no",
                  "systemd-units = no", "statsd = no"):
        assert ligne in t, ligne
    assert 'nomadVar "nomad/jobs/netdata"' in t
    assert "api key = {{ $cle }}" in t
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", t)
    # tableau de bord sur 127.0.0.1 seulement : la preuve que le job sert, lue par le rôle
    assert "bind to = 127.0.0.1" in t
    assert re.search(r"uid\s+= 201", t)


def test_role_pose_meta_variable_et_bascule():
    p = par_nom()
    assert "Meta netdata=enfant posée sur le client Nomad de cette machine" in p
    var = p["Variable Nomad du job netdata posée si elle diffère (API officielle /v1/var)"]
    assert var.get("no_log") is True
    assert "?cas={{ nd_cas }}" in var["ansible.builtin.uri"]["url"]
    lecture = p["Clé d'API et parent lus dans stream.conf (enfant seulement)"]
    assert lecture.get("no_log") is True
    arret = p["Unité netdata désactivée et arrêtée (le job Nomad est la seule source)"]
    assert arret["ansible.builtin.systemd_service"]["enabled"] is False
    assert "masked" not in arret["ansible.builtin.systemd_service"]
    assert "(nd_job_sert.status | default(0)) == 200" in arret["when"]
    reprise = p["Le job netdata ne sert pas ici, l'unité reprend (réessai au prochain passage qui rejoue ce rôle)"]
    assert reprise["ansible.builtin.systemd_service"]["state"] == "started"
