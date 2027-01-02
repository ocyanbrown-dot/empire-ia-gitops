# Module 395 yt-dlp (yt-dlp/yt-dlp, Unlicense), sonde de travail canari. Toutes les 6 h (heure de Toronto), sur la tour,
# prouve le VRAI métier du module : yt-dlp résout une vidéo de plateforme (archive.org « Big Buck Bunny », domaine public,
# permanente, sans mur anti-robot ni connexion) en métadonnées et formats TÉLÉCHARGEABLES — la matière première de la
# chasse aux virales (production UGC). Métadonnées seules (--dump-single-json), aucun téléchargement répété du média :
# honnête et respectueux. Verdict -> battement Gatus canari-yt-dlp (tunnel gatus-vers-tour, 127.0.0.1:18090). Gatus (VPS)
# le lit, Prometheus le scrape -> SLO yt-dlp-travail (slo/yt-dlp.yaml). Fenêtre 26 h (fiche) : 26 h sans battement = rouge.
#
# raw_exec user=godadmin : le binaire yt-dlp est installé dans ~/.local/bin par le rôle outils_utilisateur (version figée,
# somme SHA-256 vérifiée). La sonde (Python de la bibliothèque standard, /usr/bin/python3) appelle yt-dlp en sous-processus.
# Script et jeton Gatus passent par la variable Nomad nomad/jobs/canari-yt-dlp (taches/ytdlp_canari_jeton.yml, play « Jobs
# Nomad ») : le gabarit d'un job ne lit aucun fichier de l'hôte (hashicorp/nomad #11902). Chemin du script en args RELATIF
# ("local/…") : un chemin absolu "/local/…" casse raw_exec.
job "canari-yt-dlp" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["41 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : le binaire yt-dlp (~/.local/bin) et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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
        destination = "local/ytdlp_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-yt-dlp" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-yt-dlp" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        YTDLP_URL      = "https://archive.org/details/BigBuckBunny_124"
        TITRE_ATTENDU  = "Big Buck Bunny"
        YTDLP_BIN      = "/home/godadmin/.local/bin/yt-dlp"
        GATUS_URL      = "http://127.0.0.1:18090"
        GATUS_CLE      = "modules_canari-yt-dlp"
        HOME           = "/tmp"
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-u", "local/ytdlp_canari.py"]
      }

      resources {
        cpu    = 200
        memory = 256
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
