# Workers Prefect de la file « commun » du pool « eau », placés et multipliés par Nomad (Issue #47).
# Ocyan 16/12 18:53 « modèle pull, chaque machine prend selon sa capacité » ; 15/12 23:12 « partout où l'eau peut aller
# elle y va » ; 17/12 21:12 « Nomad doit vraiment être en service ».
# Prefect décide QUOI lancer ; Nomad décide OÙ (spread sur les appareils de classe calcul) et COMBIEN (autoscaler :
# une copie de plus quand les copies passent 70 % du CPU qui leur est réservé, une de moins sous ce seuil).
# Les workers systemd par machine (files tour et vps) restent : ils portent les files nommées et les canaris Prefect.
# API Prefect : 127.0.0.1:4200 sur chaque machine de classe calcul (le serveur sur la tour ; ailleurs, l'entrée du
# maillage posée par le rôle maillage_serve quand une nouvelle machine calcul arrive).
job "prefect-worker-commun" {
  datacenters = ["empire"]
  type        = "service"

  constraint {
    attribute = "${node.class}"
    value     = "calcul"
  }

  group "worker" {
    count = 1

    # L'eau : les copies vont d'abord sur l'appareil qui en a le moins.
    spread {
      attribute = "${node.unique.name}"
    }

    network {
      port "sante" {}
    }

    scaling {
      enabled = true
      min     = 1
      max     = 4

      policy {
        evaluation_interval = "1m"
        cooldown            = "3m"

        check "cpu" {
          source = "nomad-apm"
          query  = "avg_cpu-allocated"

          strategy "target-value" {
            target = 70
          }
        }
      }
    }

    # Sonde officielle du worker Prefect (--with-healthcheck) : /health répond 200 seulement si le worker a interrogé
    # le serveur récemment. 3 échecs d'affilée : Nomad relance la tâche.
    service {
      name     = "prefect-worker-commun"
      provider = "nomad"
      port     = "sante"
      tags     = ["sante=/health"]

      check {
        type     = "http"
        path     = "/health"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "90s"
        }
      }
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver = "raw_exec"
      user   = "godadmin"

      env {
        HOME                              = "/home/godadmin"
        PREFECT_API_URL                   = "http://127.0.0.1:4200/api"
        PREFECT_RESULTS_PERSIST_BY_DEFAULT = "true"
        PREFECT_WORKER_WEBSERVER_HOST     = "${NOMAD_IP_sante}"
        PREFECT_WORKER_WEBSERVER_PORT     = "${NOMAD_PORT_sante}"
      }

      # Même dossier de travail que le worker systemd (le dossier personnel) : les flux trouvent leurs fichiers.
      config {
        command = "/bin/sh"
        args    = ["-c", "cd \"$HOME\" && exec \"$HOME/.local/bin/prefect\" worker start --pool eau --work-queue commun --type process --limit 1 --with-healthcheck --name \"commun-${node.unique.name}-${NOMAD_ALLOC_INDEX}\""]
      }

      # Réservation qui sert au placement (l'eau) ; memory_max laisse un flux emprunter la mémoire libre.
      resources {
        cpu        = 500
        memory     = 512
        memory_max = 4096
      }
    }
  }
}
