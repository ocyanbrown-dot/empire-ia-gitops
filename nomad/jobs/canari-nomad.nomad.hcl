# Canari de Nomad (fiche 42 de docs/SLO_MODULES.json, charte niveau 5 condition d ; Ocyan 19/12 18:04Z « Répare!!! »).
# Toutes les heures, Nomad doit placer ce petit travail sur un client libre et le finir : c'est la preuve de bout en bout
# que le cluster place et termine du travail, pas seulement qu'il répond.
#
# Rien à lui : l'image officielle prom/node-exporter déjà en cache sur chaque client Docker (job node-exporter, même
# empreinte), lancée avec --version (affiche sa version et sort à 0). Aucun téléchargement, quelques millisecondes.
# Mesure : le chef de Nomad publie nomad_nomad_job_summary_complete pour chaque exécution périodique, avec l'étiquette
# parent_id="canari-nomad" (nomad/leader.go, iterateJobSummaryMetrics, v2.1.1, lu le 19/12) ; Prometheus de la tour la
# lit (job nomad), la preuve canari de la fiche 42 compte les exécutions finies dans la dernière heure.
# Pannes connues : docs/erreurs_connues/nomad.md.

job "canari-nomad" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["7 * * * *"]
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

    task "canari" {
      driver = "docker"

      config {
        cpu_hard_limit = true
        image          = "prom/node-exporter:v1.13.1@sha256:7296504d4ada44b7d7ab4431e27e9f9900d8488f8d55842f4b12ae2704e16dfe"
        args           = ["--version"]
      }

      # 50 MHz et pas 20 : à 20, Nomad 2.1.1 calcule un quota CFS sous 1 ms et Docker refuse le conteneur (« CPU cfs quota
      # can not be less than 1ms », 19/12 20:07 et 21:07Z) ; tests/test_nomad_plafonds.py le vérifie pour chaque client.
      resources {
        cpu    = 50
        memory = 32
      }

      # Journaux sous le disque de 10 Mo du groupe : Nomad garde sinon 10 fichiers de 10 Mo et refuse le job (« log
      # storage (100 MB) must be less than requested disk capacity (10 MB) », passage de la tour du 19/12 13:59 ET).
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
