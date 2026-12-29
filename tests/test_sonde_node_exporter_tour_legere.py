"""Sonde Gatus node-exporter-tour : une lecture légère, pas une deuxième collecte complète (issue 797).

Le 29/12, node_exporter de la tour (100 MHz) mettait 13 s pour une collecte seule et 22 à 25 s quand la sonde Gatus
lisait la page /metrics entière en même temps que Prometheus : la collecte dépassait ses 25 s et up tombait à 0.
Filtre officiel collect[] : README de node_exporter, « Filtering enabled collectors ».
Rouge sur main : la sonde demande tous les collecteurs.
"""
import os
from urllib.parse import parse_qs, urlsplit

import jinja2
import yaml

from conftest import RACINE


def sonde(nom):
    with open(os.path.join(RACINE, "roles/gatus_preuves/templates/50-lot9b.yaml.j2"), encoding="utf-8") as f:
        conf = yaml.safe_load(jinja2.Template(f.read()).render(renovate_jeton_present=True))
    return next(e for e in conf["endpoints"] if e["name"] == nom)


def test_la_sonde_ne_demande_que_la_charge():
    url = urlsplit(sonde("node-exporter-tour")["url"])
    assert (url.netloc, url.path) == ("100.64.0.2:9100", "/metrics")
    assert parse_qs(url.query) == {"collect[]": ["loadavg"]}
