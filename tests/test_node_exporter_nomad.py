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
    reprise = par_nom["Le job ne sert pas ici, l'unité du paquet reprend (réessai au prochain passage qui rejoue ce rôle)"]
    assert reprise["ansible.builtin.systemd_service"]["state"] == "started"
    assert "(ne_job_sert.status | default(0)) != 200" in reprise["when"]
    assert noms.index("Unité du paquet arrêtée, le job Nomad prend le port 9100") < noms.index(
        "Le job Nomad sert sur cette machine (127.0.0.1:9100 répond)")


def test_pannes_connues_ecrites():
    assert os.path.isfile(os.path.join(RACINE, "docs", "erreurs_connues", "node_exporter.md"))


# Coordination 19/12 09:21Z (sur la comparaison postée dans #239) : « Va pour Docker avec image officielle et
# cpu_hard_limit, un job à la fois, prouvé avant le suivant (node_exporter puis falcosidekick). Ancien chemin gardé tant
# que le nouveau ne répond pas. » raw_exec n'a aucune limite de CPU dans Nomad ; le pilote docker la tient
# (cpu_hard_limit). Rouge sur main : un seul groupe raw_exec, aucune limite dure.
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
    assert re.search(r'image\s+= "prom/node-exporter:\$\{local.node_exporter_image\}"', g)
    # options du README officiel (docker run --net=host --pid=host -v /:/host:ro,rslave --path.rootfs=/host)
    assert 'network_mode = "host"' in g
    assert 'pid_mode     = "host"' in g
    assert re.search(r'source\s+= "/"\s*\n\s*target\s+= "/host"\s*\n\s*readonly\s+= true', g)
    assert 'propagation = "rslave"' in g
    assert '"--path.rootfs=/host"' in g
    assert '"--collector.textfile.directory=/host${local.textfile}"' in g
    # collecteur systemd : le bus D-Bus de la machine, lu dans le montage /host
    assert 'DBUS_SYSTEM_BUS_ADDRESS = "unix:path=/host/run/dbus/system_bus_socket"' in g


def test_image_et_binaire_meme_version_vus_par_renovate():
    t = job()
    assert re.search(r'# renovate: datasource=docker depName=prom/node-exporter\n\s*node_exporter_image\s+= '
                     r'"v[0-9.]+@sha256:[0-9a-f]{64}"', t)
    v = re.search(r'node_exporter_version\s+=\s+"([^"]+)"', t).group(1)
    assert re.search(r'node_exporter_image\s+= "v%s@' % re.escape(v), t)


def test_binaire_garde_pour_les_clients_sans_docker():
    g = groupe("binaire")
    assert re.search(r'attribute = "\$\{attr\.driver\.docker\}"\s*\n\s*operator\s*=\s*"is_not_set"', g)
    assert 'driver = "raw_exec"' in g
    assert 'checksum = "sha256:${local.node_exporter_sha256}"' in g


def test_groupes_memes_adresses_et_meme_port():
    for nom in ("docker", "docker_cpu_lent", "docker_tour", "binaire"):
        g = groupe(nom)
        assert "static = 9100" in g
        assert 'address  = "${meta.maillage_ip}"' in g
    t = job()
    assert t.count("args = local.node_exporter_args") + t.count("local.node_exporter_args)") == 4


def test_udev_de_la_machine():
    assert '"--path.udev.data=/host/run/udev/data"' in groupe("docker")


def test_pilote_docker_permet_pid_host():
    import jinja2
    rendu = jinja2.Environment().from_string(lire("roles", "nomad", "templates", "nomad.hcl.j2")).render(
        nomad_datacenter="empire", inventory_hostname="tour", groups={"nomad_serveurs": []}, nomad_classe="calcul",
        nomad_serveurs_adresses=["100.64.0.2"], nomad_cpu_reserve=100, nomad_memoire_reserve=256)
    bloc = rendu[rendu.index('plugin "docker"'):]
    assert re.search(r'allowed_modes \{\s*pid = \["", "host"\]\s*\}', bloc)


def test_collecteur_systemd_hors_du_profil_apparmor_de_docker():
    """Cause lue le 19/12 10:30Z dans etat/nomad_lecture.txt (allocation 7d569b49 du VPS) : « couldn't get dbus
    connection: An AppArmor policy prevents this sender from sending this message » (profil docker-default d'Ubuntu).
    Même panne et même résolution upstream : prometheus/node_exporter#3117 (conteneur sans confinement AppArmor).
    Rouge sur main : le conteneur garde le profil docker-default, collecteur systemd à 0 sur le VPS."""
    assert re.search(r'security_opt\s*=\s*\["apparmor=unconfined"\]', groupe("docker"))


# Alerte TacheNomadAuBoutDeSaPart du 24/12 (issue #730) : sur portable4 (Pentium N3540), 100 MHz tenus par
# cpu_hard_limit = 5 % d'un coeur ; chaque collecte depassait les 10 s de Prometheus, up = 0 de 05:14Z a 08:07Z.
# Rouge sur main : aucun groupe pour ce processeur.
def test_processeur_lent_a_sa_propre_part():
    lent, normal = groupe("docker_cpu_lent"), groupe("docker")
    modele = r'attribute = "\$\{attr\.cpu\.modelname\}"\s*\n(?:\s*operator\s*=\s*"!="\s*\n)?\s*value\s*=\s*"([^"]+)"'
    assert re.search(modele, lent).group(1) == re.search(modele, normal).group(1)
    assert re.search(r'operator\s*=\s*"!="', normal)
    assert not re.search(r'operator\s*=\s*"!="', lent)
    assert "cpu_hard_limit = true" in lent
    assert int(re.search(r"(?m)^\s*cpu\s*=\s*(\d+)", lent).group(1)) >= 600
    assert int(re.search(r"(?m)^\s*cpu\s*=\s*(\d+)", normal).group(1)) == 100


def test_tour_a_sa_part_et_ignore_les_montages_nomad():
    """#797 : à 100 MHz et 128 Mo, tué par manque de mémoire et plus de 25 s par collecte (29/12)."""
    tour, normal = groupe("docker_tour"), groupe("docker")
    modele = "Intel(R) Core(TM) i5-3470 CPU @ 3.20GHz"
    assert modele in tour and '"!="' not in tour
    assert re.search(r'operator\s*=\s*"!="\s*\n\s*value\s*=\s*"' + re.escape(modele), normal)
    assert "cpu_hard_limit = true" in tour
    assert int(re.search(r"(?m)^\s*cpu\s*=\s*(\d+)", tour).group(1)) >= 600
    assert int(re.search(r"(?m)^\s*memory_max\s*=\s*(\d+)", tour).group(1)) >= 256
    motif = re.search(r"--collector\.filesystem\.mount-points-exclude=([^\"]+)", tour).group(1)
    assert re.search(motif, "/opt/nomad/data/alloc/abc/commande/secrets")
    for garde in ("/", "/boot", "/mnt/hdd", "/opt/nomad/data"):
        assert not re.search(motif, garde)
