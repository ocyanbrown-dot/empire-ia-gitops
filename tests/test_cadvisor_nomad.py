"""Module 583 cAdvisor (Ocyan 19/12 06:14Z : « Je dis oui pour C Advisor ») : job Nomad system, un par client Linux, qui
publie pour Prometheus le CPU, la mémoire et le swap de chaque conteneur ET de chaque unité systemd (--docker_only=false).
Tour et VPS : image officielle avec les options du README (privileged, montages en lecture seule, /dev/kmsg), ce que le
pilote docker de Nomad refuse par défaut ; portable_linux (sans Docker) : binaire officiel de la release, somme vérifiée.
Rouge sur main : le job, sa fiche, son objectif et ses règles n'existent pas ; le pilote docker refuse privileged."""
import json
import os
import re

import jinja2
import yaml

from conftest import RACINE

# Mesures coupées par défaut par cAdvisor (cmd/cadvisor.go, ignoreMetrics, relu le 19/12), plus nos deux ajouts.
DEFAUT_CADVISOR = {"advtcp", "cpu_topology", "cpuset", "hugetlb", "memory_numa", "process", "referenced_memory",
                   "resctrl", "sched", "tcp", "udp"}
AJOUTS = {"disk", "percpu"}


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def job():
    return lire("nomad", "jobs", "cadvisor.nomad.hcl")


def groupe(nom):
    t = job()
    i = t.index('group "%s"' % nom)
    j = t.find("\n  group ", i + 1)
    return t[i:j if j > 0 else len(t)]


def test_job_system_sur_chaque_client_linux_du_maillage():
    t = job()
    assert re.search(r'(?m)^job "cadvisor"', t)
    assert 'type        = "system"' in t
    assert re.search(r'attribute = "\$\{attr\.kernel\.name\}"\s*\n\s*value\s*=\s*"linux"', t)
    assert re.search(r'attribute = "\$\{meta\.maillage_ip\}"\s*\n\s*operator\s*=\s*"is_set"', t)
    assert re.search(r"(?m)^# vps : \S", t)
    assert "Windows" in t  # raison écrite : cAdvisor ne lit que les cgroups de Linux


def test_docker_sur_tour_et_vps_avec_les_options_du_readme():
    g = groupe("docker")
    assert re.search(r'attribute = "\$\{attr\.driver\.docker\}"\s*\n\s*value\s*=\s*"1"', g)
    assert 'driver = "docker"' in g
    assert re.search(r'image\s+= "ghcr.io/google/cadvisor:\$\{local.cadvisor_image\}"', g)
    assert "privileged = true" in g
    assert 'cgroupns = "host"' in g
    assert 'network_mode = "host"' in g
    assert 'host_path = "/dev/kmsg"' in g
    montages = re.findall(r'"(/[^"]*:[^"]*)"', g[g.index("volumes = ["):g.index("]", g.index("volumes = ["))])
    assert sorted(m.split(":")[0] for m in montages) == ["/", "/dev/disk/", "/sys", "/var/lib/docker/", "/var/run"]
    assert all(m.endswith(":ro") for m in montages), montages
    # la vérification de l'image lit localhost ; nous écoutons sur le maillage : coupée dans la tâche, pas le plugin
    assert re.search(r"healthchecks \{\s*disable = true\s*\}", g)


def test_image_et_binaire_figes_et_vus_par_renovate():
    t = job()
    assert re.search(r'# renovate: datasource=docker depName=ghcr\.io/google/cadvisor\n\s*cadvisor_image = '
                     r'"[0-9.]+@sha256:[0-9a-f]{64}"', t)
    assert re.search(r'# renovate: datasource=github-releases depName=google/cadvisor extractVersion=\S+\n'
                     r'\s*cadvisor_version = "[0-9.]+"', t)
    v = re.search(r'cadvisor_version\s+=\s+"([^"]+)"', t).group(1)
    assert re.search(r'cadvisor_sha256_version\s+=\s+"%s"' % re.escape(v), t)
    assert re.search(r'cadvisor_sha256\s+=\s+"[0-9a-f]{64}"', t)
    assert re.search(r'cadvisor_image = "%s@' % re.escape(v), t)  # image et binaire : même version
    g = groupe("binaire")
    assert re.search(r'attribute = "\$\{attr\.driver\.docker\}"\s*\n\s*operator\s*=\s*"is_not_set"', g)
    assert 'driver = "raw_exec"' in g
    assert not re.search(r"(?m)^\s*user\s*=", g)  # root : /dev/kmsg et cgroups de tous les utilisateurs
    assert 'checksum = "sha256:${local.cadvisor_sha256}"' in g


def test_options_unites_systemd_et_cout_bas():
    t = job()
    for opt in ("--listen_ip=${meta.maillage_ip}", "--port=${NOMAD_PORT_http}", "--docker_only=false",
                "--housekeeping_interval=30s", "--max_housekeeping_interval=60s"):
        assert '"%s"' % opt in t, opt
    coupees = set(re.search(r'"--disable_metrics=([a-z_,]+)"', t).group(1).split(","))
    assert coupees == DEFAUT_CADVISOR | AJOUTS
    for m in AJOUTS:  # chaque coupure ajoutée a sa raison écrite
        assert re.search(r"(?m)^\s*# - %s :" % m, t), m
    # les trois groupes : docker, docker_vps et binaire
    assert t.count("args = local.cadvisor_args") == 2 and "local.cadvisor_args)" in t


def test_service_trouve_par_prometheus_avec_sa_machine():
    for g in ("docker", "docker_vps", "binaire"):
        assert 'tags     = ["verite", "prometheus", "machine=${node.unique.name}"]' in groupe(g)
        assert 'address  = "${meta.maillage_ip}"' in groupe(g)
    p = lire("roles", "verite", "templates", "prometheus.yml.j2")
    i = p.index("job_name: nomad-services")
    bloc = p[i:p.index("- job_name:", i + 1)]
    assert '{source_labels: [__meta_nomad_tags], regex: ".*,machine=([^,]+),.*", target_label: machine}' in bloc


def test_pilote_docker_permet_privileged_et_montages():
    t = lire("roles", "nomad", "templates", "nomad.hcl.j2")
    rendu = jinja2.Environment().from_string(t).render(
        nomad_datacenter="empire", inventory_hostname="tour", groups={"nomad_serveurs": []}, nomad_classe="calcul",
        nomad_serveurs_adresses=["100.64.0.2"], nomad_cpu_reserve=100, nomad_memoire_reserve=256)
    i = rendu.index('plugin "docker"')
    bloc = rendu[i:]
    assert "allow_privileged = true" in bloc
    assert re.search(r"volumes \{\s*enabled = true\s*\}", bloc)


def test_regles_qui_tient_le_swap_par_unite():
    r = yaml.safe_load(jinja2.Template(lire("roles", "verite", "templates", "regles_verite.yml.j2")).render())
    records = {x["record"]: x["expr"] for g in r["groups"] for x in g["rules"] if "record" in x}
    for nom in ("service_systemd:swap:octets", "service_systemd:cpu:coeurs",
                "machine:service_systemd_swap_top5:octets", "machine:service_systemd_cpu_top5:coeurs"):
        assert nom in records, nom
    assert "container_memory_swap{job=\"cadvisor\"" in records["service_systemd:swap:octets"]
    assert os.path.isfile(os.path.join(RACINE, "outils", "tests_prometheus", "cadvisor.yml"))
    assert os.path.isfile(os.path.join(RACINE, "outils", "tests_prometheus", "sloth_cadvisor.yml"))


def test_fiche_objectif_et_registre():
    fiches = [m for m in json.loads(lire("docs", "SLO_MODULES.json"))["modules"] if m["cle_sonde"] == "cadvisor"]
    assert len(fiches) == 1
    f = fiches[0]
    assert f["decision"] == "décidé" and f["type"] == "cadencé" and f["sonde_slo"] == "slo-cadvisor"
    assert "06:14Z" in f["decide_par"]
    p = f["preuve"]
    assert p["copies"] == 3 and p["installe"] == {"nomad": "cadvisor"} and p["demarre"] == {"nomad": "cadvisor"}
    assert p["travail"] == {"sloth": [["cadvisor", "cadvisor-mesure-des-services"]]}
    slo = yaml.safe_load(lire("slo", "cadvisor.yaml"))
    assert slo["service"] == "cadvisor"
    requete = slo["slos"][0]["sli"]["raw"]["error_ratio_query"]
    assert 'container_cpu_usage_seconds_total{job="cadvisor", id="/"}' in requete  # le travail, pas seulement up
    assert "service_systemd:cpu:coeurs" in requete
    assert "cadvisor" in yaml.safe_load(lire("roles", "verite", "defaults", "main.yml"))["verite_slo"]
    assert re.search(r"(?m)^\| %d \| cAdvisor " % f["numero"], lire("docs", "REGISTRE_MODULES.md"))
    assert os.path.isfile(os.path.join(RACINE, "docs", "erreurs_connues", "cadvisor.md"))
