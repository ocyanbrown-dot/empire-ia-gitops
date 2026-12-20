"""Ocyan 19/12 19:53 ET (00:54Z) : « il va falloir que tous les appareils du système soit sur le même fuseau que moi.
sinon ça porte à confusion. » Lu le 20/12 00:55Z : VPS, tour, Ubuntu de WSL2 et Windows de l'EliteBook déjà sur
America/Toronto (Eastern Standard Time) ; les portables Ubuntu neufs en Etc/UTC. Une seule source (fuseau_systeme,
group_vars/all.yml), posée sur les portables Ubuntu par alimentation_portable avec le module officiel
community.general.timezone ; les jobs périodiques de Nomad gardent leur time_zone explicite. Rouge sur main."""
import glob
import re

import yaml

from conftest import RACINE


def test_fuseau_unique_toronto_pose_sur_les_portables_ubuntu():
    gv = yaml.safe_load(open(RACINE + "/group_vars/all.yml", encoding="utf-8"))
    assert gv["fuseau_systeme"] == "America/Toronto"
    taches = yaml.safe_load(open(RACINE + "/roles/alimentation_portable/tasks/main.yml", encoding="utf-8"))
    pose = [t for t in taches if "community.general.timezone" in t]
    assert len(pose) == 1 and pose[0]["community.general.timezone"]["name"] == "{{ fuseau_systeme }}"


def test_jobs_periodiques_de_nomad_au_meme_fuseau():
    for f in glob.glob(RACINE + "/nomad/jobs/*.hcl"):
        t = open(f, encoding="utf-8").read()
        if re.search(r"^\s*crons?\s*=", t, re.M):
            assert 'time_zone        = "America/Toronto"' in t or re.search(r'time_zone\s*=\s*"America/Toronto"', t), f


def test_fuseau_pose_sur_le_vps():
    """Ocyan 20/12 01:40Z : « je dis oui au fuseau dans les rôles du VPS » : un VPS réinstallé revient seul à son heure."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    vus = [p for p in plays if p.get("hosts") == "vps"
           and any((t.get("community.general.timezone") or {}).get("name") == "{{ fuseau_systeme }}"
                   for t in p.get("tasks") or [])]
    assert len(vus) == 1
    assert "reglages_appareil" in vus[0]["tags"] and vus[0].get("become") is True
