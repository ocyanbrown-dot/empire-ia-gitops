"""SLO de 16 ansible-pull rouge (19/12 18:05Z) : la tour reste hors synchro parce qu'un passage dure jusqu'à 1750 s
(etat/passages_cpu_tour.txt, 12 % d'un cœur) pour un objectif de 6 min. Aucune mesure ne dit quelles tâches prennent
ce temps. Mesure officielle d'Ansible : le rappel ansible.posix.profile_tasks (durée de chaque tâche, les plus longues
d'abord), recopié dans le bilan du passage de la tour. Rouge sur main : aucune durée par tâche."""
import configparser

import yaml

from conftest import RACINE


def test_duree_de_chaque_tache_mesuree_et_recopiee():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(RACINE + "/ansible.cfg")
    assert "ansible.posix.profile_tasks" in cfg["defaults"]["callbacks_enabled"]
    assert cfg["callback_profile_tasks"]["sort_order"] == "descending"
    assert cfg["callback_profile_tasks"]["summary_only"] == "true"
    req = yaml.safe_load(open(RACINE + "/requirements.yml", encoding="utf-8"))
    posix = [c for c in req["collections"] if c["name"] == "ansible.posix"]
    assert posix and posix[0]["version"] == "2.2.2"
    unite = open(RACINE + "/roles/ansible_pull_tour/templates/empire-gitops-tour.service.j2", encoding="utf-8").read()
    assert "TASKS RECAP" in unite, "les tâches les plus longues vont dans etat/resume_gitops_tour.txt"
