"""Module 271 (transactions + résultats persistés Prefect — zéro perte, registre ligne 271).

Le flux canari-reprise (roles/prefect_worker/files/canari_prefect.py) se coupe EXPRÈS après une étape 1 persistée
(suspend_flow_run : le process sort), puis la sonde canari-reprise-prefect le relance. À la reprise, l'étape 1 doit
revenir de son résultat persisté (état Cached) et ne JAMAIS être ré-exécutée ; l'étape finale finit ensuite.

reprise_terminee encode la décision du flux : Cached ⇒ on est à la reprise, on finit ; Completed (ou tout autre état)
⇒ 1re fois, on se coupe exprès. deployer(reprise=True) déploie sans horaire (la sonde lance) et sans l'étiquette
« reprise » (le mécanisme est suspend/resume, pas l'automatisation zombie).

Preuve rouge-vert : sur main, canari_prefect.py n'a ni reprise_terminee ni le mode --reprise, donc ces tests échouent ;
ils passent avec le correctif.
"""
import os
import sys
import types

from conftest import RACINE

DOSSIER = "roles/prefect_worker/files"


def test_reprise_terminee_seulement_sur_cached(charger):
    m = charger(DOSSIER + "/canari_prefect.py")
    # À la reprise, l'étape 1 relue de son résultat persisté (Cached) → on finit.
    assert m.reprise_terminee("Cached") is True
    # 1re fois : étape fraîche (Completed) → pas la reprise, on se coupe exprès.
    assert m.reprise_terminee("Completed") is False
    # Un état non terminal n'est jamais pris pour une reprise.
    assert m.reprise_terminee("Running") is False
    assert m.reprise_terminee("Failed") is False


def test_entree_et_nom_du_flux_reprise(charger):
    m = charger(DOSSIER + "/canari_prefect.py")
    assert m.NOM_REPRISE == "canari-reprise"
    assert m.ENTREE_REPRISE == "canari_prefect.py:canari_reprise"


def test_deploiement_reprise_sans_horaire_ni_etiquette(charger, monkeypatch):
    faux = types.ModuleType("prefect.schedules")
    faux.Interval = lambda intervalle, anchor_date=None: (intervalle, anchor_date)
    monkeypatch.setitem(sys.modules, "prefect.schedules", faux)
    m = charger(DOSSIER + "/canari_prefect.py")

    class FauxFlux:
        def __init__(self):
            self.appels = []

        def from_source(self, **_):
            return self

        def deploy(self, **kw):
            self.appels.append(kw)
            return "id"

    flux = FauxFlux()
    monkeypatch.setattr(m, "flow", flux)
    m.deployer("eau", "tour", os.path.join(RACINE, DOSSIER), reprise=True)
    kw = flux.appels[0]
    assert kw["schedule"] is None, "la reprise ne porte aucun horaire : c'est la sonde canari-reprise-prefect qui la lance"
    assert kw["tags"] == [], "la reprise ne porte pas l'étiquette « reprise » (suspend/resume, pas l'automatisation zombie)"
    assert kw["name"] == "canari-reprise-tour"
