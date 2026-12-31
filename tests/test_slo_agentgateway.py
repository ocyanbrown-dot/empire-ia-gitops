"""Issue #975 (31/12) : SloBudgetAgentgatewayAppelsGlm repartait comme nouvelle toutes les 30 min pendant une même panne.

L'objectif comptait les passages d'une sonde de 30 min sur une fenêtre de 30 min, vide juste avant chaque appel. Il doit lire
l'état de la sonde, et promtool doit tester sa requête.
"""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def _plat(texte):
    return "".join(texte.split())


def _sli():
    slo = yaml.safe_load((RACINE / "slo/agentgateway.yaml").read_text(encoding="utf-8"))
    return slo["slos"][0]["sli"]


def test_l_objectif_lit_l_etat_de_la_sonde_sans_trou():
    assert "increase(" not in str(_sli())
    assert 'gatus_results_endpoint_success{name="transaction-glm"}' in _sli()["raw"]["error_ratio_query"]


def test_promtool_teste_la_requete_de_l_objectif():
    essais = yaml.safe_load((RACINE / "outils/tests_prometheus/sloth_agentgateway.yml").read_text(encoding="utf-8"))
    requetes = {_plat(t["expr"]) for essai in essais["tests"] for t in essai["promql_expr_test"]}
    assert requetes == {_plat(_sli()["raw"]["error_ratio_query"].replace("{{.window}}", "30m"))}
