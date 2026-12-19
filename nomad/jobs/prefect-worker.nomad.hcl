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
# File « nomad » (coordination 18/12 22:46Z, Ocyan « Charge-le à 85% maximum ») : le travail partagé sans machine
# imposée (scan TruffleHog quotidien d'abord) y est déposé ; tout worker posé par Nomad l'écoute, sauf celui du VPS, que
# le plafond d'Ocyan garde sous 30 % (18/12 19:23Z, [R-12]) : le groupe « vps » garde sa file et commun seulement.

# vps : job system, le VPS garde son propre worker (groupe « vps », sa file et commun seulement, limite 1) ([F-18]).
job "prefect-worker" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 60

  # contrainte : machine qui annonce une file Prefect (aucune en particulier) : jamais un worker sans file ni limite.
  constraint {
    attribute = "${meta.prefect_file}"
    operator  = "is_set"
  }

  group "linux" {
    # contrainte : matériel : commande Linux (prefect worker start sous Linux).
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : plafond : le worker du VPS a son groupe à part, limité à sa file et commun (VPS 30 % max, [F-18]).
    constraint {
      attribute = "${meta.prefect_file}"
      operator  = "!="
      value     = "vps"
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
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun", "--work-queue", "nomad",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      resources {
        cpu    = 100
        memory = 300
      }
    }
  }

  group "vps" {
    # contrainte : matériel : commande Linux (prefect worker start sous Linux).
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : plafond : groupe du VPS, limité à sa file et commun (VPS 30 % max, [F-18]).
    constraint {
      attribute = "${meta.prefect_file}"
      value     = "vps"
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
    # contrainte : matériel : le pilote raw_exec lance prefect.exe, binaire Windows du portable.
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
      # Git (MinGit) pour cloner le code des déploiements depuis le dépôt, TruffleHog pour le scan, posés par
      # portable_windows. Nomad n'interpole pas ${env["PATH"]} dans ce bloc (vérifié, Nomad 1.10.5) : chemin en entier.
      env {
        PATH               = "C:\\empire-ia\\outils\\mingit\\cmd;C:\\empire-ia\\uv\\bin;C:\\Windows\\System32;C:\\Windows;C:\\Windows\\System32\\Wbem;C:\\Windows\\System32\\WindowsPowerShell\\v1.0"
        EMPIRE_TRUFFLEHOG  = "C:\\empire-ia\\outils\\trufflehog\\trufflehog.exe"
        EMPIRE_GIT_DOSSIER = "C:\\empire-ia\\outils\\mingit\\cmd"
      }

      config {
        command = "C:\\empire-ia\\uv\\bin\\prefect.exe"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun", "--work-queue", "nomad",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      resources {
        cpu    = 100
        memory = 300
      }
    }
  }
}
