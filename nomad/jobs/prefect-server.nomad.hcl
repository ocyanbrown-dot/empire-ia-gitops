# Serveur Prefect en job Nomad (Ocyan 29/12 « tout sous Nomad, je te dis oui »). Déménagé de l'unité systemd user
# godadmin de la tour (rôle prefect_serveur) vers le pilote raw_exec : MÊME binaire et MÊME HOME, donc MÊME base
# SQLite ~/.prefect/prefect.db — aucune copie, aucune perte de données. Épinglé sur la tour (la base y est). Écoute
# 127.0.0.1:4200 comme l'unité d'avant : le worker et l'exporteur de la tour l'atteignent en local, le VPS par le
# tunnel autossh prefect-vers-tour (module #21). Serveur à ÉTAT (SQLite mono-écrivain) : le play « Jobs Nomad » de
# site.yml arrête l'ancienne unité systemd AVANT de soumettre ce job, et ne la masque qu'une fois qu'il sert
# (/api/health), via nomad_unites_remplacees (group_vars/all.yml) ; si le job ne sert pas, l'ancienne unité reprend —
# jamais deux serveurs sur la même base. Même pilote raw_exec que les autres jobs Prefect.
job "prefect-server" {
  datacenters = ["empire"]
  type        = "service"
  # Au-dessus des workers (60) : source de vérité de Prefect, ne doit pas se faire préempter.
  priority = 80

  # contrainte : la base SQLite vit dans ~/.prefect de la tour ; ce serveur à état ne tourne QUE sur la tour.
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "serveur" {
    count = 1

    # Port fixe réservé dans Nomad (aucun autre job ne le prend). Le serveur écoute 127.0.0.1:4200, que tailscale serve
    # (rôle maillage_serve) relaie sur l'adresse du maillage de la tour (100.64.0.2:4200), atteignable de tout le cluster
    # (127.0.0.1 ET 100.64.0.2 répondent /api/health sur la tour). Le service Nomad « prefect-server » annonce donc
    # ${meta.maillage_ip} (= 100.64.0.2 tant qu'il est épinglé tour par la base SQLite), plus 127.0.0.1 : ainsi
    # nomadService "prefect-server" renvoie une adresse utilisable partout — les consommateurs n'ont plus à coder 100.64.0.2
    # en dur, et l'adresse suit le nœud si la base est un jour externalisée et le service dépinglé. Le play « Jobs Nomad »
    # lit /v1/service puis témoigne /api/health avant de masquer l'ancienne unité.
    network {
      port "api" {
        static = 4200
      }
    }

    service {
      name     = "prefect-server"
      provider = "nomad"
      port     = "api"
      address  = "${meta.maillage_ip}"
      tags     = ["prefect"]
    }

    # Aucun bloc check : hashicorp/nomad #28813 (même raison que verite-blackbox). La santé HTTP réelle (/api/health) est
    # vérifiée hors de Nomad par le play « Jobs Nomad ». task_states = sain dès que la tâche tourne.
    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "10s"
      healthy_deadline = "3m"
      auto_revert      = true
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "prefect" {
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
      driver       = "raw_exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "60s"

      env {
        HOME                      = "/home/godadmin"
        PREFECT_SERVER_UI_API_URL = "http://100.64.0.2:4200/api"
      }

      config {
        command = "/home/godadmin/.local/bin/prefect"
        args    = ["server", "start", "--host", "127.0.0.1", "--port", "4200"]
      }

      resources {
        cpu        = 500
        memory     = 1024
        memory_max = 3072
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }
}
