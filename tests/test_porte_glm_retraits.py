"""Zéro maison, famille « porte LLM et GLM » (issue #49, lot du 19/12 17:54Z).

1. pret_7h.py et diag_chaine.py sont retirés par Git : leur travail (bilan et relevé du jeudi 17/12 07:00) n'est plus
   attendu. Rouge sur main : les deux scripts y sont encore livrés et lancés à chaque passage.
2. La config de production d'agentgateway (hors dépôt) est recopiée lisible au connecteur avec ses secrets masqués,
   première étape de sa mise en dépôt. Rouge sur main : aucun masque n'existe."""
import os
import re

import yaml

from conftest import RACINE

ROLE = os.path.join(RACINE, "roles/bascule_glm")
RETIRES = ("pret_7h.py", "diag_chaine.py")


def _defaults():
    return yaml.safe_load(open(os.path.join(ROLE, "defaults/main.yml"), encoding="utf-8"))


def test_scripts_retires_ni_livres_ni_lances():
    taches = open(os.path.join(ROLE, "tasks/main.yml"), encoding="utf-8").read()
    pieces = open(os.path.join(RACINE, "ci/regles/pieces_depot.txt"), encoding="utf-8").read()
    for f in RETIRES:
        assert not os.path.exists(os.path.join(ROLE, "files", f)), f
        assert "bascule_glm_scripts }}/" + f not in taches, f
        assert "roles/bascule_glm/files/" + f not in pieces, f


def test_copies_du_vps_enlevees():
    taches = yaml.safe_load(open(os.path.join(ROLE, "tasks/main.yml"), encoding="utf-8"))
    retrait = [t for t in taches if t.get("ansible.builtin.file", {}).get("state") == "absent"]
    assert retrait and retrait[0]["loop"] == "{{ bascule_glm_pieces_retirees }}"
    assert tuple(_defaults()["bascule_glm_pieces_retirees"]) == RETIRES


EXEMPLE = """binds:
- port: 5798
  listeners:
  - routes:
    - name: ghost
      backends:
      - ai:
          name: ghost
          provider:
            openAI: {}
          hostOverride: 127.0.0.1:5799
      policies:
        backendAuth:
          key: sk-ghost-0123456789abcdefghijklmnopqrstuvwxyz
        requestHeaderModifier:
          set:
            Authorization: "Bearer eyJhbGciOiJIUzI1NiJ9.abcdefgh"
            x-langfuse: "Basic cGs6c2stbGYtc2VjcmV0LXZhbGV1cg=="
        llm:
          policies:
            apiKey:
              mode: permissive
"""
SECRETS = ("sk-ghost-0123456789", "eyJhbGciOiJIUzI1NiJ9", "cGs6c2stbGYtc2VjcmV0")


def test_masques_cachent_les_secrets_et_gardent_la_forme():
    t = EXEMPLE
    for motif, rempl in _defaults()["bascule_glm_ag_masques"]:
        t = re.sub(motif, rempl, t)
    for s in SECRETS:
        assert s not in t, s
    d = yaml.safe_load(t)
    route = d["binds"][0]["listeners"][0]["routes"][0]
    assert route["name"] == "ghost"
    assert route["backends"][0]["ai"]["hostOverride"] == "127.0.0.1:5799"
    assert route["policies"]["llm"]["policies"]["apiKey"]["mode"] == "permissive"


def test_copie_masquee_ecrite():
    taches = open(os.path.join(ROLE, "tasks/budget_passerelle.yml"), encoding="utf-8").read()
    assert "bascule_glm_ag_config_lue" in taches and "bascule_glm_ag_masques" in taches
