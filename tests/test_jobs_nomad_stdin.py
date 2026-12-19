"""18/12 18:55 ET, lu dans etat/resume_gitops_tour.txt : le play « Jobs Nomad » (hôte vps) lançait « nomad job plan
<chemin> » avec le chemin du clone du contrôleur (/home/godadmin/.cache/empire-ia-gitops-tour/nomad/jobs/…, sur la
tour) ; sur le VPS ce fichier n'existe pas (code 255, « no such file or directory »), le play échoue, et comme son seul
hôte a échoué, tout le passage s'arrête (le play du portable n'a pas joué). Le job est lu sur le contrôleur et passé
par l'entrée standard (« - », forme officielle de nomad job plan et run), quel que soit le contrôleur."""
import yaml

from conftest import RACINE


def _taches():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    p = [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]
    return {t.get("name", ""): t for t in p.get("tasks") or []}


def test_plan_et_run_lisent_le_job_sur_l_entree_standard():
    t = _taches()
    for nom in ("Plan (0 = rien à changer, 1 = changement à appliquer)", "Job soumis seulement s'il a changé"):
        c = t[nom]["ansible.builtin.command"]
        assert "argv" in c and c["argv"][-1] == "-", nom
        assert "lookup('ansible.builtin.file'" in str(c.get("stdin", "")), nom
        assert "cmd" not in c, nom
