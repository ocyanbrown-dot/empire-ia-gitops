"""Ocyan 19/12 16:01Z, oui à Docker Engine dans l'Ubuntu de WSL2 du portable (issue #237) : « oh que oui. En autant que
docker ne prennent pas toute la place de mon stockage de portable ». Docker Engine (module 124, dépôt apt officiel de
Docker) est posé par le rôle nomad seulement où host_vars le demande, seulement quand le disque de la machine tient sous
la taille max écrite (portable_wsl_disque_max_go, une seule source), avec la rotation des journaux et le ménage du
cache de construction officiels de Docker (daemon.json)."""
import json

import yaml

from conftest import RACINE


def _lire(p):
    return open(RACINE + "/" + p, encoding="utf-8").read()


def test_docker_demande_pour_portable_linux_seulement():
    assert yaml.safe_load(_lire("host_vars/portable_linux.yml")).get("nomad_docker") is True
    for h in ("tour", "vps"):
        assert not (yaml.safe_load(_lire("host_vars/%s.yml" % h)) or {}).get("nomad_docker"), h


def test_role_nomad_inclut_docker_sous_condition():
    taches = yaml.safe_load(_lire("roles/nomad/tasks/main.yml"))
    inc = [t for t in taches if "docker.yml" in str(t.get("ansible.builtin.include_tasks", ""))]
    assert inc and "nomad_docker" in str(inc[0].get("when"))


def test_docker_officiel_borne_et_range():
    texte = _lire("roles/nomad/tasks/docker.yml")
    taches = yaml.safe_load(texte)
    assert "https://download.docker.com/linux/ubuntu" in texte and "docker-ce" in texte
    assert "df -B1 --output=size /" in texte and "nomad_docker_disque_ok" in texte
    blocs = [t for t in taches if "block" in t]
    assert blocs and "nomad_docker_disque_ok" in str(blocs[0].get("when"))
    defauts = _lire("roles/nomad/defaults/main.yml")
    assert "portable_wsl_disque_max_go" in defauts and "/../portable_windows/defaults/main.yml" in defauts
    daemon = [t for t in blocs[0]["block"] if "daemon.json" in str(t)][0]
    contenu = json.loads(daemon["ansible.builtin.copy"]["content"])
    assert contenu["log-opts"]["max-size"] and contenu["builder"]["gc"]["enabled"] is True


def test_essai_a_blanc_propre_avant_docker():
    """gitops_racine commence par un essai à blanc (check mode) : sans Docker, l'installation y est sautée."""
    taches = yaml.safe_load(_lire("roles/nomad/tasks/docker.yml"))
    bloc = [t for t in taches if "block" in t][0]
    conditions = " ".join(bloc["when"]) if isinstance(bloc["when"], list) else bloc["when"]
    assert "ansible_check_mode" in conditions and "dockerd" in conditions
