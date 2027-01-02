# 239 Langfuse (langfuse/langfuse, officiel, licence MIT/EE) en job Nomad (Ocyan 22/12 : StackStorm, Honcho, puis
# Langfuse passent dans Nomad, un à la fois ; images officielles, aucune pièce maison, données en place ; 24/12 « oui »).
# Remplace le compose de la tour (/mnt/hdd/docker-volumes/langfuse/compose : docker-compose.officiel.yml + les surcouches
# override / memoire / metriques du rôle langfuse_tour) par UN job Nomad, mêmes services, mêmes données.
#
# UN seul groupe « bridge » : les sept tâches partagent un même namespace réseau (comme le réseau langfuse_default du
# compose), donc se parlent sur 127.0.0.1. Les conteneurs web/worker gardent les noms de service de leur environnement
# (postgres, clickhouse, redis, minio, statsd-exporter) : extra_hosts mappe chacun vers 127.0.0.1, donc l'environnement
# relevé en direct n'est PAS modifié. Relevé le 27/12 (docker inspect des conteneurs du projet « langfuse ») :
#   - web   : image :4@sha256, écoute 3000, publié 127.0.0.1:3100->3000, /api/public/health -> 200 {"status":"OK"} ;
#   - worker: écoute 3030 (non publié) ; DD_DOGSTATSD_HOST=statsd-exporter DD_DOGSTATSD_PORT=9125 (UDP) ;
#   - postgres 17 / redis 7 / clickhouse-server 26.3 / minio (chainguard) / statsd-exporter v0.31.0.
#
# Collision du port 9000 dans le netns partagé : ClickHouse natif (9000) ET MinIO S3 (9000) veulent le même port. En
# compose chacun a son netns, ici ils le partagent. On déplace le port NATIF de ClickHouse vers 19000 par un fragment de
# config.d (seul CLICKHOUSE_MIGRATION_URL l'utilise ; CLICKHOUSE_URL reste en HTTP 8123, inchangé ; MinIO garde 9000, donc
# les points S3 des env web/worker — minio:9000 — ne changent pas). Le fragment est un fichier hôte, à côté de
# clickhouse-sobre.xml (même dossier, même façon que le rôle pose ses surcouches). Contenu (non secret), posé à la bascule :
#     <clickhouse>
#       <tcp_port>19000</tcp_port>
#     </clickhouse>
#
# Données en place sur la tour (zéro copie) : volumes Docker nommés langfuse_langfuse_{postgres,redis,clickhouse,minio}_data
# et langfuse_langfuse_clickhouse_logs, repris par leur nom (jamais effacés, jamais « down -v »). Fichiers de config montés
# en lecture seule depuis /mnt/hdd/docker-volumes/langfuse/compose (clickhouse-sobre.xml, statsd-correspondances.yml,
# clickhouse-port-natif.xml). Secrets (mots de passe Postgres/ClickHouse/MinIO/Redis, clés de chiffrement, sel, NextAuth,
# S3) rangés une seule fois dans la variable de Nomad nomad/jobs/langfuse, lus ici par nomadVar ; JAMAIS dans Git.
#
# Bornes de mémoire du rôle langfuse_tour gardées (memory_max = la limite --memory live) : web 2560, worker 900,
# clickhouse 1500, postgres 400, redis 200, minio 300 Mio ; NODE_OPTIONS (tas 1024 Mio) voyage dans web_env.
#
# Réservations CPU taillées sur l'usage mesuré (docker stats 27/12 : web ~38 %, clickhouse ~79 %, worker ~4 %, le reste
# ~0 % d'un cœur ; la tour a 12240 MHz / 4 cœurs, réservée à 90 % mais usée à 13 %). Les services stables (postgres,
# redis, minio, statsd) ont un plafond dur (cpu_hard_limit) ; les gros (web, worker, clickhouse) NE sont PAS plafonnés et
# bursteront sur le CPU réel libre, comme en compose (même choix que l'embedder d'Honcho). Le total réservé (~900 MHz)
# tient sous le peu de réservation libre de la tour ; tout est réversible (remonter une valeur).
#
# Bascule (à la main par la session, jamais les deux en même temps sur les mêmes volumes) : dans
# /mnt/hdd/docker-volumes/langfuse/compose, `docker compose ... stop` (conteneurs GARDÉS, jamais rm, jamais down -v) ;
# poser clickhouse-port-natif.xml ; sauvegarde fraîche (pg_dump, snapshot ClickHouse/MinIO) ; puis `nomad job run`.
# Preuve : sept tâches running, web /api/public/health 200, nombre de lignes traces/observations >= l'avant, et une trace
# écrite par l'API puis relue. Retour : `nomad job stop langfuse` puis `docker compose ... start`.

locals {
  # Images officielles amont, figées « tag@sha256 » (empreintes relevées en direct le 27/12), vues par Renovate
  # (renovate.json suit /^nomad/.+\.nomad\.hcl$/). web/worker = image publiée par Langfuse ; le reste = amont officiel.
  # renovate: datasource=docker depName=docker.langfuse.com/langfuse/langfuse
  img_web = "docker.langfuse.com/langfuse/langfuse:4@sha256:20a501766b7b0d06e4f6f00482a6481f27d292889749918f8e504ca0041842ed"
  # renovate: datasource=docker depName=docker.langfuse.com/langfuse/langfuse-worker
  img_worker = "docker.langfuse.com/langfuse/langfuse-worker:4@sha256:b1bfe08d18ca8e5347e21750228a0440e9178e5436ff25f0b0ac98ce548daf86"
  # renovate: datasource=docker depName=postgres
  img_postgres = "postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9"
  # renovate: datasource=docker depName=redis
  img_redis = "redis:7@sha256:6b645a37f49b0546582468706b32e71a8b7fbb5ba4583d0f9e27a8004716b738"
  # renovate: datasource=docker depName=clickhouse/clickhouse-server
  img_clickhouse = "clickhouse/clickhouse-server:26.3@sha256:de3e47c64078aa196dae2349e048fc98ba81947f651f5c20e06e46baea8ae40a"
  # renovate: datasource=docker depName=cgr.dev/chainguard/minio
  img_minio = "cgr.dev/chainguard/minio@sha256:f6ecf956e424c4c2e1fc441a1066a49bf6fc941712572799185bc9670a595990"
  # renovate: datasource=docker depName=prom/statsd-exporter
  img_statsd = "prom/statsd-exporter:v0.31.0@sha256:1d5d341c4eb7abdd3445a3f85c3d498402b676ad29b4cf0421f5d280943871ab"

  compose_dir = "/mnt/hdd/docker-volumes/langfuse/compose"
}

job "langfuse" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 55

  group "langfuse" {
    count          = 1
    shutdown_delay = "5s"

    # Données (volumes Docker langfuse_langfuse_*) et fichiers de config y sont déjà ; Docker n'existe que sur
    # tour/vps/portable_linux ; retirer la contrainte obligerait à copier les données. La machine nommée écarte aussi
    # le VPS (classe leger, plafond 30 %, [F-18]).
    # contrainte : tour seulement — [F-25.2] placement sur une machine nommée (données + Docker déjà présents sur la tour).
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Un battement manqué de la tour (3 s le 28/12 à 16:10:29Z) faisait remplacer Langfuse sur place, donc le coupait environ
    # 10 min (#796). L'allocation attend maintenant 10 min le retour de la tour au lieu d'être déclarée perdue ; aucun
    # remplaçant pendant ce temps, puisque les données ne sont que sur la tour. Bloc officiel « disconnect » de Nomad.
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    network {
      mode = "bridge"
      # Seuls web et statsd sont publiés sur l'hôte, comme le compose (127.0.0.1:3100 et 127.0.0.1:9102). Le maillage de
      # la tour (tailscale serve, roles/maillage_serve, {nom: langfuse, port: 3100}) sert 127.0.0.1:3100 : le DNAT du
      # pont Nomad le garde joignable. Les services de soutien restent dans le netns (non publiés).
      port "web" {
        static = 3100
        to     = 3000
      }
      port "statsd" {
        static = 9102
        to     = 9102
      }
    }

    service {
      name     = "langfuse-web"
      provider = "nomad"
      port     = "web"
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
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    # ---------- services de soutien (prestart sidecars : prêts avant web/worker) ----------
    task "postgres" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "60s"
      lifecycle {
        hook    = "prestart"
        sidecar = true
      }
      config {
        image          = local.img_postgres
        cpu_hard_limit = true
        mount {
          type   = "volume"
          source = "langfuse_langfuse_postgres_data"
          target = "/var/lib/postgresql/data"
        }
      }
      template {
        env         = true
        destination = "secrets/postgres.env"
        change_mode = "restart"
        data        = <<EOT
{{ with nomadVar "nomad/jobs/langfuse" }}{{ .postgres_env }}{{ end }}
EOT
      }
      resources {
        cpu        = 80
        memory     = 96
        memory_max = 400
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "redis" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "30s"
      lifecycle {
        hook    = "prestart"
        sidecar = true
      }
      config {
        image          = local.img_redis
        cpu_hard_limit = true
        # Live : redis-server --requirepass <secret> --maxmemory-policy noeviction. Le mot de passe est un secret : il
        # vient de la variable Nomad (redis_conf), rendu en fichier de conf, jamais en argument dans Git.
        args = ["redis-server", "/local/redis.conf"]
        mount {
          type   = "volume"
          source = "langfuse_langfuse_redis_data"
          target = "/data"
        }
      }
      template {
        destination = "local/redis.conf"
        change_mode = "restart"
        data        = <<EOT
{{ with nomadVar "nomad/jobs/langfuse" }}{{ .redis_conf }}{{ end }}
EOT
      }
      resources {
        cpu        = 50
        memory     = 48
        memory_max = 200
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    task "clickhouse" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "60s"
      lifecycle {
        hook    = "prestart"
        sidecar = true
      }
      # Gros service analytique : pas de cpu_hard_limit, il burste sur le CPU libre comme en compose (merges, requêtes).
      config {
        image = local.img_clickhouse
        mount {
          type     = "bind"
          source   = "${local.compose_dir}/clickhouse-sobre.xml"
          target   = "/etc/clickhouse-server/config.d/sobre.xml"
          readonly = true
        }
        # Déplace le port NATIF vers 19000 (collision 9000 avec MinIO S3 dans le netns partagé). Fichier hôte posé à la
        # bascule, à côté de clickhouse-sobre.xml.
        mount {
          type     = "bind"
          source   = "${local.compose_dir}/clickhouse-port-natif.xml"
          target   = "/etc/clickhouse-server/config.d/port-natif.xml"
          readonly = true
        }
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
      }
      template {
        env         = true
        destination = "secrets/clickhouse.env"
        change_mode = "restart"
        data        = <<EOT
{{ with nomadVar "nomad/jobs/langfuse" }}{{ .clickhouse_env }}{{ end }}
EOT
      }
      resources {
        cpu        = 250
        memory     = 896
        memory_max = 1500
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "minio" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "30s"
      lifecycle {
        hook    = "prestart"
        sidecar = true
      }
      config {
        image          = local.img_minio
        cpu_hard_limit = true
        # Live : sh -c "mkdir -p /data/langfuse && minio server --address :9000 --console-address :9001 /data".
        entrypoint = ["sh"]
        args       = ["-c", "mkdir -p /data/langfuse && minio server --address \":9000\" --console-address \":9001\" /data"]
        mount {
          type   = "volume"
          source = "langfuse_langfuse_minio_data"
          target = "/data"
        }
      }
      template {
        env         = true
        destination = "secrets/minio.env"
        change_mode = "restart"
        data        = <<EOT
{{ with nomadVar "nomad/jobs/langfuse" }}{{ .minio_env }}{{ end }}
EOT
      }
      resources {
        cpu        = 160
        memory     = 192
        memory_max = 300
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    task "statsd-exporter" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "15s"
      lifecycle {
        hook    = "prestart"
        sidecar = true
      }
      config {
        image          = local.img_statsd
        cpu_hard_limit = true
        args           = ["--statsd.mapping-config=/etc/statsd/correspondances.yml"]
        mount {
          type     = "bind"
          source   = "${local.compose_dir}/statsd-correspondances.yml"
          target   = "/etc/statsd/correspondances.yml"
          readonly = true
        }
      }
      resources {
        cpu        = 40
        memory     = 32
        memory_max = 128
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    # ---------- Langfuse (web + worker) ----------
    task "web" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "30s"
      # Gros service Node : pas de cpu_hard_limit, il burste sur le CPU libre comme en compose.
      config {
        image = local.img_web
      }
      # ClickHouse natif en 19000 (voir le groupe), joint sur la boucle locale du netns partagé. Non secret.
      env {
        CLICKHOUSE_MIGRATION_URL = "clickhouse://127.0.0.1:19000"
      }
      # Nomad IGNORE extra_hosts vers 127.0.0.1 en mode bridge (prouvé le 27/12 : honcho mappe une IP réelle, pas la boucle
      # locale, et /etc/hosts ne reçoit rien). On réécrit donc les noms de service du compose vers 127.0.0.1 dans
      # l'environnement rendu — DATABASE_URL (@postgres:), CLICKHOUSE_URL (//clickhouse:), points S3 (//minio:), REDIS_HOST,
      # DD_DOGSTATSD_HOST — tout étant joignable sur la boucle du netns partagé (vérifié : TCP OK 5432/8123/19000/6379/9000).
      # Réécritures ciblées (jamais CLICKHOUSE_USER=clickhouse ni ..._ACCESS_KEY_ID=minio) ; le mot de passe de DATABASE_URL
      # est intact (seul @postgres: change).
      template {
        env         = true
        destination = "secrets/web.env"
        change_mode = "restart"
        data        = <<EOT
{{ with nomadVar "nomad/jobs/langfuse" }}{{ .web_env.Value | regexReplaceAll "@postgres:" "@127.0.0.1:" | regexReplaceAll "//clickhouse:" "//127.0.0.1:" | regexReplaceAll "//minio:" "//127.0.0.1:" | regexReplaceAll "(?m)^REDIS_HOST=redis$" "REDIS_HOST=127.0.0.1" | regexReplaceAll "(?m)^DD_DOGSTATSD_HOST=statsd-exporter$" "DD_DOGSTATSD_HOST=127.0.0.1" }}{{ end }}
EOT
      }
      resources {
        cpu        = 250
        memory     = 768
        memory_max = 2560
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "worker" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver       = "docker"
      kill_timeout = "30s"
      # Gros service Node : pas de cpu_hard_limit, il burste sur le CPU libre comme en compose.
      config {
        image = local.img_worker
      }
      # ClickHouse natif en 19000 (voir le groupe), joint sur la boucle locale du netns partagé. Non secret.
      env {
        CLICKHOUSE_MIGRATION_URL = "clickhouse://127.0.0.1:19000"
      }
      # Nomad IGNORE extra_hosts vers 127.0.0.1 en mode bridge (prouvé le 27/12). On réécrit donc les noms de service du
      # compose vers 127.0.0.1 dans l'environnement rendu — DATABASE_URL (@postgres:), CLICKHOUSE_URL (//clickhouse:),
      # points S3 (//minio:), REDIS_HOST, DD_DOGSTATSD_HOST — tout joignable sur la boucle du netns partagé.
      template {
        env         = true
        destination = "secrets/worker.env"
        change_mode = "restart"
        data        = <<EOT
{{ with nomadVar "nomad/jobs/langfuse" }}{{ .worker_env.Value | regexReplaceAll "@postgres:" "@127.0.0.1:" | regexReplaceAll "//clickhouse:" "//127.0.0.1:" | regexReplaceAll "//minio:" "//127.0.0.1:" | regexReplaceAll "(?m)^REDIS_HOST=redis$" "REDIS_HOST=127.0.0.1" | regexReplaceAll "(?m)^DD_DOGSTATSD_HOST=statsd-exporter$" "DD_DOGSTATSD_HOST=127.0.0.1" }}{{ end }}
EOT
      }
      resources {
        cpu        = 320
        memory     = 320
        memory_max = 900
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }
}
