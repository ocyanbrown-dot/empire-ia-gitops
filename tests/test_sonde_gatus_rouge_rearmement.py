"""Issue #792 : le 29/12 à 21:54:38Z, Gatus a redémarré ; ses mesures ont manqué environ 3 min 30. SondeGatusRouge s'est
éteinte, puis Alertmanager a renvoyé à Hermes, comme nouvelles, trois sondes rouges depuis des jours. Même défaut que
SondeSansMesure (#706), même réglage officiel : keep_firing_for.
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


def test_un_redemarrage_de_gatus_ne_relance_pas_sonde_gatus_rouge():
    regle = _alerte("SondeGatusRouge")
    duree = re.fullmatch(r"(\d+)m", regle.get("keep_firing_for", ""))
    assert duree, "sans keep_firing_for, un redémarrage de Gatus relance l'alerte"
    assert int(duree.group(1)) >= 5, "le trou d'un redémarrage de Gatus doit être couvert"
    assert regle["for"] == "10m", "le délai avant la première alerte ne change pas"
