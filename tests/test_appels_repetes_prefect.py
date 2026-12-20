"""Registre 104 (FOCUS point 2, squelette) : la détection des appels répétés tourne en flux Prefect placé par Nomad.

Défaut (lu le 20/12 00:39Z) : empire:module:niveau{numero="104"} = 1 ; appels_repetes.py marchait à la main (rc 0,
Langfuse et porte lus) mais rien ne le lançait : etat/appels_repetes.json n'existait pas sur le VPS et la sonde
reel-appels-repetes n'était chargée nulle part. La preuve de travail de la fiche était « à poser ».
"""
import json
import os

import yaml

from conftest import RACINE


def _fiche(n):
    d = json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))
    return next(m for m in d["modules"] if m["numero"] == n)


def test_le_script_porte_un_flux_prefect(charger):
    rep = charger("roles/production_flux/files/appels_repetes.py")
    assert rep.NOM_FLUX == "appels-repetes"
    assert callable(getattr(rep, "executer", None))


def test_deploiement_officiel_sur_la_file_du_vps_toutes_les_30_min():
    gabarit = open(os.path.join(RACINE, "roles/production_flux/templates/prefect.yaml.j2"), encoding="utf-8").read()
    bloc = gabarit[gabarit.index("- name: appels-repetes"):]
    bloc = bloc[:bloc.index("{% endif %}")]
    assert "entrypoint: appels_repetes.py:appels_repetes" in bloc
    assert "concurrency_limit: 1" in bloc
    assert 'work_queue_name: "{{ prefect_file }}"' in bloc  # file vps : contrainte de données (porte.jsonl)
    assert "interval: 1800" in bloc
    # dans le bloc réservé au VPS
    avant = gabarit[:gabarit.index("- name: appels-repetes")]
    assert avant.rfind("{% if prefect_file == 'vps' %}") > avant.rfind("{% endif %}")


def test_objectif_sloth_sur_les_executions_comptees_par_prefect():
    spec = yaml.safe_load(open(os.path.join(RACINE, "slo/appels-repetes.yaml"), encoding="utf-8"))
    assert spec["service"] == "appels-repetes"
    slo = spec["slos"][0]
    assert slo["name"] == "appels-repetes-rapport"
    assert 'flow_name="appels-repetes"' in slo["sli"]["events"]["total_query"]
    assert 'state_type="COMPLETED"' in slo["sli"]["events"]["error_query"]
    assert slo["alerting"]["page_alert"]["labels"]["severity"] == "page"


def test_fiche_104_nomme_ses_preuves_jusqu_au_travail():
    m = _fiche(104)
    p = m["preuve"]
    assert p["travail"] == {"sloth": [["appels-repetes", "appels-repetes-rapport"]]}
    assert p["demarre"] == {"nomad": "prefect-worker", "groupe": "vps"}
    assert m["type"] == "cadencé" and "sans_objet" in p["canari"]
    for champ in ("sli_requete", "slo_seuil", "fenetre", "verificateur", "objectif", "question_live"):
        assert not str(m[champ]).startswith("sonde à poser"), champ
    verite = yaml.safe_load(open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8"))
    assert "appels-repetes" in verite["verite_slo"]


def test_script_pose_avant_prefect_deploy():
    """20/12 00:55Z : prefect deploy --all importait l'ancienne copie (MissingFlowError) car la copie venait après."""
    taches = yaml.safe_load(open(os.path.join(RACINE, "roles/production_flux/tasks/main.yml"), encoding="utf-8"))
    noms = [t.get("name", "") for t in taches]
    copie = next(i for i, t in enumerate(taches)
                 if (t.get("ansible.builtin.copy") or {}).get("src") == "appels_repetes.py")
    deploi = next(i for i, n in enumerate(noms) if "prefect deploy --all" in n)
    assert copie < deploi
