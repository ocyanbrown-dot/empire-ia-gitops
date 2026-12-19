"""Oui écrit d'Ocyan du 19/12 16:01Z (issue #19) : eau_cause.py retiré (cAdvisor le remplace, « Donc oui »), tâches de
Hermes audit-doctrine-integrite et strangler-executeur retirées (« je dis oui aux deux »), faire-un-reel.py retiré
(« je dis oui a tout »). Rouge sur main : eau_cause.py est encore livré et lancé, les deux tâches sont seulement en
pause, faire-un-reel.py n'est retiré par aucun rôle. Vert sur la tête."""
import os

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_eau_cause_plus_livre_ni_lance():
    assert not os.path.exists(os.path.join(RACINE, "roles", "eau_top", "files", "eau_cause.py"))
    unite = lire("roles", "eau_top", "templates", "eau-cause.service.j2")
    assert "eau_cause.py --machine" not in unite
    assert "swap_cause.py --machine" in unite  # la lecture du swap reste
    taches = yaml.safe_load(lire("roles", "eau_top", "tasks", "main.yml"))
    retrait = [t for t in taches if t["name"].startswith("Script eau_cause.py retiré")]
    assert retrait and retrait[0]["ansible.builtin.file"]["state"] == "absent"
    assert "eau_cause.py --tester" not in lire("ci", "verifs.sh")


def test_remplacant_cadvisor_lu_par_prometheus():
    assert "record: service_systemd:cpu:coeurs" in lire("roles", "verite", "templates", "regles_verite.yml.j2")
    assert os.path.exists(os.path.join(RACINE, "nomad", "jobs", "cadvisor.nomad.hcl"))


def test_taches_de_hermes_retirees_par_la_commande_officielle():
    d = yaml.safe_load(lire("roles", "production_flux", "defaults", "main.yml"))
    assert d["production_flux_retirees"][:2] == ["audit-doctrine-integrite", "strangler-executeur"]
    assert not set(d["production_flux_retirees"]) & set(d["production_flux_pauses"])
    t = lire("roles", "production_flux", "tasks", "main.yml")
    assert 'cron, remove, "{{ item }}"' in t


def test_faire_un_reel_retire():
    d = yaml.safe_load(lire("roles", "production_flux", "defaults", "main.yml"))
    assert any(f.endswith("faire-un-reel.py") for f in d["production_flux_fichiers_retires"])
    assert "production_flux_fichiers_retires" in lire("roles", "production_flux", "tasks", "main.yml")


def test_retraits_ecrits_dans_pieces_maison():
    doc = lire("docs", "PIECES_MAISON.md")
    for x in ("eau_cause.py", "strangler-executeur", "faire-un-reel.py"):
        assert x in doc.split("## Retraits faits par le dépôt")[1].split("\n## ")[0], x
