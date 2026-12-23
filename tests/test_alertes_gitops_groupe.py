"""Alertes GitOps vers Hermes : un groupe à elles (issue 724).

ansible-pull est arrêté par décision ([D-29]), ses alertes restent donc en feu. Le 22/12, elles partageaient le groupe de
toutes les autres : chaque alerte nouvelle les renvoyait à Hermes comme nouvelles, un appel de modèle pour rien.
"""
import os
import re

import jinja2
import yaml

from conftest import RACINE


def route_generale_de_hermes():
    with open(os.path.join(RACINE, "roles/verite/templates/alertmanager.yml.j2"), encoding="utf-8") as f:
        am = yaml.safe_load(jinja2.Template(f.read()).render(
            verite_ntfy={"url": "", "topic": "", "user": "", "mdp": ""}, verite_hermes_webhook_url="http://h",
            verite_hermes_webhook_jeton="essai", verite_issues_port=9096, verite_issues_depot="o/r"))
    return next(r for r in am["route"]["routes"] if r["matchers"] == ['alertname!="Watchdog"'])


def sous_routes(alerte):
    trouvees = []
    for route in route_generale_de_hermes().get("routes", []):
        motif = re.fullmatch(r'alertname=~"(.*)"', route["matchers"][0]).group(1)
        if re.fullmatch(motif, alerte):  # Alertmanager ancre ses expressions des deux côtés
            trouvees.append(route)
    return trouvees


def test_alertes_gitops_hors_du_groupe_commun():
    for alerte in ("GitopsCommitTropLent", "GitopsPassageEnEchec", "GitopsDernierPassageEnEchec",
                   "SloBudgetAnsiblePullPassage"):
        assert len(sous_routes(alerte)) == 1, alerte
    for alerte in ("SloBudgetNomadQuorum", "TacheNomadAuBoutDeSaPart", "MachineMuette"):
        assert sous_routes(alerte) == [], alerte


def test_hermes_et_ntfy_recoivent_encore_les_alertes_gitops():
    generale = route_generale_de_hermes()
    assert generale["receiver"] == "hermes" and generale["continue"] is True  # ntfy vient après
    assert "receiver" not in sous_routes("GitopsCommitTropLent")[0]  # hérité de la route générale
