# Module 154 OpenSSF Scorecard (ossf/scorecard, Apache-2.0), sonde de travail canari. Toutes les 6 h (heure de Toronto),
# sur la tour, prouve le VRAI métier du module : Scorecard NOTE la posture de chaîne d'approvisionnement d'un dépôt et le
# SIGNALE sous le seuil. La sonde fabrique un dépôt canari volontairement peu sûr (workflow GitHub Actions : injection de
# script via un titre d'issue, action non épinglée par empreinte, permissions de jeton trop larges), lance
# « scorecard --local » dessus (checks de FICHIERS, aucun jeton, aucun appel à l'API d'hébergement), et n'est vert que si
# la note agrégée est réelle dans [0, 10], SOUS le seuil, et que chaque faille plantée (Dangerous-Workflow,
# Pinned-Dependencies, Token-Permissions) est vue (note 0). Verdict -> battement Gatus canari-scorecard (tunnel
# gatus-vers-tour, 127.0.0.1:18090). Gatus (VPS) le lit, Prometheus le scrape -> SLO scorecard-travail
# (slo/scorecard.yaml). Fenêtre 26 h (fiche) : 26 h sans battement = rouge.
#
# raw_exec user=godadmin : le binaire scorecard est installé dans ~/.local/bin par le rôle outils_utilisateur (version
# figée, somme SHA-256 officielle vérifiée). La sonde (Python de la bibliothèque standard, /usr/bin/python3) appelle
# scorecard en sous-processus. Script et jeton Gatus passent par la variable Nomad nomad/jobs/canari-scorecard
# (taches/scorecard_canari_jeton.yml, play « Jobs Nomad ») : le gabarit d'un job ne lit aucun fichier de l'hôte
# (hashicorp/nomad #11902). Chemin du script en args RELATIF ("local/…") : un chemin absolu "/local/…" casse raw_exec.
job "canari-scorecard" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["17 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : le binaire scorecard (~/.local/bin) et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }
    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "canari" {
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
      driver = "raw_exec"
      user   = "godadmin"

      template {
        destination = "local/scorecard_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-scorecard" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-scorecard" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        SCORECARD_BIN = "/home/godadmin/.local/bin/scorecard"
        SEUIL         = "5.0"
        GATUS_URL     = "http://127.0.0.1:18090"
        GATUS_CLE     = "modules_canari-scorecard"
        HOME          = "/tmp"
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-u", "local/scorecard_canari.py"]
      }

      resources {
        cpu    = 200
        memory = 384
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
