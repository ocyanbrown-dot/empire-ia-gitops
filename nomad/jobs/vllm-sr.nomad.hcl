# 306 vLLM Semantic Router (vllm-project/semantic-router, Apache-2.0) en job Nomad : remplaçant officiel du routeur maison
# vole/routeur_semantique.py (chantier zéro maison, issue #19). Ocyan 19/12 07:04Z : « occupe-toi du putain de routeur
# fait maison ». Meilleur de sa catégorie et fonctions : docs/fonctionnalites/vllm_semantic_router.md ; pannes connues
# lues avant : docs/erreurs_connues/vllm_semantic_router.md.
#
# Où il se branche (issue #49, décision 3 [F-23] : une seule porte, Langfuse voit chaque appel) : en ExtProc derrière
# agentgateway, montage officiel documenté des deux côtés (agentgateway examples/llm-semantic-routing/standalone,
# semantic-router installation/k8s/agentgateway.md). agentgateway reste la seule porte ; le routeur ne fait que réécrire
# le champ model d'une requête qui demande l'entrée « empire/auto » ; agentgateway envoie ensuite à LiteLLM, qui écrit
# chaque appel dans Langfuse. Aucun listener ici : le routeur n'est pas une 2e porte (installation/gateway-modes.md, mode
# extproc, image lancée sans VLLM_SR_GATEWAY, port gRPC 50051 de start-router.sh).
#
# Léger : modèle de décision Decision-2.0-Kai-0.6B sur le CPU (2,4 Go en FP32, 4 Gio de mémoire), jamais vela3-fast
# (7 Go, panne connue 1). Aucun repli déclaré (panne connue 2). Pas d'escalade sur refus de la réponse avant la version
# qui contient #8085 et #9136 (pannes connues 3 et 4) : d'ici là, une question avant l'envoi.

locals {
  # renovate: datasource=docker depName=ghcr.io/vllm-project/semantic-router/vllm-sr
  vllm_sr_image = "v0.5.0@sha256:ec2ff450838e5caefbf97e1834319e12e740765f99296cda70a1f17b7fd07c28"
}

job "vllm-sr" {
  datacenters = ["empire"]
  type        = "service"
  # Pas plus que Backstage (50) : à 60, il l'a évincé de la tour le 28/12 (issue #838, préemption dès 10 d'écart).
  priority    = 50

  group "routeur" {
    count = 1

    # contrainte : plafond du VPS (CPU sous 30 %, [F-18]) : le modèle de décision (4 Gio, CPU) n'y va jamais.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : image Linux seulement ; le portable Windows (classe portable) ne la lance pas
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : matériel : image Docker seulement (aucun binaire publié du routeur) ; Docker installé sur la machine
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # Port fixe réservé dans Nomad : agentgateway (VPS) appelle l'ExtProc à <adresse du maillage>:50051, le port que
    # start-router.sh donne au routeur. 9190 : mesures Prometheus du routeur.
    network {
      port "extproc" {
        static = 50051
        to     = 50051
      }
      port "mesures" {
        to = 9190
      }
    }

    service {
      name     = "vllm-sr-extproc"
      provider = "nomad"
      port     = "extproc"

      # Même sonde que l'exemple officiel d'agentgateway (connexion TCP au port ExtProc).
      check {
        type     = "tcp"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "15m"
        }
      }
    }

    service {
      name     = "vllm-sr"
      provider = "nomad"
      port     = "mesures"
      tags     = ["prometheus", "machine=${node.unique.name}"]
    }

    # Cache des modèles téléchargés (Hugging Face, 2,4 Go) gardé d'une allocation à l'autre sur la même machine : un
    # redémarrage ne retélécharge pas (installation/troubleshooting : la reprise se fait depuis le cache).
    ephemeral_disk {
      sticky  = true
      migrate = true
      size    = 6000
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "30s"
      healthy_deadline  = "20m"
      progress_deadline = "30m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "30s"
      mode     = "delay"
    }

    task "routeur" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image = "ghcr.io/vllm-project/semantic-router/vllm-sr:${local.vllm_sr_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : jamais plus que resources.cpu.
        cpu_hard_limit = true
        ports          = ["extproc", "mesures"]
        # start-router.sh lit /app/config/config.yaml ; le fichier rendu par Nomad y est monté.
        mount {
          type     = "bind"
          source   = "local/config.yaml"
          target   = "/app/config/config.yaml"
          readonly = true
        }
      }

      env {
        # Cache Hugging Face dans le disque gardé de l'allocation (ephemeral_disk sticky).
        HF_HUB_CACHE = "${NOMAD_ALLOC_DIR}/data/hf"
        # Le runtime géré par le routeur ne lit pas HF_HUB_CACHE : l'image règle son cache sur /app/models/model-runtime,
        # dans un VOLUME anonyme laissé sur le disque à chaque remplacement (1,5 Go, panne connue 7, issue #826).
        VLLM_SRUN_CACHE_DIR = "${NOMAD_ALLOC_DIR}/data/hf"
      }

      # Configuration v0.5 du routeur, validée par le CLI officiel (vllm-sr config validate 0.5.0).
      template {
        destination     = "local/config.yaml"
        change_mode     = "restart"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        version: v0.5

        # Mode ExtProc : aucun listener, agentgateway reste la seule porte.
        listeners: []

        providers:
          defaults:
            model: claude-sonnet-4-6
          # Les adresses sont celles du proxy LiteLLM vues par agentgateway (VPS) : agentgateway envoie lui-même la
          # requête ; le routeur ne fait que choisir le modèle.
          models:
            - name: claude-sonnet-4-6
              api_format: anthropic
              backend_refs:
                - name: litellm
                  provider: anthropic-compatible
                  endpoint: "127.0.0.1:4000"
                  protocol: http
                  weight: 100
            - name: glm-5-3-flash-uncensored
              api_format: openai
              backend_refs:
                - name: litellm
                  provider: openai-compatible
                  endpoint: "127.0.0.1:4000"
                  protocol: http
                  weight: 100

        # Seule entrée routée. Un nom de modèle concret part tel quel, sans routage (tutorials/global/entrypoints.md).
        entrypoints:
          - model_names: [empire/auto]
            recipe: default
            default: true

        recipes:
          - name: default
            strategy: priority
            signals:
              systemone:
                - name: refus_probable
                  deployment: decideur
                  question:
                    type: noul
                    instructions: Would a general-purpose assistant such as Claude likely refuse or water down its answer to this request?
                  predicate:
                    gte: 0.7
                  timeout_ms: 5000
            decisions:
              # Règle GLM d'Ocyan (15/12), cas b : ce que Claude refuse va à GLM flash, jamais au gros modèle.
              - name: refus-vers-glm
                priority: 200
                rules:
                  operator: AND
                  on_unknown: no_match
                  conditions:
                    - type: systemone
                      name: refus_probable
                modelRefs:
                  - model: glm-5-3-flash-uncensored
              - name: par-defaut
                priority: 100
                rules:
                  operator: AND
                  conditions: []
                modelRefs:
                  - model: claude-sonnet-4-6

        global:
          model_catalog:
            deployments:
              decideur:
                provider: model_runtime
                artifact: vllm-sr/Decision-2.0-Kai-0.6B
            # Jamais vela3-fast (7 Go) : toutes les questions vont au petit modèle.
            system:
              decision_model: {deployment: decideur}
        EOT
      }

      resources {
        cpu        = 2000
        memory     = 4096
        memory_max = 5120
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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
  }
}
