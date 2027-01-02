# Module 286 RedisVL SemanticCache : le Redis À SOI qui sert de cache par le sens. Redis 8 embarque le moteur de
# recherche (RediSearch, FT.*) dont RedisVL a besoin pour l'index vectoriel — vérifié en direct (MODULE LIST -> search
# redisearch.so). RedisVL (bibliothèque, module 286) écrit et interroge ici ; la sonde canari-redisvl le prouve.
#
# CACHE ÉPHÉMÈRE, PAS DE DONNÉE PERSISTANTE (donc hors du tabou DONNÉES/SAUVEGARDES) : aucun volume monté, --save ""
# (pas d'instantané RDB) et --appendonly no (pas de journal AOF). Un redémarrage repart d'un cache vide qui se remplit
# seul ; rien à sauvegarder. --maxmemory 128mb + --maxmemory-policy allkeys-lru : un cache borné qui évince le plus
# vieux, jamais une base qui grossit sans fin.
#
# Écoute sur l'adresse de MAILLAGE de la tour (${meta.maillage_ip} = 100.64.0.2) et sur 127.0.0.1, JAMAIS 0.0.0.0 (même
# doctrine qu'ollama-embed : pas d'exposition sur le LAN domestique). --protected-mode no : sur le maillage privé
# (WireGuard/Tailscale) la frontière de confiance est le maillage, comme la porte d'embeddings sans auth. Les clients du
# maillage (la sonde, et demain tout appelant qui veut couper ses appels de modèle) joignent redis://100.64.0.2:6399.
#
# Sur la tour : c'est là qu'est la sonde (venv redisvl) et l'adresse fixe du domicile. Redis est léger (mémoire bornée,
# CPU minime) ; il ne pèse pas comme un embedder. Soumis seul par le play « Jobs Nomad » (toutes les 30 min).
locals {
  # renovate: datasource=docker depName=redis
  redis_image = "8.12.2@sha256:1a83f8503a70bf0197c8a1dbf96a12ade5954714e9170955cc6e9159431b7a71"
}

job "redis-cache" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  # contrainte : Linux (image redis).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  group "cache" {
    count = 1

    # contrainte : la tour (domicile des adresses fixes et de la sonde redisvl ; le VPS est plafonné, F-18).
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port d'étiquette Nomad réservé sur la tour. mode host : redis lie lui-même ${meta.maillage_ip} et 127.0.0.1 via
    # --bind (jamais 0.0.0.0). 6399 (6379 laissé libre pour un éventuel Redis standard ; vérifié libre en direct).
    network {
      mode = "host"
      port "redis" {
        static = 6399
      }
    }

    restart {
      attempts = 3
      interval = "10m"
      delay    = "15s"
      mode     = "fail"
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "10s"
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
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
      driver         = "docker"
      kill_timeout   = "20s"
      shutdown_delay = "5s"

      config {
        image        = "redis:${local.redis_image}"
        network_mode = "host"
        args = [
          "--bind", "${meta.maillage_ip}", "127.0.0.1",
          "--port", "6399",
          "--save", "",
          "--appendonly", "no",
          "--protected-mode", "no",
          "--maxmemory", "128mb",
          "--maxmemory-policy", "allkeys-lru",
        ]
      }

      resources {
        cpu        = 100
        memory     = 256
        memory_max = 384
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }

      # Enregistré sur le maillage de la tour, à son port. Santé = Redis répond sur le port (check TCP) ; la PREUVE que
      # le cache par le sens fonctionne (store/HIT/MISS) reste la sonde canari-redisvl, lancée de la tour.
      service {
        name     = "redis-cache"
        provider = "nomad"
        address  = "${meta.maillage_ip}"
        port     = "redis"

        check {
          name     = "redis-ecoute"
          type     = "tcp"
          interval = "30s"
          timeout  = "5s"

          check_restart {
            limit = 3
            grace = "60s"
          }
        }
      }
    }
  }
}
