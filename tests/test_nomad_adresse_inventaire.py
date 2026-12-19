"""19/12 14:17Z (relevé root de la tour, job racine-releve) : 5 essais à blanc sur 5 échouent sur « nomad : Configuration
de l'ordonnanceur lue (API officielle) », qui appelle http://127.0.0.1:4646. Nomad n'écoute que sur le maillage ; le
fait tailscale0 manquait (cache « smart » des faits) et l'adresse retombait sur 127.0.0.1. Classe entière : l'adresse
locale de Nomad vient de l'inventaire (maillage_ip), et aucun rôle ne retombe sur 127.0.0.1:4646. Rouge sur main."""
import glob
import os
import re

import jinja2
import yaml

from conftest import RACINE


def _defaut(role):
    return yaml.safe_load(open(os.path.join(RACINE, "roles", role, "defaults", "main.yml"), encoding="utf-8"))["nomad_adresse_locale"]


def test_adresse_de_la_tour_sans_faits_vient_de_l_inventaire():
    hv = yaml.safe_load(open(os.path.join(RACINE, "host_vars", "tour.yml"), encoding="utf-8"))
    for role in ("nomad", "alimentation_portable"):
        rendu = jinja2.Environment(undefined=jinja2.ChainableUndefined).from_string(_defaut(role)).render(maillage_ip=hv["maillage_ip"], ansible_facts={}, ansible_host="tour")
        assert rendu == "http://%s:4646" % hv["maillage_ip"], (role, rendu)


def test_aucun_role_ne_retombe_sur_127_0_0_1_4646():
    fautes = []
    for f in glob.glob(os.path.join(RACINE, "roles", "*", "defaults", "main.yml")):
        texte = open(f, encoding="utf-8").read()
        if re.search(r"default\('127\.0\.0\.1'\)\s*\}\}:4646", texte):
            fautes.append(os.path.relpath(f, RACINE))
    assert not fautes, fautes
