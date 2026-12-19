"""Lot 2 des sondes réelles (coordination 19/12 08:59Z, « une sonde réelle par module, pas de faux vert »).
Une fiche qui nomme une sonde jamais posée reste DÉCIDÉ. Quand une sonde officielle posée par le dépôt mesure déjà
ce module, la fiche la nomme : Headscale (37) nommait maillage-paires, jamais posée, alors que headscale-sante
(Gatus sur l'API officielle /health de Headscale, rôle gatus_preuves, 54-maillage.yaml.j2) le sonde déjà.
Une sonde /health prouve RÉPOND au plus : la preuve travail reste à poser.

Rouge sur main : la fiche 37 nomme encore maillage-paires pour installe, demarre et repond."""
import json
import os

from conftest import RACINE

# numéro de fiche -> (sonde posée qui le mesure, gabarit Gatus qui la pose)
SONDES = {
    37: ("headscale-sante", "roles/gatus_preuves/templates/54-maillage.yaml.j2"),
    # 19/12 16:15Z : ansible-lint (12) nommait canari-ansible-lint, jamais posée ; ansible-lint-barriere (lot 1) lit la
    # dernière passe du workflow Barrières sur main, dont l'étape ansible-lint. Son canari reste à poser.
    12: ("ansible-lint-barriere", "roles/gatus_preuves/templates/56-modules.yaml.j2"),
}


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_les_fiches_nomment_la_sonde_officielle_deja_posee():
    fiches = {f["numero"]: f for f in json.loads(lire("docs/SLO_MODULES.json"))["modules"]}
    for numero, (sonde, gabarit) in SONDES.items():
        assert f"'{sonde}'" in lire(gabarit) or f"- name: {sonde}\n" in lire(gabarit), (numero, sonde)
        preuve = fiches[numero]["preuve"]
        for niveau in ("installe", "demarre", "repond"):
            assert f'name=\\"{sonde}\\"' in json.dumps(preuve[niveau]), (numero, niveau)
        assert "== 1" in preuve["repond"]["promql"]
        # 19/12 19:30Z : le travail de 37 est l'objectif de Sloth maillage-joignable (pings blackbox du maillage,
        # tests/test_maillage_niveau5.py) : permis, tant que l'objectif ne relit pas la sonde de réponse elle-même.
        for service, _slo in preuve["travail"].get("sloth", []):
            assert sonde not in lire("slo", service + ".yaml"), "une sonde de réponse ne prouve pas le travail"
        assert fiches[numero]["sonde_sante"] == sonde
