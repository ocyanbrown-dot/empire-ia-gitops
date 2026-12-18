"""Eau, preuve de niveau 5 (mandat : « les alertes de brûlure du SLO de l'eau ne sont pas en feu dans Prometheus »).

La sonde Gatus slo-eau lit seulement le taux d'erreur sur 5 min ; etat/garde_derive.txt n'est réécrit qu'au passage
du rôle verite (09:41 ET le 18/12, figé ensuite). Aucune sonde vivante ne lisait les alertes SloBudget* de l'eau.

Rouge sur main : pas de sonde slo-eau-alertes dans 57-verite.yaml.
Vert sur la tête : Gatus lit ALERTS{alertstate="firing", sloth_service="eau"} dans le Prometheus de la tour et
n'est vert qu'à zéro alerte de brûlure en feu.
"""
import os
import urllib.parse

import jinja2
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin)) as f:
        return f.read()


def test_sonde_vivante_des_alertes_de_brulure_de_l_eau():
    defauts = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    env = jinja2.Environment(undefined=jinja2.DebugUndefined)
    rendu = yaml.safe_load(env.from_string(lire("roles/verite/templates/57-verite.yaml.j2")).render(**defauts))
    sondes = {e["name"]: e for e in rendu["endpoints"]}
    assert "slo-eau-alertes" in sondes
    s = sondes["slo-eau-alertes"]
    requete = urllib.parse.unquote(s["url"].split("query=", 1)[1])
    assert 'ALERTS{' in requete and 'alertstate="firing"' in requete and 'sloth_service="eau"' in requete
    assert 'alertname=~"SloBudget.*"' in requete
    assert "vector(0)" in requete
    assert "[BODY].data.result[0].value[1] == 0" in s["conditions"]
