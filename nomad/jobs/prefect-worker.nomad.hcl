# [R-18] point 3 (Ocyan 18/12 21:51Z, « parfait ») : les workers Prefect tournent comme jobs Nomad, sans machine
# imposée. Type « system » : Nomad pose un worker sur chaque machine du groupe « default » (le portable compris depuis
# qu'il y est), et en pose un sur toute machine qui le rejoint, sans commande. Prefect décide QUOI lancer et donne
# chaque exécution au worker libre du pool eau ; Nomad décide OÙ. Aucune intégration officielle Prefect vers Nomad
# n'existe : rien d'inventé, c'est la commande officielle « prefect worker start » lancée par le pilote raw_exec.
# Chaque client Nomad annonce dans sa meta sa file Prefect et sa limite (VPS 1, tour 4, portable 2, Ocyan 16/12
# 18:53 UTC) : le job les lit pour nommer le worker, il ne vise aucune machine.
# Soumis par le play « Jobs Nomad » de site.yml (tout fichier de nomad/jobs, nomad job plan puis nomad job run).
# Contrainte « is_set » sur meta.prefect_file : vise toute machine qui annonce sa file Prefect, aucune en particulier.
# Tant que la meta n'est pas posée sur un client (rôle nomad, minuterie root), Nomad n'y pose pas de worker : jamais un
# worker sans file ni limite.
# Portable sur batterie : « nomad node drain -enable » arrête son worker, « -disable » le repose (rôle portable_windows).

job "prefect-worker" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 60

  constraint {
    attribute = "${meta.prefect_file}"
    operator  = "is_set"
  }

  group "linux" {
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver       = "raw_exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "60s"

      env {
        HOME                               = "/home/godadmin"
        PREFECT_API_URL                    = "http://127.0.0.1:4200/api"
        PREFECT_RESULTS_PERSIST_BY_DEFAULT = "true"
      }

      config {
        command = "/home/godadmin/.local/bin/prefect"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      resources {
        cpu    = 100
        memory = 300
      }
    }
  }

  group "windows" {
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "windows"
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver       = "raw_exec"
      kill_timeout = "60s"

      # Compte SYSTEM (celui de l'agent Nomad du portable) : son profil Prefect (rôle portable_windows) donne l'adresse
      # du serveur de la tour par le maillage et garde les résultats.
      config {
        command = "C:\\empire-ia\\uv\\bin\\prefect.exe"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      resources {
        cpu    = 100
        memory = 300
      }
    }
  }
}
