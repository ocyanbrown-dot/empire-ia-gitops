"""Mitogen niveau 5 (coordination 19/12 04:12Z) : gain mesuré. Lu 19/12 03:52Z (etat/resume_gitops_tour.txt) :
« Mitogen coupé » sur la tour contrôleur depuis le plantage Windows du 18/12 22:49 ET, cause corrigée (plays du portable
en stratégie normale) mais aucune remise en essai sur la tour ; et aucun passage ne dit sous quelle stratégie il a tourné,
donc aucun gain n'est lisible. Rouge sur main."""
import importlib.util
import os

import yaml

from conftest import RACINE

spec = importlib.util.spec_from_file_location("delais", RACINE + "/roles/ansible_pull/files/delais.py")
delais = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delais)


def test_duree_et_cpu_par_strategie_dans_prometheus():
    c = {}
    delais.cout_par_strategie(c, "mitogen_linear", 40.0, 120)
    t = delais.cout_par_strategie(c, "linear", 130.0, 400)
    assert 'empire_gitops_passage_duree_secondes{strategie="mitogen_linear"} 120\n' in t
    assert 'empire_gitops_passage_duree_secondes{strategie="linear"} 400\n' in t
    assert 'empire_gitops_passage_cpu_par_strategie_secondes{strategie="linear"} 130.0\n' in t


def test_strategie_lue_dans_l_environnement():
    assert delais.strategie({}) == "linear"
    assert delais.strategie({"ANSIBLE_STRATEGY": "mitogen_linear"}) == "mitogen_linear"


def test_tour_remet_mitogen_en_essai_une_fois():
    d = yaml.safe_load(open(RACINE + "/roles/ansible_pull_tour/defaults/main.yml", encoding="utf-8"))
    assert d.get("ansible_pull_tour_mitogen_reessai")
    taches = yaml.safe_load(open(RACINE + "/roles/ansible_pull_tour/tasks/main.yml", encoding="utf-8"))
    noms = [t.get("name", "") for t in taches]
    i_repere = next(i for i, n in enumerate(noms) if "nouvel essai de Mitogen" in n)
    i_levee = next(i for i, n in enumerate(noms) if "Coupure de Mitogen levée" in n)
    i_stat = next(i for i, n in enumerate(noms) if n.startswith("Coupure de Mitogen sur la tour"))
    assert i_repere < i_levee < i_stat
    assert taches[i_levee]["ansible.builtin.file"]["state"] == "absent"
    assert os.path.exists(RACINE + "/docs/erreurs_connues/ansible_pull_tour.md")
