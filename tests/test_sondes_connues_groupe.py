"""Sondes Gatus rouges dont la cause est déjà prouvée : un groupe à elles vers Hermes (issue 724).

Backstage canari et témoin (#711) et bpftune du VPS (#121) attendent une réparation. Dans le groupe commun des sondes,
chaque sonde qui clignotait les renvoyait à Hermes comme nouvelles (24/12 04:26Z : slo-zram et squelette).
Même cas le 24/12 09:57Z pour onWatch (#481) et squelette (#215), renvoyées par slo-zram (#763).
Même cas le 24/12 17:27Z pour les deux sondes de sortie (#792), renvoyées par node-exporter-tour (#797).
Rouge sur main : aucune sous-route pour elles.
"""
import os
import re

import jinja2
import yaml

from conftest import RACINE


def route_des_sondes():
    with open(os.path.join(RACINE, "roles/verite/templates/alertmanager.yml.j2"), encoding="utf-8") as f:
        am = yaml.safe_load(jinja2.Template(f.read()).render(
            verite_ntfy={"url": "", "topic": "", "user": "", "mdp": ""}, verite_hermes_webhook_url="http://h",
            verite_hermes_webhook_jeton="essai", verite_issues_port=9096, verite_issues_depot="o/r"))
    return am["route"]["routes"][0]


def sous_routes(sonde):
    motifs = [re.fullmatch(r'name=~"(.*)"', r["matchers"][0]).group(1) for r in route_des_sondes().get("routes", [])]
    return [m for m in motifs if re.fullmatch(m, sonde)]  # Alertmanager ancre ses expressions des deux côtés


def test_les_sondes_a_cause_connue_ont_leur_groupe():
    for sonde in ("backstage-canari", "backstage-temoin", "preuve-bpftune-vps"):
        assert len(sous_routes(sonde)) == 1, sonde
    for sonde in ("backstage-pret", "backstage-catalogue", "preuve-bpftune-tour", "slo-zram"):
        assert sous_routes(sonde) == [], sonde


def test_onwatch_et_squelette_ont_leur_groupe():
    for sonde in ("onwatch-quota-glm", "preuve-onwatch-releve", "slo-onwatch", "squelette"):
        assert len(sous_routes(sonde)) == 1, sonde
    for sonde in ("ghost-quota-semaine", "slo-squelette", "slo-eau", "slo-prometheus"):
        assert sous_routes(sonde) == [], sonde


def test_les_sondes_de_sortie_ont_leur_groupe():
    for sonde in ("plancher-reels-jour", "publication-recente"):
        assert len(sous_routes(sonde)) == 1, sonde
    assert sous_routes("node-exporter-tour") == []


def test_elles_partent_encore_a_hermes():
    route = route_des_sondes()
    assert route["receiver"] == "hermes"
    assert all("receiver" not in r and "repeat_interval" not in r for r in route["routes"])  # tout est hérité
