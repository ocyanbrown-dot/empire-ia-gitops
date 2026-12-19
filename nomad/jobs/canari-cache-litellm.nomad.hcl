# Canari du cache du proxy LiteLLM (module 52, charte condition d, 19/12). Toutes les 10 minutes, la même petite requête
# au modèle simulé canari-cache (mock_response dans la config du proxy : aucun appel au modèle, aucun quota). La 1re de
# chaque période du cache (24 h) manque, toutes les suivantes doivent sortir du cache Redis : Prometheus le lit dans
# litellm_cache_hits_metric_total{model="canari-cache"} (slo/litellm.yaml). Colle seulement : curl et la variable Nomad.
# La clé maîtresse du proxy arrive par la variable Nomad nomad/jobs/canari-cache-litellm (rôle passage_litellm).

job "canari-cache-litellm" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["*/10 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : plafond du VPS (CPU sous 30 %, [F-18]) : le canari part d'une autre machine, par le maillage.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : /bin/sh et curl de Linux ; le portable Windows (classe portable) ne le lance pas.
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "envoi" {
      driver = "raw_exec"

      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-cache-litellm" }}LITELLM_CLE={{ .cle }}{{ end }}
        EOT
        destination = "secrets/cle.env"
        env         = true
        change_mode = "noop"
      }

      config {
        command = "/bin/sh"
        args = ["-c", <<-EOF
          set -eu
          # Proxy du VPS par le relais du maillage privé (maillage_serve, vps, litellm 4000).
          curl -sS -f --max-time 30 -o /dev/null -X POST http://100.64.0.1:4000/v1/chat/completions \
            -H "x-litellm-api-key: $LITELLM_CLE" -H "Content-Type: application/json" \
            -d '{"model":"canari-cache","messages":[{"role":"user","content":"canari-cache"}]}'
          EOF
        ]
      }

      resources {
        cpu        = 20
        memory     = 16
        memory_max = 32
      }

      logs {
        max_files     = 1
        max_file_size = 1
      }
    }
  }
}
