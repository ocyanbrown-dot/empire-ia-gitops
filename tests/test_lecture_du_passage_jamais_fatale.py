"""Issue #876 (31/12) : « Serveur Nomad lu » a dépassé ses 60 s à 09:15:42Z ; tout le passage est sorti en code 2.

« timeout: » d'Ansible fait échouer la tâche sans passer par failed_when. Une lecture qui ne sert qu'au rapport ne doit pas
arrêter le passage. Et le passage suivant du même commit, réussi, doit effacer le code 2 lu par GitopsPassageEnEchec.
"""
import importlib.util

import yaml
from conftest import RACINE

spec = importlib.util.spec_from_file_location("delais", RACINE + "/roles/ansible_pull/files/delais.py")
delais = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delais)


def test_lectures_du_debut_du_passage_jamais_fatales():
    with open(RACINE + "/site.yml", encoding="utf-8") as f:
        play = next(p for p in yaml.safe_load(f) if str(p.get("name", "")).startswith("Contrôleur, début du passage"))
    lectures = [t for k in ("pre_tasks", "tasks") for t in play.get(k) or []
                if "timeout" in t and t.get("failed_when") is False]
    assert lectures
    assert [t["name"] for t in lectures if t.get("ignore_errors") is not True] == []


def compteurs(code):
    c = {}
    delais.passage(c, 100, code)
    delais.metriques(c, 129, 100, code)
    return c


def test_reprise_reussie_efface_le_code_du_commit():
    c = compteurs(2)
    assert "empire_gitops_dernier_code_sortie 2\n" in delais.rendu(c)
    t = delais.reprise(c, 0)
    assert "empire_gitops_dernier_code_sortie 0\n" in t
    # Le commit n'est ni recompté ni redaté.
    assert "empire_gitops_commits_appliques_total 1\n" in t
    assert "empire_gitops_dernier_applique_timestamp_secondes 100\n" in t


def test_reprise_ratee_ou_sans_commit_ne_change_rien():
    assert "empire_gitops_dernier_code_sortie 2\n" in delais.reprise(compteurs(2), 2)
    assert "dernier_code_sortie" not in delais.reprise({}, 0)
