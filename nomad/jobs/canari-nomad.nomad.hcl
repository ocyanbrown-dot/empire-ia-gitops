# Canari de Nomad (charte, condition d ; Issue #47). Ocyan 17/12 21:14Z : « pas décider pas installer, EN SERVICE ».
# Panne injectée : la tâche s'arrête seule toutes les 15 minutes. Nomad doit la relancer (bloc restart), la réinscrire
# sous son nom dans sa découverte native (provider nomad), et Prometheus de la tour doit la retrouver par ce nom
# (nomad_sd_configs) puis la joindre (blackbox). Mesure : nomad_client_allocs_restart + probe_success, lus par Gatus.
# Serveur HTTP de la bibliothèque standard de Python, sur l'adresse du maillage choisie par Nomad, dossier vide.
job "canari-nomad" {
  datacenters = ["empire"]
  type        = "service"

  group "canari" {
    count = 1

    network {
      port "http" {}
    }

    # Politique de mise à l'échelle qui ne change jamais le nombre (min = max = 1) : l'autoscaler l'évalue chaque
    # minute, ce qui prouve qu'il tourne (canari-nomad-autoscaler).
    scaling {
      enabled = true
      min     = 1
      max     = 1

      policy {
        evaluation_interval = "1m"
        cooldown            = "1m"

        check "cpu" {
          source = "nomad-apm"
          query  = "avg_cpu-allocated"

          strategy "target-value" {
            target = 70
          }
        }
      }
    }

    service {
      name     = "canari-nomad"
      provider = "nomad"
      port     = "http"
      tags     = ["sante=/"]

      check {
        type     = "http"
        path     = "/"
        interval = "15s"
        timeout  = "3s"

        check_restart {
          limit = 3
          grace = "20s"
        }
      }
    }

    # Relance en 5 s, sans limite pratique (4 arrêts voulus par heure, 20 permis).
    restart {
      attempts = 20
      interval = "1h"
      delay    = "5s"
      mode     = "delay"
    }

    task "canari" {
      driver = "raw_exec"
      user   = "calcul"

      config {
        command = "/usr/bin/timeout"
        args    = ["900", "/usr/bin/python3", "-m", "http.server", "--bind", "${NOMAD_IP_http}", "--directory", "${NOMAD_TASK_DIR}", "${NOMAD_PORT_http}"]
      }

      resources {
        cpu    = 20
        memory = 32
      }
    }
  }
}
