"""19/12 00:25 ET (etat/swap_vps.txt) : un 2e worker Prefect tourne sur le VPS hors dépôt et hors Nomad (issue #217,
pool claude-tache). Le seul worker doit être le job Nomad prefect-worker. Rouge sur main."""
import yaml

from conftest import RACINE


def test_worker_claude_tache_arrete_sur_le_vps():
    v = yaml.safe_load(open(RACINE + "/host_vars/vps.yml", encoding="utf-8"))
    assert "prefect-worker-claude-tache.service" in v["modules_retires_decides_utilisateur"]
    assert "phoenix.service" in v["modules_retires_decides_utilisateur"]  # clé unique, la liste existante reste
