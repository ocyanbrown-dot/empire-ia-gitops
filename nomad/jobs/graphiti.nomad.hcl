# 364 Graphiti (getzep/graphiti, Apache-2.0, décidé par Ocyan 17/12 18:18Z) : serveur MCP officiel de la mémoire
# temporelle des faits et des décisions de Hermes, en job Nomad (Ocyan 19/12 02:32Z : « pars graffiti pour la mise en
# service, la vraie mise en service… c'est mieux d'être lancé avec Nomad »). Pilote docker, image officielle
# zepai/knowledge-graph-mcp figée par empreinte, même réglage que l'ancien service mcp du compose du rôle graphiti_tour.
#
# La base FalkorDB (falkordb/falkordb v4.24.1) est le groupe « falkordb » de ce job depuis le 20/12 (Ocyan 20/12 00:23Z :
# « Quand je dis tout sur Nomad, c'est tout [...] Convertis [...] filecalldb [FalkorDB] [...] en job nomade »). Même
# image, même volume Docker graphiti_falkordb_donnees (monté par le pilote docker, volumes permis sur les clients
# depuis cAdvisor), même adresse 127.0.0.1:16379 : les données ne sont jamais recréées
# (docs/erreurs_connues/graphiti_tour.md, lignes 3 et 12).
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
#
# NOTE ADOPTION LIVE (fichier de travail, PAS déployé) : ce HCL a été aligné sur le job graphiti VIVANT (Version 16)
# pour ne garder aucune dérive de resources. Écarts adoptés depuis le dépôt figé au 21/12 : voir les tâches falkordb et
# graphiti-mcp (right-size CPU/mémoire + cpu_hard_limit=false). L'image/empreinte n'est PAS touchée (déjà identique).

locals {
  # renovate: datasource=docker depName=zepai/knowledge-graph-mcp
  graphiti_image_mcp = "1.1.5-standalone@sha256:2058a15ab170f2c1028e67971c810444b269bda26fd4b0e0fbdcbcb086e5d597"
  # Retour à v4.24.1 (18/12, cause relevée par etat/graphiti_cause.txt) : le volume falkordb_donnees contient des écritures
  # de graphe au format d'effets 2, écrites par v4.24.1. FalkorDB 6.2.1 (Valkey comme Redis) ne lit que le format 3 et
  # s'arrête au chargement (« effects buffer is version 2, this build reads 3 », 23 redémarrages). Passer en 6.x demande
  # d'abord une migration du volume, jamais une suppression. Renovate peut proposer la montée, sans fusion automatique.
  # renovate: datasource=docker depName=falkordb/falkordb
  graphiti_image_falkordb = "v4.24.1@sha256:09eb92b7de471eb83ead7781d1499fde5671115117c88ff20037af45b10654d4"
}

job "graphiti" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  # Base FalkorDB de Graphiti : un seul serveur à la fois sur le volume (redis-server ouvre son port avant de lire ses
  # données : tant que l'ancien conteneur du compose tient 127.0.0.1:16379, la tâche s'arrête sans toucher au volume,
  # et le rôle graphiti_tour fait la bascule, voir l'en-tête).
  group "falkordb" {
    count = 1

    # contrainte : données sur la tour seulement : volume Docker graphiti_falkordb_donnees de la tour (graphe de Hermes, jamais recréé vide)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Ports fixes réservés dans Nomad, sur le bouclage seulement (redis-server --bind 127.0.0.1) : le serveur MCP du
    # groupe mcp et la preuve lisent 127.0.0.1:16379 ; le navigateur officiel de l'image écoute sur 13000 (3000 est pris
    # sur la tour).
    network {
      port "redis" {
        static = 16379
      }
      port "navigateur" {
        static = 13000
      }
    }

    # Nomad (provider nomad) ne sonde qu'en tcp ou http : ouverture du port ici. La sonde qui lit la réponse est la
    # preuve de bout en bout graphiti-preuve (écrit puis relit un fait dans la base, battement Gatus graphiti-preuve).
    service {
      name     = "graphiti-falkordb"
      provider = "nomad"
      port     = "redis"
      address  = "127.0.0.1"

      check {
        type     = "tcp"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "60s"
        }
      }
    }

    # Une seule copie sur le volume : l'ancienne allocation s'arrête avant la nouvelle.
    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    restart {
      attempts = 20
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "falkordb" {
      driver = "docker"
      # Arrêt propre : redis-server écrit son instantané et ferme son journal AOF avant de sortir.
      kill_timeout = "60s"

      config {
        image = "falkordb/falkordb:${local.graphiti_image_falkordb}"
        # Live v16 : plafond CFS dur désactivé sur cette tâche — adopté tel quel (le dépôt figé portait true).
        cpu_hard_limit = false
        network_mode   = "host"
        # Volume Docker nommé du compose « graphiti » : mêmes données, jamais recréé.
        mount {
          type   = "volume"
          source = "graphiti_falkordb_donnees"
          target = "/var/lib/falkordb/data"
        }
      }

      env {
        BROWSER = "1"
        PORT    = "13000"
      }

      # run.sh officiel de l'image : REDIS_ARGS passe à redis-server. Mot de passe exigé, journal AOF, bouclage seulement.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/graphiti" }}FALKORDB_PASSWORD={{ .FALKORDB_PASSWORD }}
        REDIS_ARGS=--requirepass {{ .FALKORDB_PASSWORD }} --appendonly yes --bind 127.0.0.1 --port 16379{{ end }}
        EOT
        destination = "secrets/falkordb.env"
        env         = true
        change_mode = "restart"
      }

      # Right-size adopté du live v16 : part CPU 80, mémoire garantie 95 Mo, plafond 1 Go (dépôt figé : 1000/512/1024).
      resources {
        cpu        = 80
        memory     = 95
        memory_max = 1024
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }

      # Route naturelle (FOCUS point 3, issue #635) : jeton signé par Nomad et variables standard des SDK, comme
      # chaque tâche (la base n'appelle aucun modèle ; le bloc est le même partout).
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

        # Le serveur met jusqu'à 4 min à répondre quand la tour est chargée (mesuré le 02/01, #1150). À 90 s, Nomad le
        # tuait avant la fin de son démarrage et auto_revert annulait chaque déploiement.
        check_restart {
          limit = 3
          grace = "5m"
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
        # Live v16 : plafond CFS dur désactivé sur cette tâche — adopté tel quel (le dépôt figé portait true, avec la
        # note Ocyan 19/12 03:26Z « respecter les limites » ; le live right-sizé ne pose pas de quota CFS dur).
        cpu_hard_limit = false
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

      # Right-size adopté du live v16 : part CPU 80, mémoire garantie 345 Mo, plafond 2 Go (dépôt figé : 500/512/1024).
      resources {
        cpu        = 80
        memory     = 256
        memory_max = 2048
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
