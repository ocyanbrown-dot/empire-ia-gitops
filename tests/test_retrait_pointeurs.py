"""Eau (18/12) : les pointeurs de lots (vole/lot-*/pointer.sh, pièces maison) prennent 3,9 % du VPS.

Leurs remplaçants existent déjà : sondes HTTP du groupe modules (mêmes fichiers) et battements du groupe production
poussés par le vrai programme après un vrai travail (prod-*.yaml). Le dépôt arrête les 2 minuteries et retire de
Gatus les battements qu'elles nourrissaient, sans toucher aux sondes HTTP ni au groupe production.
"""
import os

import jinja2
import yaml

from conftest import RACINE

UNITES = ["lot-1-10-pointer.timer", "lot-1-10-pointer.service", "lot-21-30-pointer.timer", "lot-21-30-pointer.service"]

LOT_1_10 = {
    "endpoints": [
        {"name": "l05-mpt-http", "group": "modules", "url": "http://127.0.0.1:8081/docs"},
        {"name": "l09-phoenix-http", "group": "modules", "url": "http://127.0.0.1:6006/"},
    ],
    "external-endpoints": [
        {"name": "l01-rag-llamaindex", "group": "battements", "token": "${GATUS_TOKEN}"},
        {"name": "l03-flow-prefect", "group": "battements", "token": "${GATUS_TOKEN}"},
    ],
}


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def combine(a, b):
    r = dict(a)
    r.update(b)
    return r


def tache(taches, debut):
    return next(t for t in taches if t.get("name", "").startswith(debut))


def test_minuteries_des_pointeurs_arretees():
    d = lire("roles/modules_retires/defaults/main.yml")
    assert set(UNITES) <= set(d["modules_retires_remplaces_utilisateur"])
    taches = lire("roles/modules_retires/tasks/main.yml")
    boucle = tache(taches, "État de chargement des modules retirés (unités utilisateur)")["loop"]
    assert "modules_retires_remplaces_utilisateur" in boucle


def test_battements_retires_sondes_http_et_production_gardees():
    d = lire("roles/gatus_preuves/defaults/main.yml")
    groupes = d["gatus_groupes_retires_par_fichier"]
    assert groupes == {"lot-1-10.yaml": ["battements"], "lot-21-30.yaml": ["battements"], "lot-41-50.yaml": ["battements"]}
    taches = lire("roles/gatus_preuves/tasks/main.yml")
    t = tache(taches, "Battements des pointeurs de lots retirés")
    env = jinja2.Environment()
    env.filters["combine"] = combine
    expr = t["vars"]["gatus_sans_battements"].strip()
    assert expr.startswith("{{") and expr.endswith("}}")
    rendu = env.compile_expression(expr[2:-2])(gatus_lu=LOT_1_10, gatus_groupes=groupes["lot-1-10.yaml"])
    assert [e["name"] for e in rendu["endpoints"]] == ["l05-mpt-http", "l09-phoenix-http"]
    assert rendu["external-endpoints"] == []
    production = {"external-endpoints": [{"name": "l01-rag-llamaindex", "group": "production"}]}
    rendu = env.compile_expression(expr[2:-2])(gatus_lu=production, gatus_groupes=["battements"])
    assert rendu == production
