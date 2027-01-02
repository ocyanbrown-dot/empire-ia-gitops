# Module 173 MoneyPrinterTurbo (« Montage MPT »), sonde de travail canari. Toutes les 6 h (heure de Toronto), sur la tour,
# prouve le VRAI métier du module, SANS clé externe : un sujet devient un court VERTICAL FINI. La sonde synthétise un petit
# clip vertical avec ffmpeg (matière "local", aucune dépendance réseau), le téléverse au service, puis — VRAIE entrée
# métier UGC — écrit le SCRIPT à partir du sujet par GLM (modèle glm-5-3-uncensored, porte agentgateway voie OpenAI,
# joignable depuis la tour en 127.0.0.1:25798 via le tunnel glm-vers-tour) ; si la porte ne répond pas, repli sur un
# script par défaut (le montage reste prouvé, le niveau ne dépend jamais du LLM). Elle demande alors un montage (POST
# /videos, source "local", script fourni) — le service pose la voix Edge-TTS, grave les sous-titres, assemble en ffmpeg —
# attend la fin, télécharge le rendu et vérifie par ffprobe
# un flux vidéo 9:16 + un flux audio + une durée réelle. Verdict -> battement Gatus canari-montage-mpt (tunnel
# gatus-vers-tour, 127.0.0.1:18090). Gatus (VPS) le lit, Prometheus le scrape -> SLO montage-mpt-travail
# (slo/montage-mpt.yaml). Fenêtre 26 h (fiche) : 26 h sans battement = rouge.
#
# raw_exec user=godadmin sur la tour : ffmpeg/ffprobe y sont (module 47, déport tour) et le tunnel gatus-vers-tour écoute
# sur 127.0.0.1:18090. La sonde (Python de la bibliothèque standard, /usr/bin/python3) résout l'adresse réelle du service
# par la découverte de services de Nomad (le service montage-mpt n'est épinglé à aucun nœud). Script et jeton Gatus par la
# variable Nomad nomad/jobs/canari-montage-mpt (taches/mpt_canari_jeton.yml, play « Jobs Nomad »). Chemin du script en
# args RELATIF ("local/…") : un chemin absolu "/local/…" casse raw_exec.
job "canari-montage-mpt" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["23 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : ffmpeg/ffprobe (module 47) et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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
        destination = "local/mpt_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-montage-mpt" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-montage-mpt" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        NOMAD_ADDR   = "http://100.64.0.2:4646"
        MPT_SUJET    = "Three quick reasons morning sunlight boosts your energy"
        MPT_VOICE    = "en-US-JennyNeural-Female"
        FFMPEG_BIN   = "/usr/bin/ffmpeg"
        FFPROBE_BIN  = "/usr/bin/ffprobe"
        GATUS_URL    = "http://127.0.0.1:18090"
        GATUS_CLE    = "modules_canari-montage-mpt"
        # porte LLM agentgateway, voie OpenAI, joignable depuis la tour par le tunnel glm-vers-tour (127.0.0.1:25798) :
        # SUJET -> SCRIPT par GLM. Repli sur le script par défaut si la porte ne répond pas (montage quand même prouvé).
        LLM_DOOR     = "http://127.0.0.1:25798/v1"
        LLM_MODELE   = "glm-5-3-uncensored"
        LLM_APPELANT = "manuel"
        HOME         = "/tmp"
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-u", "local/mpt_canari.py"]
      }

      # 31/12 : 600 MHz ne tenaient plus sur la tour (188 à 488 libres), le passage de 17:23Z restait en file. Le montage
      # se fait dans le job montage-mpt ; la sonde attend surtout sa réponse (25 MHz au plus dans les relevés).
      resources {
        cpu    = 150
        memory = 512
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
