# 23 et 52 Porte LiteLLM (BerriAI/litellm, passage obligé de chaque appel Claude du VPS, issue #49) et son cache exact Redis,
# en job Nomad. Ocyan 20/12 : « TOUT doit être un job nomad… donc tout ce qui ne l'est pas, ça dégage et ça reprend depuis
# nomad » (docs/NOMAD_PARTOUT.md, lot C). Mêmes images, mêmes adresses et mêmes réglages que l'ancien compose « passage »
# du rôle passage_litellm : proxy sur 127.0.0.1:4000, Redis sur 127.0.0.1:6390.
#
# vps : Claude Code et Hermes du VPS appellent 127.0.0.1:4000 ; la porte joint agentgateway (127.0.0.1:5798) et le tunnel
#       Langfuse (127.0.0.1:13100) de la même machine. Elle ne peut pas tourner ailleurs sans changer ces adresses.
#
# Réglages et secrets : variable Nomad nomad/jobs/porte-litellm, posée par le rôle passage_litellm depuis les fichiers 0600
# du VPS (config_yaml, LITELLM_MASTER_KEY, REDIS_PASSWORD, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY), jamais dans Git.
#
# Bascule : tant que cette variable n'existe pas, les gabarits retiennent les deux tâches (rien ne démarre, l'ancien compose
# sert toujours, aucun port n'est disputé). Le rôle arrête l'ancien compose, pose la variable, et le job démarre. S'il ne
# sert pas, le rôle arrête le job, retire la variable et redémarre l'ancien compose (roles/passage_litellm/tasks/bascule.yml
# et retour.yml). Pannes connues : docs/erreurs_connues/passage_litellm.md, lignes 18 à 23.

locals {
  # renovate: datasource=docker depName=ghcr.io/berriai/litellm
  litellm_image = "v1.114.0@sha256:083269b7619034e75be8fbbd04aa05abadcdd509cc48b786338bd81bf5754ab4"
  # renovate: datasource=docker depName=redis
  redis_image = "8.12-alpine@sha256:7c001f908c1ff6b7cb87fabf75dce17abea4de0f4a4a1e26d94a43a7c2a4ddb2"
}

job "porte-litellm" {
  datacenters = ["empire"]
  type        = "service"
  # Chaque appel de modèle du VPS passe ici : la porte est placée avant les autres jobs du VPS.
  priority = 80

  group "porte" {
    count = 1

    # contrainte : adresses du VPS seulement : 127.0.0.1:4000 lu par Claude Code et Hermes, agentgateway et tunnel Langfuse
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    # Ports fixes réservés dans Nomad, écoutés sur le bouclage seulement.
    network {
      port "proxy" {
        static = 4000
      }
      port "redis" {
        static = 6390
      }
    }

    service {
      name     = "porte-litellm"
      provider = "nomad"
      port     = "proxy"
      address  = "127.0.0.1"
      task     = "porte-litellm"

      # Même sonde que l'ancien compose. grace : démarrage lent avec un demi-cœur sur un VPS chargé (180 s mesurées).
      check {
        type     = "http"
        path     = "/health/liveliness"
        interval = "30s"
        timeout  = "10s"

        check_restart {
          limit = 3
          grace = "300s"
        }
      }
    }

    # Une seule copie (ports fixes) ; une version qui ne devient pas saine est remplacée par la précédente.
    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    # Une porte malade ne mange pas le CPU du VPS en redémarrant sans fin : 5 essais par 30 min.
    restart {
      attempts = 5
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    # Cache exact des réponses : lancé avant le proxy (prestart, sidecar), comme depends_on dans l'ancien compose.
    # En mémoire seulement (aucune écriture disque), comme avant : il repart vide à chaque démarrage.
    task "porte-redis" {
      driver = "docker"

      lifecycle {
        hook    = "prestart"
        sidecar = true
      }

      config {
        image          = "redis:${local.redis_image}"
        cpu_hard_limit = true
        network_mode   = "host"
        command        = "sh"
        args = ["-c",
          "exec redis-server --bind 127.0.0.1 --port 6390 --requirepass \"$REDIS_PASSWORD\" --maxmemory 256mb --maxmemory-policy allkeys-lru --save '' --appendonly no"
        ]
      }

      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/porte-litellm" }}REDIS_PASSWORD={{ .REDIS_PASSWORD }}{{ end }}
        EOT
        destination = "secrets/redis.env"
        env         = true
        change_mode = "restart"
      }

      # Un dixième de cœur : le VPS a 1400 MHz libres sous son plafond de 55 % (lu dans Nomad le 21/12 à 15 h 20 ET), dont
      # 1000 pour le proxy.
      resources {
        cpu        = 200
        memory     = 256
        memory_max = 320
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }

      # Route naturelle (FOCUS point 3, issue #635) : jeton signé par Nomad et variables standard des SDK, comme
      # chaque tâche (Redis n'appelle aucun modèle ; le bloc est le même partout).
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
    }

    task "porte-litellm" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image          = "ghcr.io/berriai/litellm:${local.litellm_image}"
        cpu_hard_limit = true
        network_mode   = "host"
        args           = ["--config", "/local/config.yaml", "--host", "127.0.0.1", "--port", "4000"]

        # La santé est celle du bloc service (hashicorp/nomad #14068).
        healthchecks {
          disable = true
        }
      }

      env {
        REDIS_HOST    = "127.0.0.1"
        REDIS_PORT    = "6390"
        LANGFUSE_HOST = "http://127.0.0.1:13100"
      }

      # config.yaml rendu par le rôle (templates/config.yaml.j2), sans secret.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/porte-litellm" }}{{ .config_yaml }}{{ end }}
        EOT
        destination = "local/config.yaml"
        change_mode = "restart"
      }

      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/porte-litellm" }}LITELLM_MASTER_KEY={{ .LITELLM_MASTER_KEY }}
        REDIS_PASSWORD={{ .REDIS_PASSWORD }}
        LANGFUSE_PUBLIC_KEY={{ .LANGFUSE_PUBLIC_KEY }}
        LANGFUSE_SECRET_KEY={{ .LANGFUSE_SECRET_KEY }}{{ end }}
        EOT
        destination = "secrets/porte.env"
        env         = true
        change_mode = "restart"
      }

      # Pas de bloc « route naturelle » ici, exprès : cette tâche EST la porte. LiteLLM lit ANTHROPIC_BASE_URL et
      # ANTHROPIC_AUTH_TOKEN dans son environnement (litellm/llms/anthropic/common_utils.py, v1.114.0) : ce bloc enverrait
      # chaque appel Claude à la passerelle avec le jeton de Nomad, au lieu de l'abonnement de l'appelant vers Anthropic
      # (docs/erreurs_connues/passage_litellm.md, ligne 18 ; tests/test_route_naturelle.py, PORTES).

      # Mêmes bornes que l'ancien compose : un demi-cœur (1000 des 4000 MHz, 2 cœurs) et 1,5 Go au plus.
      resources {
        cpu        = 1000
        memory     = 1024
        memory_max = 1536
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }
}
