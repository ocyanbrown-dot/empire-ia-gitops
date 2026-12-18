"""Eau en direct (Ocyan 18/12 18:27Z « t'as juste besoin de voir en live que la charge elle travaille sur mon PC
portable puis sur la tour ») : etat/eau.txt dit, pour les 15 dernières minutes, combien d'exécutions Prefect chaque
machine a finies et lesquelles (nom du déploiement), lu dans l'API officielle de Prefect (POST /flow_runs/filter puis
POST /deployments/filter). Rouge sur main : eau_mesure.py ne lit que l'heure entière et seulement par file."""
import json

MESURE = "roles/eau/files/eau_mesure.py"


def _run(file, dep, etat="COMPLETED"):
    return {"id": "x", "work_queue_name": file, "deployment_id": dep, "state_type": etat}


def test_direct_par_machine_et_par_deploiement_sur_15_min(charger):
    m = charger(MESURE)
    appels = []

    def lire_post(url, corps):
        appels.append((url, corps))
        if url.endswith("/flow_runs/filter"):
            return json.dumps([_run("portable", "d1"), _run("portable", "d2"), _run("portable", "d2"),
                               _run("tour", "d3"), _run("tour", "d4", "FAILED"), _run("vps", "d5")])
        return json.dumps([{"id": "d1", "name": "canari-portable"}, {"id": "d2", "name": "fuites-depot-portable"},
                           {"id": "d3", "name": "canari-tour"}, {"id": "d4", "name": "temoin-echec-tour"},
                           {"id": "d5", "name": "canari-vps"}])

    d = m.direct_prefect("http://127.0.0.1:4200/api", lire_post=lire_post, maintenant=lambda: 7200.0)
    assert d == {"portable": {"canari-portable": {"ok": 1, "ko": 0}, "fuites-depot-portable": {"ok": 2, "ko": 0}},
                 "tour": {"canari-tour": {"ok": 1, "ko": 0}, "temoin-echec-tour": {"ok": 0, "ko": 1}},
                 "vps": {"canari-vps": {"ok": 1, "ko": 0}}}
    assert appels[0][1]["flow_runs"]["end_time"]["after_"] == "1970-01-01T01:45:00Z"
    assert appels[1][0] == "http://127.0.0.1:4200/api/deployments/filter"


def test_direct_dans_le_texte_de_l_eau(charger):
    m = charger(MESURE)
    mesures = {"vps": {"cpu_pct": 10.0, "charge_pct": 5.0, "coeurs": 2}}
    t = m.texte_lisible("x", mesures, m.juger(mesures, {}), [], direct={
        "portable": {"fuites-depot-portable": {"ok": 2, "ko": 0}}, "vps": {"canari-vps": {"ok": 1, "ko": 0}}})
    assert "En direct (Prefect, 15 dernières minutes, par machine)" in t
    assert "portable 2 : fuites-depot-portable 2" in t and "vps 1 : canari-vps 1" in t
    t2 = m.texte_lisible("x", mesures, m.juger(mesures, {}), [], direct={"erreur": "connexion refusée"})
    assert "En direct : Prefect illisible" in t2
