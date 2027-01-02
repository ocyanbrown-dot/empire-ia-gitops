# Honcho (plastic-labs/honcho, Apache-2.0) en job Nomad (Ocyan 22/12 : StackStorm, Honcho, puis Langfuse passent dans
# Nomad, un à la fois ; images officielles, aucune pièce maison, données en place). Remplace le compose de la tour
# (/mnt/hdd/vole/honcho : docker-compose.yml + docker-compose.override.yml) par UN job Nomad, mêmes services.
#
# UN seul groupe « bridge » : les 5 tâches partagent un même namespace réseau (comme le réseau honcho_default du
# compose), donc se parlent sur 127.0.0.1 (database 5432, redis 6379, api 8000, mcp 3000). C'est le seul
# écart au compose : là où le compose utilisait les NOMS de service (database/redis/api), ici 127.0.0.1.
#   - config.toml a déjà [db] CONNECTION_URI = ...@localhost:5432 : gardé tel quel, il marche en netns partagé ;
#   - le compose ACTIVE le cache (CACHE_ENABLED=true vers redis://redis:6379) : rendu par env CACHE_URL vers localhost ;
#   - config.toml [embedding] base_url = http://ollama:11434/v1 : gardé tel quel ; « ollama » résolu vers l'embedder
#     externe 100.64.0.4:11434 par extra_hosts (api/deriver/mcp), donc config.toml n'est PAS modifié ; l'ancien side-car
#     ollama embarqué (port 11434) a été retiré : l'embedding passe désormais par la porte répartie hors de ce groupe ;
#   - config.toml route modèle = http://172.20.0.1:15799/claude (tunnel SSH 0.0.0.0:15799 de la tour) : gardé tel quel,
#     joignable depuis un conteneur bridge Nomad (prouvé le 22/12 : /claude -> 403). Le `docker compose stop` GARDE le
#     réseau honcho_default (172.20.0.1) vivant car ses conteneurs restent (arrêtés, jamais down -v).
#
# Images (code officiel plastic-labs @ commit 0be37c2 = v3.8.0, celui déployé sur la tour) : api/deriver/mcp hébergés
# dans le registre maison 127.0.0.1:5000 (comme backstage) car ghcr.io/plastic-labs/honcho n'a PAS de tag 3.8.0
# (vérifié le 22/12 : ghcr a seulement :latest ; :3.8.0 -> 404). Ce sont les images EN SERVICE poussées telles quelles
# (parité exacte avec la base live), provenance = source officielle sur la tour. database/redis = images
# officielles amont, figées par empreinte. (Rebuild reproductible depuis la source : honcho-mcp-image.nomad.hcl.)
#
# Données en place sur la tour (zéro copie) : volumes Docker honcho_pgdata / honcho_redis-data / honcho_lancedb-data,
# binds /mnt/hdd/vole/honcho/{config.toml,.env,database/init.sql}. Secrets (.env, 2 clés)
# montés en lecture seule, jamais dans le dépôt.
#
# Bascule (à la main par la session) : docker compose stop dans /mnt/hdd/vole/honcho (conteneurs GARDÉS), sauvegarde
# fraîche (pg_dumpall), puis `nomad job run`. JAMAIS les deux ensemble (mêmes données Postgres). Preuve : les 5 tâches
# running, api /health 200 sur 10.77.0.5:8000, config.toml jointe, route modèle joignable, messages comptés (= avant).
# Retour : `nomad job stop honcho` puis `docker compose start` dans /mnt/hdd/vole/honcho.
# Contrainte tour : données + tunnel modèle y sont ; seuls tour/vps/portable_linux ont Docker.

locals {
  # Code officiel plastic-labs/honcho @ 0be37c2 (v3.8.0), registre maison (HTTP, 127.0.0.1:5000, tour).
  img_api     = "127.0.0.1:5000/empire-ia/honcho:0be37c2"
  img_deriver = "127.0.0.1:5000/empire-ia/honcho-deriver:0be37c2"
  img_mcp     = "127.0.0.1:5000/empire-ia/honcho-mcp:0be37c2"

  # renovate: datasource=docker depName=pgvector/pgvector
  img_database = "pgvector/pgvector:pg15@sha256:a5d6858530e7969de86f546e075b1abb7fb875d002a7b3053154576ab7811a1a"
  # renovate: datasource=docker depName=redis
  img_redis = "redis:8.2@sha256:6958cfe3442d4b115602fcba225504639ce0044f8839dd7f0923220ce9acfc15"

  honcho_dir = "/mnt/hdd/vole/honcho"
}

job "honcho" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "honcho" {
    count          = 1
    shutdown_delay = "5s"

    # Données (volumes Docker honcho_*, binds /mnt/hdd/vole/honcho) y sont déjà ; Docker n'existe
    # que sur tour/vps/portable_linux ; retirer la contrainte obligerait à copier les données.
    # contrainte : tour seulement — [F-25.2] placement sur une machine nommée (données + Docker déjà présents sur la tour).
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    network {
      mode = "bridge"
      port "api" {
        static = 8000
        to     = 8000
      }
      port "mcp" {
        static = 3000
        to     = 3000
      }
    }

    service {
      name     = "honcho-api"
      provider = "nomad"
      port     = "api"
      check {
        type     = "http"
        path     = "/health"
        interval = "30s"
        timeout  = "5s"
        check_restart {
          limit = 5
          grace = "120s"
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

    # ---------- services de soutien (backing) ----------
    task "database" {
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
      config {
        image = local.img_database
        args  = ["postgres", "-c", "max_connections=200"]
        mount {
          type     = "bind"
          source   = "${local.honcho_dir}/database/init.sql"
          target   = "/docker-entrypoint-initdb.d/init.sql"
          readonly = true
        }
        mount {
          type   = "volume"
          source = "honcho_pgdata"
          target = "/var/lib/postgresql/data"
        }
      }
      env {
        POSTGRES_DB              = "postgres"
        POSTGRES_USER            = "postgres"
        POSTGRES_PASSWORD        = "postgres"
        POSTGRES_HOST_AUTH_METHOD = "trust"
        PGDATA                   = "/var/lib/postgresql/data/pgdata"
      }
      resources {
        cpu        = 80
        memory     = 64
        memory_max = 768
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
      config {
        image = local.img_redis
        mount {
          type   = "volume"
          source = "honcho_redis-data"
          target = "/data"
        }
      }
      resources {
        cpu        = 80
        memory     = 64
        memory_max = 192
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    # ---------- Honcho ----------
    task "api" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image = local.img_api
        # entrypoint de l'image = ["sh","docker/entrypoint.sh"] : migrations provision_db.py puis fastapi run (0.0.0.0:8000).
        # « ollama » (config.toml [embedding]) résolu vers l'embedder externe réparti 100.64.0.4 (side-car local retiré).
        extra_hosts = ["ollama:100.64.0.4"]
        mount {
          type     = "bind"
          source   = "${local.honcho_dir}/config.toml"
          target   = "/app/config.toml"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "${local.honcho_dir}/.env"
          target   = "/app/.env"
          readonly = true
        }
        mount {
          type   = "volume"
          source = "honcho_lancedb-data"
          target = "/app/lancedb_data"
        }
      }
      # Écart compose (netns partagé) : les noms de service -> localhost. config.toml garde ses valeurs localhost ; ici on
      # ne fait que reproduire l'ACTIVATION du cache que le compose faisait par env (precedence env > .env > toml).
      env {
        CACHE_ENABLED     = "true"
        CACHE_URL         = "redis://localhost:6379/0?suppress=true"
        DB_CONNECTION_URI = "postgresql+psycopg://postgres:postgres@localhost:5432/postgres"
      }
      resources {
        cpu        = 80
        memory     = 320
        memory_max = 768
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "deriver" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image      = local.img_deriver
        entrypoint = ["/app/.venv/bin/python", "-m", "src.deriver"]
        extra_hosts = ["ollama:100.64.0.4"]
        mount {
          type     = "bind"
          source   = "${local.honcho_dir}/config.toml"
          target   = "/app/config.toml"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "${local.honcho_dir}/.env"
          target   = "/app/.env"
          readonly = true
        }
        mount {
          type   = "volume"
          source = "honcho_lancedb-data"
          target = "/app/lancedb_data"
        }
      }
      env {
        CACHE_ENABLED     = "true"
        CACHE_URL         = "redis://localhost:6379/0?suppress=true"
        DB_CONNECTION_URI = "postgresql+psycopg://postgres:postgres@localhost:5432/postgres"
      }
      resources {
        cpu        = 80
        memory     = 256
        memory_max = 512
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "mcp" {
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
      config {
        image = local.img_mcp
        # entrypoint/cmd de l'image = docker-entrypoint.sh / bun src/http.ts (écoute 3000). bun charge /app/.env tout seul.
        extra_hosts = ["ollama:100.64.0.4"]
        mount {
          type     = "bind"
          source   = "${local.honcho_dir}/.env"
          target   = "/app/.env"
          readonly = true
        }
      }
      env {
        HONCHO_API_URL = "http://localhost:8000"
      }
      resources {
        cpu        = 80
        memory     = 64
        memory_max = 192
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
