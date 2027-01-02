"""Module 585 : un remplacement court du serveur MCP ne doit pas rendre le canari rouge pour 10 min (issue 723).

Panne du 02/01 : Nomad remplace prometheus-mcp, le canari passe a 03:10:00Z pendant le demarrage, n'essaie qu'une fois et
pousse rouge jusqu'au passage suivant. Rouge sur main : main() pousse success=false des la premiere connexion refusee.
Les autres tests gardent l'exigence : serveur absent pour de bon, erreur HTTP ou mesure vide restent rouges."""
import importlib.util
import urllib.error

import pytest

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/prometheus_mcp_canari.py"
REPONSE_VRAIE = '{"result": "{} => 47 @[1798838717.516]", "warnings": null}'
REFUS = urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))


@pytest.fixture
def canari(monkeypatch):
    """Joue main() avec une suite de reponses du serveur ; rend (succes pousses a Gatus, nombre d'appels)."""
    spec = importlib.util.spec_from_file_location("prometheus_mcp_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setenv("GATUS_TOKEN", "essai")
    monkeypatch.setattr("time.sleep", lambda _s: None)

    def joue(*reponses):
        appels, pousses = [], []

        def faux_appel(*_a, **_k):
            reponse = reponses[min(len(appels), len(reponses) - 1)]
            appels.append(reponse)
            if isinstance(reponse, Exception):
                raise reponse
            return reponse

        def fausse_poussee(_url, _cle, _token, succes, _erreur=""):
            pousses.append(succes)
            return 200

        monkeypatch.setattr(m, "appelle_query", faux_appel)
        monkeypatch.setattr(m, "pousse", fausse_poussee)
        assert m.main() == 0
        return pousses, len(appels)

    return joue


def test_vert_apres_un_remplacement_court(canari):
    assert canari(REFUS, REFUS, REPONSE_VRAIE) == ([True], 3)


def test_rouge_si_le_serveur_reste_absent(canari):
    pousses, appels = canari(REFUS)
    assert pousses == [False]
    assert 1 < appels <= 20, "reprise bornee : le canari passe toutes les 10 min"


def test_erreur_http_rouge_sans_reprise(canari):
    assert canari(urllib.error.HTTPError("http://x", 500, "erreur", None, None), REPONSE_VRAIE) == ([False], 1)


def test_mesure_vide_rouge_sans_reprise(canari):
    assert canari('{"result": "", "warnings": null}', REPONSE_VRAIE) == ([False], 1)
