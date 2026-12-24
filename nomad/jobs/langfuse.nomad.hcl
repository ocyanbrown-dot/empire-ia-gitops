# 34 Langfuse (langfuse/langfuse, MIT/EE — self-hosted, OSS core) en job Nomad (Ocyan 22/12 : StackStorm, Honcho, puis
# Langfuse passent dans Nomad, un à la fois ; images officielles, aucune pièce maison, données EN PLACE, ancien ARRÊTÉ
# non supprimé). Remplace le compose de la tour (/mnt/hdd/docker-volumes/langfuse/compose : docker-compose.officiel.yml
# + docker-compose.override.yml + surcouches du rôle langfuse_tour) par UN job Nomad, mêmes services, mêmes volumes.
#
# UN seul groupe « bridge » : les 7 tâches partagent un même namespace réseau (comme le réseau langfuse_default du
# compose), donc se parlent sur 127.0.0.1. C'est le seul écart au compose : là où le compose résolvait les NOMS de
# service (postgres/redis/clickhouse/minio/statsd-exporter), ici extra_hosts les renvoie tous vers 127.0.0.1, donc les
# chaînes de connexion du .env (DATABASE_URL=...@postgres:5432, REDIS_HOST=redis, CLICKHOUSE_URL=http://clickhouse:8123,
# LANGFUSE_S3_*_ENDPOINT=http://minio:9190) restent EXACTEMENT celles du compose, sans réécriture.
#   - UN SEUL conflit de port dans le netns partagé : ClickHouse écoute 9000 (protocole natif) ET MinIO écoutait 9000
#     (API S3). MinIO est déplacé sur 9190 (--address ":9190", drapeau officiel) ; les LANGFUSE_S3_*_ENDPOINT suivent
#     (http://minio:9190). ClickHouse garde 9000 (CLICKHOUSE_MIGRATION_URL=clickhouse://clickhouse:9000). Aucun autre
#     conflit (postgres 5432, redis 6379, clickhouse 8123/9000/9009, minio 9190/9191, web 3000, worker 3030,
#     statsd-exporter 9102/9125).
#   - MinIO n'a AUCUN port publié sur l'hôte (comme le live : l'override faisait « ports: !reset [] » sur minio) ;
#     seuls le web (127.0.0.1:3100) et statsd-exporter (127.0.0.1:9102) sont publiés, sur la BOUCLE LOCALE (host_network
#     « loopback », déclaré sur le client Nomad de la tour, roles/nomad). Le web reste donc joignable à l'adresse EXACTE
#     que lisent déjà : le tunnel SSH du VPS (Hermes, TABOU), NEXTAUTH_URL=http://127.0.0.1:3100, la sonde Gatus
#     langfuse-web, le canari-langfuse (blackbox) et Prometheus (statsd 127.0.0.1:9102). Zéro changement en aval.
#
# Images (étiquette LANGFUSE_IMAGE_TAG=4, figées par empreinte relevée sur le live le 24/12, release 4.98.0) : officielles
# amont, aucune pièce maison. renovate suit chaque dépôt.
#
# Données EN PLACE (zéro copie) : volumes Docker nommés du projet compose « langfuse », montés tels quels par le pilote
# docker (volumes permis sur les clients depuis cAdvisor) — langfuse_langfuse_postgres_data, _clickhouse_data,
# _clickhouse_logs, _minio_data, _redis_data. Jamais recréés vides.
#
# Secrets (.env 0600 de la tour) : jamais dans Git. Le rôle langfuse_nomad les range dans la variable Nomad
# « nomad/jobs/langfuse » (clé app_env pour web/worker + clés des bases). Les gabarits les rendent en env ; tant que la
# variable n'est pas posée, les tâches redémarrent (bloc restart), comme graphiti.
#
# Bascule (préparée ici ; Opus l'exécute en live, docs/plans/langfuse_nomad_bascule.md) : docker compose stop dans le
# dossier compose (conteneurs GARDÉS), sauvegarde fraîche (pg_dumpall + clickhouse backup + tar des volumes), pose de la
# variable, puis `nomad job run`. JAMAIS les deux ensemble (mêmes volumes Postgres/ClickHouse/MinIO). Preuve MÉTIER :
# une trace OTLP postée sur le web, rangée par le worker (otel_ingestion) dans ClickHouse, PUIS RELUE par l'API publique
# (pas un simple 200). Retour : `nomad job stop langfuse` puis `docker compose start` dans le dossier compose.
# Contrainte tour : données + tunnel VPS + Prometheus/canari y sont ; seuls tour/vps/portable_linux ont Docker.

locals {
  # langfuse/langfuse release 4.98.0 (LANGFUSE_IMAGE_TAG=4), empreintes relevées sur le live de la tour (24/12).
  # renovate: datasource=docker depName=docker.langfuse.com/langfuse/langfuse
  img_web = "docker.langfuse.com/langfuse/langfuse:4@sha256:20a501766b7b0d06e4f6f00482a6481f27d292889749918f8e504ca0041842ed"
  # renovate: datasource=docker depName=docker.langfuse.com/langfuse/langfuse-worker
  img_worker = "docker.langfuse.com/langfuse/langfuse-worker:4@sha256:b1bfe08d18ca8e5347e21750228a0440e9178e5436ff25f0b0ac98ce548daf86"
  # renovate: datasource=docker depName=postgres
  img_postgres = "postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9"
  # renovate: datasource=docker depName=redis
  img_redis = "redis:7@sha256:6b645a37f49b0546582468706b32e71a8b7fbb5ba4583d0f9e27a8004716b738"
  # renovate: datasource=docker depName=clickhouse/clickhouse-server
  img_clickhouse = "clickhouse/clickhouse-server:26.3.62.3@sha256:de3e47c64078aa196dae2349e048fc98ba81947f651f5c20e06e46baea8ae40a"
  # renovate: datasource=docker depName=cgr.dev/chainguard/minio
  img_minio = "cgr.dev/chainguard/minio@sha256:f6ecf956e424c4c2e1fc441a1066a49bf6fc941712572799185bc9670a595990"
  # renovate: datasource=docker depName=prom/statsd-exporter
  img_statsd = "prom/statsd-exporter:v0.31.0@sha256:1d5d341c4eb7abdd3445a3f85c3d498402b676ad29b4cf0421f5d280943871ab"
}

job "langfuse" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "langfuse" {
    count          = 1
    shutdown_delay = "5s"

    # contrainte : tour seulement — volumes Docker nommés (données de Langfuse) et Docker présents sur la tour ;
    # adresses 127.0.0.1:3100 (tunnel VPS/Hermes) et 127.0.0.1:9102 (Prometheus) lues sur la tour. [F-25.2]
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Seuls web et statsd-exporter sont publiés, sur la BOUCLE LOCALE (host_network « loopback » du client Nomad de la
    # tour, roles/nomad) : adresses EXACTES de l'ère compose. Le reste du stack ne sort pas du netns du groupe.
    network {
      mode = "bridge"
      port "web" {
        static       = 3100
        to           = 3000
        host_network = "loopback"
      }
      port "statsd" {
        static       = 9102
        to           = 9102
        host_network = "loopback"
      }
    }

    # Sonde de santé officielle de Langfuse (/api/public/health) sur l'adresse publiée (127.0.0.1:3100), la même que lit
    # la sonde Gatus langfuse-web. La PREUVE MÉTIER (trace ingérée puis relue) reste le canari-langfuse (blackbox) +
    # l'objectif Sloth langfuse-ingestions (compteurs StatsD du worker), inchangés.
    service {
      name     = "langfuse-web"
      provider = "nomad"
      port     = "web"
      address  = "127.0.0.1"
      check {
        type     = "http"
        path     = "/api/public/health"
        interval = "30s"
        timeout  = "5s"
        check_restart {
          limit = 5
          grace = "180s"
        }
      }
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "30s"
      healthy_deadline  = "15m"
      progress_deadline = "20m"
      auto_revert       = true
    }

    # La bascule prend l'ancien conteneur compose de court : assez d'essais pour laisser le temps à la pose de la
    # variable et à l'arrêt du compose, sans rester bloqué.
    restart {
      attempts = 20
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    # ---------- bases (backing) ----------
    task "postgres" {
      driver       = "docker"
      kill_timeout = "40s"
      config {
        image = local.img_postgres
        mount {
          type   = "volume"
          source = "langfuse_langfuse_postgres_data"
          target = "/var/lib/postgresql/data"
        }
      }
      env {
        POSTGRES_USER = "postgres"
        POSTGRES_DB   = "postgres"
        TZ            = "UTC"
        PGTZ          = "UTC"
      }
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/langfuse" }}POSTGRES_PASSWORD={{ .postgres_password }}{{ end }}
        EOT
        destination = "secrets/postgres.env"
        env         = true
        change_mode = "restart"
      }
      resources {
        cpu        = 200
        memory     = 256
        memory_max = 512
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "redis" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image = local.img_redis
        # Mot de passe hors ligne de commande (visible dans nomad job inspect) : fichier de conf rendu dans secrets/.
        # Mêmes réglages que le compose (requirepass + maxmemory-policy noeviction, pas d'AOF). « redis-server » explicite
        # pour l'entrypoint officiel (sans lui, il tente d'exécuter le chemin de conf comme un binaire).
        args = ["redis-server", "/secrets/redis.conf"]
        mount {
          type   = "volume"
          source = "langfuse_langfuse_redis_data"
          target = "/data"
        }
      }
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/langfuse" }}requirepass {{ .redis_auth }}{{ end }}
        maxmemory-policy noeviction
        dir /data
        EOT
        destination = "secrets/redis.conf"
        change_mode = "restart"
      }
      resources {
        cpu        = 80
        memory     = 64
        memory_max = 256
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    task "clickhouse" {
      driver       = "docker"
      kill_timeout = "60s"
      # Même utilisateur que le compose (user: "101:101") : les volumes de données appartiennent à l'uid 101.
      user = "101:101"
      config {
        image = local.img_clickhouse
        mount {
          type   = "volume"
          source = "langfuse_langfuse_clickhouse_data"
          target = "/var/lib/clickhouse"
        }
        mount {
          type   = "volume"
          source = "langfuse_langfuse_clickhouse_logs"
          target = "/var/log/clickhouse-server"
        }
        # Réglages sobres pour la tour (rôle langfuse_tour, repris tels quels) : moins de fusions parallèles, caches
        # réduits, mémoire 0,9 de la borne du conteneur (memory_max), journaux système coupés.
        mount {
          type     = "bind"
          source   = "local/clickhouse-sobre.xml"
          target   = "/etc/clickhouse-server/config.d/sobre.xml"
          readonly = true
        }
      }
      env {
        CLICKHOUSE_DB = "default"
      }
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/langfuse" }}CLICKHOUSE_USER={{ .clickhouse_user }}
        CLICKHOUSE_PASSWORD={{ .clickhouse_password }}{{ end }}
        EOT
        destination = "secrets/clickhouse.env"
        env         = true
        change_mode = "restart"
      }
      template {
        destination = "local/clickhouse-sobre.xml"
        change_mode = "restart"
        data        = <<-EOT
        <clickhouse>
          <!-- Géré par empire-ia-gitops (job langfuse). ClickHouse sobre pour la tour. -->
          <mark_cache_size>134217728</mark_cache_size>
          <uncompressed_cache_size>0</uncompressed_cache_size>
          <max_server_memory_usage_to_ram_ratio>0.9</max_server_memory_usage_to_ram_ratio>
          <max_concurrent_queries>20</max_concurrent_queries>
          <background_pool_size>4</background_pool_size>
          <background_merges_mutations_concurrency_ratio>2</background_merges_mutations_concurrency_ratio>
          <background_schedule_pool_size>16</background_schedule_pool_size>
          <background_common_pool_size>2</background_common_pool_size>
          <background_move_pool_size>1</background_move_pool_size>
          <background_fetches_pool_size>1</background_fetches_pool_size>
          <merge_tree>
            <!-- doivent rester sous background_pool_size x ratio, sinon les tables refusent de démarrer -->
            <number_of_free_entries_in_pool_to_execute_mutation>4</number_of_free_entries_in_pool_to_execute_mutation>
            <number_of_free_entries_in_pool_to_lower_max_size_of_merge>4</number_of_free_entries_in_pool_to_lower_max_size_of_merge>
            <number_of_free_entries_in_pool_to_execute_optimize_entire_partition>4</number_of_free_entries_in_pool_to_execute_optimize_entire_partition>
          </merge_tree>
          <query_log><ttl>event_date + INTERVAL 3 DAY</ttl></query_log>
          <part_log><ttl>event_date + INTERVAL 3 DAY</ttl></part_log>
          <trace_log remove="1"/>
          <text_log remove="1"/>
          <metric_log remove="1"/>
          <asynchronous_metric_log remove="1"/>
          <query_thread_log remove="1"/>
          <query_views_log remove="1"/>
          <processors_profile_log remove="1"/>
          <opentelemetry_span_log remove="1"/>
          <session_log remove="1"/>
          <asynchronous_insert_log remove="1"/>
          <backup_log remove="1"/>
          <error_log remove="1"/>
          <latency_log remove="1"/>
          <blob_storage_log remove="1"/>
          <query_metric_log remove="1"/>
        </clickhouse>
        EOT
      }
      resources {
        cpu        = 600
        memory     = 512
        memory_max = 1536
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "minio" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image      = local.img_minio
        entrypoint = ["sh"]
        # MinIO sur 9190 (API S3) / 9191 (console) pour ne pas heurter le 9000 natif de ClickHouse dans le netns
        # partagé. Crée le seau « langfuse » avant de démarrer, comme le compose officiel.
        args = ["-c", "mkdir -p /data/langfuse && minio server --address \":9190\" --console-address \":9191\" /data"]
        mount {
          type   = "volume"
          source = "langfuse_langfuse_minio_data"
          target = "/data"
        }
      }
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/langfuse" }}MINIO_ROOT_USER={{ .minio_root_user }}
        MINIO_ROOT_PASSWORD={{ .minio_root_password }}{{ end }}
        EOT
        destination = "secrets/minio.env"
        env         = true
        change_mode = "restart"
      }
      resources {
        cpu        = 100
        memory     = 96
        memory_max = 384
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    task "statsd-exporter" {
      driver       = "docker"
      kill_timeout = "15s"
      config {
        image = local.img_statsd
        args  = ["--statsd.mapping-config=/local/correspondances.yml"]
      }
      # Correspondances officielles : langfuse.queue.<file>.rate -> langfuse_queue_jobs_total{queue="<file>",type=...}.
      # Lu par Prometheus de la tour sur 127.0.0.1:9102 (verite_langfuse_statsd), base de l'objectif Sloth
      # langfuse-ingestions et de la preuve canari (otel_ingestion completed).
      template {
        destination = "local/correspondances.yml"
        change_mode = "restart"
        data        = <<-EOT
        mappings:
          - match: "langfuse.queue.*.rate"
            name: "langfuse_queue_jobs_total"
            labels:
              queue: "$1"
        EOT
      }
      resources {
        cpu        = 50
        memory     = 32
        memory_max = 96
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    # ---------- Langfuse ----------
    task "langfuse-worker" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image = local.img_worker
        # Netns partagé : les NOMS de service du compose -> 127.0.0.1 (chaînes du .env gardées telles quelles).
        extra_hosts = [
          "postgres:127.0.0.1",
          "redis:127.0.0.1",
          "clickhouse:127.0.0.1",
          "minio:127.0.0.1",
          "statsd-exporter:127.0.0.1",
        ]
      }
      # Réglages NON secrets du compose officiel (hôtes de service gardés, résolus par extra_hosts). Disjoints des clés
      # du .env (app_env), donc aucun écrasement. MinIO sur 9190.
      env {
        CLICKHOUSE_MIGRATION_URL                     = "clickhouse://clickhouse:9000"
        CLICKHOUSE_URL                               = "http://clickhouse:8123"
        CLICKHOUSE_CLUSTER_ENABLED                   = "false"
        REDIS_HOST                                   = "redis"
        REDIS_PORT                                   = "6379"
        LANGFUSE_S3_EVENT_UPLOAD_BUCKET              = "langfuse"
        LANGFUSE_S3_EVENT_UPLOAD_REGION              = "auto"
        LANGFUSE_S3_EVENT_UPLOAD_ACCESS_KEY_ID       = "minio"
        LANGFUSE_S3_EVENT_UPLOAD_ENDPOINT            = "http://minio:9190"
        LANGFUSE_S3_EVENT_UPLOAD_FORCE_PATH_STYLE    = "true"
        LANGFUSE_S3_EVENT_UPLOAD_PREFIX              = "events/"
        LANGFUSE_S3_MEDIA_UPLOAD_BUCKET              = "langfuse"
        LANGFUSE_S3_MEDIA_UPLOAD_REGION              = "auto"
        LANGFUSE_S3_MEDIA_UPLOAD_ACCESS_KEY_ID       = "minio"
        LANGFUSE_S3_MEDIA_UPLOAD_ENDPOINT            = "http://minio:9190"
        LANGFUSE_S3_MEDIA_UPLOAD_FORCE_PATH_STYLE    = "true"
        LANGFUSE_S3_MEDIA_UPLOAD_PREFIX              = "media/"
        LANGFUSE_S3_MEDIA_UPLOAD_REQUEST_TIMEOUT_MS  = "30000"
        # Compteurs StatsD du worker (DogStatsD) vers statsd-exporter:9125 (surcouche langfuse-metriques du compose).
        DD_DOGSTATSD_HOST = "statsd-exporter"
        DD_DOGSTATSD_PORT = "9125"
      }
      # Secrets de l'app (DATABASE_URL, SALT, ENCRYPTION_KEY, CLICKHOUSE_USER/PASSWORD, REDIS_AUTH, clés S3, NEXTAUTH_*,
      # LANGFUSE_INIT_*...) = le .env 0600 de la tour, rangé dans la variable Nomad par le rôle langfuse_nomad. Jamais Git.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/langfuse" }}{{ .app_env }}{{ end }}
        EOT
        destination = "secrets/app.env"
        env         = true
        change_mode = "restart"
      }
      resources {
        cpu        = 300
        memory     = 384
        memory_max = 1024
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "langfuse-web" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image = local.img_web
        extra_hosts = [
          "postgres:127.0.0.1",
          "redis:127.0.0.1",
          "clickhouse:127.0.0.1",
          "minio:127.0.0.1",
        ]
      }
      env {
        CLICKHOUSE_MIGRATION_URL                     = "clickhouse://clickhouse:9000"
        CLICKHOUSE_URL                               = "http://clickhouse:8123"
        CLICKHOUSE_CLUSTER_ENABLED                   = "false"
        REDIS_HOST                                   = "redis"
        REDIS_PORT                                   = "6379"
        LANGFUSE_S3_EVENT_UPLOAD_BUCKET              = "langfuse"
        LANGFUSE_S3_EVENT_UPLOAD_REGION              = "auto"
        LANGFUSE_S3_EVENT_UPLOAD_ACCESS_KEY_ID       = "minio"
        LANGFUSE_S3_EVENT_UPLOAD_ENDPOINT            = "http://minio:9190"
        LANGFUSE_S3_EVENT_UPLOAD_FORCE_PATH_STYLE    = "true"
        LANGFUSE_S3_EVENT_UPLOAD_PREFIX              = "events/"
        LANGFUSE_S3_MEDIA_UPLOAD_BUCKET              = "langfuse"
        LANGFUSE_S3_MEDIA_UPLOAD_REGION              = "auto"
        LANGFUSE_S3_MEDIA_UPLOAD_ACCESS_KEY_ID       = "minio"
        # Endpoint « externe » (navigateur) : non publié sur l'hôte, comme le live (override « ports: !reset [] » sur
        # minio). Endpoint interne = le MinIO du netns (9190).
        LANGFUSE_S3_MEDIA_UPLOAD_ENDPOINT          = "http://minio:9190"
        LANGFUSE_S3_MEDIA_UPLOAD_INTERNAL_ENDPOINT = "http://minio:9190"
        LANGFUSE_S3_MEDIA_UPLOAD_FORCE_PATH_STYLE  = "true"
        LANGFUSE_S3_MEDIA_UPLOAD_PREFIX            = "media/"
        # Borne mémoire du web (next-server tué par le noyau sinon, #730) : tas de Node réglé SOUS la borne du conteneur
        # (memory_max 2560), doc Langfuse « Node.js memory settings ».
        NODE_OPTIONS = "--max-old-space-size=1024"
      }
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/langfuse" }}{{ .app_env }}{{ end }}
        EOT
        destination = "secrets/app.env"
        env         = true
        change_mode = "restart"
      }
      resources {
        cpu        = 400
        memory     = 768
        memory_max = 2560
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }
}
