"""239 Langfuse (langfuse/langfuse, officiel) en job Nomad (Ocyan 22/12 « StackStorm, Honcho, puis Langfuse passent
dans Nomad, un à la fois » ; 24/12 « oui ») : un seul groupe « bridge », sept tâches Docker qui partagent le réseau
(comme le réseau langfuse_default du compose), donc se parlent par le nom de service mappé vers 127.0.0.1. Images
officielles figées « tag@sha256 » et vues par Renovate ; les mêmes volumes Docker de données, jamais effacés ; les
secrets (mots de passe, clés) dans la variable de Nomad nomad/jobs/langfuse, jamais dans Git ; les bornes de mémoire
du rôle langfuse_tour gardées ; la contrainte « tour » (données en place) porte sa raison écrite.

Faits mesurés en direct le 27/12 (containers du projet « langfuse » sur la tour) : web /api/public/health -> 200
{"status":"OK"} ; web publié 127.0.0.1:3100->3000 et statsd 127.0.0.1:9102 (le reste non publié, comme le compose) ;
collision du port 9000 (ClickHouse natif vs MinIO S3) dans le netns partagé -> ClickHouse natif déplacé en 19000."""
import json
import re

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/langfuse.nomad.hcl"

# tâche -> (volume Docker nommé déjà existant, cible dans le conteneur) ; relevé par docker inspect le 27/12.
VOLUMES_DONNEES = {
    "postgres": ("langfuse_langfuse_postgres_data", "/var/lib/postgresql/data"),
    "redis": ("langfuse_langfuse_redis_data", "/data"),
    "clickhouse": ("langfuse_langfuse_clickhouse_data", "/var/lib/clickhouse"),
    "minio": ("langfuse_langfuse_minio_data", "/data"),
}
# tâche -> borne dure de mémoire (--memory du rôle/du live, en Mio).
MEMOIRE_MAX = {"web": 2560, "worker": 900, "clickhouse": 1500, "postgres": 400, "redis": 200, "minio": 300}
TACHES = ("postgres", "redis", "clickhouse", "minio", "statsd-exporter", "web", "worker")


def _lire(chemin):
    return open(chemin, encoding="utf-8").read()


def _code(job):
    """Le job sans ses lignes de commentaire : les interdits (secret, effacement) se jugent sur les directives, pas sur
    la documentation qui explique justement ce qu'on évite."""
    return "\n".join(l for l in job.splitlines() if not l.lstrip().startswith("#"))


def _bloc_tache(job, nom):
    """Le texte d'une tâche, de task "nom" { jusqu'à son } fermant (accolades équilibrées)."""
    debut = job.index('task "%s"' % nom)
    i = job.index("{", debut)
    prof = 0
    for j in range(i, len(job)):
        if job[j] == "{":
            prof += 1
        elif job[j] == "}":
            prof -= 1
            if prof == 0:
                return job[debut:j + 1]
    return job[debut:]


def test_job_service_bridge_sept_taches_docker():
    job = _lire(JOB)
    assert re.search(r'(?m)^job "langfuse" \{', job)
    assert re.search(r'(?m)^\s*type\s*=\s*"service"', job)
    assert 'datacenters = ["empire"]' in job
    assert re.search(r'network \{\s*mode\s*=\s*"bridge"', job), "un seul groupe bridge (netns partagé)"
    assert len(re.findall(r'driver\s*=\s*"docker"', job)) == 7, "sept tâches Docker"
    for t in TACHES:
        assert ('task "%s"' % t) in job, "tâche %s absente" % t


def test_contrainte_tour_avec_sa_raison_et_vps_ecarte():
    lignes = _lire(JOB).splitlines()
    blocs = [i for i, l in enumerate(lignes) if l.strip() == "constraint {"]
    assert blocs, "aucune contrainte"
    for i in blocs:
        assert lignes[i - 1].strip().startswith("# contrainte :"), "ligne %d sans « # contrainte : » [F-25]" % (i + 1)
    job = _lire(JOB)
    # La contrainte « tour » écarte aussi le VPS (classe leger) : elle vise une machine nommée (RE_HORS_VPS, [F-18]).
    assert re.search(r'constraint \{\s*attribute = "\$\{node\.unique\.name\}"\s*value\s*=\s*"tour"', job)


def test_images_officielles_figees_et_suivies_par_renovate():
    job = _lire(JOB)
    imgs = re.findall(r'(?m)^\s*(img_[a-z_]+)\s*=\s*"([^"]+)"', job)
    assert len(imgs) == 7, imgs
    for nom, ref in imgs:
        assert re.search(r'@sha256:[0-9a-f]{64}$', ref), "%s n'est pas figée par empreinte : %s" % (nom, ref)
    assert ":latest" not in job, "aucune image flottante"
    # Chaque image amont porte sa ligne « # renovate: datasource=docker depName=… » juste au-dessus (renovate.json
    # suit déjà /^nomad/.+\.nomad\.hcl$/) : les montées de version passent par Renovate, jamais à l'aveugle.
    cfg = json.load(open(RACINE + "/renovate.json"))
    assert any(any(re.compile(p.strip("/")).search("nomad/jobs/langfuse.nomad.hcl") for p in m["managerFilePatterns"])
               for m in cfg["customManagers"]), "renovate.json ne suit pas les jobs Nomad"
    for nom, _ in imgs:
        assert re.search(r'# renovate: datasource=docker depName=\S+\n\s*%s\s*=' % re.escape(nom), job), \
            "%s sans ligne Renovate au-dessus" % nom


def test_memes_volumes_de_donnees_jamais_efface():
    job = _lire(JOB)
    for tache, (vol, cible) in VOLUMES_DONNEES.items():
        assert re.search(r'type\s*=\s*"volume"\s*source\s*=\s*"%s"\s*target\s*=\s*"%s"'
                         % (re.escape(vol), re.escape(cible)), job), "%s : volume %s -> %s absent" % (tache, vol, cible)
    # Le volume des journaux de ClickHouse est repris lui aussi (il existe déjà, ne pas en créer un neuf).
    assert 'source = "langfuse_langfuse_clickhouse_logs"' in job
    # Aucun effacement de données nulle part (jugé sur les directives, pas sur les commentaires).
    code = _code(job)
    for danger in ("volume rm", "volume delete", "down -v", "rm -rf /var/lib", "DROP DATABASE", "TRUNCATE"):
        assert danger not in code, "le job efface des données (« %s »)" % danger


def test_secrets_dans_la_variable_de_nomad_hors_de_git():
    job = _lire(JOB)
    for cle in ("web_env", "worker_env", "postgres_env", "clickhouse_env", "minio_env", "redis_conf"):
        # Chaque bloc vient de la variable Nomad (web_env/worker_env sont ensuite passés dans regexReplaceAll pour
        # réécrire les noms de service, d'où le \b plutôt qu'un }} immédiat).
        assert re.search(r'\{\{\s*with nomadVar "nomad/jobs/langfuse"\s*\}\}\{\{\s*\.%s\b' % cle,
                         job), "le bloc %s ne vient pas de la variable Nomad" % cle
    # Jugé sur les directives (pas les commentaires qui décrivent le piège évité).
    code = _code(job)
    # Le mot de passe Redis vit dans la variable, jamais en argument ni en clair.
    assert not re.search(r'--requirepass\s+\S', code), "mot de passe Redis en argument (secret dans Git)"
    assert "d113fdf03dc1f8e52295dd998e65b59c" not in job, "mot de passe Redis live en clair dans le job"
    # Aucune valeur de secret en dur : toute paire sensible passe par nomadVar.
    for motif in (r'PASSWORD\s*=\s*"[^"]', r'ENCRYPTION_KEY\s*=\s*"[^"]', r'NEXTAUTH_SECRET\s*=\s*"[^"]',
                  r'SALT\s*=\s*"[^"]'):
        assert not re.search(motif, code), "secret en clair : %s" % motif


def test_reseau_partage_noms_de_service_vers_localhost_et_port_9000_resolu():
    job = _lire(JOB)
    # Nomad ignore extra_hosts vers 127.0.0.1 en mode bridge (prouvé le 27/12). web et worker atteignent donc les
    # services de soutien en réécrivant leurs noms (compose) vers 127.0.0.1 dans l'environnement rendu, via
    # regexReplaceAll : DATABASE_URL (@postgres:), CLICKHOUSE_URL (//clickhouse:), points S3 (//minio:), REDIS_HOST,
    # DD_DOGSTATSD_HOST. Jamais CLICKHOUSE_USER=clickhouse ni ..._ACCESS_KEY_ID=minio (ce ne sont pas des hôtes).
    assert 'regexReplaceAll "@postgres:" "@127.0.0.1:"' in job, "réécriture de l'hôte Postgres absente"
    assert 'regexReplaceAll "//clickhouse:" "//127.0.0.1:"' in job, "réécriture de l'hôte ClickHouse absente"
    assert 'regexReplaceAll "//minio:" "//127.0.0.1:"' in job, "réécriture de l'hôte MinIO absente"
    assert 'regexReplaceAll "(?m)^REDIS_HOST=redis$" "REDIS_HOST=127.0.0.1"' in job, "réécriture de REDIS_HOST absente"
    assert 'regexReplaceAll "(?m)^DD_DOGSTATSD_HOST=statsd-exporter$" "DD_DOGSTATSD_HOST=127.0.0.1"' in job, \
        "réécriture de DD_DOGSTATSD_HOST absente"
    # Les deux tâches applicatives réécrivent (web et worker) : la chaîne apparaît deux fois.
    assert job.count('regexReplaceAll "@postgres:" "@127.0.0.1:"') == 2, "web ou worker ne réécrit pas l'hôte Postgres"
    # Collision 9000 (ClickHouse natif vs MinIO S3) : ClickHouse natif déplacé en 19000, migration sur la boucle locale.
    assert "config.d/port-natif.xml" in job, "fichier de config qui déplace le port natif de ClickHouse absent"
    assert 'CLICKHOUSE_MIGRATION_URL = "clickhouse://127.0.0.1:19000"' in job
    # Seuls web (3100->3000) et statsd (9102) sont publiés sur l'hôte, comme le compose.
    assert re.search(r'port "web" \{\s*static\s*=\s*3100\s*to\s*=\s*3000\s*\}', job)
    assert re.search(r'port "statsd" \{\s*static\s*=\s*9102', job)
    assert not re.search(r'port "(pg|postgres|clickhouse|redis|minio|worker)"', job), "service de soutien publié par erreur"


def test_bornes_memoire_du_role_gardees():
    job = _lire(JOB)
    for tache, mx in MEMOIRE_MAX.items():
        bloc = _bloc_tache(job, tache)
        assert re.search(r'memory_max\s*=\s*%d\b' % mx, bloc), "%s : borne de mémoire (memory_max=%d) non gardée" % (tache, mx)


def test_sante_web_et_plafond_cpu():
    job = _lire(JOB)
    web = _bloc_tache(job, "web")
    # Sonde de santé officielle de Langfuse, vérifiée en direct le 27/12 (200 {"status":"OK"}).
    assert re.search(r'service \{\s*name\s*=\s*"langfuse-web"', job)
    assert "/api/public/health" in job
    # Plafond CPU dur sur les services stables (postgres/redis/minio/statsd) ; les gros (web/worker/clickhouse)
    # bursteront sur le CPU libre (tour réservée à 90 % mais usée à 13 %), parité avec le compose.
    assert "cpu_hard_limit = true" in job
    assert re.search(r'resources \{[^}]*memory\b', web)


def test_erreurs_connues_de_la_version_figee_ecrites():
    texte = _lire(RACINE + "/docs/erreurs_connues/langfuse_tour.md")
    # Les pannes connues qui nous concernent pour la bascule Nomad sont consignées (table « | n | … »).
    assert len(re.findall(r"(?m)^\|\s*\d+\s*\|\s*[^|\s]", texte)) >= 3, "pannes connues de la bascule non consignées"
    for sujet in ("9000", "19000", "netns"):
        assert sujet in texte, "panne connue « %s » absente" % sujet
