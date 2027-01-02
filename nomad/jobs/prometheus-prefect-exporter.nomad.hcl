# 362 prometheus-prefect-exporter (PrefectHQ/prometheus-prefect-exporter, Apache-2.0) en job Nomad, sans machine imposée.
# Ocyan 20/12 00:23Z : « Quand je dis tout sur Nomad, c'est tout. Parce que sinon, il peut pas y avoir un équilibre entre
# les machines. [...] Convertis [...] l'exporteur prefect en job nomade. » Remplace l'unité systemd utilisateur de la tour
# (roles/prefect_serveur, retirée puis masquée par le rôle une fois ce job servi).
#
# Ce qu'il fait : il résout le serveur Prefect par le catalogue Nomad (service « prefect-server », adresse du maillage
# servie à tout le cluster via tailscale serve) — plus de 100.64.0.2:4200 codé en dur — et publie
# prefect_flow_runs_terminal_total et les autres mesures de Prefect.
# Lu par le job Prometheus « nomad-services » (service Nomad « prefect », étiquette prometheus) : la série garde
# job="prefect", celle que lisent les preuves des fiches 19, 329, 348 et 362 et les objectifs de Sloth.
# Aucune donnée gardée : Nomad le place où il y a de la place, sous les plafonds réservés par chaque client ([F-18]).
# Pannes connues : docs/erreurs_connues/prefect_serveur.md.
locals {
  # renovate: datasource=docker depName=prefecthq/prometheus-prefect-exporter
  prefect_exporteur_image = "5.3.0@sha256:465c3e1c6a38ec9a89206db875864cbbdac7780e295cd435fcfc2533f883d124"
}

job "prometheus-prefect-exporter" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "exporteur" {
    count = 1

    # contrainte : matériel : image Docker officielle, Docker installé et sain sur la machine
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # Prometheus de la tour lit le service à l'adresse du maillage de sa machine.
    # contrainte : machine qui annonce son adresse du maillage (meta.maillage_ip), aucune en particulier
    constraint {
      attribute = "${meta.maillage_ip}"
      operator  = "is_set"
    }

    # contrainte : plafond du VPS (55 %, [F-18]) : l'exporteur va sur la tour ou un portable, jamais sur la classe « leger »
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    network {
      port "http" {}
    }

    service {
      name     = "prefect"
      provider = "nomad"
      port     = "http"
      address  = "${meta.maillage_ip}"
      tags     = ["prometheus"]
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "20s"
      healthy_deadline = "5m"
      auto_revert      = true
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "10s"
      mode     = "delay"
    }

    task "exporteur" {
      driver = "docker"

      env {
        METRICS_ADDR = "${meta.maillage_ip}"
        METRICS_PORT = "${NOMAD_PORT_http}"
      }

      # PREFECT_API_URL vient du catalogue Nomad (service « prefect-server ») au lieu d'une adresse codée en dur :
      # « la collectivité règne », l'adresse vit à un seul endroit (l'enregistrement du service prefect-server), et
      # l'exporteur la suit si le serveur bouge. nomadService renvoie l'adresse du maillage annoncée par prefect-server.
      template {
        destination = "secrets/prefect.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        PREFECT_API_URL=http://{{ range nomadService "prefect-server" }}{{ .Address }}:{{ .Port }}{{ end }}/api
        EOT
      }

      config {
        cpu_hard_limit = true
        image          = "prefecthq/prometheus-prefect-exporter:${local.prefect_exporteur_image}"
        network_mode   = "host"
      }

      # Part réglée sur la mesure (01/01) : à 100 MHz, soit 0,05 cœur sur portable4, 67 % des périodes étaient bridées et une
      # lecture de Prometheus sur douze dépassait son délai de 10 s. La moyenne est basse, ce sont les pointes qui comptent.
      resources {
        cpu        = 300
        memory     = 128
        memory_max = 256
      }

      logs {
        max_files     = 2
        max_file_size = 5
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
