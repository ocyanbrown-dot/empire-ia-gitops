# 364 Graphiti : preuve de travail (charte, niveau 5), en job Nomad périodique (Ocyan 19/12 02:32Z, « la vraie mise en
# service… c'est mieux d'être lancé avec Nomad »). Remplace la minuterie systemd graphiti-preuve de la tour.
#
# Ce que la preuve montre, dans le groupe à part canari-graphiti (vidé au début de chaque passage) : un fait daté T1
# (« Pivert travaille pour Alpha ») écrit, un fait daté T2 qui le remplace, puis, relu par le serveur MCP, le fait Alpha
# INVALIDE avec la date T2 (invalid_at), le fait Beta valide, et la recherche temporelle (invalid_at_after) qui retrouve
# le fait Alpha. Vert seulement si les trois tiennent : battement Gatus memoire_graphiti-preuve (rouge tout de suite si la
# preuve échoue, rouge après 7 h sans battement). Le relevé (une ligne JSON) est dans le journal de l'allocation.
# Client indépendant du serveur : le paquet officiel mcp de l'image (même version que le serveur), dans une allocation à
# part, qui lit le serveur par le maillage comme Hermes.
#
# Script : roles/graphiti_tour/files/preuve_graphiti.py (pièce du dépôt, ci/regles/pieces_depot.txt), passé par la
# variable Nomad « nomad/jobs/graphiti-preuve » avec le jeton Gatus (posée par le rôle graphiti_tour, jamais dans Git).
#
# Heure : 03:17, 09:17, 15:17, 21:17 (Toronto), décalée de 3 h sur l'ancienne minuterie (00/6:17) pour que les deux ne se
# croisent jamais dans le même groupe canari pendant la bascule. prohibit_overlap : jamais deux preuves à la fois.
# Aucun nouvel essai ni replacement : une preuve rouge reste rouge (Gatus) et ne redépense pas le quota GLM.

locals {
  # renovate: datasource=docker depName=zepai/knowledge-graph-mcp
  graphiti_image_mcp = "1.1.5-standalone@sha256:2058a15ab170f2c1028e67971c810444b269bda26fd4b0e0fbdcbcb086e5d597"
}

job "graphiti-preuve" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["17 3/6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "preuve" {
    # La preuve pousse son battement au Gatus du VPS par le tunnel gatus-vers-tour (127.0.0.1:18090 de la tour seulement,
    # Gatus n'est pas ouvert sur le maillage) ; l'image MCP (plus de 1 Go) n'est tirée que sur la tour, jamais sur le VPS.
    # contrainte : tunnel gatus-vers-tour sur la tour seulement ; plafond : VPS 30 % ([F-18]), pas d'image MCP tirée là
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

    task "preuve" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image = "zepai/knowledge-graph-mcp:${local.graphiti_image_mcp}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part
        # resources.cpu, même quand la machine a du CPU libre (quota CFS, option officielle du pilote docker).
        cpu_hard_limit = true
        # Réseau de l'hôte : serveur MCP sur 100.64.0.2:8020 (maillage), Gatus par le tunnel en 127.0.0.1:18090.
        network_mode = "host"
        entrypoint   = ["/app/mcp/.venv/bin/python"]
        args = ["/local/preuve_graphiti.py",
                "--url", "http://100.64.0.2:8020/mcp/",
                "--groupe", "canari-graphiti",
                # 5400 s (90 min) : fenêtre d'attente du SERVEUR graphiti (la tâche canari ne fait que sonder). Le serveur
                # traite les 2 add_memory en série (SEMAPHORE_LIMIT=1) : embedder nomic CPU + extraction GLM, 8 à 13 min
                # l'épisode, davantage sous charge. 1500 s coupait avant la fin du 2e (24/12) ; depuis, ~10 modules de plus
                # sont EN SERVICE (tour plus contendue) et 3000 s ne suffisait plus — passage du 31/12 09:17 coupé à 52 min
                # (« episodes-non-traites » alors que le métier réussit, #941). La contention de fond relève de #1010 +
                # rééquilibreur. prohibit_overlap + cron 6 h (360 min) : un passage de 90 min ne croise jamais le suivant.
                "--attente", "5400",
                "--gatus", "http://127.0.0.1:18090",
                "--cle", "memoire_graphiti-preuve"]

        # Pas de serveur dans ce conteneur : la sonde Docker de l'image n'a rien à lire (hashicorp/nomad #14068).
        healthchecks {
          disable = true
        }
      }

      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/graphiti-preuve" }}{{ .preuve_graphiti }}{{ end }}
        EOT
        destination = "local/preuve_graphiti.py"
        perms       = "0755"
        # Une preuve en cours n'est jamais relancée par un changement de la variable (elle n'a aucun nouvel essai) :
        # le script ou le jeton changé sert à la preuve suivante.
        change_mode = "noop"
      }

      # GATUS_TOKEN passe par l'environnement, jamais par les arguments.
      template {
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/graphiti-preuve" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
      }

      resources {
        cpu        = 100
        memory     = 256
        memory_max = 512
      }

      logs {
        max_files     = 2
        max_file_size = 5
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
