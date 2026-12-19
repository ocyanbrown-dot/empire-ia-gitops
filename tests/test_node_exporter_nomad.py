"""[F-27] (Ocyan 19/12 03:38Z, « pourquoi TOUT TOUT TOUT n'est pas un job nomad? ») : node_exporter, agent de mesure de
chaque machine (lot B de docs/NOMAD_PARTOUT.md), tourne en job Nomad system. Le rôle garde l'unité du paquet tant que
le job ne sert pas sur la machine et la masque seulement quand 127.0.0.1:9100 répond ; sinon il la relance.
Essai fait le 19/12 05:51Z avec Nomad 2.1.1 en mode dev : artefact téléchargé et vérifié, tâche lancée en nobody,
127.0.0.1:9100 et l'adresse de meta.maillage_ip servent 678 séries node_*.
Rouge sur main : le job n'existe pas et le rôle relance toujours l'unité du paquet."""
import os
import re

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def job():
    return lire("nomad", "jobs", "node-exporter.nomad.hcl")


def taches():
    return yaml.safe_load(lire("roles", "node_exporter", "tasks", "main.yml"))


def test_job_system_linux_sur_le_maillage():
    t = job()
    assert re.search(r'(?m)^job "node-exporter"', t)
    assert 'type        = "system"' in t
    assert re.search(r'attribute = "\$\{attr\.kernel\.name\}"\s*\n\s*value\s*=\s*"linux"', t)
    assert re.search(r'attribute = "\$\{meta\.maillage_ip\}"\s*\n\s*operator\s*=\s*"is_set"', t)
    assert "--web.listen-address=127.0.0.1:${NOMAD_PORT_metrics}" in t
    assert "--web.listen-address=${meta.maillage_ip}:${NOMAD_PORT_metrics}" in t
    assert "static = 9100" in t
    assert "--collector.systemd" in t
    assert 'user   = "nobody"' in t
    assert re.search(r"(?m)^# vps : \S", t)


def test_somme_et_version_ensemble():
    t = job()
    v = re.search(r'node_exporter_version\s+=\s+"([^"]+)"', t).group(1)
    assert re.search(r'node_exporter_sha256_version\s+=\s+"%s"' % re.escape(v), t)
    assert re.search(r'node_exporter_sha256\s+=\s+"[0-9a-f]{64}"', t)
    assert "checksum = \"sha256:${local.node_exporter_sha256}\"" in t


def test_role_bascule_seulement_si_le_job_sert():
    noms = [x["name"] for x in taches()]
    assert "Job Nomad node-exporter lu sur le serveur" in noms
    par_nom = {x["name"]: x for x in taches()}
    garde = par_nom["Node_exporter actif et lancé au démarrage (le job Nomad n'existe pas encore)"]
    assert "not ne_job_present" in garde["when"]
    masque = par_nom["Unité du paquet désactivée et masquée (le job Nomad est la seule source)"]
    assert masque["ansible.builtin.systemd_service"]["masked"] is True
    assert "(ne_job_sert.status | default(0)) == 200" in masque["when"]
    reprise = par_nom["Le job ne sert pas ici, l'unité du paquet reprend (réessai au passage suivant)"]
    assert reprise["ansible.builtin.systemd_service"]["state"] == "started"
    assert "(ne_job_sert.status | default(0)) != 200" in reprise["when"]
    assert noms.index("Unité du paquet arrêtée, le job Nomad prend le port 9100") < noms.index(
        "Le job Nomad sert sur cette machine (127.0.0.1:9100 répond)")


def test_pannes_connues_ecrites():
    assert os.path.isfile(os.path.join(RACINE, "docs", "erreurs_connues", "node_exporter.md"))
