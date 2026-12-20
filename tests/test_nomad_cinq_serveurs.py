"""Ocyan 20/12 15:07Z (« Parfait. Rappelle toi en », docs/RAPPELS.md [R-29]) : Nomad à 5 serveurs sur les machines
toujours allumées et branchées (VPS, tour, portables 1 à 3) ; l'EliteBook (portable_linux) client seulement, parce qu'il
bouge : il était le chef quand la coupure de 3 h 18 ET le 20/12 a laissé le cluster sans chef jusqu'à 3 h 50.
5 serveurs tolèrent 2 pannes (doc Consensus Protocol de Nomad, tableau des serveurs).
Rouge sur main : 3 serveurs, dont l'EliteBook ; aucun port de Raft ni de Serf ouvert dans ufw des portables."""
import os

import yaml

from conftest import RACINE


def _inv():
    return yaml.safe_load(open(os.path.join(RACINE, "inventory/hosts.yml"), encoding="utf-8"))["all"]["children"]


def test_cinq_serveurs_sur_les_machines_toujours_allumees():
    serveurs = sorted(_inv()["nomad_serveurs"]["hosts"])
    assert serveurs == ["empire-ia-portable1", "empire-ia-portable2", "empire-ia-portable3", "tour", "vps"]


def test_elitebook_client_seulement():
    inv = _inv()
    assert "portable_linux" not in inv["nomad_serveurs"]["hosts"]
    assert "portable_linux" in inv["nomad_clients"]["hosts"]


def test_chaque_serveur_a_son_adresse_du_maillage():
    for hote in _inv()["nomad_serveurs"]["hosts"]:
        hv = yaml.safe_load(open(os.path.join(RACINE, f"host_vars/{hote}.yml"), encoding="utf-8"))
        assert str(hv["maillage_ip"]).startswith("100.64."), hote


def test_raft_et_serf_ouverts_au_maillage_sur_les_serveurs():
    taches = yaml.safe_load(open(os.path.join(RACINE, "roles/nomad/tasks/main.yml"), encoding="utf-8"))
    ufw = [t for t in taches if "community.general.ufw" in t]
    assert ufw, "aucune règle ufw pour Raft et Serf"
    t = ufw[0]
    assert t["community.general.ufw"]["from_ip"] == "100.64.0.0/10"
    assert {(i["port"], i["proto"]) for i in t["loop"]} == {("4647", "tcp"), ("4648", "tcp"), ("4648", "udp")}
    assert "inventory_hostname in groups['nomad_serveurs']" in t["when"]
