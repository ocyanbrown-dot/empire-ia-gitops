"""Liaison de service any-to-any (Ocyan 31/12) : chaque worker Prefect résout le serveur par le catalogue
Nomad (nomadService « prefect-server »), jamais par une adresse codée en dur ni par un tunnel. Autoroute
directe vers le serveur où que Nomad le place, aucun appareil exclu.

Rouge sur main (groupes linux/vps figés en 127.0.0.1:4200 — qui n'est « local » que sur la tour et passe
par le tunnel autossh sur le VPS — et conteneur figé en 100.64.0.2:4200) ; vert avec le correctif.
"""
import os
import re

from conftest import RACINE

JOB = open(os.path.join(RACINE, "nomad/jobs/prefect-worker.nomad.hcl"), encoding="utf-8").read()


def _groupes(txt):
    d = {}
    for p in re.split(r'\n  group "', txt)[1:]:
        d[p.split('"', 1)[0]] = p
    return d


def test_aucune_adresse_prefect_codee_en_dur():
    # Plus aucun PREFECT_API_URL figé vers une IP ou un loopback : ni le 127.0.0.1 « local » (tunnel autossh
    # sur le VPS), ni le 100.64.0.2 codé en dur du conteneur.
    assert 'PREFECT_API_URL                    = "http://127.0.0.1:4200/api"' not in JOB
    assert 'PREFECT_API_URL                    = "http://100.64.0.2:4200/api"' not in JOB


def test_groupes_linux_vps_conteneur_par_le_catalogue():
    g = _groupes(JOB)
    for nom in ("linux", "vps", "conteneur"):
        assert nom in g, nom
        assert 'PREFECT_API_URL=http://{{ range nomadService "prefect-server" }}{{ .Address }}:{{ .Port }}{{ end }}/api' in g[nom], nom
        assert 'destination = "secrets/prefect-api.env"' in g[nom], nom


def test_windows_joint_le_serveur_par_le_maillage_pas_un_tunnel():
    # Le worker Windows prend l'adresse du maillage de son profil Prefect : aucun 127.0.0.1 « local » ni tunnel.
    g = _groupes(JOB)
    assert "windows" in g
    assert "127.0.0.1:4200" not in g["windows"]
