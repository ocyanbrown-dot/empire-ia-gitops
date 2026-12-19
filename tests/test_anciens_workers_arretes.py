"""[F-24] étape 2 (19/12 01:26Z, lu dans eau.txt : un worker Prefect sous Nomad sur la tour, le VPS et le portable) :
les anciens workers hors Nomad (unité systemd tour-1 et vps-1, tâche planifiée EmpireIA-Prefect du portable) écoutent
les mêmes files. Chacun est arrêté et désactivé (pas supprimé : retour possible) seulement si Nomad montre, à ce
passage, une allocation prefect-worker en cours sur la même machine ; sinon il reste lancé (aucune file sans worker)."""
import yaml

from conftest import RACINE


def _taches(f):
    return {t.get("name", ""): t for t in yaml.safe_load(open(RACINE + "/" + f, encoding="utf-8"))}


def test_ancien_worker_linux_arrete_si_nomad_le_remplace():
    t = _taches("roles/prefect_worker/tasks/main.yml")
    lu = [n for n in t if n.startswith("Worker Prefect de cette machine sous Nomad")]
    assert lu and "job allocs" in str(t[lu[0]])
    arret = [n for n in t if n.startswith("Ancien worker systemd arrêté")]
    assert arret
    s = t[arret[0]]["ansible.builtin.systemd_service"]
    assert s["enabled"] is False and s["state"] == "stopped"
    assert "NOMAD_OK" in str(t[arret[0]].get("when"))
    garde = [n for n in t if n.startswith("Worker actif et lancé au démarrage")]
    assert garde and "NOMAD_OK" in str(t[garde[0]].get("when"))


def test_ancien_worker_du_portable_arrete_si_nomad_le_remplace():
    t = _taches("roles/portable_windows/tasks/prefect.yml")
    lu = [n for n in t if n.startswith("Worker Prefect du portable sous Nomad")]
    assert lu and "job allocs" in str(t[lu[0]])
    tache = t["Worker Prefect du portable, seulement sur le secteur (tâche planifiée Windows)"]
    assert "NOMAD_OK" in str(tache["community.windows.win_scheduled_task"]["enabled"])
    assert any(n.startswith("Ancien worker du portable arrêté") for n in t)
