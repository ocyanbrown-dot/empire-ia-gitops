"""mcp-duet.service, sans limite de CPU, passe de 0,1 % à 25-30 % du VPS pendant 3 à 4 min et pousse la machine
au-dessus de son plafond de 55 % (cAdvisor, 30/12 14:51Z et 15:17Z ; déjà vu les 24/12 et 30/12 00:23Z, #254).
Rouge sur main : aucun plafond posé. Vert : au plus 40 % d'un cœur (20 % du VPS à 2 cœurs), sans redémarrage."""
import os
import re

import yaml

from conftest import RACINE

ROLE = os.path.join(RACINE, "roles", "masque_connecteur")


def charger_yaml(*chemin):
    with open(os.path.join(ROLE, *chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_mcp_duet_a_un_plafond_de_cpu():
    quota = charger_yaml("defaults", "main.yml").get("masque_connecteur_mcp_duet_cpu_quota", "")
    m = re.fullmatch(r"(\d+)%", quota)
    assert m, "aucun plafond de CPU pour mcp-duet.service"
    assert 0 < int(m.group(1)) <= 40


def test_plafond_pose_en_complement_sans_redemarrage():
    taches = charger_yaml("tasks", "main.yml")
    poses = [t["ansible.builtin.copy"] for t in taches
             if "/mcp-duet.service.d/" in str(t.get("ansible.builtin.copy", {}).get("dest", ""))]
    assert len(poses) == 1, "complément de mcp-duet.service absent"
    assert "CPUQuota={{ masque_connecteur_mcp_duet_cpu_quota }}" in poses[0]["content"]
    for t in taches:
        s = t.get("ansible.builtin.systemd_service", {})
        assert not ("mcp-duet" in str(s.get("name", "")) and s.get("state") == "restarted")
