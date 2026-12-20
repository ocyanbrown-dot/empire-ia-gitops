# Canari d'OpenBao (fiche 277, chantier ROUTE NATURELLE pièce 2, issue #643). Toutes les heures, de bout en bout, la
# route qu'un job prend pour lire un secret sans rien porter : l'OpenBao Agent officiel (bao agent, image
# openbao/openbao) se connecte avec l'identité de charge du job (identité « openbao », JWT signé par Nomad, méthode
# jwt-nomad), rend le secret canari par son gabarit, puis sort (exit_after_auth). Le shell vérifie la valeur rendue.
# Adresse d'OpenBao trouvée par la découverte intégrée de Nomad (service « openbao »), rien d'écrit en dur.
# Mesure : nomad_nomad_job_summary_complete et _failed avec parent_id="canari-openbao" (lus par Prometheus).
# Pannes connues : docs/erreurs_connues/openbao.md.

locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
}

job "canari-openbao" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["23 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : plafond du VPS (55 %, [F-18]) : le canari va sur la tour ou un portable, jamais sur la classe « leger »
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

    restart {
      attempts = 0
      mode     = "fail"
    }

    # L'exécution suivante arrive dans une heure : un échec reste un échec, visible dans la mesure.
    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "agent" {
      driver = "docker"

      # Identité de charge pour OpenBao : audience « openbao », celle du rôle nomad-taches de la méthode jwt-nomad.
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        cpu_hard_limit = true
        image          = "openbao/openbao:${local.openbao_image}"
        entrypoint     = ["/bin/sh"]
        # Réseau de l'hôte : OpenBao écoute sur l'adresse du maillage de la tour (docs/erreurs_connues/nomad.md R4).
        network_mode   = "host"
        args = ["-c", <<-EOF
          set -e
          bao agent -config=/local/agent.hcl
          [ "$(cat /tmp/canari.txt)" = "route-naturelle" ]
          echo "openbao : identité Nomad acceptée, secret canari rendu par l'Agent"
          EOF
        ]
      }

      # Délimiteurs [[ ]] : le gabarit de l'Agent garde ses {{ }} pour OpenBao.
      template {
        destination     = "local/agent.hcl"
        change_mode     = "noop"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        exit_after_auth = true
        pid_file        = "/tmp/agent.pid"

        vault {
          address = "[[ range nomadService "openbao" ]]http://[[ .Address ]]:[[ .Port ]][[ end ]]"
          retry {
            num_retries = 3
          }
        }

        auto_auth {
          method "jwt" {
            mount_path = "auth/jwt-nomad"
            config = {
              path                     = "/secrets/nomad_openbao.jwt"
              role                     = "nomad-taches"
              remove_jwt_after_reading = false
            }
          }
        }

        template_config {
          exit_on_retry_failure = true
        }

        template {
          destination          = "/tmp/canari.txt"
          error_on_missing_key = true
          contents             = "{{ with secret \"secret/data/canari\" }}{{ .Data.data.valeur }}{{ end }}"
        }
        EOT
      }

      # 50 MHz et pas 20 : sous 1 ms de quota CFS, Docker refuse le conteneur (tests/test_nomad_plafonds.py).
      resources {
        cpu    = 50
        memory = 64
      }

      # Journaux sous le disque de 10 Mo du groupe.
      logs {
        max_files     = 1
        max_file_size = 1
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
