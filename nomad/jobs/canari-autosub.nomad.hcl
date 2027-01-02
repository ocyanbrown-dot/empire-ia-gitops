# Module 181 auto-subtitle (sous-titres automatiques via Whisper, faster-whisper tiny int8), sonde de travail canari.
# Toutes les 6 h (heure de Toronto), sur la tour, avec le Python du venv officiel autosub (roles/outils_utilisateur :
# faster-whisper), prouve le VRAI métier du module : un extrait audio à parole CONNUE (fixture 16 kHz mono, domaine
# public) est transcrit en segments HORODATÉS dont le texte contient les mots dits. Verdict -> battement Gatus
# sous-titres-canari (tunnel gatus-vers-tour, 127.0.0.1:18090). Gatus (VPS) le lit, Prometheus le scrape -> SLO
# auto-subtitle-travail (slo/auto-subtitle.yaml). Fenêtre 26 h (fiche) : 26 h sans battement = rouge (dead-man).
#
# 100 % hors ligne : le modèle Whisper tiny (4 fichiers, sommes figées) et la fixture sont posés par le rôle
# outils_utilisateur ; WhisperModel charge en local_files_only (aucun appel HF, aucun jeton). La fixture est lue par la
# bibliothèque standard `wave` et passée en tableau numpy : pas de PyAV ni de ffmpeg (av 19 casse faster-whisper 1.2.1).
#
# raw_exec user=godadmin : le venv appartient à godadmin. HOME=/tmp (cache). Script et jeton Gatus passent par la
# variable Nomad nomad/jobs/canari-autosub (taches/autosub_canari_jeton.yml, play « Jobs Nomad ») : le gabarit d'un job
# ne lit aucun fichier de l'hôte (hashicorp/nomad #11902). Chemin du script en args RELATIF ("local/…") : un chemin
# absolu "/local/…" casse raw_exec.
job "canari-autosub" {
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

    # contrainte : le venv autosub, le modèle/la fixture et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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
        destination = "local/autosub_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-autosub" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-autosub" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        AUTOSUB_MODELE  = "/home/godadmin/.local/share/faster-whisper/tiny"
        AUTOSUB_FIXTURE = "/home/godadmin/.local/share/faster-whisper/autosub_fixture16.wav"
        AUTOSUB_LANGUE  = "en"
        AUTOSUB_PHRASES = "ask not what your country"
        GATUS_URL       = "http://127.0.0.1:18090"
        GATUS_CLE       = "modules_sous-titres-canari"
        HF_HUB_OFFLINE  = "1"
        HOME            = "/tmp"
      }

      config {
        command = "/home/godadmin/.local/share/venvs/autosub/bin/python"
        args    = ["-u", "local/autosub_canari.py"]
      }

      resources {
        # Réservation (pas plafond : aucun cpu_hard_limit, la tâche peut dépasser). La transcription tiny int8 d'un
        # extrait de 11 s dure ~1,5 s. 31/12 : 500 MHz ne tenaient plus sur la tour (138 à 488 libres), le passage de
        # 17:17Z restait en file ; 100 tient, comme canari-librosa.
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
