"""Décision 3 de docs/PLAN_MISE_EN_SERVICE.md, tranchée par Ocyan le 18/12 22:02Z ([F-23]) : « il faut tranché et
arrêter d'y revenir tout le temps. » Bifrost (164), Agent Router (166), Kong AI Gateway (168), new-api (170) et Higress
(172) sont écartés : une seule porte LLM (agentgateway devant, LiteLLM derrière). Charte, règle 5 et règle 11 : un module
remplacé par décision d'Ocyan est RETIRÉ (champ retire de la fiche, avec sa phrase datée) et sort du calcul et de la
poussée. Rouge sur main : les 5 fiches restent « décidé » sans retire, comptées à DÉCIDÉ et poussées par une issue.
TensorZero (167) n'est pas écarté : il attend sa carte des fonctionnalités."""
import json
import os

from conftest import RACINE

ECARTES = {164, 166, 168, 170, 172}


def _fiches():
    with open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8") as f:
        return {m["numero"]: m for m in json.load(f)["modules"]}


def test_les_5_portes_ecartees_sont_retirees_avec_la_phrase_d_ocyan():
    fiches = _fiches()
    for n in ECARTES:
        r = fiches[n].get("retire", "")
        assert r.startswith("Ocyan 18/12 22:02Z : «"), n
        assert "arrêter d'y revenir" in r and "[F-23]" in r, n


def test_tensorzero_reste_decide():
    assert "retire" not in _fiches()[167]


def test_retirees_sorties_du_calcul(charger):
    regles = charger("ci/regles/regles.py")
    _, rendu = regles.rendre_niveaux(RACINE)
    numeros = {r["labels"].get("numero") for g in rendu["groups"] for r in g["rules"] if "labels" in r}
    assert not numeros & {str(n) for n in ECARTES}
