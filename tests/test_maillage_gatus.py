"""Eau, remplaçant de ruche-sentinelle (Ocyan 18/12 14:10Z « Oui aux deux » : chaque pièce maison remplacée par un
module officiel). Le maillage (Headscale, Nomad) est sondé par Gatus (TwiN/gatus) avec ses sondes natives, puis
ruche-sentinelle est arrêtée par le rôle modules_retires.

Rouge sur main : pas de fichier 54-maillage.yaml, ruche-sentinelle tourne encore.
Vert sur la tête : le gabarit rend des sondes HTTP natives sur les API officielles, le fichier est géré par le dépôt,
et les unités ruche-sentinelle sont dans la liste des pièces remplacées.
"""
import os

import jinja2
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin)) as f:
        return f.read()


def test_sondes_natives_du_maillage():
    gabarit = lire("roles/gatus_preuves/templates/54-maillage.yaml.j2")
    defauts = yaml.safe_load(lire("roles/gatus_preuves/defaults/main.yml"))
    rendu = yaml.safe_load(jinja2.Template(gabarit).render(**defauts))
    noms = {e["name"]: e for e in rendu["endpoints"]}
    for nom in ("headscale-sante", "nomad-leader-tour", "nomad-leader-vps", "nomad-noeuds-prets"):
        assert nom in noms, nom
        assert noms[nom]["url"].startswith("http://"), noms[nom]
    assert "/v1/status/leader" in noms["nomad-leader-tour"]["url"]
    assert any("len([BODY])" in c for c in noms["nomad-noeuds-prets"]["conditions"])
    assert "54-maillage.yaml" in defauts["gatus_fichiers_geres"]


def test_tache_ecrit_le_maillage_et_ruche_retiree():
    taches = yaml.safe_load(lire("roles/gatus_preuves/tasks/main.yml"))
    assert any(t.get("ansible.builtin.template", {}).get("src") == "54-maillage.yaml.j2" for t in taches)
    retires = yaml.safe_load(lire("roles/modules_retires/defaults/main.yml"))
    assert {"ruche-sentinelle.timer", "ruche-sentinelle.service"} <= set(retires["modules_retires_remplaces_utilisateur"])


def test_battement_de_ruche_sentinelle_retire_avec_elle():
    """ruche-sentinelle arrêtée (10:24 ET le 18/12) : son battement minuteur-ruche-sentinelle est rouge à 10:58
    (« no update received within 20m »). Il part avec la pièce, comme l41-litellm-http avec LiteLLM."""
    defauts = yaml.safe_load(lire("roles/gatus_preuves/defaults/main.yml"))
    assert "minuteur-ruche-sentinelle" in defauts["gatus_sondes_retirees"]
