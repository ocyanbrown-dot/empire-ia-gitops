"""Backstage étape 2 (110, Tech Insights 227, plugin Prometheus de Roadie 393 ; Ocyan 18/12 18:13Z « Donc, j'ai dit oui à
tout. », 19/12 02:32Z « c'est mieux d'être lancé avec Nomad. On veut pas loader encore une fois le VPS ») : application
create-app officielle avec ses plugins, construite par un job Nomad batch, poussée dans un registre local (job Nomad),
empreinte relue par le play « Jobs Nomad » ; Tech Insights avec ses seuls récupérateurs intégrés et des contrôles en
configuration (aucun module maison : la fiche de la charte est un TROU écrit dans docs/PIECES_MAISON.md) ; le catalogue
porte la série OUI/NON des sondes slo-* pour le plugin Prometheus. Rien de tout cela ne peut faire échouer le
passage, et l'image officielle continue de servir le catalogue tant que l'image construite n'est pas prouvée."""
import json
import re

import yaml

from conftest import RACINE

APP = RACINE + "/backstage/app"
JOB_IMAGE = RACINE + "/nomad/jobs/backstage-image.nomad.hcl"
JOB_REGISTRE = RACINE + "/nomad/jobs/registre-images.nomad.hcl"
VOLUME_REGISTRE = RACINE + "/nomad/volumes/registre-images.volume.hcl"
JOB_BACKSTAGE = RACINE + "/nomad/jobs/backstage.nomad.hcl"
PLAY = "Jobs Nomad (tout fichier de nomad/jobs, soumis seul toutes les 30 min par ansible-pull)"


def _lire(chemin):
    return open(chemin, encoding="utf-8").read()


def _json(chemin):
    return json.loads(_lire(chemin))


def _taches_play():
    plays = yaml.safe_load(_lire(RACINE + "/site.yml"))
    return [p for p in plays if p.get("name") == PLAY][0]["tasks"]


def _tache(nom_contient):
    t = [t for t in _taches_play() if nom_contient in t.get("name", "")]
    assert len(t) == 1, "tâche « %s » absente ou en double dans le play Jobs Nomad" % nom_contient
    return t[0]


def _contraintes(texte):
    """(raison, bloc) de chaque « constraint { » ; la ligne juste au-dessus doit être « # contrainte : <raison> »."""
    lignes = texte.splitlines()
    out = []
    for i, ligne in enumerate(lignes):
        if re.match(r"\s*constraint\s*\{", ligne):
            m = re.match(r"\s*# contrainte : (\S.*)", lignes[i - 1])
            assert m, "contrainte ligne %d sans « # contrainte : <raison> »" % (i + 1)
            fin = next(j for j in range(i, len(lignes)) if lignes[j].strip() == "}")
            out.append((m.group(1), "\n".join(lignes[i:fin + 1])))
    return out


def _images_vues_par_renovate(chemin):
    cfg = _json(RACINE + "/renovate.json")
    nom = chemin[len(RACINE) + 1:]
    motifs = [re.compile(s.replace("(?<", "(?P<")) for m in cfg["customManagers"]
              if any(re.compile(p.strip("/")).search(nom) for p in m["managerFilePatterns"]) for s in m["matchStrings"]]
    texte, vues = _lire(chemin), {}
    for p in motifs:
        for m in p.finditer(texte):
            var = re.match(r"\s*([a-z_]+)", texte[m.start():m.end()].splitlines()[-1]).group(1)
            vues[var] = m.groupdict()
    return vues


def test_application_create_app_officielle_avec_ses_plugins():
    assert re.fullmatch(r"\d+\.\d+\.\d+", _json(APP + "/backstage.json")["version"])
    racine = _json(APP + "/package.json")
    assert racine["scripts"]["build:backend"] == "yarn workspace backend build" and racine["scripts"]["tsc"] == "tsc"
    backend = _json(APP + "/packages/backend/package.json")["dependencies"]
    app = _json(APP + "/packages/app/package.json")["dependencies"]
    for dep in ("@backstage-community/plugin-tech-insights-backend",
                "@backstage-community/plugin-tech-insights-backend-module-jsonfc"):
        assert dep in backend, dep
    for dep in ("@backstage-community/plugin-tech-insights", "@roadiehq/backstage-plugin-prometheus"):
        assert dep in app, dep
    verrou = _lire(APP + "/yarn.lock")
    for dep, version in list(backend.items()) + list(app.items()):
        if version.startswith("npm:") or version[:1] in "^~0123456789":
            assert '"%s@npm:' % dep in verrou, "%s absent de yarn.lock (yarn install --immutable refuserait)" % dep
    index = _lire(APP + "/packages/backend/src/index.ts")
    # backend-ligne 21 : un module seul laisse Tech Insights « still initializing » (essai local du 19/12).
    for p in ("@backstage-community/plugin-tech-insights-backend'", "plugin-tech-insights-backend-module-jsonfc'"):
        assert re.search(r"backend\.add\(\s*import\('[^']*%s\)" % re.escape(p), index), p


def test_aucun_module_maison_et_trou_de_la_fiche_ecrit():
    """Zéro pièce maison (Ocyan 17/12 14:01) : aucun paquet @internal/ ni plugin à nous dans l'application ; le besoin
    (un fait par champ de la fiche, annotations empire-ia/*) est un TROU de docs/PIECES_MAISON.md avec les candidats
    officiels vérifiés."""
    import os
    assert sorted(os.listdir(APP + "/plugins")) == ["README.md"], "plugin ou module maison dans backstage/app/plugins"
    for paquet in ("/package.json", "/packages/backend/package.json", "/packages/app/package.json"):
        deps = _json(APP + paquet)
        for cle in ("dependencies", "devDependencies"):
            assert not [d for d in deps.get(cle, {}) if d.startswith("@internal/")], paquet
    assert "@internal/" not in _lire(APP + "/yarn.lock")
    assert "@internal/" not in _lire(APP + "/packages/backend/src/index.ts")
    doc = _lire(RACINE + "/docs/PIECES_MAISON.md")
    ligne = [l for l in doc.splitlines() if l.startswith("| `*fiche-empire*` |")]
    assert len(ligne) == 1, "ligne TROU de la fiche absente de docs/PIECES_MAISON.md"
    assert ligne[0].count(" | ") == 3, "la ligne doit garder les 4 colonnes lues par amorcage/pieces_maison.py"
    remplacant = ligne[0].split(" | ")[2]
    # TROU comblé le 20/12 (issue #636) par le plugin Scorecard officiel et son module catalog.
    assert not remplacant.startswith("TROU")
    for candidat in ("entityMetadataFactRetriever", "entityOwnershipFactRetriever", "techdocsFactRetriever", "jsonfc",
                     "backstage-plugin-scorecard-backend 4.8.0", "scorecard-backend-module-catalog"):
        assert candidat in remplacant, candidat
    # Le motif passe avant « * » (le premier motif qui correspond gagne).
    assert doc.index("| `*fiche-empire*` |") < doc.index("| `*` |")


def test_controles_tech_insights_sur_les_faits_integres_seulement():
    cfg = yaml.safe_load(_lire(APP + "/app-config.yaml"))
    ti = cfg["techInsights"]
    # Faits rendus par les trois récupérateurs intégrés de @backstage-community/plugin-tech-insights-backend 3.4.0 (dist
    # lu le 19/12) : aucun autre récupérateur n'existe dans l'application.
    faits = {"entityMetadataFactRetriever": {"hasTitle", "hasDescription", "hasTags"},
             "entityOwnershipFactRetriever": {"hasOwner", "hasGroupOwner"},
             "techdocsFactRetriever": {"hasAnnotationBackstageIoTechdocsRef", "hasAnnotationBackstageIoTechdocsEntity"}}
    assert set(ti["factRetrievers"]) == set(faits)
    for r in faits:
        assert ti["factRetrievers"][r]["cadence"], r
    checks = ti["factChecker"]["checks"]
    assert checks
    for nom, c in checks.items():
        assert c["type"] == "json-rules-engine" and c["factIds"] and set(c["factIds"]) <= set(faits), nom
        permis = set().union(*(faits[r] for r in c["factIds"]))
        for cond in c["rule"]["conditions"]["all"]:
            assert cond["fact"] in permis, (nom, cond["fact"])
    onglet = [e for e in cfg["app"]["extensions"] if isinstance(e, dict) and "entity-content:tech-insights/scorecards-content" in e]
    assert onglet and set(onglet[0]["entity-content:tech-insights/scorecards-content"]["config"]["checkIds"]) == set(checks)
    assert "tech-insights" in cfg["backend"]["actions"]["pluginSources"], "actions MCP de Tech Insights allumées"


def test_plugin_prometheus_branche_sur_le_prometheus_de_la_tour():
    cfg = yaml.safe_load(_lire(APP + "/app-config.yaml"))
    verite = yaml.safe_load(_lire(RACINE + "/roles/verite/defaults/main.yml"))
    url = verite["verite_url_depuis_vps"].replace("{{ prometheus_port }}", str(verite["prometheus_port"]))
    assert url == "http://100.64.0.2:9095", url
    ep = cfg["proxy"]["endpoints"]["/prometheus/api"]
    assert ep["target"] == url + "/api/v1/" and ep["allowedMethods"] == ["GET"]
    assert cfg["prometheus"]["proxyPath"] == "/prometheus/api"
    app = _lire(APP + "/packages/app/src/App.tsx")
    assert "prometheusPlugin" in app
    module = _lire(APP + "/packages/app/src/modules/prometheus/index.ts")
    for f in ("convertLegacyPlugin", "convertLegacyEntityContentExtension", "EntityPrometheusContent",
              "isPrometheusAvailable"):
        assert f in module, f
    # Ligne 20 : forme objet de backend.listen, sinon « Invalid type in config for key 'backend.listen' ».
    prod = yaml.safe_load(_lire(APP + "/app-config.production.yaml"))
    assert isinstance(prod["backend"]["listen"], dict)


def test_catalogue_porte_la_serie_oui_non_des_sondes_slo():
    sonde = re.search(r"- name: slo-\{\{ s \}\}.*?url: \"\{\{ verite_url_depuis_vps \}\}/api/v1/query\?query=\{\{ \('(.*?)'\) \| urlencode",
                      _lire(RACINE + "/roles/verite/templates/57-verite.yaml.j2"), re.S).group(1)
    attendue = sonde.replace("' ~ s ~ '", "%q").replace('\\"', "")
    job = _lire(JOB_BACKSTAGE)
    regle = re.search(r'prometheus\.io/rule: \{\{ printf "(.*?)" \$s \$s \| toJSON \}\}', job).group(1)
    assert regle == attendue, (regle, attendue)
    assert "," not in regle and "|" not in regle, "le plugin de Roadie coupe prometheus.io/rule aux virgules et barres"
    assert '{{- with .sonde_slo }}{{ $s := regexReplaceAll "^slo-" "" (printf "%v" .) }}' in job
    assert 'prometheus.io/labels: {{ printf "sloth_service=%v" $s | toJSON }}' in job


def test_jobs_places_par_nomad_hors_du_vps_images_figees():
    for chemin in (JOB_IMAGE, JOB_REGISTRE):
        texte = _lire(chemin)
        raisons = _contraintes(texte)
        assert any("30 %" in r and '"leger"' in b and '"!="' in b for r, b in raisons), "%s : VPS non écarté" % chemin
        assert not re.search(r"check_restart|^\s*check\s*\{", texte, re.M), "nomad #28813 / #28832"
    vues = {**_images_vues_par_renovate(JOB_IMAGE), **_images_vues_par_renovate(JOB_REGISTRE)}
    for var, dep in (("node_image", "node"), ("registre_image", "registry")):
        v = vues[var]
        assert v["datasource"] == "docker" and v["depName"] == dep
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", v.get("currentDigest") or ""), var
    assert '"node:${local.node_image}"' in _lire(JOB_IMAGE) and '"registry:${local.registre_image}"' in _lire(JOB_REGISTRE)
    # Ligne 18 : même Node majeur que le FROM du Dockerfile officiel.
    dockerfile = _lire(APP + "/packages/backend/Dockerfile")
    assert re.search(r"(?m)^FROM node:(\d+)-", dockerfile).group(1) == vues["node_image"]["currentValue"].split(".")[0]
    donnees = [r for r in _json(RACINE + "/renovate.json")["packageRules"] if r.get("dependencyDashboardApproval")
               and "docker" in r.get("matchDatasources", [])]
    assert any(re.search(r["matchDepNames"][0].strip("/"), "registry") for r in donnees), "registre = données"


def test_registre_local_127_volume_jamais_efface():
    job = _lire(JOB_REGISTRE)
    assert re.search(r'(?m)^\s*type\s*=\s*"service"', job)
    assert re.search(r'volume "images" \{\s*type\s*=\s*"host"\s*source\s*=\s*"registre-images"', job)
    assert re.search(r'volume_mount \{\s*volume\s*=\s*"images"\s*destination\s*=\s*"/var/lib/registry"', job)
    assert 'REGISTRY_HTTP_ADDR                      = "127.0.0.1:${NOMAD_PORT_registre}"' in job
    assert re.search(r'port "registre" \{\s*static\s*=\s*5000\s*\}', job)
    assert 'REGISTRY_HTTP_DEBUG_PROMETHEUS_ENABLED  = "true"' in job and 'OTEL_TRACES_EXPORTER = "none"' in job
    assert "REGISTRY_STORAGE_DELETE_ENABLED" in job and "true" not in re.findall(r"STORAGE_DELETE_ENABLED\s*=\s*\"(\w+)\"", job)
    vol = _lire(VOLUME_REGISTRE)
    assert re.search(r'(?m)^name\s*=\s*"registre-images"', vol) and re.search(r'(?m)^plugin_id\s*=\s*"mkdir"', vol)
    assert _contraintes(vol), "le volume dit sur quel disque il vit"
    tout = _lire(RACINE + "/site.yml") + job + _lire(JOB_IMAGE)
    assert "volume delete" not in tout and "garbage-collect" not in tout


def test_construction_batch_selon_la_doc_officielle():
    job = _lire(JOB_IMAGE)
    assert re.search(r'(?m)^\s*type\s*=\s*"batch"', job)
    assert re.search(r'variable "app_commit" \{[^}]*default\s*=\s*"main"', job)
    raisons = _contraintes(job)
    tour = [r for r, b in raisons if "meta.appareil" in b]
    assert tour and "registre-images" in tour[0], "machine fixée par le volume du registre, raison écrite"
    app = job[job.index('task "application"'):job.index('task "image"')]
    assert re.search(r'hook\s*=\s*"prestart"\s*sidecar\s*=\s*false', app)
    assert 'source      = "${local.depot}/archive/${var.app_commit}.tar.gz//empire-ia-gitops-${var.app_commit}/backstage/app"' in app
    assert 'destination = "../alloc/app"' in app
    # Les trois commandes de l'en-tête du Dockerfile officiel, dans l'ordre.
    dockerfile = _lire(APP + "/packages/backend/Dockerfile")
    for cmd in ("yarn install --immutable", "yarn tsc", "yarn build:backend"):
        assert "# %s" % cmd in dockerfile, cmd
    assert "yarn install --immutable && yarn tsc && yarn build:backend" in app
    assert re.search(r"memory_max\s*=\s*\d+", app) and "--max-old-space-size=" in app
    img = job[job.index('task "image"'):]
    assert 'driver = "raw_exec"' in img and 'command = "docker"' in img
    for a in ('"buildx", "build"', '"--file", "${NOMAD_ALLOC_DIR}/app/packages/backend/Dockerfile"',
              '"--tag", "${local.registre}/empire-ia/backstage:${var.app_commit}"', '"--push"'):
        assert a in img, a
    assert 'registre = "127.0.0.1:5000"' in job
    assert re.search(r"restart \{\s*attempts = 0\s*mode\s*=\s*\"fail\"", job), "un échec ne boucle pas"
    assert re.search(r"reschedule \{[^}]*unlimited = false", job)


def test_play_jobs_nomad_prepare_et_relit_l_empreinte_sans_pouvoir_echouer():
    commit = _tache("Commit de l'application Backstage")
    assert commit["ansible.builtin.command"]["argv"][-1] == "backstage/app/", "roles_a_jouer.py lit « backstage/app/ »"
    for n in ("Plan (", "Job soumis seulement"):
        env = _tache(n).get("environment") or {}
        assert "app_commit.stdout" in env.get("NOMAD_VAR_app_commit", ""), n
    volume = _tache("Volume des images du registre local créé")
    assert any("'registre-images' not in" in str(c) for c in volume["when"])
    assert "nomad/volumes/registre-images.volume.hcl" in volume["ansible.builtin.command"]["stdin"]
    lecture = _tache("Empreinte de l'image de Backstage construite")
    assert lecture["ansible.builtin.uri"]["method"] == "HEAD"
    assert lecture["ansible.builtin.uri"]["url"].startswith("http://127.0.0.1:5000/v2/empire-ia/backstage/manifests/")
    assert "application/vnd.oci.image.index.v1+json" in lecture["ansible.builtin.uri"]["headers"]["Accept"]
    ecrit = _tache("Empreinte de l'image de Backstage écrite sur le VPS")
    assert ecrit["ansible.builtin.copy"]["dest"].endswith("/empire-ia/etat/backstage_image.txt")
    assert "docker_content_digest" in ecrit["ansible.builtin.copy"]["content"]
    for t in (commit, volume, lecture, ecrit):
        assert t.get("failed_when") is False, t["name"]
    noms = [t.get("name", "") for t in _taches_play()]
    plan = next(i for i, n in enumerate(noms) if n.startswith("Plan"))
    soumis = next(i for i, n in enumerate(noms) if n.startswith("Job soumis"))
    assert noms.index(commit["name"]) < plan and noms.index(volume["name"]) < plan
    # Module 110 en service (19/12) : l'empreinte est relue AVANT le plan, le job backstage tourne sur cette image.
    assert noms.index(lecture["name"]) < plan and noms.index(ecrit["name"]) > soumis


def test_catalogue_sur_l_image_construite_figee_par_son_empreinte():
    """Bascule faite (module 110 en service, 19/12) : le job backstage tourne sur 127.0.0.1:5000/empire-ia/backstage au
    commit de backstage/app, figée par l'empreinte relue au registre avant le plan (NOMAD_VAR_image) ; sans nouvelle image, il garde celle qu'il sert (panne connue 39)."""
    job = _lire(JOB_BACKSTAGE)
    assert "ghcr.io/backstage/backstage:" not in job.split("locals {", 1)[1]
    assert 'backstage_image = var.image != "" ? var.image : "127.0.0.1:5000/empire-ia/backstage:${var.app_commit}"' in job
    assert "image        = local.backstage_image" in job
    erreurs = _lire(RACINE + "/docs/erreurs_connues/backstage.md")
    assert len(re.findall(r"(?m)^\|\s*\d+\s*\|\s*[^|\s]", erreurs)) >= 30
    assert len(re.findall(r"(?m)^\|\s*\d+\s*\|\s*[^|\s]", _lire(RACINE + "/docs/erreurs_connues/registre_images.md"))) >= 5
