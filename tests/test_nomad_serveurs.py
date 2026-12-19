"""Ocyan 19/12 04:39Z : « Oui, ajoute un serveur nomade par appareil. » Un seul cluster Nomad (un seul Raft) sur les
3 appareils. Doc officielle (Consensus Protocol) : 3 serveurs tolèrent 1 panne, 2 serveurs n'en tolèrent aucune et
demandent les deux pour le quorum (pire qu'un seul). Donc :
- le nombre de serveurs de l'inventaire est toujours impair (test statique nomad_serveurs_impair) ;
- chaque serveur rejoint les autres par le maillage (server_join.retry_join) et revient après un arrêt
  (rejoin_after_leave : le portable qui dort) ;
- chaque client, Linux et Windows, connaît tous les serveurs (une tour éteinte ne coupe plus les clients).
Rouge sur main : un seul serveur codé en dur (nomad_serveur_adresse), ni retry_join, ni rejoin_after_leave, ni test."""
import os
import shutil

import jinja2
import yaml

from conftest import RACINE


def _env():
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(RACINE), undefined=jinja2.StrictUndefined)
    # Filtre « extract » d'Ansible (ansible.builtin.extract) : conteneur[élément][clé].
    env.filters["extract"] = lambda item, conteneur, cle=None: conteneur[item] if cle is None else conteneur[item][cle]
    return env


def _rendre(chemin, hote, serveurs, ips):
    hostvars = {h: {"maillage_ip": ip} for h, ip in ips.items()}
    groupes = {"nomad_serveurs": serveurs}
    contexte = {
        "inventory_hostname": hote, "groups": groupes, "hostvars": hostvars,
        "nomad_datacenter": "empire", "nomad_classe": "calcul", "nomad_memoire_reserve": 512,
        "nomad_cpu_reserve": 200, "nomad_cpu_reserve_mesuree": 300, "nomad_raft_multiplier": 1,
        "nomad_serveurs_adresses": [ips[s] for s in serveurs],
    }
    return _env().get_template(chemin).render(**contexte)


def test_serveurs_impairs_dans_inventaire(charger):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["nomad_serveurs_impair"](RACINE) == []
    inv = yaml.safe_load(open(os.path.join(RACINE, "inventory/hosts.yml"), encoding="utf-8"))
    serveurs = list(inv["all"]["children"]["nomad_serveurs"]["hosts"])
    assert len(serveurs) % 2 == 1


def test_deux_serveurs_refuses(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "inventory"), copie / "inventory")
    p = copie / "inventory/hosts.yml"
    t = p.read_text(encoding="utf-8")
    assert "    nomad_serveurs:\n      hosts:\n        tour:\n" in t
    p.write_text(t.replace("    nomad_serveurs:\n      hosts:\n        tour:\n",
                           "    nomad_serveurs:\n      hosts:\n        tour:\n        vps:\n"), encoding="utf-8")
    assert any("impair" in f for f in regles.TESTS["nomad_serveurs_impair"](str(copie)))


def test_trois_serveurs_un_seul_cluster():
    ips = {"tour": "100.64.0.2", "vps": "100.64.0.1", "portable-wsl": "100.64.0.4"}
    serveurs = ["tour", "vps", "portable-wsl"]
    hcl = _rendre("roles/nomad/templates/nomad.hcl.j2", "vps", serveurs, ips)
    assert "bootstrap_expect = 3" in hcl
    assert "rejoin_after_leave = true" in hcl
    assert 'retry_join = ["100.64.0.2", "100.64.0.4"]' in hcl
    assert "raft_multiplier  = 1" in hcl
    assert 'servers    = ["100.64.0.2", "100.64.0.1", "100.64.0.4"]' in hcl


def test_client_seul_connait_tous_les_serveurs():
    ips = {"tour": "100.64.0.2", "vps": "100.64.0.1", "portable-wsl": "100.64.0.4"}
    serveurs = ["tour", "vps", "portable-wsl"]
    hcl = _rendre("roles/nomad/templates/nomad.hcl.j2", "client-x", serveurs, ips)
    assert "server {" not in hcl
    assert 'servers    = ["100.64.0.2", "100.64.0.1", "100.64.0.4"]' in hcl
    defauts = open(os.path.join(RACINE, "roles/portable_windows/templates/nomad.hcl.j2"), encoding="utf-8").read()
    assert "nomad_serveurs_adresses" in defauts
    assert "nomad_serveurs_adresses" in open(os.path.join(RACINE, "group_vars/all.yml"), encoding="utf-8").read()


def test_un_serveur_aujourd_hui_inchange():
    """Rien ne change sur les machines tant que l'inventaire garde un seul serveur : même bootstrap_expect, même
    adresse de serveur pour les clients, aucun retry_join vide."""
    hcl = _rendre("roles/nomad/templates/nomad.hcl.j2", "tour", ["tour"], {"tour": "100.64.0.2"})
    assert "bootstrap_expect = 1" in hcl
    assert "retry_join" not in hcl
    assert 'servers    = ["100.64.0.2"]' in hcl


def test_latence_lue_dans_le_prometheus_de_la_tour():
    """Lu le 19/12 06:45Z dans etat/nomad_lecture.txt : les trois requêtes de latence n'avaient aucune réponse. Le play
    tourne sur le VPS (contrôleur) et Prometheus est sur la tour : 127.0.0.1:9095 ne répond pas sur le VPS, et curl -s
    taisait l'erreur. L'adresse est celle de la tour sur le maillage, et curl dit son erreur."""
    site = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    taches = [t for p in site for t in (p.get("tasks") or []) if t.get("name", "").startswith("Serveur Nomad lu")]
    assert taches, "tâche « Serveur Nomad lu » absente de site.yml"
    t = taches[0]
    assert t["environment"]["PROM_URL"] == "http://{{ nomad_serveur_adresse }}:{{ prometheus_port | default(9095) }}"
    assert "curl -sS " in t["ansible.builtin.shell"]


def test_latence_tour_portable_mesuree():
    """Coordinateur 19/12 09:07Z : rouvrir les 3 serveurs avec une mesure de latence entre la tour et le portable. Seul
    le VPS était sondé par icmp_maillage (lu le 19/12 09:01Z : une seule série, machine=vps)."""
    conf = open(os.path.join(RACINE, "roles", "verite", "templates", "prometheus.yml.j2"), encoding="utf-8").read()
    bloc = conf.split("job_name: icmp_maillage", 1)[1].split("job_name:", 1)[0]
    assert "verite_portable_maillage" in bloc and "machine: portable" in bloc
    defauts = yaml.safe_load(open(os.path.join(RACINE, "roles", "verite", "defaults", "main.yml"), encoding="utf-8"))
    assert defauts["verite_portable_maillage"] == "100.64.0.3"


def test_cpu_par_service_du_vps_lu_par_cadvisor():
    """Preuve demandée avant le retrait de eau_cause.py (pièce maison, #19) : le CPU par unité systemd du VPS, unités
    --user comprises, lu dans Prometheus (cAdvisor, règle service_systemd:cpu:coeurs) et écrit à côté du relevé
    maison, pour les comparer."""
    site = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    t = [t for p in site for t in (p.get("tasks") or []) if t.get("name", "").startswith("Serveur Nomad lu")][0]
    assert 'service_systemd:cpu:coeurs{machine="vps"}' in t["environment"]["Q_SERVICES_VPS"]
    assert "$Q_SERVICES_VPS" in t["ansible.builtin.shell"]


def test_groupes_des_agents_et_collecteur_systemd_lus():
    """Coordination 19/12 09:21Z : chaque agent passé en image Docker (node-exporter puis falcosidekick) est prouvé avant
    le suivant. La preuve se lit dans etat/nomad_lecture.txt : groupe placé sur chaque machine (docker ou binaire),
    et collecteur systemd de node_exporter qui répond sur chaque machine (non prouvé dans l'essai, bac à sable sans
    systemd). Rouge sur main : la lecture ne dit ni l'un ni l'autre."""
    site = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    t = [t for p in site for t in (p.get("tasks") or []) if t.get("name", "").startswith("Serveur Nomad lu")][0]
    sh = t["ansible.builtin.shell"]
    assert "for j in node-exporter falcosidekick cadvisor netdata prometheus-mcp; do" in sh
    assert "nomad job status -address=http://{{ nomad_serveur_adresse }}:4646 $j" in sh
    assert t["environment"]["Q_SYSTEMD"] == 'node_scrape_collector_success{collector="systemd"}'
    assert "$Q_SYSTEMD" in sh


def test_cause_des_echecs_lue_dans_nomad():
    """[R-16] cause vérifiée, jamais supposée. Le 19/12 10:03Z, le groupe docker de node-exporter échoue sur la tour et
    le collecteur systemd vaut 0 sur le VPS : la lecture écrit les événements de la dernière allocation en échec de
    chaque groupe et les erreurs du journal de chaque allocation en marche. Rouge sur main : ni l'un ni l'autre."""
    site = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    t = [t for p in site for t in (p.get("tasks") or []) if t.get("name", "").startswith("Serveur Nomad lu")][0]
    sh = t["ansible.builtin.shell"]
    assert 'eq .ClientStatus "failed"' in sh and "sed -n '/^Recent Events/,/^$/p'" in sh
    assert 'eq .ClientStatus "running"' in sh and "nomad alloc logs" in sh and "-stderr" in sh


def test_netdata_lu_avec_les_autres_agents():
    """Netdata passe en job Nomad (PR 547) : sa preuve se lit dans etat/nomad_lecture.txt comme celle des autres agents.
    Rouge sur main : la boucle ne lit pas le job netdata."""
    site = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    t = [t for p in site for t in (p.get("tasks") or []) if t.get("name", "").startswith("Serveur Nomad lu")][0]
    assert "for j in node-exporter falcosidekick cadvisor netdata prometheus-mcp; do" in t["ansible.builtin.shell"]


def test_prometheus_mcp_lu_avec_les_autres_jobs():
    """Sonde Gatus modules/prometheus-mcp rouge à 16:46Z (19/12) sans cause lue : etat/nomad_lecture.txt ne lisait pas
    le job prometheus-mcp (PR 557). Rouge sur main : la boucle ne lit pas ce job, donc ni ses allocations ni ses erreurs."""
    site = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    t = [t for p in site for t in (p.get("tasks") or []) if t.get("name", "").startswith("Serveur Nomad lu")][0]
    assert "for j in node-exporter falcosidekick cadvisor netdata prometheus-mcp; do" in t["ansible.builtin.shell"]
