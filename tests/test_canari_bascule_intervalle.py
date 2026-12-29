"""Canari du budget de bascule : jamais au même rythme que la coupure des connexions inactives d'agentgateway.

Le 29/12 03:51:02Z, la sonde a reçu « EOF » : elle passait toutes les 10 min, et agentgateway ferme une connexion
HTTP/1 inactive après 10 min (http1_idle_timeout, valeur par défaut). Le module 121 est tombé au niveau 2.
"""
import pathlib
import re

RACINE = pathlib.Path(__file__).resolve().parent.parent
SONDE = RACINE / "roles/bascule_glm/templates/52-budget-bascule.yaml.j2"
COUPURE_MIN = 10  # http1_idle_timeout par défaut d'agentgateway, crates/agentgateway/src/lib.rs


def test_canari_passe_bien_avant_la_coupure_des_connexions():
    bloc = SONDE.read_text(encoding="utf-8").split("- name: canari-budget-bascule")[1].split("- name:")[0]
    minutes = int(re.search(r"(?m)^\s*interval:\s*(\d+)m\s*$", bloc).group(1))
    assert minutes <= COUPURE_MIN / 2
