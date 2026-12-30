"""Module 55 (#722) : canari-battements ne dépend plus d'un compteur que Gatus remet à zéro à chaque rechargement.

Le 30/12, deux rechargements en 45 min : la série des manques est née deux fois à 1, increase() a rendu 0 et la sonde est
passée au rouge alors que le témoin avait été vu rouge et vert dans l'heure. promtool joue la requête du rôle.
"""

from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def _plat(texte):
    return "".join(texte.split())


def _requete():
    defauts = yaml.safe_load((RACINE / "roles/verite/defaults/main.yml").read_text(encoding="utf-8"))
    return next(c["requete"] for c in defauts["verite_canaris_gatus"] if c["nom"] == "canari-battements")


def test_le_canari_ne_lit_pas_un_compteur_remis_a_zero():
    assert "gatus_results_total" not in _requete()
    assert "gatus_results_endpoint_success" in _requete()


def test_promtool_teste_la_requete_du_role():
    essais = yaml.safe_load((RACINE / "outils/tests_prometheus/canari_battements.yml").read_text(encoding="utf-8"))
    requetes = {_plat(t["expr"]) for essai in essais["tests"] for t in essai["promql_expr_test"]}
    assert requetes == {_plat(f"({_requete()}) > bool 0")}
