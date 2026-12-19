"""364 Graphiti en jobs Nomad (Ocyan 19/12 02:32Z : « pars graffiti pour la mise en service, la vraie mise en service…
c'est mieux d'être lancé avec Nomad. On veut pas loader encore une fois le VPS »).

Le serveur MCP (job graphiti) et sa preuve de travail (job périodique graphiti-preuve) sont des jobs Nomad au pilote
docker ; FalkorDB reste dans le compose de la tour avec son volume (docs/erreurs_connues/graphiti_tour.md, ligne 3).
Ce test garde : les deux jobs, l'image figée vue par Renovate, les contraintes avec leur raison, la même adresse et le
même port pour chaque lecteur (Hermes, Gatus, maillage_preuve), aucun secret dans Git, la bascule faite par le rôle
seulement une fois Nomad en service, et l'ancienne preuve systemd masquée."""
import json
import re

import yaml

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/graphiti.nomad.hcl"
JOB_PREUVE = RACINE + "/nomad/jobs/graphiti-preuve.nomad.hcl"
ROLE = RACINE + "/roles/graphiti_tour"


def _lire(chemin):
    return open(chemin, encoding="utf-8").read()


def _yaml(chemin):
    return yaml.safe_load(open(chemin, encoding="utf-8"))


def _defauts():
    return _yaml(ROLE + "/defaults/main.yml")


def _groupe_vars():
    return _yaml(RACINE + "/group_vars/all.yml")


def _taches():
    def aplatir(liste):
        for t in liste or []:
            yield t
            for k in ("block", "rescue", "always"):
                yield from aplatir(t.get(k))
    return list(aplatir(_yaml(ROLE + "/tasks/main.yml")))


def _noms_taches():
    return [t.get("name", "") for t in _taches()]


def test_deux_jobs_docker_service_et_periodique():
    job, preuve = _lire(JOB), _lire(JOB_PREUVE)
    assert re.search(r'(?m)^job "graphiti" \{', job)
    assert re.search(r'(?m)^\s*type\s*=\s*"service"', job)
    assert re.search(r'(?m)^\s*driver\s*=\s*"docker"', job)
    assert re.search(r'(?m)^job "graphiti-preuve" \{', preuve)
    assert re.search(r'(?m)^\s*type\s*=\s*"batch"', preuve)
    assert re.search(r'(?m)^\s*driver\s*=\s*"docker"', preuve)
    periodic = re.search(r"(?s)periodic\s*\{(.*?)\}", preuve)
    assert periodic and re.search(r"prohibit_overlap\s*=\s*true", periodic.group(1))
    assert re.search(r'crons\s*=\s*\["17 3/6 \* \* \*"\]', periodic.group(1)), "toutes les 6 h, décalée de l'ancienne minuterie"
    # Une preuve rouge ne redépense pas le quota GLM : aucun nouvel essai, aucun replacement.
    assert re.search(r"(?s)restart\s*\{\s*attempts\s*=\s*0", preuve)
    assert re.search(r"(?s)reschedule\s*\{\s*attempts\s*=\s*0", preuve)


def test_image_figee_vue_par_renovate_meme_valeur_dans_les_deux_jobs():
    motif = re.compile(r'# renovate: datasource=docker depName=zepai/knowledge-graph-mcp\n\s*graphiti_image_mcp\s*=\s*'
                       r'"([^"@]+)@(sha256:[a-f0-9]{64})"')
    valeurs = [motif.search(_lire(f)) for f in (JOB, JOB_PREUVE)]
    assert all(valeurs), "image sans ligne « # renovate: » juste au-dessus, ou sans empreinte"
    assert valeurs[0].groups() == valeurs[1].groups(), "les deux jobs doivent lancer la même image"
    for f in (JOB, JOB_PREUVE):
        assert 'image = "zepai/knowledge-graph-mcp:${local.graphiti_image_mcp}"' in _lire(f)
    # Le gestionnaire « jobs Nomad » de renovate.json voit l'étiquette ET l'empreinte (il les monte ensemble).
    cfg = json.loads(_lire(RACINE + "/renovate.json"))
    nomad = [m for m in cfg["customManagers"] if any("nomad" in p for p in m["managerFilePatterns"])][0]
    motifs = [re.compile(s.replace("(?<", "(?P<")) for s in nomad["matchStrings"]]
    vus = [m for p in motifs for m in p.finditer(_lire(JOB)) if "currentDigest" in m.groupdict() and m.group("currentDigest")]
    assert vus and vus[0].group("depName") == "zepai/knowledge-graph-mcp"
    # Plus de seconde copie de l'image dans le rôle : une seule source par job.
    assert "graphiti_tour_image_mcp" not in _defauts()


def test_chaque_contrainte_a_sa_raison_donnees_de_la_tour():
    for f in (JOB, JOB_PREUVE):
        lignes = _lire(f).split("\n")
        for n, ligne in enumerate(lignes):
            if ligne.strip() == "constraint {":
                assert lignes[n - 1].strip().startswith("# contrainte :"), "%s ligne %d sans raison" % (f, n + 1)
    job = _lire(JOB)
    assert re.search(r"# contrainte : données et adresses sur la tour[^\n]*graphiti_falkordb_donnees[^\n]*\n\s*constraint \{", job)


def test_meme_adresse_et_meme_port_pour_chaque_lecteur():
    gv = _groupe_vars()
    hote, port = gv["graphiti_hote"], gv["graphiti_port"]
    job, preuve = _lire(JOB), _lire(JOB_PREUVE)
    assert 'SERVER__HOST = "%s"' % hote in job
    assert 'SERVER__PORT = "%s"' % port in job
    assert re.search(r"static\s*=\s*%d" % port, job), "port fixe réservé dans Nomad"
    assert 'address  = "%s"' % hote in job
    assert '"http://%s:%d/mcp/"' % (hote, port) in preuve
    # Lecteurs inchangés : Hermes (VPS), Gatus graphiti-sante, maillage_preuve.
    hermes = _lire(RACINE + "/roles/hermes_config/defaults/main.yml")
    assert "{{ graphiti_hote }}:{{ graphiti_port }}" in hermes
    assert "{{ graphiti_tour_url }}/health" in _lire(ROLE + "/templates/59-graphiti.yaml.j2")
    assert "{appareil: tour, nom: graphiti, port: %d}" % port in _lire(RACINE + "/roles/maillage_preuve/defaults/main.yml")


def test_arguments_de_la_preuve_suivent_le_role():
    d = _defauts()
    preuve = _lire(JOB_PREUVE)
    tour = _yaml(RACINE + "/host_vars/tour.yml")
    assert '"--groupe", "%s"' % d["graphiti_tour_preuve_groupe"] in preuve
    assert '"--attente", "%d"' % d["graphiti_tour_preuve_attente_s"] in preuve
    assert '"--gatus", "%s"' % tour["falco_gatus_url"] in preuve
    assert '"--cle", "%s_%s"' % (d["graphiti_tour_gatus_groupe"], d["graphiti_tour_gatus_preuve"]) in preuve
    assert 'SEMAPHORE_LIMIT = "%s"' % d["graphiti_tour_semaphore"] in _lire(JOB)


def test_aucun_secret_dans_git_variables_nomad_du_job():
    job, preuve = _lire(JOB), _lire(JOB_PREUVE)
    assert re.search(r'FALKORDB_PASSWORD=\{\{ with nomadVar "nomad/jobs/graphiti" \}\}\{\{ \.FALKORDB_PASSWORD \}\}', job)
    assert re.search(r'GATUS_TOKEN=\{\{ with nomadVar "nomad/jobs/graphiti-preuve" \}\}\{\{ \.GATUS_TOKEN \}\}', preuve)
    for texte in (job, preuve):
        assert not re.search(r"(PASSWORD|TOKEN)\s*=\s*\"[^\"$]", texte), "secret écrit dans un job"
        assert "disable_file_sandbox" not in texte
    # Le rôle pose les variables par l'API officielle, sans jamais les afficher.
    poses = [t for t in _taches() if "/v1/var/nomad/jobs/" in json.dumps(t)]
    assert poses and all(t.get("no_log") is True for t in poses)
    assert any((t.get("ansible.builtin.uri") or {}).get("method") == "PUT" for t in poses)


def test_config_montee_la_ou_le_serveur_la_lit_et_sonde_docker_coupee():
    job = _lire(JOB)
    # getzep/graphiti #1736 : CONFIG_PATH est écrasé par --config ; le fichier est monté sur le chemin par défaut.
    assert re.search(r'(?s)mount\s*\{[^}]*source\s*=\s*"local/config\.yaml"[^}]*target\s*=\s*"/app/mcp/config/config\.yaml"', job)
    assert 'nomadVar "nomad/jobs/graphiti" }}{{ .config_yaml }}' in job
    for f in (JOB, JOB_PREUVE):
        assert re.search(r"(?s)healthchecks\s*\{\s*disable\s*=\s*true", _lire(f))
    assert re.search(r'(?s)service\s*\{.*?path\s*=\s*"/health"', job)


def test_falkordb_reste_dans_le_compose_avec_son_volume():
    compose = _lire(ROLE + "/templates/compose.yaml.j2")
    assert "  falkordb:\n" in compose and "falkordb_donnees:/var/lib/falkordb/data" in compose
    assert "\n  mcp:\n" not in compose, "le serveur MCP est le job Nomad graphiti"
    assert "graphiti_tour_image_falkordb" in compose
    # Jamais « down » ni « -v » sur le projet (le volume garde les données).
    for t in _taches():
        argv = json.dumps((t.get("ansible.builtin.command") or {}).get("argv", ""))
        assert '"down"' not in argv and '"-v"' not in argv and '"--volumes"' not in argv


def test_bascule_seulement_quand_nomad_sert_puis_ancienne_preuve_masquee():
    noms = _noms_taches()
    i_bascule = noms.index("Le serveur MCP du job Nomad répond sur le maillage (sonde /health officielle)")
    i_alloc = noms.index("Et c'est bien la tâche du job Nomad qui tourne")
    i_orphelin = noms.index("Ancien conteneur graphiti-mcp retiré du compose (orphelin), FalkorDB inchangé")
    i_masque = noms.index("Anciennes unités de la preuve masquées (plus aucun démarrage possible)")
    assert i_bascule < i_alloc < i_orphelin < i_masque
    taches = {t.get("name"): t for t in _taches()}
    arret = taches["Ancien conteneur arrêté (libère 100.64.0.2:8020 pour le job Nomad)"]
    assert arret["ansible.builtin.command"]["argv"][:2] == ["docker", "stop"], "arrêté, pas supprimé avant la preuve"
    reprise = taches["Bascule ratée, l'ancien conteneur reprend le service (il n'a aucune donnée)"]
    assert reprise["ansible.builtin.command"]["argv"][:2] == ["docker", "start"]
    assert set(_defauts()["graphiti_tour_anciennes_unites"]) == {"graphiti-preuve.timer", "graphiti-preuve.service"}
    masque = taches["Anciennes unités de la preuve masquées (plus aucun démarrage possible)"]
    assert masque["ansible.builtin.systemd_service"]["masked"] is True
    arretees = taches["Ancienne preuve systemd arrêtée et désactivée (la preuve tourne en job Nomad)"]
    assert arretees["ansible.builtin.systemd_service"]["enabled"] is False
    assert arretees["ansible.builtin.systemd_service"]["state"] == "stopped"
    # Les unités ne sont plus posées par le rôle et ont quitté la liste figée « à migrer ».
    a_migrer = _lire(RACINE + "/ci/regles/hors_nomad_a_migrer.txt")
    assert "graphiti-preuve.service" not in a_migrer and "graphiti-preuve.timer" not in a_migrer
    assert "roles/graphiti_tour/templates/compose.yaml.j2" in a_migrer, "FalkorDB reste hors Nomad, écrit dans la liste"
    # La liste figée ne remonte jamais : son plafond descend avec elle.
    lignes = [l for l in a_migrer.splitlines() if l.strip() and not l.startswith("#")]
    assert re.search(r"(?m)^A_MIGRER_MAX = %d\b" % len(lignes), _lire(RACINE + "/ci/regles/regles.py"))
    assert not any("graphiti-preuve" in json.dumps((t.get("ansible.builtin.template") or {})) for t in _taches())


def test_play_graphiti_apres_la_soumission_des_jobs():
    plays = [p.get("name", "") for p in _yaml(RACINE + "/site.yml")]
    jobs = [i for i, n in enumerate(plays) if n.startswith("Jobs Nomad")][0]
    graphiti = [i for i, n in enumerate(plays) if n.startswith("Tour, Graphiti")][0]
    assert graphiti > jobs, "la bascule doit voir le job soumis dans le même passage"


def test_osquery_voit_le_conteneur_du_job():
    slo = json.loads(_lire(RACINE + "/docs/SLO_MODULES.json"))
    g = [m for m in slo["modules"] if m.get("numero") == 364][0]
    # Nomad nomme le conteneur <tâche>-<allocation> : graphiti-mcp-<uuid>.
    assert "LIKE '%graphiti-mcp%'" in g["osquery"]["demarre"]
    assert 'task "graphiti-mcp"' in _lire(JOB)
