# Un worker Prefect sur CHAQUE appareil de classe "calcul", placé automatiquement par Nomad.
# Type "system" : dès qu'un nouvel appareil "calcul" rejoint Nomad, il reçoit ce worker sans commande.
# Prefect décide QUOI lancer ; Nomad décide OÙ.
# Vérifier : nomad job plan nomad/jobs/prefect-worker.nomad.hcl   Lancer (sur le oui d'Ocyan) : nomad job run ...

variable "prefect_version" {
  default = "3.9.8"
}

variable "prefect_api_url" {
  # A rendre joignable sur le maillage (Prefect écoute aujourd'hui seulement en 127.0.0.1 sur le VPS).
  default = "http://vps.maillage.empire:4200/api"
}

job "prefect-worker" {
  datacenters = ["empire"]
  type        = "system"

  constraint {
    attribute = "${node.class}"
    value     = "calcul"
  }

  group "worker" {
    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver = "raw_exec"
      user   = "calcul"

      env {
        PREFECT_API_URL = var.prefect_api_url
        HOME            = "/home/calcul"
      }

      config {
        command = "/bin/sh"
        args = ["-c", "command -v uvx >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh; $HOME/.local/bin/uvx --from prefect==${var.prefect_version} prefect worker start --pool calcul --name ${node.unique.name}"]
      }

      resources {
        cpu    = 200
        memory = 256
      }
    }
  }
}
