"""Nomad par défaut ([R-18]) : le rôle nomad est root, appliqué sur la tour (serveur Nomad) par sa minuterie root. Son
bilan (etat/resume_gitops_racine_tour.txt, écrit sur la tour) n'arrivait jamais sur le VPS : la sonde Gatus racine-tour
était rouge sans cause lisible par le connecteur. Le premier play lancé par la tour le recopie sur le VPS avec ses
autres bilans, sans toucher group_vars (qui ferait rejouer tous les plays root)."""
import yaml

from conftest import RACINE


def test_bilan_racine_tour_recopie():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    lecture = [t for t in taches if t.get("name", "").startswith("Bilan, délais et CPU du passage précédent lus")]
    assert lecture, "tâche de lecture des bilans de la tour absente"
    boucle = str(lecture[0].get("loop"))
    assert "resume_gitops_racine_tour.txt" in boucle and "empire-ia/etat/resume_gitops_racine_tour.txt" in boucle
