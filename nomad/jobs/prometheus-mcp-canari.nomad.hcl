# 585 serveur MCP du projet Prometheus : canari de bout en bout (charte, niveau 5 condition d ; issue #238).
# Toutes les 10 min, MCP Inspector en ligne de commande (modelcontextprotocol/inspector, MIT, client officiel du projet
# MCP) appelle l'outil build_info du serveur par le maillage, comme Hermes (outil que Hermes n'appelle pas : l'appel du
# canari se lit seul). Le serveur compte l'appel lui-même (prom_mcp_tool_call_duration_seconds et
# prom_mcp_tool_calls_failed_total, étiquette tool_name) ; Prometheus le lit : preuve canari de la fiche 585.
# Le cache npm de chaque machine garde le paquet entre deux exécutions (téléchargé une fois par version).

locals {
  # renovate: datasource=npm depName=@modelcontextprotocol/inspector
  inspector_version = "2.20.0"
  # Variante -slim (issue 826) : Nomad efface l'image entre deux passages, chaque passage la retélécharge ; l'image
  # complète (447 Mo compressés, contre 83) prenait 1,8 Go du SSD de la tour à chaque fois.
  # renovate: datasource=docker depName=node
  node_image = "24.24.0-trixie-slim@sha256:fc3d17e5f2086c620cceb5410af6a7b1e44e6e3079865fbd991101784c896fe6"
}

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
    # contrainte : plafond : VPS 55 % ([F-18]) ; le paquet npm et node ne tournent que sur la tour ou le portable
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : image Docker (pilote docker sain sur la machine)
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "appel-query" {
      driver       = "docker"
      kill_timeout = "10s"

      config {
        image = "node:${local.node_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part.
        cpu_hard_limit = true
        # Réseau de l'hôte : le serveur MCP écoute sur l'adresse du maillage 100.64.0.2:8021 (job prometheus-mcp).
        network_mode = "host"
        volumes      = ["/var/cache/empire-npm:/root/.npm"]
        command      = "npx"
        args = ["--yes", "@modelcontextprotocol/inspector@${local.inspector_version}", "--cli",
                "http://100.64.0.2:8021/mcp", "--transport", "http",
                "--method", "tools/call", "--tool-name", "build_info"]
      }

      # 23/12 02:30Z : à 256 Mo, chaque exécution était tuée faute de mémoire (nomad_client_allocs_oom_killed = 1, issue
      # #730). La réserve reste 256 (placement inchangé) ; memory_max laisse npx et l'Inspector monter à 512.
      resources {
        cpu        = 200
        memory     = 256
        memory_max = 512
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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
