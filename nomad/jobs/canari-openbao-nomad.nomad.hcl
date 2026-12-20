# Essai de compatibilité Nomad + OpenBao (chantier ROUTE NATURELLE pièce 2, issue #643) : l'intégration native de Nomad
# (bloc vault de la tâche, rôle par défaut nomad-taches de la méthode jwt-nomad, identité de charge « vault_default »
# d'audience « openbao » signée par le serveur Nomad) rend le secret canari par un gabarit { with secret }, sans Agent.
# Résultat écrit dans docs/erreurs_connues/openbao.md (section compatibilité). Mesure : nomad_nomad_job_summary_* avec
# parent_id="canari-openbao-nomad".

locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
}

job "canari-openbao-nomad" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["29 * * * *"]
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

    task "nomad" {
      driver = "docker"

      # Intégration native : Nomad se connecte à OpenBao avec l'identité de charge de la tâche (config client vault du
      # rôle nomad, rôle par défaut de la méthode jwt-nomad) et renouvelle le jeton lui-même.
      vault {}

      config {
        cpu_hard_limit = true
        image          = "openbao/openbao:${local.openbao_image}"
        entrypoint     = ["/bin/sh"]
        args = ["-c", <<-EOF
          set -e
          [ "$CANARI" = "route-naturelle" ]
          echo "openbao : bloc vault de Nomad accepté, secret canari rendu par le gabarit de Nomad"
          EOF
        ]
      }

      template {
        destination = "secrets/canari.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        {{ with secret "secret/data/canari" }}CANARI={{ .Data.data.valeur }}{{ end }}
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
