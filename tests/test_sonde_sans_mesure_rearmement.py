"""Issue #706 : une collecte de Gatus ratée (24/12 03:17:30Z, up = 0 pendant 30 s) ou un redémarrage de Gatus éteignait
SondeSansMesure ; 10 min après, Alertmanager renvoyait à Hermes, comme nouvelles, les mêmes sondes (7 fois en 48 h).
keep_firing_for (option officielle des règles d'alerte de Prometheus) garde l'alerte en feu pendant ce trou.
Rouge sur main : l'option est absente."""
import os
import re

import jinja2
import yaml

from conftest import RACINE


def _alerte(nom):
    with open(os.path.join(RACINE, "roles/verite/templates/regles_verite.yml.j2"), encoding="utf-8") as f:
        rendu = yaml.safe_load(jinja2.Template(f.read()).render())
    return [r for g in rendu["groups"] for r in g["rules"] if r.get("alert") == nom][0]


def test_une_collecte_ratee_ne_relance_pas_sonde_sans_mesure():
    regle = _alerte("SondeSansMesure")
    duree = re.fullmatch(r"(\d+)m", regle.get("keep_firing_for", ""))
    assert duree, "sans keep_firing_for, une seule collecte ratée relance l'alerte"
    assert int(duree.group(1)) >= 5, "le trou d'une collecte ratée ou d'un redémarrage de Gatus doit être couvert"
    assert regle["for"] == "10m", "le délai avant la première alerte ne change pas"
