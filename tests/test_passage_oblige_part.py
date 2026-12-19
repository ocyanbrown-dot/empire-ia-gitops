"""Module 23, passage obligé par le proxy LiteLLM, niveau 5 sur le vrai travail (Ocyan 19/12 19:05Z, le socle d'abord).

Rouge sur main : la preuve était verte dès 1 appel par le proxy, une heure illisible poussait un succès (charte, règle 3),
le canari du cache comptait comme un appel d'agent, et la fiche 23 n'avait aucun objectif Sloth du travail."""
import json
import os

import yaml

from conftest import RACINE


def test_part_des_appels_de_hermes(charger):
    p = charger("roles/passage_litellm/files/preuve_passage.py")
    assert p.juger(True, 66, 137, 71)[0] is True
    assert p.juger(True, 1, 137, 71)[0] is False
    assert p.compter([{"name": "litellm-x", "model": "canari-cache", "metadata": {}}]) == (0, 0)


def test_illisible_ne_pousse_aucun_succes():
    texte = open(os.path.join(RACINE, "roles/passage_litellm/files/preuve_passage.py"), encoding="utf-8").read()
    assert "vert is not False" not in texte and "vert_h is not False" not in texte


def test_fiche_23_objectif_du_travail():
    m = [m for m in json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]
         if m["numero"] == 23][0]
    assert m["preuve"]["travail"] == {"sloth": [["litellm", "litellm-passage-oblige"]]}
    assert "canari-cache" in m["preuve"]["canari"]["promql"]
    spec = yaml.safe_load(open(os.path.join(RACINE, "slo/litellm.yaml"), encoding="utf-8"))
    assert "litellm-passage-oblige" in [s["name"] for s in spec["slos"]]
