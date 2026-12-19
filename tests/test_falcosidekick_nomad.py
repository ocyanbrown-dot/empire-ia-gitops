"""[F-27] (Ocyan 19/12 03:38Z, « pourquoi TOUT TOUT TOUT n'est pas un job nomad? ») : falcosidekick, relais des alertes
de Falco vers Gatus (lot B de docs/NOMAD_PARTOUT.md), tourne en job Nomad system sur chaque machine où Falco tourne
(meta.falco posée par le rôle falco, aucune machine nommée). Le jeton Gatus passe par la variable Nomad du job, jamais
par Git ni par un fichier de l'hôte. Le rôle garde l'unité falcosidekick tant que le job ne sert pas sur la machine et la
masque seulement quand 127.0.0.1:2801/healthz répond ; sinon il la relance.
Rouge sur main : le job n'existe pas et le rôle relance toujours l'unité."""
import os
import re

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def job():
    return lire("nomad", "jobs", "falcosidekick.nomad.hcl")


def taches():
    return yaml.safe_load(lire("roles", "falco", "tasks", "main.yml"))


def par_nom():
    return {x["name"]: x for x in taches()}


def test_job_system_sur_les_machines_de_falco():
    t = job()
    assert re.search(r'(?m)^job "falcosidekick"', t)
    assert 'type        = "system"' in t
    assert re.search(r'attribute = "\$\{meta\.falco\}"\s*\n\s*value\s*=\s*"oui"', t)
    assert "static = 2801" in t
    assert re.search(r"(?m)^# vps : \S", t)
    # aucune machine nommée dans une contrainte (système = un tout, [F-25])
    assert "node.unique.name}" not in t


def test_jeton_par_la_variable_nomad_jamais_dans_git():
    t = job()
    assert 'nomadVar "nomad/jobs/falcosidekick"' in t
    assert 'destination = "secrets/config.yaml"' in t
    assert "Bearer {{ $v.jeton }}" in t
    assert not re.search(r"Bearer [A-Za-z0-9]{16,}", t)


def test_somme_et_version_ensemble():
    t = job()
    v = re.search(r'falcosidekick_version\s+=\s+"([^"]+)"', t).group(1)
    assert re.search(r'falcosidekick_sha256_version\s+=\s+"%s"' % re.escape(v), t)
    assert re.search(r'falcosidekick_sha256\s+=\s+"[0-9a-f]{64}"', t)
    assert 'checksum = "sha256:${local.falcosidekick_sha256}"' in t


def test_role_pose_meta_et_variable():
    p = par_nom()
    assert "Meta falco=oui posée sur le client Nomad de cette machine" in p
    var = p["Variable Nomad du job falcosidekick posée si elle diffère (API officielle /v1/var)"]
    assert var.get("no_log") is True
    # chaque machine n'écrit que sa clé, avec ?cas= : le passage root limité à une machine n'efface pas l'autre
    assert "?cas={{ fsk_cas }}" in var["ansible.builtin.uri"]["url"]
    voulu = p["Contenu voulu de la variable Nomad du job falcosidekick (clé de cette machine et jeton)"]
    assert "'gatus_' ~ inventory_hostname" in voulu["ansible.builtin.set_fact"]["fsk_items"]


def test_role_bascule_seulement_si_le_job_sert():
    p = par_nom()
    noms = [x["name"] for x in taches()]
    garde = p["Falcosidekick actif et lancé au démarrage (le job Nomad n'existe pas encore)"]
    assert "not fsk_job_present" in garde["when"]
    arret = p["Unité falcosidekick désactivée et arrêtée (le job Nomad est la seule source)"]
    assert arret["ansible.builtin.systemd_service"]["enabled"] is False
    assert "masked" not in arret["ansible.builtin.systemd_service"]
    assert "(fsk_job_sert.status | default(0)) == 200" in arret["when"]
    reprise = p["Le job falcosidekick ne sert pas ici, l'unité reprend (réessai au prochain passage qui rejoue ce rôle)"]
    assert reprise["ansible.builtin.systemd_service"]["state"] == "started"
    assert "(fsk_job_sert.status | default(0)) != 200" in reprise["when"]
    assert noms.index("Unité falcosidekick arrêtée, le job Nomad prend le port 2801") < noms.index(
        "Le job falcosidekick sert sur cette machine (127.0.0.1:2801/healthz répond)")


def test_pannes_connues_ecrites():
    assert os.path.isfile(os.path.join(RACINE, "docs", "erreurs_connues", "falco.md"))


# Coordination 19/12 09:21Z : « Va pour Docker avec image officielle et cpu_hard_limit, un job à la fois, prouvé avant le
# suivant (node_exporter puis falcosidekick). » raw_exec n'a aucune limite de CPU ; le pilote docker la tient.
# Rouge sur main : un seul groupe raw_exec.
def groupe(nom):
    t = job()
    i = t.index('group "%s"' % nom)
    j = t.find("\n  group ", i + 1)
    return t[i:j if j > 0 else len(t)]


def test_docker_image_officielle_tenue_a_sa_part():
    g = groupe("docker")
    assert re.search(r'attribute = "\$\{attr\.driver\.docker\}"\s*\n\s*value\s*=\s*"1"', g)
    assert 'driver = "docker"' in g
    assert "cpu_hard_limit = true" in g
    assert re.search(r'image\s+= "falcosecurity/falcosidekick:\$\{local.falcosidekick_image\}"', g)
    # Falco écrit sur 127.0.0.1:2801 de la machine : réseau de la machine, aucune publication de port
    assert 'network_mode = "host"' in g
    assert '"/secrets/config.yaml"' in g
    # l'image tourne en utilisateur 1234 : la config 0600 lui appartient
    assert re.search(r'uid\s+= 1234', g) and re.search(r'gid\s+= 1234', g)


def test_image_et_binaire_meme_version_vus_par_renovate():
    t = job()
    assert re.search(r'# renovate: datasource=docker depName=falcosecurity/falcosidekick\n\s*falcosidekick_image\s+= '
                     r'"[0-9.]+@sha256:[0-9a-f]{64}"', t)
    v = re.search(r'falcosidekick_version\s+=\s+"([^"]+)"', t).group(1)
    assert re.search(r'falcosidekick_image\s+= "%s@' % re.escape(v), t)


def test_binaire_garde_pour_les_clients_sans_docker():
    g = groupe("binaire")
    assert re.search(r'attribute = "\$\{attr\.driver\.docker\}"\s*\n\s*operator\s*=\s*"is_not_set"', g)
    assert 'driver = "raw_exec"' in g
    assert 'checksum = "sha256:${local.falcosidekick_sha256}"' in g


def test_deux_groupes_meme_port_et_meme_config():
    for nom in ("docker", "binaire"):
        g = groupe(nom)
        assert "static = 2801" in g
        assert "data        = local.falcosidekick_config" in g
