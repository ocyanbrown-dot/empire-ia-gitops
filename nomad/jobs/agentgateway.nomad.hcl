# 169 Passerelle agentgateway (agentgateway/agentgateway v1.8.1), porte LLM unique du VPS devant GLM (fournisseur ghost
# 127.0.0.1:5799), EN JOB NOMAD — NOMAD_PARTOUT (Ocyan 20/12 : « TOUT doit être un job nomad ; tout ce qui ne l'est pas,
# ça dégage et ça reprend depuis nomad », en-tête de porte-litellm.nomad.hcl). Remplace le service systemd --user
# agentgateway.service (aujourd'hui géré par le rôle bascule_glm, ADR 0009). Mêmes adresses, même configuration, même
# base de budgets (data.db) que le service systemd : 127.0.0.1 pour la porte 5798, l'admin 15000, les mesures 15020 et
# la sonde de disponibilité 15021 ; amont GLM sur 127.0.0.1:5799 ; traçage OTLP vers le tunnel Langfuse 127.0.0.1:3100.
#
# EN SERVICE : count = 1, une allocation placée sur le VPS sert la porte 5798 — elle a REMPLACÉ le service systemd
# --user agentgateway (arrêté lors de la bascule témoignée du 01/01, NOMAD_PARTOUT). La config et les secrets viennent
# de la variable Nomad nomad/jobs/agentgateway (posée sur le VPS depuis les fichiers 0600, jamais dans Git) ; la
# contrainte node.unique.name épingle l'alloc au VPS. (Dormance éventuelle = count = 0 ; JAMAIS une contrainte sur un
# meta absent, qui laisserait une évaluation bloquée permanente et une alloc « queued » que le SLO nomad-placement,
# slo/nomad.yaml, compterait 24 h/24 — un meta n'est pas dans la classe calculée du nœud.) RETOUR si l'alloc flanche :
# relancer le service systemd agentgateway et repasser count = 0 ; la base de budgets data.db est au même chemin, donc
# elle continue sans perte. Un essai à blanc (image sur d'autres ports, copie de data.db) a validé le démarrage AVANT
# la bascule.
#
# [zéro-perte] data.db = le REGISTRE DES BUDGETS par appelant (quota tokens consommés, ADR 0012). Monté depuis le
# dossier hôte EXISTANT du service systemd : mêmes octets, jamais copié ni effacé par ce job.
#
# vps : la porte joint Ghost (127.0.0.1:5799) et le tunnel Langfuse OTLP (127.0.0.1:3100) de la même machine ; elle ne
#       peut pas tourner ailleurs sans changer ces adresses.

locals {
  # renovate: datasource=docker depName=ghcr.io/agentgateway/agentgateway
  agentgateway_image = "v1.8.1@sha256:d6298255637ec9712b02287d7eb097dc419dd2093b0946567714b51838b9b695"
}

job "agentgateway" {
  datacenters = ["empire"]
  type        = "service"
  # Chaque appel GLM du VPS passe ici : la porte est placée avant les autres jobs du VPS (comme porte-litellm = 80).
  priority = 82

  group "passerelle" {
    # EN SERVICE : une copie sert la porte 5798 sur le VPS (a remplacé le service systemd). Dormance éventuelle =
    # count = 0 ; JAMAIS une contrainte sur un meta (voir l'en-tête : elle salirait le SLO nomad-placement).
    count = 1

    # contrainte : VPS seulement (adresses locales 5798/5799/3100 et base de budgets sur le VPS) ; attribut du nœud, dans la classe calculée, donc au réveil (count = 1) le job se place droit sur le VPS, sans éval bloquée.
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    # Un battement manqué du VPS ne doit pas remplacer l'allocation sur place (base de budgets) : attendre le retour du
    # VPS 10 min, aucun remplaçant (le job ne peut tourner que sur le VPS).
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    # Ports fixes, écoutés sur le bouclage par la configuration d'agentgateway.
    network {
      mode = "host"
      port "porte" {
        static = 5798
      }
      port "admin" {
        static = 15000
      }
      port "stats" {
        static = 15020
      }
      port "readiness" {
        static = 15021
      }
    }

    service {
      name     = "agentgateway"
      provider = "nomad"
      port     = "porte"
      address  = "127.0.0.1"
      task     = "agentgateway"

      # La disponibilité est servie par agentgateway sur readinessAddr (15021). Le vrai résultat métier (un appel GLM
      # flash réussi) reste prouvé par la sonde Gatus transaction-glm (module 169, slo/agentgateway.yaml).
      check {
        type     = "tcp"
        port     = "readiness"
        interval = "30s"
        timeout  = "10s"

        check_restart {
          limit = 3
          grace = "120s"
        }
      }
    }

    # Une seule copie (ports fixes) ; une version qui ne devient pas saine est remplacée par la précédente.
    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
    }

    # Une porte malade ne mange pas le CPU du VPS en redémarrant sans fin : 5 essais par 30 min.
    restart {
      attempts = 5
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "agentgateway" {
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
        image        = "ghcr.io/agentgateway/agentgateway:${local.agentgateway_image}"
        network_mode = "host"

        # Image distrolesss : l'entrypoint par défaut EST le binaire agentgateway ; on ne passe que ses arguments
        # (mêmes que le service systemd : -f <config>).
        args = ["-f", "/local/config_prod.yaml"]

        # [zéro-perte] la base de budgets (data.db) vit dans le dossier hôte du service systemd : mêmes octets, jamais
        # copiée. Montée au MÊME chemin pour que la configuration (sqlite:///home/godadmin/.local/share/agentgateway/
        # data.db) ne change pas. L'essai à blanc de la bascule utilise une COPIE à part (jamais la base vivante).
        volumes = ["/home/godadmin/.local/share/agentgateway:/home/godadmin/.local/share/agentgateway"]

        # cpu_hard_limit comme porte-litellm (plafond dur, jamais dépassé) ; la tranche Nomad du VPS borne déjà (F-18).
        cpu_hard_limit = true

        # La santé est celle du bloc service (hashicorp/nomad #14068).
        healthchecks {
          disable = true
        }
      }

      # L'image tourne sous l'uid du propriétaire de data.db (godadmin, 1000) pour écrire la base de budgets.
      user = "1000:1000"

      # Configuration rendue par le rôle bascule_glm (config_prod.yaml + secrets des fichiers 0600 du VPS) et posée dans
      # la variable Nomad nomad/jobs/agentgateway ; JAMAIS de secret dans Git. Vide tant que la bascule n'a pas posé la
      # variable (et de toute façon aucune allocation tant que count = 0).
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/agentgateway" }}{{ .config_yaml }}{{ end }}
        EOT
        destination = "local/config_prod.yaml"
        change_mode = "restart"
      }

      # Clés Langfuse du traçage OTLP (jamais dans Git) : mêmes variables que le fichier env du service systemd.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/agentgateway" }}LANGFUSE_PUBLIC_KEY={{ .LANGFUSE_PUBLIC_KEY }}
        LANGFUSE_SECRET_KEY={{ .LANGFUSE_SECRET_KEY }}
        LANGFUSE_HOST={{ .LANGFUSE_HOST }}
        LANGFUSE_OTEL_HOST={{ .LANGFUSE_OTEL_HOST }}{{ end }}
        EOT
        destination = "secrets/agentgateway.env"
        env         = true
        change_mode = "restart"
      }

      # Part réglée sur la mesure : pic d'environ 2 MHz sur 7 jours (service systemd, cAdvisor), 1 MHz sous Nomad. À 600,
      # il ne restait que 5 MHz libres sur le VPS et le worker Prefect du VPS attendait sa place (01/01, 12:54Z).
      # Mémoire : coussin au démarrage.
      resources {
        cpu        = 100
        memory     = 512
        memory_max = 1024
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }
}
