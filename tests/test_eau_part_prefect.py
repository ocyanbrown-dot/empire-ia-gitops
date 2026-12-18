"""Eau, preuve de la part de chaque machine (coordination 18/12 17:19Z, point 3) : nombre d'exécutions Prefect finies
sur la dernière heure, par file du pool « eau » (vps, tour, portable, commun), réussies ou non, lu dans l'API
officielle de Prefect (POST /flow_runs/filter) et écrit dans etat/eau.txt et eau.json à chaque passage."""
import json
import os

from conftest import RACINE

MESURE = "roles/eau/files/eau_mesure.py"


def _run(file, etat):
    return {"id": "x", "work_queue_name": file, "state_type": etat}


def test_part_prefect_par_file_sur_une_heure(charger):
    m = charger(MESURE)
    appels = []

    def lire_post(url, corps):
        appels.append((url, corps))
        return json.dumps([_run("portable", "COMPLETED"), _run("portable", "COMPLETED"), _run("tour", "COMPLETED"),
                           _run("tour", "FAILED"), _run("vps", "COMPLETED"), _run(None, "CRASHED")])

    p = m.part_prefect("http://127.0.0.1:4200/api", lire_post=lire_post, maintenant=lambda: 7200.0)
    assert p == {"portable": {"ok": 2, "ko": 0}, "tour": {"ok": 1, "ko": 1}, "vps": {"ok": 1, "ko": 0},
                 "?": {"ok": 0, "ko": 1}}
    url, corps = appels[0]
    assert url == "http://127.0.0.1:4200/api/flow_runs/filter"
    assert corps["flow_runs"]["end_time"]["after_"] == "1970-01-01T01:00:00Z"


def test_part_dans_le_texte_de_l_eau(charger):
    m = charger(MESURE)
    mesures = {"vps": {"cpu_pct": 10.0, "charge_pct": 5.0, "coeurs": 2}}
    t = m.texte_lisible("x", mesures, m.juger(mesures, {}), [], part={"portable": {"ok": 6, "ko": 0},
                                                                       "tour": {"ok": 6, "ko": 1}})
    assert "Part du travail" in t and "portable 6 finies OK" in t and "tour 6 finies OK, 1 en échec" in t
    t2 = m.texte_lisible("x", mesures, m.juger(mesures, {}), [], part={"erreur": "connexion refusée"})
    assert "Prefect illisible" in t2


def test_conf_de_l_eau_donne_l_api_prefect():
    with open(os.path.join(RACINE, "roles/eau/templates/eau.json.j2"), encoding="utf-8") as f:
        assert '"prefect_api"' in f.read()
