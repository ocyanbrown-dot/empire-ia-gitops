"""Ocyan 19/12 04:39Z : « Oui, ajoute un serveur nomade par appareil. » 19/12 16:01Z, sur le report du VPS et du
portable comme serveurs : « c'est inacceptable ». Activation des 3 serveurs (tour, VPS, Ubuntu WSL2 du portable).

Mesures lues avant (etat/nomad_lecture.txt, Prometheus de la tour, 19/12 15:40Z, blackbox icmp) : tour vers VPS 26,8 ms
en médiane et 35,4 ms au 99e centile sur 1 h, chemin direct (etat/maillage.txt) ; tour vers portable 2,1 ms et 3,3 ms.
Doc officielle : « sub 10 millisecond » est attendu entre serveurs, sans « must » ; raft_multiplier (1 à 10) relâche les
délais de Raft pour un réseau lent ou un CPU affamé (VPS bridé, vol de CPU de 69 % mesuré le 18/12, [R-05]).
Coût mesuré : l'agent Nomad de la tour (chef du cluster, serveur et client, 28 jobs) prend 0,6 % d'un cœur en moyenne
depuis son départ (etat/eau_top_tour.txt, 19/12 10:12 ET).
Étape 1 (PR 554, fusionnée 16:13Z) : raft_multiplier 5, ports de Raft et de Serf ouverts dans le pare-feu Hyper-V du
portable (règles relevées posées à 16:56Z, etat/portable_wsl_etat.txt), alerte NomadSansTolerance.
Étape 2 : rouge sur main, un seul serveur dans l'inventaire ; les 3 entrent dans le même commit (jamais 2)."""
import os

import yaml

from conftest import RACINE


def _yaml(chemin):
    return yaml.safe_load(open(os.path.join(RACINE, chemin), encoding="utf-8"))


def test_serveurs_dans_l_inventaire():
    # 20/12 ([R-29]) : 5 serveurs, l'EliteBook client seulement (tests/test_nomad_cinq_serveurs.py).
    serveurs = list(_yaml("inventory/hosts.yml")["all"]["children"]["nomad_serveurs"]["hosts"])
    assert len(serveurs) == 5 and "portable_linux" not in serveurs


def test_delais_de_raft_relaches_pour_le_vps():
    m = _yaml("group_vars/all.yml")["nomad_raft_multiplier"]
    assert 2 <= m <= 10


def test_raft_et_serf_ouverts_au_maillage_dans_hyperv():
    regles = _yaml("roles/portable_windows/defaults/main.yml")["portable_wsl_ports_entrants"]
    vus = {(r["ports"], r.get("protocole", "TCP")) for r in regles}
    assert {("4647", "TCP"), ("4648", "TCP"), ("4648", "UDP")} <= vus
    script = open(os.path.join(RACINE, "roles/portable_windows/tasks/wsl.yml"), encoding="utf-8").read()
    assert "-Protocol $proto" in script


def test_alerte_quand_le_cluster_ne_tolere_plus_de_panne():
    regles = open(os.path.join(RACINE, "roles/verite/templates/regles_verite.yml.j2"), encoding="utf-8").read()
    bloc = regles.split("alert: NomadSansTolerance", 1)[1].split("- alert:", 1)[0]
    assert "nomad_nomad_autopilot_failure_tolerance" in bloc
