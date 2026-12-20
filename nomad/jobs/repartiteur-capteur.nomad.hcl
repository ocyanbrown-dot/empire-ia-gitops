# Capteur de preuve du répartiteur des sessions (route dorée) : processus de sessions Claude Code hors Nomad, sur chaque
# machine Linux, toutes les 15 s, pour le collecteur textfile de node_exporter. Une mesure, pas un mur : rien n'est tué.
# Code : roles/repartiteur/files/capteur_hors_nomad.py, rangé par le rôle repartiteur dans la variable Nomad
# nomad/jobs/repartiteur-capteur (clé script), que la tâche lit par son identité (comme le jeton de claude-rc).
# vps : capteur de preuve (15 s, quelques ms de CPU) : une session Claude Code lancée à la main sur le VPS serait hors
# Nomad, c'est là aussi qu'il faut la voir (critère 5 du module 589).
job "repartiteur-capteur" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # contrainte : matériel : /proc et cgroups de Linux, dossier textfile de node_exporter.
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
