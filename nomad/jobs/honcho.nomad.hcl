# Honcho (plastic-labs/honcho, Apache-2.0) en job Nomad. DÉCLOUÉ DE LA TOUR vers portable_linux le 24/12 (mandat
# Ocyan « déclouer la tour » / hive rebalancing : la tour, classe calcul, est saturée ; portable_linux est son jumeau
# calcul, toujours allumé, vide — mémoire libre ~18 Go, disque ~1 To, drivers docker+exec+raw_exec le 24/12). Honcho
# est la mémoire long terme de Hermes : brève coupure tolérée, pas de temps réel.
#
# UN seul groupe « bridge » : les 5 tâches partagent un même namespace réseau (comme le réseau honcho_default du
# compose d'origine), donc se parlent sur 127.0.0.1 (database 5432, redis 6379, api 8000, mcp 3000).
#
# TROIS écarts à l'ancien job de la tour, imposés par le changement de machine (documentés, aucune preuve maquillée) :
#   1) EMBEDDINGS — l'ancien job embarquait sa propre tâche « ollama » et publiait 11434 sur l'hôte pour Graphiti.
#      portable_linux fait déjà tourner l'embedder partagé du cluster : le job SYSTÈME ollama-embed
#      (nomad/jobs/ollama-embed.nomad.hcl) écoute 100.64.0.3:11434 (meta.maillage_ip), MÊME modèle nomic-embed-text
#      (768 dims, vecteurs compatibles). On SUPPRIME donc la tâche ollama de Honcho (moins de CPU/mémoire, aucun
#      conflit de port static 11434 avec ollama-embed) et on route l'embedding de config.toml
#      (base_url = http://ollama:11434/v1) vers l'embedder du nœud par extra_hosts ollama:100.64.0.3. Graphiti n'est
#      PAS touché : il consomme l'ollama-embed d'un portable (graphiti_tour_ollama_url_forcee), jamais celui de Honcho.
#   2) ROUTE MODÈLE (deriver) — config.toml pointe la route modèle sur http://172.20.0.1:15799/claude (passerelle SSH
#      0.0.0.0:15799 DE LA TOUR, atteinte par le gateway bridge 172.20.0.1 quand on est sur la tour). Depuis
#      portable_linux, 172.20.0.1 est le gateway bridge LOCAL du portable (rien sur 15799). Le runbook réécrit cette
#      ligne de config.toml en http://100.64.0.2:15799/claude (IP de maillage de la tour ; la passerelle écoute en
#      0.0.0.0, joignable depuis le maillage ; preuve attendue : /claude -> 403).
#   3) DONNÉES — l'ancien job montait le volume docker honcho_pgdata (données en place sur la tour). Ici database monte
#      le volume hôte dynamique honcho-postgres (nomad/volumes/honcho-postgres.volume.hcl, épinglé portable_linux),
#      restauré depuis le pg_dump custom (runbook, pg_restore) et vérifié à l'identité (même nombre de lignes).
#
# Images code officiel plastic-labs @ 0be37c2 (v3.8.0, EN SERVICE) dans le registre maison 127.0.0.1:5000 de la TOUR.
# JOIGNABILITÉ DU REGISTRE DEPUIS LA CIBLE (résolu par PRÉ-CHARGE, pas de ruelle) : le registre HTTP 127.0.0.1:5000
# n'existe que sur la tour et le daemon docker de portable_linux ne doit pas être reconfiguré (insecure-registries +
# redémarrage = risque pour les autres jobs du nœud). Le runbook fait donc `docker save` des 3 images sur la tour vers
# un tar sur le partage NFS ~/travail, puis `docker load` sur portable_linux. Les tags restent 127.0.0.1:5000/... ; le
# pilote docker de Nomad ne tire PAS une image déjà présente localement (force_pull défaut=false), donc aucun contact
# registre à l'exécution. database/redis = images amont officielles (Docker Hub), tirées normalement par le nœud.
# (Rebuild reproductible des 3 images depuis la source : honcho-mcp-image.nomad.hcl.)
#
# config.toml / .env / database/init.sql : copiés par le runbook dans /opt/honcho sur portable_linux (secrets .env en
# lecture seule, jamais dans le dépôt). lancedb et le cache redis repartent vides (données dérivées, reconstruites) ;
# la source de vérité est PostgreSQL, couvert par le pg_dump.

locals {
  # Code officiel plastic-labs/honcho @ 0be37c2 (v3.8.0), registre maison de la tour, PRÉ-CHARGÉ sur portable_linux.
  img_api     = "127.0.0.1:5000/empire-ia/honcho:0be37c2"
  img_deriver = "127.0.0.1:5000/empire-ia/honcho-deriver:0be37c2"
  img_mcp     = "127.0.0.1:5000/empire-ia/honcho-mcp:0be37c2"

  # renovate: datasource=docker depName=pgvector/pgvector
  img_database = "pgvector/pgvector:pg15@sha256:a5d6858530e7969de86f546e075b1abb7fb875d002a7b3053154576ab7811a1a"
  # renovate: datasource=docker depName=redis
  img_redis = "redis:8.2@sha256:6958cfe3442d4b115602fcba225504639ce0044f8839dd7f0923220ce9acfc15"

  # Dossier des binds de config sur la TOUR (config.toml / .env / database/init.sql), inchangé depuis l'origine.
  honcho_dir = "/mnt/hdd/vole/honcho"

  # Embedder partagé (job système ollama-embed) : portable1 (100.64.0.4), MÊME modèle nomic-embed-text prouvé.
  # Choisi 24/12 car son alloc ollama-embed est stable (>1 h) et le nœud a de la marge ; portable_linux (100.64.0.3)
  # écarté (EliteBook, « serve » sort en code 1 + il dort). Saut réseau de maillage toléré pour un service mémoire.
  # Repointable sur un autre nœud ollama-embed au besoin (changer la seule valeur ci-dessous).
  ollama_noeud = "100.64.0.4"
}

job "honcho" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "honcho" {
    count          = 1
    shutdown_delay = "5s"

    # DÉCLOUAGE PARTIEL (24/12, appliqué en live) : Honcho RESTE sur la TOUR — ses données postgres y sont (volume
    # docker honcho_pgdata) — mais sa tâche « ollama » (llama-server, gros consommateur CPU/burst de la tour) est
    # RETIRÉE et les embeddings de config.toml (base_url http://ollama:11434/v1) sont routés par extra_hosts vers
    # l'embedder partagé du cluster (job système ollama-embed) sur portable1 (100.64.0.4). Même modèle nomic-embed-text
    # (768 dims, vecteurs compatibles). Le déménagement COMPLET des données vers un portable toujours allumé
    # (pg_dump + parité de lignes, ancien arrêté jamais supprimé) reste un chantier à part. Rollback de CE pas :
    # réintroduire la tâche ollama (spec sauvegardée ~/travail/relais/honcho-LIVE-avant-declouage.json) ou
    # `nomad job revert honcho 1`.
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
        # Données PostgreSQL : volume docker nommé honcho_pgdata, sur la TOUR (inchangé depuis l'origine).
        # PGDATA = sous-dossier pgdata (voir env plus bas).
        mount {
          type   = "volume"
          source = "honcho_pgdata"
          target = "/var/lib/postgresql/data"
        }
      }
      env {
        POSTGRES_DB               = "postgres"
        POSTGRES_USER             = "postgres"
        POSTGRES_PASSWORD         = "postgres"
        POSTGRES_HOST_AUTH_METHOD = "trust"
        PGDATA                    = "/var/lib/postgresql/data/pgdata"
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
        # Cache (données dérivées) : volume docker nommé, recréé vide sur portable_linux. Rien à migrer.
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
        # config.toml garde embedding base_url = http://ollama:11434/v1 ; « ollama » est routé vers l'embedder du nœud
        # (job système ollama-embed, 100.64.0.3:11434) par extra_hosts — config.toml n'est PAS modifié pour l'embedding.
        extra_hosts = ["ollama:${local.ollama_noeud}"]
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
      # Écart compose (netns partagé) : les noms de service -> localhost. Reproduit l'ACTIVATION du cache par env.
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
        image       = local.img_deriver
        entrypoint  = ["/app/.venv/bin/python", "-m", "src.deriver"]
        extra_hosts = ["ollama:${local.ollama_noeud}"]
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
        # entrypoint/cmd de l'image = docker-entrypoint.sh / bun src/http.ts (écoute 3000). bun charge /app/.env seul.
        # extra_hosts ollama:<embedder> : mcp n'appelle pas l'embedder (il parle à l'API honcho), mais on garde la même
        # résolution « ollama » que les autres tâches pour une parité totale et un repointage en un seul endroit.
        extra_hosts = ["ollama:${local.ollama_noeud}"]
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
