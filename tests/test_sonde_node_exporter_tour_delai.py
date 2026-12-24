"""Sonde Gatus node-exporter-tour : même délai que la collecte de Prometheus (issue 797).

node_exporter de la tour est tenu à 100 MHz ; sa collecte dépasse parfois 10 s, le délai par défaut de Gatus, alors que
Prometheus la lit avec 25 s (#717). Le 24/12, la sonde était rouge pendant que up valait 1.
Rouge sur main : la sonde n'a aucun délai à elle.
"""
import os

import jinja2
import yaml

from conftest import RACINE


def secondes(duree):
    return int(duree[:-1]) * {"s": 1, "m": 60}[duree[-1]]


def sonde(nom):
    with open(os.path.join(RACINE, "roles/gatus_preuves/templates/50-lot9b.yaml.j2"), encoding="utf-8") as f:
        conf = yaml.safe_load(jinja2.Template(f.read()).render(renovate_jeton_present=True))
    return next(e for e in conf["endpoints"] if e["name"] == nom)


def test_la_sonde_attend_plus_que_le_defaut_et_moins_que_son_intervalle():
    tour = sonde("node-exporter-tour")
    assert 10 < secondes(tour.get("client", {}).get("timeout", "10s")) < secondes(tour["interval"])


def test_la_sonde_verifie_toujours_le_contenu():
    assert sonde("node-exporter-tour")["conditions"] == ["[STATUS] == 200", "[BODY] == pat(*node_load1*)"]
