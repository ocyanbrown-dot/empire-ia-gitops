# Canari de Nomad Autoscaler (fiche 228 de docs/SLO_MODULES.json, charte niveau 5 condition d ; Ocyan 19/12 19:05Z, le
# socle fondateur d'abord). Toutes les 6 h (minutes 0 à 9 de 00, 06, 12 et 18 h UTC), la tâche témoin prend toute sa
# part de CPU (50 MHz, tenue par cpu_hard_limit : aucune charge réelle pour la machine). L'autoscaler lit cette part
# dans le Prometheus de la tour (APM prometheus du job autoscaler) et doit passer le groupe à 2 copies, puis revenir à 1
# quand la charge tombe. Mesure : nomad_nomad_job_summary_running{exported_job="canari-autoscaler"} publiée par le chef
# de Nomad (nomad/leader.go v2.1.1).
#
# Rien à lui : image officielle prom/node-exporter déjà en cache (même empreinte que le job node-exporter), son sh et son
# yes (busybox de l'image) ; stratégie target-value et APM prometheus officiels de hashicorp/nomad-autoscaler.
# Pannes connues : docs/erreurs_connues/nomad.md.

job "canari-autoscaler" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 20

  group "canari" {
    count = 1

    # contrainte : plafond du VPS (55 %, [F-29]) : le témoin va sur la tour ou un portable, jamais sur la classe « leger »
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : Docker installé et sain sur la machine (image officielle, cpu_hard_limit)
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    scaling {
      enabled = true
      min     = 1
      max     = 2

      policy {
        evaluation_interval = "1m"
        cooldown            = "5m"

        check "part_cpu" {
          source = "prometheus"
          query  = "100 * sum(nomad_client_allocs_cpu_total_ticks{exported_job=\"canari-autoscaler\"}) / sum(nomad_client_allocs_cpu_allocated{exported_job=\"canari-autoscaler\"})"

          strategy "target-value" {
            target = 50
          }
        }
      }
    }

    task "temoin" {
      driver = "docker"

      config {
        cpu_hard_limit = true
        image          = "prom/node-exporter:v1.13.1@sha256:7296504d4ada44b7d7ab4431e27e9f9900d8488f8d55842f4b12ae2704e16dfe"
        entrypoint     = ["/bin/sh", "-c"]
        args           = ["while :; do if [ $(( $(date +%s) % 21600 )) -lt 600 ]; then yes > /dev/null & p=$!; sleep 60; kill $p; else sleep 60; fi; done"]
      }

      resources {
        cpu    = 50
        memory = 16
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
