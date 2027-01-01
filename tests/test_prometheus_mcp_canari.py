"""Module 585 (serveur MCP du projet Prometheus) jusqu'a EN SERVICE : la sonde canari ne pousse vert que pour une VRAIE
requete PromQL, passee par le chemin MCP du serveur, qui rend une mesure numerique.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : echoue sur main (roles/verite/files/prometheus_mcp_canari.py
absent) et passe ici. Verifie la LOGIQUE (mesure_ok, _evenement_sse) sans serveur MCP : une mesure numerique finie ->
vert ; result vide, reponse non-JSON, aucune mesure, ou mesure non finie -> rouge. C'est ce qui empeche une erreur ou du
vide de passer pour une vraie mesure, et ce qui distingue le chemin MCP->Prometheus sain d'une panne."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/prometheus_mcp_canari.py"


def _module():
    spec = importlib.util.spec_from_file_location("prometheus_mcp_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


REPONSE_VRAIE = '{"result": "{} => 47 @[1798838717.516]", "warnings": null}'


def test_vert_si_mesure_numerique():
    m = _module()
    ok, raison = m.mesure_ok(REPONSE_VRAIE)
    assert ok is True, raison


def test_rouge_si_result_vide():
    m = _module()
    ok, _ = m.mesure_ok('{"result": "", "warnings": null}')
    assert ok is False


def test_rouge_si_reponse_non_json():
    m = _module()
    ok, _ = m.mesure_ok("pas du json du tout")
    assert ok is False


def test_rouge_si_aucune_mesure():
    m = _module()
    ok, _ = m.mesure_ok('{"result": "erreur de parsing a la position 3", "warnings": null}')
    assert ok is False


def test_rouge_si_mesure_non_finie():
    m = _module()
    ok, _ = m.mesure_ok('{"result": "{} => NaN @[1798838717.516]", "warnings": null}')
    assert ok is False


def test_sse_extrait_le_json_rpc():
    m = _module()
    evt = m._evenement_sse(
        'event: message\ndata: {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"x"}]}}')
    assert evt["result"]["content"][0]["text"] == "x"
