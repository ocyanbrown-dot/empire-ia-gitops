# Module 180 librosa (librosa/librosa, ISC), sonde de travail canari. Toutes les 6 h (heure de Toronto), sur la tour,
# avec le Python du venv officiel librosa (roles/outils_utilisateur : librosa==0.11.0 + numpy/scipy/numba/soundfile),
# prouve le VRAI métier du module : un clip de clics synthétisé à 128 BPM est mesuré au bon tempo (128 ± 2) par
# librosa.beat.beat_track. Verdict -> battement Gatus canari-librosa (tunnel gatus-vers-tour, 127.0.0.1:18090). Gatus
# (VPS) le lit, Prometheus le scrape -> SLO librosa-travail (slo/librosa.yaml). Fenêtre 26 h (fiche) : 26 h sans
# battement = rouge (dead-man).
#
# 128 et non 120 : l'estimateur de librosa 0.11 cale sur une grille log (128 -> 129.20, dans ±2 ; 120 -> 117.45,
# hors ±2) ; 128 est aussi le tempo court-format canonique (UGC/TikTok). Tolérance ±2 non élargie, cible honnête.
#
# raw_exec user=godadmin : le venv appartient à godadmin. HOME=/tmp : numba y écrit son cache de compilation. Script
# et jeton Gatus passent par la variable Nomad nomad/jobs/canari-librosa (taches/librosa_canari_jeton.yml, play « Jobs
# Nomad ») : le gabarit d'un job ne lit aucun fichier de l'hôte (hashicorp/nomad #11902). Chemin du script en args
# RELATIF ("local/…") : un chemin absolu "/local/…" casse raw_exec.
job "canari-librosa" {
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

    # contrainte : le venv librosa et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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
        destination = "local/librosa_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-librosa" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-librosa" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        CIBLE_BPM     = "128"
        TOLERANCE_BPM = "2"
        DUREE_S       = "30"
        GATUS_URL     = "http://127.0.0.1:18090"
        GATUS_CLE     = "modules_canari-librosa"
        HOME          = "/tmp"
      }

      config {
        command = "/home/godadmin/.local/share/venvs/librosa/bin/python"
        args    = ["-u", "local/librosa_canari.py"]
      }

      # 31/12 : 500 MHz ne tenaient plus sur la tour (138 à 488 libres), le passage de 17:41Z restait en file. Part
      # réservée, pas un plafond : le calcul dure quelques secondes et peut la dépasser (3294 MHz relevés).
      resources {
        cpu    = 100
        memory = 1024
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
