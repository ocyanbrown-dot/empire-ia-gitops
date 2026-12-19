"""Reprise des exécutions Prefect coupées par Nomad et alerte « worker hors Nomad » (19/12, coordination 01:49Z).

Une exécution coupée (worker arrêté par Nomad, allocation déplacée, portable sur batterie) reprend après sa dernière
tâche finie, sur n'importe quel worker, avec les seules fonctions officielles de Prefect 3 :
  - battement de cœur des flux (PREFECT_FLOWS_HEARTBEAT_FREQUENCY, job Nomad prefect-worker) et automatisations
    officielles « reprise-* » (rôle verite) : sans battement -> Crashed, ce Crashed-là -> Scheduled (2 fois au plus) ;
  - tâche de scan persistée, politique de cache INPUTS + TASK_SOURCE + RUN_ID, stockage des résultats lisible par
    toutes les machines (bloc officiel RemoteFileSystem en sftp vers la tour ; clé dans une variable Nomad) ;
  - nouveaux essais de la tâche et du flux ; arrêt propre du worker Windows (kill_signal SIGINT, nomad #13430).
Et Prometheus alerte en quelques minutes quand un worker du pool eau n'a pas été posé par Nomad, ou quand deux workers
tournent à la fois sur le portable (nomad #28775)."""
import base64
import json
import os
import re

import jinja2
import yaml

from conftest import RACINE

JOB = "nomad/jobs/prefect-worker.nomad.hcl"
FLUX = "roles/prefect_worker/files/fuites_depot.py"
CANARI = "roles/prefect_worker/files/canari_prefect.py"
AUTOS = "roles/verite/files/automations_prefect.py"


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _yaml(chemin):
    return yaml.safe_load(_texte(chemin))


def _groupes(job):
    morceaux = re.split(r'(?m)^  group "([^"]+)" \{', job)
    return {morceaux[i]: morceaux[i + 1] for i in range(1, len(morceaux), 2)}


def test_job_donne_battement_stockage_et_cle_a_chaque_groupe():
    g = _groupes(_texte(JOB))
    assert set(g) == {"linux", "vps", "windows"}
    for nom, texte in g.items():
        assert re.search(r'PREFECT_FLOWS_HEARTBEAT_FREQUENCY\s*=\s*"60"', texte), nom
        assert re.search(r'PREFECT_RESULTS_PERSIST_BY_DEFAULT\s*=\s*"true"', texte), nom
        assert re.search(r'EMPIRE_RESULTATS_HOTE\s*=\s*"100\.64\.0\.2"', texte), nom
        assert re.search(r'EMPIRE_RESULTATS_DOSSIER\s*=\s*"/home/godadmin/empire-ia/prefect-resultats"', texte), nom
        gabarit = re.search(r"(?s)template \{(.*?)\n      \}", texte)
        assert gabarit, nom
        g_txt = gabarit.group(1)
        # Jamais bloquant : sans la variable, le worker démarre quand même (rien dans l'environnement, résultats
        # locaux). Clé donnée par l'environnement : un fichier rendu par Nomad appartient à root, illisible par godadmin.
        # .Value : nomadVar rend des NomadVarItem (essai local Nomad 1.10.5 : « expected string; got NomadVarItem »).
        assert 'nomadVarExists "nomad/jobs/prefect-worker"' in g_txt, nom
        assert g_txt.index("nomadVarExists") < g_txt.index('nomadVar "nomad/jobs/prefect-worker"'), nom
        assert "EMPIRE_RESULTATS_CLE_B64={{ .cle_resultats.Value | base64Encode }}" in g_txt, nom
        assert 'destination = "secrets/resultats.env"' in g_txt and re.search(r"env\s*=\s*true", g_txt), nom
        assert 'change_mode = "noop"' in g_txt, nom  # jamais de redémarrage qui couperait les flux en cours
        if nom != "windows":
            assert 'perms       = "0600"' in g_txt, nom  # le dossier des secrets de raw_exec est ouvert à tous


def test_worker_windows_arrete_par_sigint():
    """nomad #13430 (docs/erreurs_connues/nomad.md, ligne 4) : contournement du mainteneur sur la tâche windows."""
    w = _groupes(_texte(JOB))["windows"]
    assert re.search(r'kill_signal\s*=\s*"SIGINT"', w)
    lignes = _texte("docs/erreurs_connues/nomad.md").splitlines()
    ligne4 = [l for l in lignes if l.startswith("| 4 |")][0]
    assert "posé le 19/12" in ligne4 and "tests/test_prefect_reprises.py" in ligne4


def test_stockage_partage_seulement_avec_la_cle_de_nomad(charger, tmp_path):
    m = charger(FLUX)
    d = str(tmp_path / "cle")
    assert m.reglages_resultats({}, d) is None  # variable Nomad pas encore posée
    assert m.reglages_resultats({"EMPIRE_RESULTATS_CLE_B64": "pas du base64 !"}, d) is None
    assert m.reglages_resultats({"EMPIRE_RESULTATS_CLE_B64": base64.b64encode(b"bonjour").decode()}, d) is None
    cle = b"-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n-----END OPENSSH PRIVATE KEY-----\n"
    env = {"EMPIRE_RESULTATS_CLE_B64": base64.b64encode(cle).decode(), "EMPIRE_RESULTATS_HOTE": "100.64.0.2",
           "EMPIRE_RESULTATS_DOSSIER": "/home/godadmin/empire-ia/prefect-resultats/"}
    r = m.reglages_resultats(env, d)
    assert r["basepath"] == "sftp://100.64.0.2/home/godadmin/empire-ia/prefect-resultats"
    s = r["settings"]
    chemin = os.path.join(d, "prefect_resultats")
    assert s["key_filename"] == chemin and s["username"] == "godadmin"
    assert open(chemin, "rb").read() == cle
    if os.name != "nt":
        assert os.stat(chemin).st_mode & 0o777 == 0o600
    assert s["port"] == 22 and s["look_for_keys"] is False and s["allow_agent"] is False
    assert m.reglages_resultats(env, d)["settings"] == s  # même chemin à chaque exécution : bloc stable
    # Un bloc enregistré par machine (Prefect 3.9.8 refuse un stockage non enregistré).
    assert m.nom_bloc("DESKTOP-Ocyan_01") == "resultats-desktop-ocyan-01" and m.nom_bloc("") == "resultats-machine"


def test_scan_en_deux_taches_cache_par_execution():
    t = _texte(FLUX)
    # La tâche longue est persistée et reprise dans la même exécution seulement (RUN_ID).
    assert re.search(r"@task\(name=NOM_ETAPE_SCAN, cache_policy=INPUTS \+ TASK_SOURCE \+ RUN_ID,", t)
    assert "persist_result=True" in t and 'result_serializer="json"' in t
    assert "retries=ESSAIS_SCAN, retry_delay_seconds=DELAIS_SCAN_S" in t
    assert "retries=ESSAIS_FLUX, retry_delay_seconds=DELAI_FLUX_S" in t
    assert "scanner.with_options(result_storage=stockage)" in t
    assert "bloc.save(nom, overwrite=True)" in t


def test_jugement_separe_et_sans_valeur_de_secret(charger):
    m = charger(FLUX)
    assert m.ESSAIS_SCAN >= 1 and m.ESSAIS_FLUX >= 1 and m.GARDE_SCAN_S <= 24 * 3600
    assert m.juger_scan({"bilan": {"verifies": 0}, "verifies": []}) == {"verifies": 0}
    try:
        m.juger_scan({"bilan": {}, "verifies": [{"detecteur": "Github", "fichier": "a.yml", "commit": "0123abcd"}]})
        raise AssertionError("un secret vérifié doit faire échouer le jugement")
    except RuntimeError as e:
        assert "Github a.yml@0123abcd" in str(e)


def test_deploiements_etiquetes_reprise(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau"])
    assert m.plan_nomad(a)["etiquettes"] == ["reprise"]
    assert "tags=ETIQUETTES" in _texte(FLUX) and 'tags=p["etiquettes"]' in _texte(FLUX)
    c = charger(CANARI)
    assert c.etiquettes(False) == ["reprise"] and c.etiquettes(True) == []
    assert "tags=etiquettes(temoin)" in _texte(CANARI)


def test_automatisations_de_reprise(charger):
    a = charger(AUTOS)
    job = _texte(JOB)
    battement = int(re.search(r'PREFECT_FLOWS_HEARTBEAT_FREQUENCY\s*=\s*"(\d+)"', job).group(1))
    assert a.BATTEMENT_S == battement
    assert a.SILENCE_S >= 3 * a.BATTEMENT_S  # doc officielle « detect zombie flows » : au moins 3 battements
    assert a.REPRISES_MAX == 2 and a.ETIQUETTE_REPRISE == "reprise"
    t = _texte(AUTOS)
    assert 'after={"prefect.flow-run.heartbeat"}' in t and "Posture.Proactive" in t
    assert '"prefect.state-message": MESSAGE_SANS_BATTEMENT + "*"' in t  # seul ce Crashed-là est replanifié
    assert 'range(1, REPRISES_MAX + 1)' in t  # run-count 1 ou 2, jamais 0 (boucle vue en essai local)
    assert "StateType.SCHEDULED" in t and "StateType.CRASHED" in t
    assert 'if definition(existante) == definition(auto):' in t  # pas de mise à jour qui oublie les seaux
    taches = _yaml("roles/verite/tasks/main.yml")
    t_auto = [x for x in taches if "--appliquer" in json.dumps(x)][0]
    assert "count('AUTOMATION ') != 4" in t_auto["failed_when"]


def test_paramiko_installe_avec_prefect_partout():
    d = _yaml("roles/prefect_worker/defaults/main.yml")
    dp = _yaml("roles/portable_windows/defaults/main.yml")
    assert d["paramiko_version"] == dp["paramiko_version_portable"]
    assert "depName=paramiko" in _texte("roles/prefect_worker/defaults/main.yml")
    assert "depName=paramiko" in _texte("roles/portable_windows/defaults/main.yml")
    taches = json.dumps(_yaml("roles/prefect_worker/tasks/main.yml"), ensure_ascii=False)
    assert "--with paramiko=={{ paramiko_version }}" in taches and "tool list --show-with" in taches
    assert "--with paramiko=={{ paramiko_version_portable }}" in _texte("roles/portable_windows/tasks/prefect.yml")


def test_tour_pose_dossier_cle_restreinte_et_variable_nomad():
    taches = _yaml("roles/prefect_worker/tasks/main.yml")
    reprise = [x for x in taches if x.get("name", "").startswith("Reprise,")]
    assert reprise and all("inventory_hostname == 'tour'" in json.dumps(x.get("when", "")) for x in reprise)
    autorisee = [x for x in reprise if "ansible.builtin.lineinfile" in x][0]["ansible.builtin.lineinfile"]["line"]
    assert autorisee.startswith("restrict,from=") and 'command="{{ prefect_resultats_sftp_server }} -d' in autorisee
    put = [x for x in reprise if x.get("ansible.builtin.uri", {}).get("method") == "PUT"][0]
    assert put["no_log"] is True and put["ansible.builtin.uri"]["url"].endswith("/v1/var/{{ prefect_resultats_variable }}")
    assert "cle_resultats" in put["ansible.builtin.uri"]["body"]["Items"]
    d = _yaml("roles/prefect_worker/defaults/main.yml")
    assert d["prefect_resultats_variable"] == "nomad/jobs/prefect-worker"
    assert d["prefect_resultats_dossier"].endswith("/empire-ia/prefect-resultats")


def _bloc_blackbox():
    t = jinja2.Template(_texte("roles/verite/templates/blackbox.yml.j2")).render(
        verite_ntfy={"url": "", "topic": "", "user": ""}, langfuse_canari_cles={})
    return yaml.safe_load(t)["modules"]["prefect_workers_nomad"]


def test_sonde_workers_lit_l_api_de_prefect():
    m = _bloc_blackbox()
    assert m["prober"] == "http" and m["http"]["method"] == "POST"
    assert json.loads(m["http"]["body"])["workers"]["status"]["any_"] == ["ONLINE"]
    motif = re.compile(m["http"]["fail_if_body_matches_regexp"][0])
    corps = '[{"id":"x","name":"%s","work_pool_id":"y","status":"ONLINE"}]'
    for bon in ("tour-nomad", "vps-nomad", "portable-nomad", "portable-pere-1-nomad"):
        assert not motif.search(corps % bon), bon
    for hors in ("tour-1", "vps-1", "portable-1", "nomad", "xnomad", "tour-nomad-2", "ad"):
        assert motif.search(corps % hors), hors
    prom = _texte("roles/verite/templates/prometheus.yml.j2")
    assert "job_name: prefect-workers" in prom and "params: {module: [prefect_workers_nomad]}" in prom
    assert '{{ verite_prefect_api }}/work_pools/eau/workers/filter' in prom


def test_alertes_et_leurs_essais_promtool():
    regles = yaml.safe_load(jinja2.Template(_texte("roles/verite/templates/regles_verite.yml.j2")).render())
    alertes = {r["alert"]: r for g in regles["groups"] for r in g["rules"] if "alert" in r}
    assert alertes["PrefectWorkerHorsNomad"]["expr"] == 'probe_failed_due_to_regex{job="prefect-workers"} == 1'
    assert "probe_success" in alertes["PrefectWorkersIllisibles"]["expr"]
    assert 'process="prefect"' in alertes["PortableDeuxWorkersPrefect"]["expr"]
    assert alertes["PortableDeuxWorkersPrefect"]["expr"].rstrip().endswith("> 1")
    essais = _texte("outils/tests_prometheus/workers_prefect.yml")
    for nom in ("PrefectWorkerHorsNomad", "PrefectWorkersIllisibles", "PortableDeuxWorkersPrefect"):
        assert "alertname: %s" % nom in essais
    d = _yaml("roles/portable_windows/defaults/main.yml")
    assert "process" in d["windows_exporter_collecteurs"].split(",")
    assert d["windows_exporter_options"] == "--collector.process.include=^prefect$"
    taches = json.dumps(_yaml("roles/portable_windows/tasks/main.yml"), ensure_ascii=False)
    assert "EXTRA_FLAGS" in taches and "arguments.txt" in taches
