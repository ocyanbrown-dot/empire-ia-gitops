"""29/12, sonde canari-prefect-automation rouge deux fois (05:22Z et 07:19Z) sans panne de Prefect ni de ntfy.

Le rôle prefect_worker redéploie canari_prefect.py à chaque passage ansible-pull. deploy(interval=...) sans anchor_date
fait repartir l'horaire de l'heure du redéploiement : le témoin horaire est repoussé d'une heure à chaque passage, donc
sauté quand deux passages sont à moins d'une heure. Chaque déploiement doit donner la même ancre fixe.
"""
import os
import sys
import types
from datetime import datetime, timedelta, timezone

import pytest

from conftest import RACINE

DOSSIER = "roles/prefect_worker/files"
CAS = [({}, 600), ({"cache": True}, 1800), ({"temoin": True}, 3600)]


class FauxFlux:
    """Remplace prefect.flow : garde les arguments de deploy() au lieu de parler à un serveur."""

    def __init__(self):
        self.appels = []

    def from_source(self, **_):
        return self

    def deploy(self, **kw):
        self.appels.append(kw)
        return "id"


def deploiement(charger, monkeypatch, options):
    faux = types.ModuleType("prefect.schedules")
    faux.Interval = lambda intervalle, anchor_date=None: (intervalle, anchor_date)
    monkeypatch.setitem(sys.modules, "prefect.schedules", faux)
    m = charger(DOSSIER + "/canari_prefect.py")
    flux = FauxFlux()
    monkeypatch.setattr(m, "flow", flux)
    m.deployer("eau", "tour", os.path.join(RACINE, DOSSIER), **options)
    return flux.appels[0]


@pytest.mark.parametrize("options,intervalle", CAS)
def test_ancre_fixe_a_chaque_deploiement(charger, monkeypatch, options, intervalle):
    un = deploiement(charger, monkeypatch, options)
    deux = deploiement(charger, monkeypatch, options)
    assert "interval" not in un, "interval= sans ancre : chaque redéploiement repousse l'exécution suivante"
    assert un["schedule"][0] == intervalle
    ancre = un["schedule"][1]
    assert ancre is not None and ancre.tzinfo is not None
    assert ancre == deux["schedule"][1], "l'ancre change d'un déploiement à l'autre"
    assert ancre < datetime.now(timezone.utc) - timedelta(days=1), "l'ancre suit l'heure du déploiement"
