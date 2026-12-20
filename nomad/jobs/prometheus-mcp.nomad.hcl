# 585 Serveur MCP du projet Prometheus (prometheus/prometheus-mcp, Apache-2.0, v0.18.0 ; ancien nom
# tjhop/prometheus-mcp-server, repris par l'organisation prometheus) : Hermes lit les mesures, les alertes, les règles et
# les cibles de Prometheus en direct, par MCP, au lieu de fichiers etat/*.txt écrits par des scripts maison (écart 2 de
# l'alignement de Hermes sur sa référence). Oui d'Ocyan 19/12 16:01Z (« je dis oui aux deux »), meilleur de sa catégorie :
# comparaison dans la fiche 585 de docs/SLO_MODULES.json ([R-25]).
#
# Transport HTTP (Streamable HTTP, chemin /mcp), servi seulement sur l'adresse du maillage de la tour ; mesures du serveur
# lui-même sur /metrics (prom_mcp_server_ready, prom_mcp_tool_calls_failed_total, prom_mcp_tool_call_duration_seconds),
# lues par Prometheus par le service Nomad (étiquette « prometheus ») : objectif de Sloth slo/prometheus-mcp.yaml.
# Aucun bloc check : hashicorp/nomad #28813 (Nomad 2.1.1). Pannes connues : docs/erreurs_connues/prometheus_mcp.md.

locals {
  # renovate: datasource=docker depName=ghcr.io/tjhop/prometheus-mcp-server
  prometheus_mcp_image = "0.18.0@sha256:f36084c0b510b8cfb43e03cdaaa83011f3618884b37a4ffe89a46f6241ada0fc"
}

job "prometheus-mcp" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  group "mcp" {
    count = 1

    # contrainte : adresse fixe 100.64.0.2:8021 lue par Hermes du VPS et par Gatus (group_vars/all.yml), à côté de Prometheus (tour, 127.0.0.1:9095) ; plafond : VPS 30 % ([F-18])
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe réservé dans Nomad : aucun autre job ne le prend ; Hermes et Gatus lisent 100.64.0.2:8021.
    network {
      port "mcp" {
        static = 8021
      }
    }

    # Découverte de services intégrée à Nomad (provider nomad, sans Consul) ; l'étiquette « prometheus » fait lire
    # /metrics par Prometheus (nomad_sd_configs du rôle verite), sous job="prometheus-mcp".
    service {
      name     = "prometheus-mcp"
      provider = "nomad"
      port     = "mcp"
      address  = "100.64.0.2"
      tags     = ["prometheus"]
    }

    # Santé du déploiement par l'état de la tâche (aucun bloc check, #28813) ; une version qui ne tient pas est
    # remplacée par la précédente.
    update {
      max_parallel      = 1
      health_check      = "task_states"
      min_healthy_time  = "20s"
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "prometheus-mcp" {
      driver       = "docker"
      kill_timeout = "15s"

      config {
        image = "ghcr.io/tjhop/prometheus-mcp-server:${local.prometheus_mcp_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part.
        cpu_hard_limit = true
        # Réseau de l'hôte : Prometheus en 127.0.0.1:9095, écoute seulement sur l'adresse du maillage.
        network_mode = "host"
        # Tous les outils du serveur (règle « exploiter l'entièreté », 16/12 21:08), sauf trois, raison écrite :
        #  - quit : arrête Prometheus (API de gestion, --web.enable-lifecycle est allumé), le vérificateur de toute la
        #    charte ; un appel de modèle ne doit jamais pouvoir l'éteindre ;
        #  - snapshot, delete_series, clean_tombstones : API d'administration de la base, déjà fermée par décision
        #    d'Ocyan (18/12 18:13Z, Prometheus admin API OFF) ; --dangerous.enable-tsdb-admin-tools reste éteint ;
        #  - list_stores : propre à Thanos, sans objet ici (backend prometheus).
        # Les outils de base (docs_*, query, range_query, metric_metadata, label_names, label_values, series) sont
        # toujours chargés par le serveur ; la liste ci-dessous les complète.
        args = [
          "--mcp.transport=http",
          "--web.listen-address=100.64.0.2:${NOMAD_PORT_mcp}",
          "--prometheus.url=http://127.0.0.1:9095",
          "--prometheus.backend=prometheus",
          "--docs.auto-update",
          "--log.format=json",
          "--mcp.tools=alertmanagers",
          "--mcp.tools=build_info",
          "--mcp.tools=config",
          "--mcp.tools=exemplar_query",
          "--mcp.tools=flags",
          "--mcp.tools=healthy",
          "--mcp.tools=list_alerts",
          "--mcp.tools=list_rules",
          "--mcp.tools=list_targets",
          "--mcp.tools=ready",
          "--mcp.tools=reload",
          "--mcp.tools=runtime_info",
          "--mcp.tools=targets_metadata",
          "--mcp.tools=tsdb_stats",
          "--mcp.tools=wal_replay_status",
        ]
      }

      # Serveur Go d'un seul binaire : petite part de la tour (eau).
      resources {
        cpu        = 200
        memory     = 128
        memory_max = 256
      }

      logs {
        max_files     = 3
        max_file_size = 10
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
