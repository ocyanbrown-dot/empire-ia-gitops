# Module 278 Scrapling (D4Vinci/Scrapling, BSD-3), sonde de travail canari. Toutes les 6 h (heure de Toronto), sur la
# tour, avec le Python du venv officiel scrapling (roles/outils_utilisateur : scrapling[fetchers]==0.5.4 + markdownify),
# prouve le VRAI métier du module : une adresse (example.com, RFC 2606, page statique stable) est rendue par Scrapling
# en Markdown NON VIDE portant le titre attendu. Verdict -> battement Gatus canari-scrapling (tunnel gatus-vers-tour,
# 127.0.0.1:18090). Gatus (VPS) le lit, Prometheus le scrape -> SLO scrapling-travail (slo/scrapling.yaml). Fenêtre 26 h
# (fiche) : 26 h sans battement = rouge (dead-man).
#
# raw_exec user=godadmin : le venv appartient à godadmin ; Scrapling Fetcher = curl_cffi (HTTP pur, AUCUN navigateur,
# mode anti-robot ÉTEINT, Ocyan 16/12 01:25). Script et jeton Gatus passent par la variable Nomad nomad/jobs/canari-scrapling
# (taches/scrapling_canari_jeton.yml, play « Jobs Nomad ») : le gabarit d'un job ne lit aucun fichier de l'hôte
# (hashicorp/nomad #11902). Chemin du script en args RELATIF ("local/…") : un chemin absolu "/local/…" casse raw_exec.
job "canari-scrapling" {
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

    # contrainte : le venv scrapling et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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
        destination = "local/scrapling_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-scrapling" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-scrapling" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        SCRAPLING_URL  = "https://example.com"
        TITRE_ATTENDU  = "Example Domain"
        GATUS_URL      = "http://127.0.0.1:18090"
        GATUS_CLE      = "modules_canari-scrapling"
        HOME           = "/tmp"
      }

      config {
        command = "/home/godadmin/.local/share/venvs/scrapling/bin/python"
        args    = ["-u", "local/scrapling_canari.py"]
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
