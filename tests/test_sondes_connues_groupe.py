"""Sondes Gatus rouges dont la cause est déjà prouvée : un groupe à elles vers Hermes (issue 724).

Backstage canari et témoin (#711) et bpftune du VPS (#121) attendent une réparation. Dans le groupe commun des sondes,
chaque sonde qui clignotait les renvoyait à Hermes comme nouvelles (24/12 04:26Z : slo-zram et squelette).
Même cas le 24/12 09:57Z pour onWatch (#481) et squelette (#215), renvoyées par slo-zram (#763).
Même cas le 24/12 17:27Z pour les deux sondes de sortie (#792), renvoyées par node-exporter-tour (#797).
Même cas le 31/12 04:52Z pour aide, Renovate et GLM (#706), renvoyées par slo-sloth-specs.
Rouge sur main : aucune sous-route pour elles.
"""
import os
import re

import jinja2
import yaml

from conftest import RACINE

CLIGNOTANTES = ("netdata-parent-ml", "slo-eau", "slo-eau-alertes", "eau-vps-sous-25", "slo-ansible-pull")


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
    for sonde in ("ghost-quota-semaine", "slo-squelette", "slo-nomad", "slo-prometheus"):
        assert sous_routes(sonde) == [], sonde


def test_les_sondes_de_sortie_ont_leur_groupe():
    for sonde in ("plancher-reels-jour", "publication-recente"):
        assert len(sous_routes(sonde)) == 1, sonde
    assert sous_routes("node-exporter-tour") == []


def test_aide_renovate_et_glm_ont_leur_groupe():
    for sonde in ("preuve-aide-rapport", "slo-aide", "preuve-renovate-tableau", "slo-renovate", "transaction-glm",
                  "slo-glm-flash", "slo-agentgateway"):
        assert len(sous_routes(sonde)) == 1, sonde
    for sonde in ("garde-glm", "l41-agentgateway-http", "canari-budget-bascule", "slo-sloth-specs"):
        assert sous_routes(sonde) == [], sonde


def test_les_sondes_qui_clignotent_ne_reveillent_hermes_que_toutes_les_6h():
    """30/12 : 122 envois à Hermes en 24 h, netdata-parent-ml a changé d'état 124 fois. Un groupe à part ne suffit pas :
    une alerte revenue au rouge compte comme nouvelle à chaque group_interval (15 min hérité). Rouge sur main : aucune
    sous-route pour elles."""
    for sonde in CLIGNOTANTES:
        assert len(sous_routes(sonde)) == 1, sonde
    motifs = {sous_routes(sonde)[0] for sonde in CLIGNOTANTES}
    assert len(motifs) == 1
    motif = motifs.pop()
    assert motif not in sous_routes("backstage-canari")
    route = next(r for r in route_des_sondes()["routes"] if r["matchers"] == [f'name=~"{motif}"'])
    assert route["group_interval"] == "6h"
    assert route_des_sondes()["group_interval"] == "15m"  # les autres sondes gardent leur délai
    for sonde in ("netdata-relais-alarmes", "eau-ecart", "slo-ansible-core"):
        assert sous_routes(sonde) == [], sonde


def test_elles_partent_encore_a_hermes():
    route = route_des_sondes()
    assert route["receiver"] == "hermes"
    # récepteur et répétition hérités
    assert all("receiver" not in r and "repeat_interval" not in r for r in route["routes"])
