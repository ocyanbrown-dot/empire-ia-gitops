"""[F-24] étape 2, sans contournement (Ocyan 19/12 01:37Z : « est-ce que les anciens vont toujours se réactiver? Si…
je parle avec Hermès, est-ce que Hermès, il va bypass tout notre setup »). Le worker Prefect de chaque machine est le
job Nomad prefect-worker, seule source. Les rôles ne déclarent plus d'ancien worker : unité systemd arrêtée, désactivée
et masquée (tour-1, vps-1), tâche planifiée du portable désactivée et arrêtée, et Hermes ne peut pas les relancer
(approvals.deny, règle officielle de Hermes)."""
import yaml

from conftest import RACINE


def _taches(f):
    return {t.get("name", ""): t for t in yaml.safe_load(open(RACINE + "/" + f, encoding="utf-8"))}


def test_ancien_worker_linux_masque():
    t = _taches("roles/prefect_worker/tasks/main.yml")
    assert not any("template" in str(x) and "prefect-worker-tour.service.j2" in str(x) for x in t.values())
    masque = [x for n, x in t.items() if n.startswith("Ancien worker systemd masqué")]
    assert masque and masque[0]["ansible.builtin.systemd_service"]["masked"] is True
    arret = [x for n, x in t.items() if n.startswith("Ancien worker systemd arrêté")]
    assert arret and arret[0]["ansible.builtin.systemd_service"]["enabled"] is False


def test_ancien_worker_du_portable_desactive():
    t = _taches("roles/portable_windows/tasks/prefect.yml")
    tache = t["Worker Prefect du portable, seulement sur le secteur (tâche planifiée Windows)"]
    assert tache["community.windows.win_scheduled_task"]["enabled"] is False
    assert "/Run /TN EmpireIA-Prefect" not in open(RACINE + "/roles/portable_windows/tasks/prefect.yml").read()


def test_hermes_ne_relance_pas_un_worker_hors_nomad():
    d = yaml.safe_load(open(RACINE + "/roles/hermes_config/defaults/main.yml", encoding="utf-8"))
    deny = " ".join(d["hermes_reglages"]["approvals"]["deny"])
    for motif in ("prefect*worker*start", "prefect-worker", "EmpireIA-Prefect", "nomad*job*stop*prefect-worker"):
        assert motif in deny, motif
