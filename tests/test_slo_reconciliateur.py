"""Issue #992 (01/01) : slo-reconciliateur sans mesure 6 h après un rechargement de Gatus, sans panne.

Le test passe une fois par jour et Gatus efface son résultat à chaque rechargement. L'objectif doit lire le dernier
résultat sur plus d'un jour, et promtool doit tester sa requête. Rouge sur main : lecture instantanée.
"""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def _plat(texte):
    return "".join(texte.split())


def _requete():
    slo = yaml.safe_load((RACINE / "slo/reconciliateur.yaml").read_text(encoding="utf-8"))
    return _plat(slo["slos"][0]["sli"]["raw"]["error_ratio_query"].replace("{{.window}}", "5m"))


def test_le_dernier_resultat_du_jour_survit_a_un_rechargement_de_gatus():
    assert 'last_over_time(gatus_results_endpoint_success{name=~"test-reconciliateur"}[26h])' in _requete()


def test_promtool_teste_la_requete_de_l_objectif():
    essais = yaml.safe_load((RACINE / "outils/tests_prometheus/sloth_reconciliateur.yml").read_text(encoding="utf-8"))
    requetes = {_plat(t["expr"]) for essai in essais["tests"] for t in essai["promql_expr_test"]}
    assert requetes == {_requete()}
