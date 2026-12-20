# 364 Graphiti (getzep/graphiti, Apache-2.0, décidé par Ocyan 17/12 18:18Z) : serveur MCP officiel de la mémoire
# temporelle des faits et des décisions de Hermes, en job Nomad (Ocyan 19/12 02:32Z : « pars graffiti pour la mise en
# service, la vraie mise en service… c'est mieux d'être lancé avec Nomad »). Pilote docker, image officielle
# zepai/knowledge-graph-mcp figée par empreinte, même réglage que l'ancien service mcp du compose du rôle graphiti_tour.
#
# Ce qui reste hors Nomad, et pourquoi : la base FalkorDB (falkordb/falkordb v4.24.1) reste dans le compose « graphiti »
# de la tour. Ses données sont dans le volume Docker graphiti_falkordb_donnees ; le pilote docker de Nomad ne monte un
# volume Docker nommé (ou un chemin de l'hôte) que si le client l'autorise (plugin docker « volumes { enabled = true } »,
# ou un host_volume), réglage du passage root qui redémarre l'unique serveur Nomad. La bascule de la base se fera dans un
# changement à part (docs/erreurs_connues/graphiti_tour.md, ligne 3), sans jamais recréer le volume vide.
#
# Réglages lus par le rôle graphiti_tour et passés par la variable Nomad « nomad/jobs/graphiti » (API officielle
# /v1/var, posée par le rôle avant chaque soumission) : config.yaml rendu par le rôle (clés officielles de
# mcp_server/config/config.yaml) et FALKORDB_PASSWORD, lu dans le fichier 0600 de la tour (~/.config/empire/graphiti.env),
# jamais dans Git. Une variable change : Nomad réécrit le gabarit et relance la tâche (change_mode restart).
#
# Bascule depuis le compose : ce job est soumis par le play « Jobs Nomad » de site.yml, AVANT le play de Graphiti. Tant
# que l'ancien conteneur graphiti-mcp tient 100.64.0.2:8020, la tâche ne peut pas écouter et Nomad la relance (bloc
# restart). Le rôle graphiti_tour arrête alors l'ancien conteneur, relance l'allocation, attend que /health réponde par
# Nomad, et seulement là retire le conteneur du compose et masque l'ancienne minuterie de preuve. Échec : l'ancien
# conteneur est redémarré, rien n'est perdu (il n'a aucune donnée).
# Pannes connues : docs/erreurs_connues/graphiti_tour.md.

locals {
  # renovate: datasource=docker depName=zepai/knowledge-graph-mcp
  graphiti_image_mcp = "1.1.5-standalone@sha256:2058a15ab170f2c1028e67971c810444b269bda26fd4b0e0fbdcbcb086e5d597"
}

job "graphiti" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "mcp" {
    count = 1

    # Base FalkorDB servie en 127.0.0.1:16379 de la tour, adresse d'écoute 100.64.0.2:8020 du maillage (graphiti_hote,
    # lue par Hermes, Gatus et maillage_preuve), bout du tunnel glm-vers-tour (GLM flash) et conteneur honcho-ollama.
    # contrainte : données et adresses sur la tour seulement : volume Docker graphiti_falkordb_donnees (FalkorDB) et 100.64.0.2
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe réservé dans Nomad : Hermes (VPS), la sonde Gatus graphiti-sante et maillage_preuve lisent
    # 100.64.0.2:8020 (group_vars/all.yml, graphiti_hote et graphiti_port). Aucun autre job ne peut le prendre.
    network {
      port "mcp" {
        static = 8020
      }
    }

    # Découverte de services intégrée à Nomad (provider nomad, sans Consul). Même sonde que l'ancien compose : /health
    # officiel sur l'adresse où le serveur écoute vraiment. 3 échecs d'affilée : Nomad relance la tâche.
    service {
      name     = "graphiti-mcp"
      provider = "nomad"
      port     = "mcp"
      address  = "100.64.0.2"

      check {
        type     = "http"
        path     = "/health"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "90s"
        }
      }
    }

    # Une seule copie (port fixe) : l'ancienne allocation s'arrête avant la nouvelle ; une version qui ne devient pas
    # saine est remplacée par la précédente (auto_revert).
    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    # Assez d'essais pour la bascule (l'ancien conteneur tient le port quelques minutes) sans rester des heures sans
    # nouvel essai : 20 essais par 30 min, 20 s entre deux.
    restart {
      attempts = 20
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "graphiti-mcp" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image = "zepai/knowledge-graph-mcp:${local.graphiti_image_mcp}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part
        # resources.cpu, même quand la machine a du CPU libre (quota CFS, option officielle du pilote docker).
        cpu_hard_limit = true
        # Réseau de l'hôte, comme l'ancien compose : le serveur joint FalkorDB (127.0.0.1:16379), la passerelle GLM par
        # le tunnel (127.0.0.1:25798) et Ollama de la tour, et n'écoute que sur l'adresse du maillage.
        network_mode = "host"

        # Panne connue getzep/graphiti #1736 : CONFIG_PATH est écrasé par la valeur par défaut de --config. Le fichier
        # rendu par Nomad est donc monté là où le serveur le lit vraiment (chemin par défaut de l'image), comme le compose.
        mount {
          type     = "bind"
          source   = "local/config.yaml"
          target   = "/app/mcp/config/config.yaml"
          readonly = true
        }

        # La sonde Docker de l'image vise 0.0.0.0 (port par défaut) et serait fausse ici ; la santé est celle du bloc
        # service (même /health, sur 100.64.0.2:8020). Réglage officiel du pilote (hashicorp/nomad #14068).
        healthchecks {
          disable = true
        }
      }

      env {
        CONFIG_PATH     = "/app/mcp/config/config.yaml"
        SEMAPHORE_LIMIT = "1"
        # L'image pose SERVER__HOST=0.0.0.0, qui passe avant config.yaml : redit ici pour n'écouter que sur le maillage.
        SERVER__HOST = "100.64.0.2"
        SERVER__PORT = "8020"
        BROWSER      = "1"
      }

      # config.yaml rendu par le rôle graphiti_tour (Ollama lu dans Docker, GLM flash, FalkorDB), sans secret : le mot de
      # passe y reste « ${FALKORDB_PASSWORD} », lu par le serveur dans son environnement.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/graphiti" }}{{ .config_yaml }}{{ end }}
        EOT
        destination = "local/config.yaml"
        change_mode = "restart"
      }

      # Mot de passe de FalkorDB : variable Nomad posée par le rôle depuis le fichier 0600 de la tour, jamais Git.
      template {
        data        = <<-EOT
        FALKORDB_PASSWORD={{ with nomadVar "nomad/jobs/graphiti" }}{{ .FALKORDB_PASSWORD }}{{ end }}
        EOT
        destination = "secrets/graphiti.env"
        env         = true
        change_mode = "restart"
      }

      # Part de la tour (eau) : même borne mémoire que l'ancien compose (1 Go au plus).
      resources {
        cpu        = 500
        memory     = 512
        memory_max = 1024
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
