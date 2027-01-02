# 585 serveur MCP du projet Prometheus (prometheus/prometheus-mcp), sonde de travail canari. Toutes les 10 min (heure de
# Toronto), sur la tour, avec le Python systeme. Elle prouve le VRAI metier du module : une VRAIE requete PromQL
# (count(up)) passee par le chemin MCP du serveur (Streamable HTTP, 100.64.0.2:8021/mcp) rend une mesure numerique. Elle
# ouvre une session MCP (initialize + notifications/initialized), appelle l'outil « query », lit la reponse et ne pousse
# le battement Gatus canari-prometheus-mcp en vert que si une mesure numerique finie revient ; sinon rouge tout de suite
# avec la raison. Gatus (VPS) le lit, Prometheus le scrape -> SLO prometheus-mcp-outils-reussis (slo/prometheus-mcp.yaml).
# 35 min sans battement = rouge (dead-man, fenetre de la fiche).
#
# Le canari mesure un appel CONTROLE (count(up)), pas le trafic client ad hoc : une requete cliente mal formee que le
# serveur rejette A RAISON ne compte plus comme une panne du serveur (anomalie corrigee, ancien SLI sur les compteurs
# d'appels globaux). Plus d'image Node a retelecharger (issue 826/730 : 1,8 Go par passage, OOM a 256 Mo) :
# raw_exec Python stdlib, aucune image.
#
# raw_exec user=godadmin : HOME=/tmp (dossier inscriptible). Script et jeton Gatus passent par la variable Nomad
# nomad/jobs/prometheus-mcp-canari (taches/prometheus_mcp_canari_jeton.yml, play « Jobs Nomad ») : le gabarit d'un job ne
# lit aucun fichier de l'hote (hashicorp/nomad #11902). Chemin du script en args RELATIF ("local/…") : un chemin absolu
# "/local/…" casse raw_exec. Pannes connues : docs/erreurs_connues/prometheus_mcp.md.
job "prometheus-mcp-canari" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["*/10 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : le serveur MCP (100.64.0.2:8021) et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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
        destination = "local/prometheus_mcp_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/prometheus-mcp-canari" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/prometheus-mcp-canari" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        MCP_URL     = "http://100.64.0.2:8021/mcp"
        MCP_REQUETE = "count(up)"
        GATUS_URL   = "http://127.0.0.1:18090"
        GATUS_CLE   = "modules_canari-prometheus-mcp"
        HOME        = "/tmp"
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-u", "local/prometheus_mcp_canari.py"]
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
