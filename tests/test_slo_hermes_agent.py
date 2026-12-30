"""Issue #792 (30/12) : slo-hermes-agent passait au vert à tort quand Gatus perdait la mesure de heartbeat-ame.

min() ne lisait plus que hermes-regles (verte). L'objectif doit exiger les deux sondes, et promtool doit tester sa requête.
"""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def _plat(texte):
    return "".join(texte.split())


def _requete():
    slo = yaml.safe_load((RACINE / "slo/hermes-agent.yaml").read_text(encoding="utf-8"))
    return _plat(slo["slos"][0]["sli"]["raw"]["error_ratio_query"].replace("{{.window}}", "5m"))


def test_les_deux_sondes_doivent_etre_mesurees():
    assert 'andon()(count(gatus_results_endpoint_success{name=~"heartbeat-ame|hermes-regles"})==2)' in _requete()


def test_promtool_teste_la_requete_de_l_objectif():
    essais = yaml.safe_load((RACINE / "outils/tests_prometheus/sloth_hermes_agent.yml").read_text(encoding="utf-8"))
    requetes = {_plat(t["expr"]) for essai in essais["tests"] for t in essai["promql_expr_test"]}
    assert requetes == {_requete()}
