"""Module 55 : la requête testée par promtool est celle de slo/battements.yaml, et elle voit un témoin après rechargement."""

from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def _plat(texte):
    return "".join(texte.split())


def _requete():
    slo = yaml.safe_load((RACINE / "slo/battements.yaml").read_text(encoding="utf-8"))
    evenements = slo["slos"][0]["sli"]["events"]
    erreur, total = (evenements[c].replace("{{.window}}", "5m") for c in ("error_query", "total_query"))
    return _plat(f"({erreur})/({total})")


def test_promtool_teste_la_requete_de_l_objectif():
    essais = yaml.safe_load((RACINE / "outils/tests_prometheus/sloth_battements.yml").read_text(encoding="utf-8"))
    requetes = {_plat(t["expr"]) for essai in essais["tests"] for t in essai["promql_expr_test"]}
    assert requetes == {_requete()}


def test_une_serie_nee_au_rechargement_compte():
    assert 'sum_over_time(up{job="gatus"}[30m])' in _requete()
