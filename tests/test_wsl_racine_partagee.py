"""Panne connue node_exporter.md ligne 7 (19/12 18:17Z, portable_linux) : dans WSL2, / est privé, Docker refuse le
montage /:/host:ro,rslave de node-exporter. Le rôle nomad pose, sur les clients WSL, un complément de l'unité docker qui
rend / rshared à chaque départ de Docker, et relit l'unité quand il change."""
import os

import yaml

from conftest import RACINE


def _bloc():
    with open(os.path.join(RACINE, "roles/nomad/tasks/docker.yml"), encoding="utf-8") as f:
        return next(t for t in yaml.safe_load(f) if "block" in t)["block"]


def test_racine_rshared_a_chaque_depart_de_docker_sur_wsl():
    bloc = _bloc()
    noms = [t["name"] for t in bloc]
    unite = next(t for t in bloc if t["name"].startswith("Racine partagée dans WSL2"))
    copie = unite["ansible.builtin.copy"]
    assert copie["dest"] == "/etc/systemd/system/docker.service.d/racine-partagee.conf"
    assert "ExecStartPre=/usr/bin/mount --make-rshared /" in copie["content"]
    assert unite["when"] == "nomad_wsl | default(false)" and unite["register"] == "nomad_docker_racine"
    dossier = noms.index("Dossier des compléments de l'unité docker (WSL2)")
    docker = next(t for t in bloc if t["name"].startswith("Docker démarré à chaque démarrage"))
    assert dossier < noms.index(unite["name"]) < noms.index(docker["name"])
    s = docker["ansible.builtin.systemd_service"]
    assert "nomad_docker_racine is changed" in s["state"] and "nomad_docker_racine is changed" in s["daemon_reload"]
