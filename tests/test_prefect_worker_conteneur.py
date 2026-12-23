"""Issue #237 : le worker Prefect du portable tourne dans l'Ubuntu de WSL2, en conteneur Docker tenu à sa part
(cpu_hard_limit), image officielle figée par digest ; jamais en raw_exec sur un client sans binaire prefect."""
import os
import re

import yaml

from conftest import RACINE


def lire(*p):
    with open(os.path.join(RACINE, *p), encoding="utf-8") as f:
        return f.read()


JOB = lire("nomad/jobs/prefect-worker.nomad.hcl")


def _groupe(nom):
    m = re.search(r'(?ms)^  group "%s" \{\n(.*?)^  \}\n' % nom, JOB)
    assert m, "groupe %s absent" % nom
    return m.group(1)


def test_groupe_conteneur_docker_plafond_dur():
    g = _groupe("conteneur")
    assert 'driver       = "docker"' in g
    assert "cpu_hard_limit = true" in g
    assert re.search(r'attribute = "\$\{meta\.prefect_conteneur\}"\n\s+value\s+= "oui"', g)
    assert '"${attr.driver.docker}"' in g
    assert 'image          = "prefecthq/prefect:${local.prefect_image}"' in g
    assert re.search(r'prefect_image = "3\.9\.8-python3\.12@sha256:[0-9a-f]{64}"', JOB)
    assert "--name\", \"${node.unique.name}-docker-nomad\"" in g
    assert '"--work-queue", "nomad"' in g
    assert 'checksum = "sha256:${local.trufflehog_sha256}"' in g and g.find('PATH = "/local:') > 0


def test_groupe_linux_exclut_les_clients_conteneur():
    g = _groupe("linux")
    assert re.search(r'attribute = "\$\{meta\.prefect_conteneur\}"\n\s+operator\s+= "!="\n\s+value\s+= "oui"', g)


def test_portable_linux_annonce_file_et_conteneur():
    hv = yaml.safe_load(lire("host_vars/portable_linux.yml"))
    assert hv["prefect_file"] == "portable" and hv["prefect_limite"] == 2 and hv["prefect_conteneur"] == "oui"
    site = lire("site.yml")
    assert "prefect_conteneur=' ~ hostvars[item].prefect_conteneur" in site
    assert '"prefect_conteneur", "sessions_claude"), sys.argv[1:6]' in site
