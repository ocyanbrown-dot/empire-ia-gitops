"""110 Backstage et 392 son PostgreSQL (Ocyan 18/12 18:13Z « Donc, j'ai dit oui à tout. », 19/12 02:32Z « c'est mieux
d'être lancé avec Nomad. On veut pas loader encore une fois le VPS ») : un job Nomad placé par Nomad, jamais sur le VPS,
image officielle figée avec empreinte et vue par Renovate, données sur un volume hôte dynamique (jamais effacé), mot de
passe hors de Git (variables de Nomad), catalogue nourri par la fiche de chaque module de docs/SLO_MODULES.json avec
les 13 champs de la charte. Le play « Jobs Nomad » prépare tout sans pouvoir faire échouer le passage."""
import json
import re

import yaml

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/backstage.nomad.hcl"
VOLUME = RACINE + "/nomad/volumes/backstage-postgres.volume.hcl"
PLAY = "Jobs Nomad (tout fichier de nomad/jobs, soumis seul toutes les 30 min par ansible-pull)"


def _lire(chemin):
    return open(chemin, encoding="utf-8").read()


def _taches_play():
    plays = yaml.safe_load(_lire(RACINE + "/site.yml"))
    return [p for p in plays if p.get("name") == PLAY][0]["tasks"]


def _tache(nom_contient):
    t = [t for t in _taches_play() if nom_contient in t.get("name", "")]
    assert len(t) == 1, "tâche « %s » absente ou en double dans le play Jobs Nomad" % nom_contient
    return t[0]


def _tache_backstage(job):
    debut = job.index('task "backstage"')
    return job[debut:]


def test_job_service_docker_place_par_nomad():
    job = _lire(JOB)
    assert re.search(r'(?m)^job "backstage" \{', job)
    assert re.search(r'(?m)^\s*type\s*=\s*"service"', job)
    assert 'datacenters = ["empire"]' in job
    assert len(re.findall(r'driver\s*=\s*"docker"', job)) == 2, "PostgreSQL et Backstage : deux tâches Docker"
    # Aucune machine nommée dans le job ([F-25]) : c'est le volume de données qui fixe la machine.
    assert not re.search(r"node\.unique\.|meta\.appareil|attr\.unique\.hostname|node_pool", job)


def test_chaque_contrainte_a_sa_raison_et_le_vps_est_ecarte():
    for chemin in (JOB, VOLUME):
        lignes = _lire(chemin).splitlines()
        blocs = [i for i, ligne in enumerate(lignes) if re.match(r"\s*constraint\s*\{", ligne)]
        assert blocs, "%s : aucune contrainte" % chemin
        for i in blocs:
            assert re.match(r"\s*# contrainte : \S", lignes[i - 1]), "%s ligne %d sans « # contrainte : »" % (chemin, i + 1)
    job = _lire(JOB)
    vps = re.search(r'# contrainte : ([^\n]*)\n\s*constraint \{\s*attribute = "\$\{node\.class\}"\s*operator\s*=\s*"!="\s*'
                    r'value\s*=\s*"leger"', job)
    assert vps, "le VPS (classe leger) n'est pas écarté"
    assert "30 %" in vps.group(1), "raison du VPS écarté sans son plafond de 30 %"


def test_images_officielles_figees_avec_empreinte_et_vues_par_renovate():
    job = _lire(JOB)
    # Backstage lui-même tourne sur l'image construite (backstage/app, figée « commit@sha256 », module 110 en service) :
    # ses versions sont celles de backstage/app/package.json, vues par Renovate dans le gestionnaire npm.
    attendues = {"postgres_image": "postgres"}
    cfg = json.loads(_lire(RACINE + "/renovate.json"))
    motifs = [re.compile(s.replace("(?<", "(?P<")) for m in cfg["customManagers"]
              if any(re.compile(p.strip("/")).search("nomad/jobs/backstage.nomad.hcl") for p in m["managerFilePatterns"])
              for s in m["matchStrings"]]
    vues = {}
    for p in motifs:
        for m in p.finditer(job):
            nom = re.match(r"\s*([a-z_]+)", job[m.start():m.end()].splitlines()[-1]).group(1)
            vues[nom] = m.groupdict()
    for var, dep in attendues.items():
        assert var in vues, "%s pas vue par Renovate (gestionnaire des jobs Nomad de renovate.json)" % var
        v = vues[var]
        assert v["datasource"] == "docker" and v["depName"] == dep
        assert re.fullmatch(r"\d+\.\d+(\.\d+)?", v["currentValue"]), v["currentValue"]
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", v.get("currentDigest") or ""), "%s sans empreinte" % var
        assert '"%s:${local.%s}"' % (dep, var) in job, "image %s lancée sans sa variable figée" % dep
    # Image qui garde des données : aucune montée sans approbation dans le tableau de Renovate.
    donnees = [r for r in cfg["packageRules"] if r.get("dependencyDashboardApproval") and "docker" in r.get("matchDatasources", [])]
    assert any(re.search(r["matchDepNames"][0].strip("/"), "postgres") for r in donnees)


def test_donnees_sur_un_volume_hote_jamais_efface():
    vol = _lire(VOLUME)
    assert re.search(r'(?m)^name\s*=\s*"backstage-postgres"', vol)
    assert re.search(r'(?m)^plugin_id\s*=\s*"mkdir"', vol), "plugin officiel intégré de Nomad"
    assert re.search(r'uid\s*=\s*999', vol) and re.search(r'mode\s*=\s*"0700"', vol)
    job = _lire(JOB)
    assert re.search(r'volume "postgres" \{\s*type\s*=\s*"host"\s*source\s*=\s*"backstage-postgres"', job)
    # PostgreSQL 18 : PGDATA sous /var/lib/postgresql/18/docker, le volume couvre /var/lib/postgresql (backstage.md l. 8).
    assert re.search(r'volume_mount \{\s*volume\s*=\s*"postgres"\s*destination\s*=\s*"/var/lib/postgresql"\s*\}', job)
    tout = _lire(RACINE + "/site.yml") + job
    assert "volume delete" not in tout and "volume_delete" not in tout


def test_postgres_sidecar_local_et_mot_de_passe_hors_de_git():
    job = _lire(JOB)
    pg = job[job.index('task "postgres"'):job.index('task "backstage"')]
    assert re.search(r'hook\s*=\s*"prestart"\s*sidecar\s*=\s*true', pg)
    assert "listen_addresses=127.0.0.1" in pg and "port=${NOMAD_PORT_pg}" in pg
    for ligne in job.splitlines():
        if "POSTGRES_PASSWORD=" in ligne:
            assert ligne.strip() == ('POSTGRES_PASSWORD={{ with nomadVar "nomad/jobs/backstage" }}'
                                     '{{ .postgres_password }}{{ end }}'), ligne
    fichier = _tache("Mot de passe de PostgreSQL de Backstage (fichier 0600")
    assert fichier["ansible.builtin.copy"]["mode"] == "0600" and fichier["ansible.builtin.copy"]["force"] is False
    assert fichier.get("no_log") is True
    var = _tache("rangé dans les variables de Nomad")
    assert var["ansible.builtin.uri"]["url"].endswith("/v1/var/nomad/jobs/backstage?cas=0"), "jamais réécrit"
    assert var.get("no_log") is True and var.get("failed_when") is False


def test_preparation_du_job_ne_peut_pas_faire_echouer_le_passage():
    noms = ["Commit des fiches du catalogue", "Dossier des secrets du contrôleur",
            "Mot de passe de PostgreSQL de Backstage (fichier 0600", "rangé dans les variables de Nomad",
            "Volumes hôtes de Nomad (lecture)", "Volume de données de PostgreSQL de Backstage créé"]
    for n in noms:
        t = _tache(n)
        assert t.get("failed_when") is False, n
    for n in ("Commit des fiches du catalogue", "Volume de données de PostgreSQL de Backstage créé"):
        assert isinstance(_tache(n).get("timeout"), int), n
    for n in ("rangé dans les variables de Nomad", "Volumes hôtes de Nomad (lecture)"):
        assert isinstance(_tache(n)["ansible.builtin.uri"].get("timeout"), int), n
    creation = _tache("Volume de données de PostgreSQL de Backstage créé")
    assert any("'backstage-postgres' not in" in str(c) for c in creation["when"]), "volume créé seulement s'il manque"
    # Ordre : tout est prêt avant le plan des jobs.
    noms_ordre = [t.get("name", "") for t in _taches_play()]
    plan = next(i for i, n in enumerate(noms_ordre) if n.startswith("Plan"))
    for n in noms:
        assert next(i for i, x in enumerate(noms_ordre) if n in x) < plan, n


def test_fiches_au_commit_qui_les_a_changees():
    job = _lire(JOB)
    assert re.search(r'variable "fiches_commit" \{[^}]*default\s*=\s*"main"', job)
    assert ('source      = "${local.depot_fiches}/${var.fiches_commit}/docs/SLO_MODULES.json"' in job)
    assert 'depot_fiches   = "https://raw.githubusercontent.com/ocyanbrown-dot/empire-ia-gitops"' in job
    commit = _tache("Commit des fiches du catalogue")
    assert commit["ansible.builtin.command"]["argv"][-1] == "docs/SLO_MODULES.json"
    for n in ("Plan (", "Job soumis seulement"):
        env = _tache(n).get("environment") or {}
        assert "fiches_commit.stdout" in env.get("NOMAD_VAR_fiches_commit", ""), "%s sans NOMAD_VAR_fiches_commit" % n
    # roles_a_jouer.py rejoue ce play quand un fichier nommé hors commentaire change : SLO_MODULES.json doit l'être.
    site = _lire(RACINE + "/site.yml")
    section = site[site.index("- name: " + PLAY):]
    section = section[:section.index("\n- name: ", 1)]
    assert any("docs/SLO_MODULES.json" in ligne and not ligne.lstrip().startswith("#") for ligne in section.splitlines())


def test_catalogue_porte_les_13_champs_de_la_charte():
    charte = _lire(RACINE + "/docs/CHARTE_STATUTS.md")
    bloc = charte[charte.index("## La fiche obligatoire"):charte.index("Sans fiche complète")]
    champs = re.findall(r"(?m)^- ([a-z_]+)(?: :|,)", bloc) + re.findall(r"(?m)^- [a-z_]+, ([a-z_]+)", bloc)
    assert len(champs) == 13, champs
    job = _lire(JOB)
    for c in champs:
        assert "empire-ia/%s: {{ with .%s }}" % (c.replace("_", "-"), c) in job, "champ %s absent du catalogue" % c
    assert "{{- range .modules }}" in job and "name: module-{{ .numero }}" in job
    assert "target: /local/catalogue/modules.yaml" in job


def test_gabarit_lit_l_artefact_par_le_data_dir_des_clients():
    data_dir = re.search(r'(?m)^data_dir\s*=\s*"([^"]+)"', _lire(RACINE + "/roles/nomad/templates/nomad.hcl.j2")).group(1)
    assert 'nomad_data_dir = "%s"' % data_dir in _lire(JOB)


def test_reglages_de_l_image_officielle():
    b = _tache_backstage(_lire(JOB))
    assert "dangerouslyAllowOutsideDevelopment: true" in b
    assert re.search(r"generator:\s*\n(\s*#[^\n]*\n)*\s*runIn: local", b)
    assert re.search(r"listen:\s*\n\s*host: 127.0.0.1", b)
    assert '"--config", "/local/app-config.empire.yaml"' in b
    assert "token" not in re.search(r"integrations:(.*?)\ntechdocs:", b, re.S).group(1), "dépôt public : aucun jeton"
    assert re.search(r"memory_max\s*=\s*\d+", b) and "--max-old-space-size=" in b
    assert not re.search(r"check_restart\s*\{", _lire(JOB)), "nomad #28832 : grace ignoré, Backstage tué pendant ses migrations"


def test_backstage_servi_sur_le_maillage_de_la_tour():
    d = yaml.safe_load(_lire(RACINE + "/roles/maillage_serve/defaults/main.yml"))
    assert {"nom": "backstage", "port": 7007} in d["maillage_serve_ports"]["tour"]
    job = _lire(JOB)
    assert re.search(r'port "http" \{\s*static\s*=\s*7007\s*\}', job)
    assert 'url_maillage   = "http://100.64.0.2:7007"' in job


def test_erreurs_connues_ecrites():
    for nom in ("backstage", "maillage_serve"):
        texte = _lire(RACINE + "/docs/erreurs_connues/%s.md" % nom)
        assert len(re.findall(r"(?m)^\|\s*\d+\s*\|\s*[^|\s]", texte)) >= 5, nom
    assert "#28868" in _lire(RACINE + "/docs/erreurs_connues/nomad.md")
