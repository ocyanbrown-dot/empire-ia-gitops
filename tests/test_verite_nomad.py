"""Ocyan 19/12 02:32Z : « lancer aussi la mise en service de Backstage et de Prometheus… c'est mieux d'être lancé avec
Nomad. On veut pas loader encore une fois le VPS » ; « Ah oui, c'est ça, sloth ». [R-21], [F-25] : le vérificateur
tourne en jobs Nomad. Première étape : blackbox_exporter et l'interface de Sloth (sans données). Sloth est placé par
Nomad où il y a de la place (aucune machine imposée) et trouvé par Prometheus par la découverte de Nomad ; blackbox
reste sur la tour pour une raison écrite (sa configuration secrète et le tunnel ntfy-vers-tour y sont) et garde
127.0.0.1:9115 pour tous ses lecteurs. Les anciennes unités systemd sont arrêtées juste avant la soumission et masquées
seulement quand le job sert ; sinon relancées. Prometheus et Alertmanager (données sur la tour) : étape suivante."""
import os
import re

import yaml

from conftest import RACINE

JOBS = os.path.join(RACINE, "nomad", "jobs")
ROLE = os.path.join(RACINE, "roles", "verite")


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def defaults():
    return yaml.safe_load(lire("roles", "verite", "defaults", "main.yml"))


def sloth():
    return lire("nomad", "jobs", "verite-sloth.nomad.hcl")


def blackbox():
    return lire("nomad", "jobs", "verite-blackbox.nomad.hcl")


def jobs_nomad_play():
    plays = yaml.safe_load(lire("site.yml"))
    return [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]


def test_jobs_existent():
    assert os.path.isfile(os.path.join(JOBS, "verite-sloth.nomad.hcl"))
    assert os.path.isfile(os.path.join(JOBS, "verite-blackbox.nomad.hcl"))
    assert re.search(r'(?m)^job "verite-sloth"', sloth()) and re.search(r'(?m)^job "verite-blackbox"', blackbox())


def test_chaque_contrainte_a_sa_raison():
    for texte in (sloth(), blackbox()):
        lignes = texte.splitlines()
        for i, ligne in enumerate(lignes):
            if ligne.strip() == "constraint {":
                assert lignes[i - 1].strip().startswith("# contrainte : "), ligne


def test_sloth_sans_machine_imposee():
    """Sloth n'a aucune donnée : aucune machine nommée ni pool. Seule exclusion : le VPS (classe leger, plafond de 30 %,
    19/12 22:24 ET), test vps_epargne ; tour et portable restent au choix de Nomad."""
    texte = sloth()
    assert not re.search(r"node\.unique\.|meta\.appareil|attr\.unique\.hostname|node_pool", texte)
    assert re.findall(r'node\.class\}"\s*\n\s*operator\s*=\s*"([^"]+)"\s*\n\s*value\s*=\s*"([^"]+)"', texte) == [("!=", "leger")]


def test_sloth_image_officielle_epinglee():
    t = sloth()
    m = re.search(r"# renovate: datasource=docker depName=ghcr\.io/slok/sloth\n\s*sloth_image\s*=\s*\"(v[\d.]+)@sha256:[0-9a-f]{64}\"", t)
    assert m, "image Sloth non épinglée étiquette@sha256 avec sa ligne renovate"
    assert m.group(1) == defaults()["sloth_version"], "étiquette de l'image différente du binaire du rôle (validate, generate)"
    assert 'image        = "ghcr.io/slok/sloth:${local.sloth_image}"' in t
    assert re.search(r'driver\s*=\s*"docker"', t)


def test_sloth_ecoute_sur_le_maillage():
    t = sloth()
    assert 'network_mode = "host"' in t
    assert '"--app-listen-address=${meta.maillage_ip}:${NOMAD_PORT_app}"' in t
    assert '"--status-listen-address=${meta.maillage_ip}:${NOMAD_PORT_statut}"' in t
    assert re.search(r'attribute = "\$\{meta\.maillage_ip\}"\s*operator\s*=\s*"is_set"', t)
    assert t.count('address  = "${meta.maillage_ip}"') == 2
    # La meta est posée par le play « Jobs Nomad » avant le plan, depuis host_vars.
    meta = [x for x in jobs_nomad_play()["tasks"] if "métadonnées dynamiques" in x.get("name", "")][0]
    assert "maillage_ip=" in str(meta["ansible.builtin.shell"])
    for h in ("tour", "vps"):
        assert yaml.safe_load(lire("host_vars", h + ".yml"))["maillage_ip"].startswith("100.64.")


def test_prometheus_trouve_sloth_par_nomad():
    conf = lire("roles", "verite", "templates", "prometheus.yml.j2")
    assert "nomad_sd_configs:" in conf and 'server: "http://{{ nomad_serveur_adresse }}:4646"' in conf
    assert '{source_labels: [__meta_nomad_tags], regex: ".*,prometheus,.*", action: keep}' in conf
    assert re.search(r'name\s*=\s*"verite-sloth-statut"(?:\n[^\n]*){1,4}\n\s*tags\s*=\s*\["verite", "prometheus"\]', sloth())


def test_aucune_sonde_nomad():
    """hashicorp/nomad #28813 (Nomad 2.1.1) : pas de bloc check ; santé par l'état des tâches."""
    for t in (sloth(), blackbox()):
        assert not re.search(r"(?m)^\s*check\s*\{", t)
        assert 'health_check     = "task_states"' in t


def test_blackbox_version_et_binaire_du_role():
    t = blackbox()
    m = re.search(r"# renovate: datasource=github-releases depName=prometheus/blackbox_exporter\n\s*blackbox_version\s*=\s*\"([\d.]+)\"", t)
    assert m and m.group(1) == defaults()["blackbox_version"]
    assert 'verite_opt       = "/home/godadmin/.local/share/verite/opt"' in t
    assert "${local.verite_opt}/blackbox_exporter-${local.blackbox_version}.linux-amd64/blackbox_exporter" in t
    assert defaults()["verite_blackbox_bin"] == "{{ verite_opt }}/blackbox_exporter-{{ blackbox_version }}.linux-amd64"
    assert re.search(r'driver\s*=\s*"raw_exec"', t) and 'user = "godadmin"' in t


def test_blackbox_reste_sur_la_tour_avec_sa_raison():
    lignes = blackbox().splitlines()
    i = [n for n, x in enumerate(lignes) if 'attribute = "${node.unique.name}"' in x][0]
    assert lignes[i + 1].strip() == 'value     = "tour"'
    raison = " ".join(x.strip() for x in lignes[i - 8:i - 1])
    assert "blackbox.yml" in raison and "ntfy-vers-tour" in raison


def test_blackbox_memes_adresses_pour_ses_lecteurs():
    t = blackbox()
    assert defaults()["blackbox_port"] == 9115
    assert re.search(r'port "http" \{\s*static = 9115\s*\}', t)
    assert '"--web.listen-address=127.0.0.1:${NOMAD_PORT_http}"' in t
    assert '"--config.enable-auto-reload"' in t
    conf = lire("roles", "verite", "templates", "prometheus.yml.j2")
    assert 'static_configs: [{targets: ["127.0.0.1:{{ blackbox_port }}"]}]' in conf
    assert conf.count('replacement: "127.0.0.1:{{ blackbox_port }}"') >= 3


def test_blackbox_config_verifiee():
    taches = lire("roles", "verite", "tasks", "main.yml")
    assert "blackbox_exporter --config.check --config.file=%s" in taches
    assert "/-/reload" in taches and "blackbox_port }}/-/reload" in taches


def test_role_ne_pose_plus_les_anciennes_unites():
    # 19/12 : Prometheus et Alertmanager aussi en jobs Nomad (tests/test_verite_prometheus_nomad.py) : plus aucune unité.
    taches = lire("roles", "verite", "tasks", "main.yml")
    assert "systemd/user/verite-" not in taches and "blackbox, sloth]" not in taches
    for u in ("verite-blackbox.service.j2", "verite-sloth.service.j2"):
        assert not os.path.exists(os.path.join(ROLE, "templates", u))
        assert "roles/verite/templates/" + u not in lire("ci", "regles", "hors_nomad_a_migrer.txt")
    assert "verite_sloth_commande" not in defaults() and "verite_blackbox_commande" not in defaults()


def test_bascule_arrete_avant_et_masque_apres():
    remplacees = yaml.safe_load(lire("group_vars", "all.yml"))["nomad_unites_remplacees"]
    par_job = {r["job"]: r for r in remplacees}
    assert par_job["verite-blackbox"]["unites"] == ["verite-blackbox.service"]
    assert par_job["verite-sloth"]["unites"] == ["verite-sloth.service"]
    for r in remplacees:
        assert os.path.isfile(os.path.join(JOBS, r["fichier"])) and r["machine"] == "tour" and r["sante"].startswith("/")
    taches = jobs_nomad_play()["tasks"]
    noms = [x.get("name", "") for x in taches]
    arret = noms.index("Anciennes unités arrêtées juste avant la soumission de leur job")
    run = noms.index("Job soumis seulement s'il a changé")
    sante = noms.index("Adresse du job basculé répond (le job sert, l'ancienne unité est arrêtée)")
    masque = noms.index("Anciennes unités masquées (plus aucun démarrage possible, le job Nomad est la seule source)")
    relance = noms.index("Anciennes unités relancées, leur job ne sert pas (bascule réessayée au passage suivant)")
    assert arret == run - 1, "l'arrêt doit précéder immédiatement la soumission"
    assert run < sante < masque < relance
    assert taches[masque]["ansible.builtin.systemd_service"]["masked"] is True
    assert "item.0.job in jobs_qui_servent" in taches[masque]["when"]
    assert "item.0.job not in jobs_qui_servent" in taches[relance]["when"]
    assert taches[relance]["ansible.builtin.systemd_service"]["state"] == "started"
    # Bascule pas finie : le play rejoue au passage suivant (commit non noté), sans faire tomber le passage.
    rejoue = noms.index("Bascule pas finie, le play rejoue au passage suivant (l'ancienne unité sert en attendant)")
    assert rejoue > relance and taches[rejoue]["ansible.builtin.set_fact"]["passage_a_rejouer"] is True
    fin = yaml.safe_load(lire("taches", "passage_fin.yml"))
    note = [x for x in fin if x.get("name", "").startswith("Ce play est appliqué à ce commit")][0]
    assert "not (passage_a_rejouer | default(false))" in note["when"]
    assert fin[-1]["ansible.builtin.set_fact"]["passage_a_rejouer"] is False


def test_pannes_connues_lues():
    t = lire("docs", "erreurs_connues", "verite.md")
    for n in ("#28813", "#2676", "#17257", "#10440", "#819"):
        assert n in t, n


def test_liste_a_migrer_descend(charger):
    """La liste figée des services hors Nomad ne fait que descendre : son plafond suit la sortie des deux unités."""
    regles = charger("ci/regles/regles.py")
    lignes = [x for x in lire("ci", "regles", "hors_nomad_a_migrer.txt").splitlines() if x.strip() and not x.startswith("#")]
    assert regles.A_MIGRER_MAX == len(lignes) <= 19
