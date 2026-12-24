"""14 Tailscale : la vraie sonde tailscale-client-code remplace la sonde fantôme « à poser ».

Le module 14 (client Tailscale du maillage posé en code) était bloqué à 1.0 : la fiche visait une sonde
tailscale-client-code inexistante (preuve.travail = a_poser), aucun producteur de battement, service hors verite_slo.
Le vrai travail est prouvé live (VPS et tour BackendState=Running sur notre Headscale 10.77.0.1:8080). Ce test garde :
preuves.sh pousse le battement seulement sur les 2 machines conformes avec le BON ControlURL (10.77.0.1:8080, pas le
seul nom public), l'endpoint battement existe, l'objectif Sloth existe et est déclaré, et la fiche câble le travail.
"""
import json

import yaml

from conftest import RACINE

FICHES = RACINE + "/docs/SLO_MODULES.json"
PREUVES = RACINE + "/roles/gatus_preuves/templates/preuves.sh.j2"
ENDPOINTS = RACINE + "/roles/gatus_preuves/templates/50-lot9b.yaml.j2"
SLO = RACINE + "/slo/tailscale.yaml"
VERITE = RACINE + "/roles/verite/defaults/main.yml"


def _lire(chemin):
    return open(chemin, encoding="utf-8").read()


def _fiche_14():
    for m in json.load(open(FICHES, encoding="utf-8"))["modules"]:
        if m.get("numero") == 14:
            return m
    raise AssertionError("fiche 14 absente")


def test_preuve_travail_cablee_sur_sloth_tailscale():
    m = _fiche_14()
    assert m["preuve"]["travail"] == {"sloth": [["tailscale", "tailscale-client-code"]]}
    assert "a_poser" not in m["preuve"]["travail"]
    assert m["sonde_slo"] == "tailscale-client-code"


def test_preuves_sh_pousse_le_battement_sur_le_bon_controlurl():
    s = _lire(PREUVES)
    assert "P tailscale-client-code" in s
    # les deux machines (local + ssh tour) doivent être vérifiées
    assert "ssh -o BatchMode=yes -o ConnectTimeout=5 tour" in s
    # le ControlURL réel des 2 machines est l'interne 10.77.0.1:8080 : l'accepter (sinon sonde rouge à jamais)
    assert "10.77.0.1:8080" in s
    assert "BackendState" in s


def test_endpoint_battement_present():
    s = _lire(ENDPOINTS)
    assert "tailscale-client-code" in s
    assert "group: battements" in s


def test_slo_et_declaration_verite():
    d = yaml.safe_load(open(SLO, encoding="utf-8"))
    assert d["service"] == "tailscale"
    assert any(o["name"] == "tailscale-client-code" for o in d["slos"])
    assert "tailscale" in yaml.safe_load(open(VERITE, encoding="utf-8"))["verite_slo"]
