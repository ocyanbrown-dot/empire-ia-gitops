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
    # contrainte : plafond du VPS (55 %, [F-29]) : le canari va sur la tour ou un portable, jamais sur la classe « leger »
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

      resources {
        cpu    = 20
        memory = 32
      }

      # Journaux tenus sous le disque de 10 Mo (défaut de Nomad : 10 x 10 Mo = 100 Mo, plan refusé le 19/12 18:59Z,
      # docs/erreurs_connues/nomad.md).
      logs {
        max_files     = 1
        max_file_size = 1
      }
    }
  }
}
