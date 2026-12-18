"""[R-18] Preuve de Nomad par défaut (coordination 18/12 22:03Z : « un vrai job lancé sans machine imposée atterrit sur
la tour ou le portable, lu dans Nomad et dans eau.txt, avec l'heure »). etat/eau.txt dit, à chaque passage :
- les jobs que Nomad fait tourner en ce moment sur chaque machine (API officielle GET /v1/nodes et /v1/allocations) ;
- sur quelle machine chaque exécution Prefect a vraiment tourné (infrastructure_pid = « hôte:pid », posé par le worker
  officiel de Prefect), pas seulement la file qui l'a prise.
Rouge sur main : eau_mesure.py n'a ni allocs_nomad ni hotes_prefect."""
import json
import os

from conftest import RACINE

MESURE = "roles/eau/files/eau_mesure.py"


def test_nomad_jobs_en_cours_par_machine(charger):
    m = charger(MESURE)
    urls = []

    def lire(url):
        urls.append(url)
        if url.endswith("/v1/nodes"):
            return json.dumps([
                {"Name": "tour", "NodePool": "default", "Status": "ready", "SchedulingEligibility": "eligible"},
                {"Name": "portable", "NodePool": "default", "Status": "ready", "SchedulingEligibility": "eligible"},
                {"Name": "vps", "NodePool": "vps", "Status": "ready", "SchedulingEligibility": "eligible"}])
        return json.dumps([
            {"NodeName": "tour", "JobID": "prefect-worker", "ClientStatus": "running"},
            {"NodeName": "portable", "JobID": "prefect-worker", "ClientStatus": "running"},
            {"NodeName": "tour", "JobID": "ancien", "ClientStatus": "complete"}])

    n = m.allocs_nomad("http://100.64.0.2:4646", lire=lire)
    assert urls == ["http://100.64.0.2:4646/v1/nodes", "http://100.64.0.2:4646/v1/allocations"]
    assert n["allocs"] == {"tour": {"prefect-worker": 1}, "portable": {"prefect-worker": 1}}
    assert n["noeuds"]["portable"] == {"pool": "default", "statut": "ready", "eligible": True}

    def panne(url):
        raise OSError("connexion refusée")

    assert "erreur" in m.allocs_nomad("http://x:4646", lire=panne)


def test_machine_reelle_de_chaque_execution_prefect(charger):
    m = charger(MESURE)

    def lire_post(url, corps):
        return json.dumps([
            {"work_queue_name": "commun", "infrastructure_pid": "empire-ia-tour:4242", "state_type": "COMPLETED"},
            {"work_queue_name": "commun", "infrastructure_pid": "EliteBook840G8:77", "state_type": "COMPLETED"},
            {"work_queue_name": "tour", "infrastructure_pid": "empire-ia-tour:12", "state_type": "FAILED"},
            {"work_queue_name": "vps", "infrastructure_pid": None, "state_type": "COMPLETED"}])

    h = m.hotes_prefect("http://127.0.0.1:4200/api", lire_post=lire_post, maintenant=lambda: 7200.0)
    assert h == {"empire-ia-tour": {"commun": 1, "tour": 1}, "EliteBook840G8": {"commun": 1}, "?": {"vps": 1}}


def test_nomad_et_hotes_dans_le_texte_de_l_eau(charger):
    m = charger(MESURE)
    mesures = {"vps": {"cpu_pct": 10.0, "charge_pct": 5.0, "coeurs": 2}}
    t = m.texte_lisible("x", mesures, m.juger(mesures, {}), [],
                        nomad={"noeuds": {"tour": {"pool": "default", "statut": "ready", "eligible": True},
                                          "vps": {"pool": "vps", "statut": "ready", "eligible": True}},
                               "allocs": {"tour": {"prefect-worker": 1}}},
                        hotes={"empire-ia-tour": {"commun": 2}})
    assert "Nomad (en direct, jobs en cours par machine)" in t
    assert "tour (pool default, ready) : prefect-worker 1" in t
    assert "vps (pool vps, ready) : aucun job" in t
    assert "empire-ia-tour : commun 2" in t
    t2 = m.texte_lisible("x", mesures, m.juger(mesures, {}), [], nomad={"erreur": "connexion refusée"})
    assert "Nomad illisible (connexion refusée)" in t2


def test_conf_de_l_eau_donne_l_api_nomad():
    with open(os.path.join(RACINE, "roles/eau/templates/eau.json.j2"), encoding="utf-8") as f:
        assert '"nomad_api"' in f.read()
    with open(os.path.join(RACINE, "roles/eau/defaults/main.yml"), encoding="utf-8") as f:
        assert "eau_api_nomad:" in f.read()
