"""Ocyan 19/12 02:32Z : « lancer aussi la mise en service de Backstage et de Prometheus… c'est mieux d'être lancé avec
Nomad ». [R-21], [F-25] : Prometheus et Alertmanager du rôle verite passent en jobs Nomad (pilote raw_exec sur les
binaires officiels que le rôle télécharge et vérifie). Leurs données sont sur la tour (base TSDB, silences) : contrainte
écrite avec sa raison ; jamais sur le VPS. Mêmes drapeaux, mêmes adresses et ports pour tous leurs lecteurs. Jamais
deux Prometheus sur la même base : l'ancienne unité est arrêtée juste avant « nomad job run », masquée quand le job
sert, et le verrou de la base n'est jamais coupé. Le rôle fait relire leur configuration par /-/reload au lieu de
relancer des unités systemd. Rouge sur main : les jobs n'existaient pas, le rôle posait encore les deux unités."""
import os
import re

import yaml

from conftest import RACINE

JOBS = os.path.join(RACINE, "nomad", "jobs")


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def defaults():
    return yaml.safe_load(lire("roles", "verite", "defaults", "main.yml"))


def prometheus():
    return lire("nomad", "jobs", "verite-prometheus.nomad.hcl")


def alertmanager():
    return lire("nomad", "jobs", "verite-alertmanager.nomad.hcl")


def args(job):
    m = re.search(r"args = \[(.*?)\]", job, re.S)
    return re.findall(r'"([^"]*)"', m.group(1))


def taches_role():
    return yaml.safe_load(lire("roles", "verite", "tasks", "main.yml"))


def test_jobs_existent():
    assert re.search(r'(?m)^job "verite-prometheus"', prometheus())
    assert re.search(r'(?m)^job "verite-alertmanager"', alertmanager())


def test_versions_annotees_et_egales_au_role():
    d = defaults()
    for job, nom, cle in ((prometheus(), "prometheus", "prometheus_version"),
                          (alertmanager(), "alertmanager", "alertmanager_version")):
        m = re.search(r"# renovate: datasource=github-releases depName=prometheus/%s\n\s*%s\s*=\s*\"([\d.]+)\"" % (nom, cle), job)
        assert m, "version de %s sans sa ligne renovate" % nom
        assert m.group(1) == d[cle], "version du job %s différente du binaire du rôle" % nom
        assert '${local.verite_opt}/%s-${local.%s}.linux-amd64/%s"' % (nom, cle, nom) in job
        assert re.search(r'driver\s*=\s*"raw_exec"', job) and 'user = "godadmin"' in job
    assert d["verite_prometheus_bin"] == "{{ verite_opt }}/prometheus-{{ prometheus_version }}.linux-amd64"


def test_sur_la_tour_avec_la_raison_de_ses_donnees():
    for job, dossier in ((prometheus(), "prometheus-donnees"), (alertmanager(), "alertmanager-donnees")):
        lignes = job.splitlines()
        contraintes = [n for n, x in enumerate(lignes) if x.strip() == "constraint {"]
        assert len(contraintes) == 1
        n = contraintes[0]
        assert lignes[n - 1].strip().startswith("# contrainte : données %s sur la tour" % dossier), lignes[n - 1]
        assert lignes[n + 1].strip() == 'attribute = "${node.unique.name}"' and lignes[n + 2].strip() == 'value     = "tour"'
        assert "--storage" in job and "${local.verite_dossier}/%s" % dossier in job


def test_memes_drapeaux_qu_avant():
    p = args(prometheus())
    assert p == ["--config.file=${local.verite_conf}/prometheus.yml",
                 "--storage.tsdb.path=${local.verite_dossier}/prometheus-donnees",
                 "--storage.tsdb.retention.time=${local.retention}",
                 "--web.listen-address=127.0.0.1:${NOMAD_PORT_http}",
                 "--web.listen-address=${local.maillage_tour}:${NOMAD_PORT_http}",
                 "--web.enable-lifecycle",
                 "--web.external-url=http://${local.maillage_tour}:${NOMAD_PORT_http}",
                 "--enable-feature=concurrent-rule-eval,memory-snapshot-on-shutdown,exemplar-storage",
                 "--config.auto-reload",
                 "--config.auto-reload-interval=30s",
                 "--web.enable-remote-write-receiver",
                 "--web.enable-otlp-receiver"]
    assert 'retention     = "30d"' in prometheus()
    a = args(alertmanager())
    assert a == ["--config.file=${local.verite_conf}/alertmanager.yml",
                 "--storage.path=${local.verite_dossier}/alertmanager-donnees",
                 "--web.listen-address=127.0.0.1:${NOMAD_PORT_http}",
                 "--cluster.listen-address=",
                 "--web.external-url=http://127.0.0.1:${NOMAD_PORT_http}",
                 "--enable-feature=receiver-name-in-metrics,alert-names-in-metrics,group-key-in-metrics",
                 "--auto-gomemlimit"]
    # Fonctions éteintes seulement avec leur raison (Ocyan 18/12 17:42Z).
    eteintes = " ".join(f["fonction"] for f in defaults()["verite_fonctions_eteintes"])
    for f in ("--web.enable-admin-api", "classic-mode", "event-recorder", "muted-alerts-in-nflog"):
        assert f in eteintes, f
    assert "--web.enable-admin-api" not in prometheus()


def test_memes_adresses_pour_les_lecteurs():
    d = defaults()
    assert d["prometheus_port"] == 9095 and d["alertmanager_port"] == 9093
    assert re.search(r'port "http" \{\s*static = 9095\s*\}', prometheus())
    assert re.search(r'port "http" \{\s*static = 9093\s*\}', alertmanager())
    maillage = yaml.safe_load(lire("host_vars", "tour.yml"))["maillage_ip"]
    assert 'maillage_tour = "%s"' % maillage in prometheus()
    assert d["verite_url_depuis_vps"] == "http://%s:{{ prometheus_port }}" % maillage
    conf = lire("roles", "verite", "templates", "prometheus.yml.j2")
    assert 'targets: ["127.0.0.1:{{ alertmanager_port }}"]' in conf and 'targets: ["127.0.0.1:{{ prometheus_port }}"]' in conf


def test_jamais_deux_prometheus_sur_la_meme_base():
    """Verrou de la base jamais coupé (prometheus #8140) ; arrêt de l'ancienne unité juste avant la soumission."""
    assert not [a for a in args(prometheus()) if "no-lockfile" in a]
    for chemin in ("roles/verite/defaults/main.yml", "roles/verite/tasks/main.yml"):
        assert "no-lockfile" not in lire(*chemin.split("/"))
    remplacees = {r["job"]: r for r in yaml.safe_load(lire("group_vars", "all.yml"))["nomad_unites_remplacees"]}
    for job, unite, service in (("verite-prometheus", "verite-prometheus.service", "verite-prometheus"),
                                ("verite-alertmanager", "verite-alertmanager.service", "verite-alertmanager")):
        r = remplacees[job]
        assert r["fichier"] == job + ".nomad.hcl" and r["machine"] == "tour" and r["unites"] == [unite]
        assert r["service"] == service and r["sante"] == "/-/healthy"
        assert re.search(r'name\s*=\s*"%s"' % service, lire("nomad", "jobs", r["fichier"]))
    # Une seule allocation à la fois, jamais de canari qui ouvrirait la même base.
    assert "canary" not in prometheus() and re.search(r"count = 1\n", prometheus())


def test_anciennes_unites_plus_posees_ni_relancees():
    for u in ("verite-prometheus.service.j2", "verite-alertmanager.service.j2"):
        assert not os.path.exists(os.path.join(RACINE, "roles", "verite", "templates", u))
        assert "roles/verite/templates/" + u not in lire("ci", "regles", "hors_nomad_a_migrer.txt")
    texte = lire("roles", "verite", "tasks", "main.yml")
    assert "systemd_service" not in texte and "verite-prometheus.service" not in texte
    assert "journalctl" not in texte, "le journal d'Alertmanager est dans son allocation Nomad"
    d = defaults()
    assert "verite_prometheus_commande" not in d and "verite_alertmanager_commande" not in d


def test_relecture_par_l_api_http_officielle():
    taches = {t["name"]: t for t in taches_role()}
    am = taches["Alertmanager relit sa configuration (job Nomad, /-/reload)"]
    assert am["ansible.builtin.uri"]["url"] == "http://127.0.0.1:{{ alertmanager_port }}/-/reload"
    assert am["ansible.builtin.uri"]["method"] == "POST" and "verite_confs.changed" in am["when"]
    pr = taches["Prometheus relit les règles fraîchement compilées par Sloth"]
    assert pr["ansible.builtin.uri"]["url"].endswith("{{ prometheus_port }}/-/reload") and pr["ansible.builtin.uri"]["method"] == "POST"
    assert "--web.enable-lifecycle" in args(prometheus())
    journal = taches["Journal d'Alertmanager (dernières erreurs d'envoi)"]["ansible.builtin.command"]["argv"]
    assert journal[:3] == ["nomad", "alloc", "logs"] and "verite-alertmanager" in journal


def test_hors_du_vps_et_sans_sonde_nomad(charger):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["vps_epargne"](RACINE) == []
    assert regles.TESTS["parallele_systeme"](RACINE) == []
    for job in (prometheus(), alertmanager()):
        assert not re.search(r"(?m)^\s*check\s*\{", job)
        assert re.search(r'health_check\s*=\s*"task_states"', job)
        assert re.search(r'kill_timeout\s*=\s*"30s"', job)


def test_liste_a_migrer_descend(charger):
    regles = charger("ci/regles/regles.py")
    lignes = [x for x in lire("ci", "regles", "hors_nomad_a_migrer.txt").splitlines() if x.strip() and not x.startswith("#")]
    assert regles.A_MIGRER_MAX == len(lignes) == 14  # 14 depuis l'exporteur de Prefect en job Nomad (20/12)
    assert regles.TESTS["hors_nomad_exception"](RACINE) == []


def test_pannes_connues_lues():
    t = lire("docs", "erreurs_connues", "verite.md")
    for n in ("#8140", "#6934", "#10686", "#5197", "#3410", "#9073"):
        assert n in t, n
