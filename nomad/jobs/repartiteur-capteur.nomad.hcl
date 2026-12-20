# Capteur de preuve du répartiteur des sessions (route dorée) : processus de sessions Claude Code hors Nomad, sur chaque
# machine Linux, toutes les 15 s, pour le collecteur textfile de node_exporter. Une mesure, pas un mur : rien n'est tué.
# Code : roles/repartiteur/files/capteur_hors_nomad.py, rangé par le rôle repartiteur dans la variable Nomad
# nomad/jobs/repartiteur-capteur (clé script), que la tâche lit par son identité (comme le jeton de claude-rc).
job "repartiteur-capteur" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  group "capteur" {
    restart {
      attempts = 10
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "capteur" {
      # root : lire /proc de tous les processus et écrire dans le dossier textfile de node_exporter.
      driver = "raw_exec"

      template {
        destination = "local/capteur.py"
        perms       = "0755"
        change_mode = "restart"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/repartiteur-capteur" }}{{ .script }}{{ end }}
        EOT
      }

      config {
        command = "/bin/sh"
        args = ["-c", "mkdir -p /var/lib/prometheus/node-exporter && exec /usr/bin/python3 -I ${NOMAD_TASK_DIR}/capteur.py /var/lib/prometheus/node-exporter/repartiteur.prom /home/godadmin/.local/state/route-nomad"]
      }

      resources {
        cpu    = 50
        memory = 64
      }
    }
  }
}
