"""29/12, sonde squelette/bertopic-groupes rouge à 07:46Z sans aucun échec du flux : il n'a pas été lancé.

Le rôle prefect_worker redéploie ces flux à chaque passage ansible-pull. deploy(interval=...) sans anchor_date fait
repartir l'horaire de l'heure du redéploiement (ancre lue dans Prefect : 08:27:53Z, dernier passage réel : 06:12Z).
Même défaut que canari_prefect.py (tests/test_canari_prefect_ancre_fixe.py).
"""
import os
import sys
import types
from datetime import datetime, timedelta, timezone

import pytest

from conftest import RACINE

DOSSIER = "roles/prefect_worker/files"
CAS = [
    ("bertopic_groupes.py", "deployer_nomad", 3600),
    ("fuites_depot.py", "deployer_nomad", 86400),
    ("fuites_depot.py", "deployer", 3600),
]


class FauxFlux:
    """Remplace prefect.flow : garde les arguments de deploy() au lieu de parler à un serveur."""

    def __init__(self):
        self.appels = []

    def from_source(self, **_):
        return self

    def deploy(self, **kw):
        self.appels.append(kw)
        return "id"


def deploiement(charger, monkeypatch, fichier, fonction):
    horaires = types.ModuleType("prefect.schedules")
    horaires.Interval = lambda intervalle, anchor_date=None: (intervalle, anchor_date)
    deploiements = types.ModuleType("prefect.deployments")
    deploiements.run_deployment = lambda **_: types.SimpleNamespace(id="id", state_name="Scheduled")
    stockage = types.ModuleType("prefect.runner.storage")
    stockage.GitRepository = lambda **_: None
    for faux in (horaires, deploiements, stockage):
        monkeypatch.setitem(sys.modules, faux.__name__, faux)
    monkeypatch.syspath_prepend(os.path.join(RACINE, DOSSIER))
    m = charger("%s/%s" % (DOSSIER, fichier))
    flux = FauxFlux()
    monkeypatch.setattr(m, "flow", flux)
    getattr(m, fonction)(types.SimpleNamespace(
        pool="eau", file="portable", depot=True, dossier="", trufflehog="", git_dossier="",
        langfuse="http://l", gatus="http://g", ollama="http://o"))
    return flux.appels[0]


@pytest.mark.parametrize("fichier,fonction,intervalle", CAS)
def test_ancre_fixe_a_chaque_deploiement(charger, monkeypatch, fichier, fonction, intervalle):
    un = deploiement(charger, monkeypatch, fichier, fonction)
    deux = deploiement(charger, monkeypatch, fichier, fonction)
    assert "interval" not in un, "interval= sans ancre : chaque redéploiement repousse l'exécution suivante"
    assert un["schedule"][0] == intervalle
    ancre = un["schedule"][1]
    assert ancre is not None and ancre.tzinfo is not None
    assert ancre == deux["schedule"][1], "l'ancre change d'un déploiement à l'autre"
    assert ancre < datetime.now(timezone.utc) - timedelta(days=1), "l'ancre suit l'heure du déploiement"
