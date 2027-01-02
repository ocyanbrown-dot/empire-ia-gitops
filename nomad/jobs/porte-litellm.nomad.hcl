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
# 195 Routeur d'embeddings (Ocyan 28/12) : SECOND groupe « embed-router » de CE job (pas un nouveau module : même LiteLLM,
# même image). Il répartit nomic-embed-text sur un déploiement PAR APPAREIL (portable_linux + portable1-3), met à l'écart
# un appareil en échec (cooldown), sans AUCUN repli vers un autre modèle. Il écoute sur le MAILLAGE 100.64.0.1:4001 (pas
# 127.0.0.1) car Honcho, Graphiti et BERTopic de la TOUR doivent le joindre ; la porte Claude reste en 127.0.0.1:4000,
# intouchée. Sa config n'a aucun secret → en clair ici. Panne d'origine : docs/erreurs_connues/embeddings_nomic.md.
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

    # Un battement manqué du VPS (1 s le 28/12 à 14:00Z, de nouveau le 29/12 à 01:50Z) faisait remplacer l'allocation sur
    # place (#796) : LiteLLM coupé, cache Redis vidé, sonde slo-litellm rouge.
    # L'allocation attend maintenant 10 min le retour du VPS ; aucun remplaçant, le job ne peut tourner que sur le VPS.
    disconnect {
      lost_after = "10m"
      replace    = false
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

      # Réservation au RÉEL mesuré (Prometheus tour, 3 jours) : pic 384 MHz, p95 44 MHz. 600 = pic + ~55 % de marge,
      # plafond dur (cpu_hard_limit) donc jamais dépassé mais jamais bridée sous son pic réel. Rend 400 MHz de la
      # tranche Nomad du VPS (2200 MHz) pour que les canaris du VPS (deepeval) trouvent leur place. Mémoire inchangée.
      resources {
        cpu        = 600
        memory     = 1024
        memory_max = 1536
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }

  # ── 195 : routeur d'embeddings sur le maillage (voir l'en-tête). Même LiteLLM, autre écoute. ──────────────────────────
  group "embed-router" {
    count = 1

    # contrainte : VPS (plafond 55 %, F-18). L'écoute sur 100.64.0.1 (maillage) le rend joignable de la tour ET du VPS.
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    # Un battement manqué du VPS (1 s le 28/12 à 14:00Z, de nouveau le 29/12 à 01:50Z) faisait remplacer l'allocation sur
    # place (#796) : le routeur d'embeddings était coupé aussi.
    # L'allocation attend maintenant 10 min le retour du VPS ; aucun remplaçant, le job ne peut tourner que sur le VPS.
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    network {
      mode = "host"
      port "embed" {
        static = 4001
      }
    }

    service {
      name     = "porte-embeddings"
      provider = "nomad"
      port     = "embed"
      address  = "100.64.0.1"
      task     = "embed-router"

      check {
        type     = "http"
        path     = "/health/liveliness"
        interval = "30s"
        timeout  = "10s"

        check_restart {
          limit = 3
          grace = "180s"
        }
      }
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "embed-router" {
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
        image          = "ghcr.io/berriai/litellm:${local.litellm_image}"
        cpu_hard_limit = true
        network_mode   = "host"
        args           = ["--config", "/local/config.yaml", "--host", "100.64.0.1", "--port", "4001"]

        healthchecks {
          disable = true
        }
      }

      # Config SANS SECRET (dépôt public OK). Un déploiement par appareil, MÊME model_name → répartition LiteLLM native.
      # num_retries reste DANS le groupe nomic-embed-text (reprise sur un autre appareil, jamais un autre modèle).
      # drop_params : Honcho envoie dimensions=768, qu'ollama ne connaît pas → on l'ignore au lieu d'un 400.
      # Délai + reprises + mise à l'écart (28/12, mesuré + panne #4 VÉCUE ; voir docs/erreurs_connues/embeddings_nomic.md).
      # Un embed SEUL fait ~2,5 s partout ; un gros LOT de réconciliation (~98 textes, Honcho) est embé en UNE requête,
      # séquentiellement (OLLAMA_NUM_PARALLEL=1). Le moteur CAPABLE (portable_linux, 100.64.0.3, 16 Gio) finit un gros lot
      # (~2,4 s à froid, isolé), mais sous rafale (plusieurs lots en file) ça dépasse 10 s → panne #4 : un délai de 10 s est
      # TROP COURT, le lot légitime échoue en litellm.Timeout 408 sur TOUS les moteurs, et la réconciliation de Honcho ne
      # se résorbe jamais (failed > 0 bloqué). CORRECTIF panne #4 : le moteur CAPABLE a un délai dimensionné sur un vrai gros
      # lot = 120 s (= request_timeout), pour qu'une reprise finisse dessus. Les ÉTRIQUÉS (2,6-3,3 Gio, .4/.5/.6) gardent
      # 10 s : ils ne finissent DE TOUTE FAÇON jamais un gros lot, donc on les écarte vite et le lot retombe via
      # num_retries:6 sur le capable. L'eject d'un moteur MORT est assuré par allowed_fails:1 + cooldown_time 180 s, PAS par
      # un délai minuscule. Rançon acceptée : un embed seul qui tombe sur un capable GELÉ attend jusqu'à 120 s avant l'eject
      # — borné par la sonde « vrai vecteur » + check_restart (panne #1) qui relance un moteur figé, et par allowed_fails:1.
      # Aucun repli vers un autre modèle.
      # weight (28/12, mesuré) : un gros lot (~98) fait ~2,4 s sur le capable mais ÉTRANGLE un étriqué (>60 s) ; simple-shuffle
      # pur tape des étriqués à répétition et épuise les reprises. On PRÉFÈRE donc le capable (poids 8 contre 1) SANS
      # l'épingler : les étriqués restent dans le groupe (bons pour un embed seul ~2,5 s et comme repli), et si le capable
      # dort (ses sondes tombent → écarté), les embed seuls retombent sur les étriqués. On répartit, personne n'est épinglé.
      template {
        destination = "local/config.yaml"
        change_mode = "restart"
        data        = <<YAML
model_list:
  - model_name: nomic-embed-text
    litellm_params:
      model: openai/nomic-embed-text
      api_base: http://100.64.0.3:11435/v1
      api_key: "aucune-cle-embed"
      timeout: 120
      weight: 8
  - model_name: nomic-embed-text
    litellm_params:
      model: openai/nomic-embed-text
      api_base: http://100.64.0.4:11435/v1
      api_key: "aucune-cle-embed"
      timeout: 10
      weight: 1
  - model_name: nomic-embed-text
    litellm_params:
      model: openai/nomic-embed-text
      api_base: http://100.64.0.5:11435/v1
      api_key: "aucune-cle-embed"
      timeout: 10
      weight: 1
  - model_name: nomic-embed-text
    litellm_params:
      model: openai/nomic-embed-text
      api_base: http://100.64.0.6:11435/v1
      api_key: "aucune-cle-embed"
      timeout: 10
      weight: 1
router_settings:
  routing_strategy: simple-shuffle
  num_retries: 6
  cooldown_time: 180
  allowed_fails: 1
litellm_settings:
  request_timeout: 120
  drop_params: true
general_settings:
  disable_spend_logs: true
  dangerously_permit_weak_or_unset_master_key: true
YAML
      }

      # Routeur léger : il ne calcule aucun embedding, il relaie vers les embedders des appareils. Taillé pour tenir dans
      # la marge libre du VPS (plafond 55 %, F-18) SANS évincer gatus/ntfy ni les canaris. memory_max = coussin au boot.
      resources {
        cpu        = 200
        memory     = 640
        memory_max = 896
      }

      logs {
        max_files     = 2
        max_file_size = 10
      }
    }
  }
}
