# Honcho (plastic-labs/honcho, Apache-2.0) en job Nomad (Ocyan 22/12 : StackStorm, Honcho, puis Langfuse passent dans
# Nomad, un à la fois ; images officielles, aucune pièce maison, données en place). Remplace le compose de la tour
# (/mnt/hdd/vole/honcho : docker-compose.yml + docker-compose.override.yml) par UN job Nomad, mêmes services.
#
# UN seul groupe « bridge » : les 6 tâches partagent un même namespace réseau (comme le réseau honcho_default du
# compose), donc se parlent sur 127.0.0.1 (database 5432, redis 6379, ollama 11434, api 8000, mcp 3000). C'est le seul
# écart au compose : là où le compose utilisait les NOMS de service (database/redis/api/ollama), ici 127.0.0.1.
#   - config.toml a déjà [db] CONNECTION_URI = ...@localhost:5432 : gardé tel quel, il marche en netns partagé ;
#   - le compose ACTIVE le cache (CACHE_ENABLED=true vers redis://redis:6379) : rendu par env CACHE_URL vers localhost ;
#   - config.toml [embedding] base_url = http://ollama:11434/v1 : gardé tel quel ; « ollama » résolu vers 127.0.0.1
#     par extra_hosts (api/deriver), donc config.toml n'est PAS modifié ;
#   - config.toml route modèle = http://172.20.0.1:15799/claude (tunnel SSH 0.0.0.0:15799 de la tour) : gardé tel quel,
#     joignable depuis un conteneur bridge Nomad (prouvé le 22/12 : /claude -> 403). Le `docker compose stop` GARDE le
#     réseau honcho_default (172.20.0.1) vivant car ses conteneurs restent (arrêtés, jamais down -v).
#
# Images (code officiel plastic-labs @ commit 0be37c2 = v3.8.0, celui déployé sur la tour) : api/deriver/mcp hébergés
# dans le registre maison 127.0.0.1:5000 (comme backstage) car ghcr.io/plastic-labs/honcho n'a PAS de tag 3.8.0
# (vérifié le 22/12 : ghcr a seulement :latest ; :3.8.0 -> 404). Ce sont les images EN SERVICE poussées telles quelles
# (parité exacte avec la base live), provenance = source officielle sur la tour. database/redis/ollama = images
# officielles amont, figées par empreinte. (Rebuild reproductible depuis la source : honcho-mcp-image.nomad.hcl.)
#
# Données en place sur la tour (zéro copie) : volumes Docker honcho_pgdata / honcho_redis-data / honcho_lancedb-data,
# binds /mnt/hdd/vole/honcho/{config.toml,.env,database/init.sql} et /mnt/hdd/vole/ollama. Secrets (.env, 2 clés)
# montés en lecture seule, jamais dans le dépôt.
#
# Bascule (à la main par la session) : docker compose stop dans /mnt/hdd/vole/honcho (conteneurs GARDÉS), sauvegarde
# fraîche (pg_dumpall), puis `nomad job run`. JAMAIS les deux ensemble (mêmes données Postgres). Preuve : les 6 tâches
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
  # renovate: datasource=docker depName=ollama/ollama
  img_ollama = "ollama/ollama:latest@sha256:d7edb5650ebf7affccf385e66c64dd65c73bb4d49b8d56f9d1250f5873ffcc06"

  honcho_dir = "/mnt/hdd/vole/honcho"
}

job "honcho" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "honcho" {
    count          = 1
    shutdown_delay = "5s"

    # Données (volumes Docker honcho_*, binds /mnt/hdd/vole/honcho et /mnt/hdd/vole/ollama) y sont déjà ; Docker n'existe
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
      # 23/12 : publier Ollama (nomic-embed-text) sur l'hôte. Graphiti (serveur MCP, réseau hôte de la tour) calcule ses
      # vecteurs via l'embedder sur 127.0.0.1:11434 (roles/graphiti_tour, host_vars/tour.yml graphiti_tour_ollama_url_forcee).
      # Sans ce port, Ollama restait enfermé dans le netns bridge du groupe → « Connection error », base Graphiti VIDE
      # (#707/#742). Ollama écoute 0.0.0.0:11434 dans le netns ; Nomad mappe l'hôte 11434 vers lui. Prouvé live.
      port "ollama" {
        static = 11434
        to     = 11434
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
        cpu        = 300
        memory     = 320
        memory_max = 768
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

    task "ollama" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image = local.img_ollama
        mount {
          type   = "bind"
          source = "/mnt/hdd/vole/ollama"
          target = "/root/.ollama"
        }
      }
      env {
        OLLAMA_KEEP_ALIVE  = "30m"
        OLLAMA_NUM_PARALLEL = "1"
      }
      # Embeddings nomic-embed-text : rafales CPU (mesuré pic 1332 MHz) ; pas de cpu_hard_limit -> burste sur le CPU libre
      # comme en compose. Réservation = part garantie pour le bin-pack.
      resources {
        cpu        = 500
        memory     = 768
        memory_max = 1792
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
        extra_hosts = ["ollama:127.0.0.1"]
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
        cpu        = 400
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
        extra_hosts = ["ollama:127.0.0.1"]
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
        cpu        = 200
        memory     = 256
        memory_max = 512
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "mcp" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image = local.img_mcp
        # entrypoint/cmd de l'image = docker-entrypoint.sh / bun src/http.ts (écoute 3000). bun charge /app/.env tout seul.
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
        cpu        = 100
        memory     = 96
        memory_max = 192
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
