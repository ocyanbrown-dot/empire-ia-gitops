# Embedder dédié sur portable1 (idle, reste allumé, load ~0.3, 2 cœurs libres) : sort les embeddings nomic du CPU
# saturé de la tour (load 8-12 sur 4 cœurs). Graphiti (serveur MCP sur la tour) l'atteint par le maillage à
# http://100.64.0.4:11434 (voir graphiti_tour_ollama_url_forcee du rôle graphiti_tour). Même modèle que la tour
# (nomic-embed-text, 768 dims) → les vecteurs déjà enregistrés restent valides. Prouvé en direct le 23/12 :
# embed ~3,8 s à chaud sur portable1 contre des minutes sur la tour saturée ; la preuve métier graphiti-preuve
# est passée verte après la bascule. Soumis par le play « Jobs Nomad » de site.yml (tout fichier de nomad/jobs).
locals {
  # Digest figé = celui que la tour (honcho-ollama) ET portable1 font déjà tourner le 23/12 : aucun re-pull.
  img_ollama = "ollama/ollama:latest@sha256:d7edb5650ebf7affccf385e66c64dd65c73bb4d49b8d56f9d1250f5873ffcc06"
}

job "ollama-embed" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  # Premier pull sur un nœud neuf peut être lent (image ~3 Go) : deadline de déploiement large pour ne pas
  # marquer "unhealthy" pendant le pull. Sans effet quand l'image est déjà en cache (cas courant).
  update {
    healthy_deadline  = "45m"
    progress_deadline = "50m"
    min_healthy_time  = "10s"
  }

  group "embed" {
    count = 1

    # contrainte : hors du VPS (classe « leger ») — l'embedder ne doit jamais peser sur le VPS (plafond 55 %, F-18)
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : portable1 nommément — nœud toujours allumé, idle, 2 cœurs libres (jamais l'EliteBook qui dort ni la tour saturée)
    constraint {
      attribute = "${node.unique.name}"
      value     = "empire-ia-portable1"
    }

    ephemeral_disk {
      size = 2000
    }

    restart {
      attempts = 3
      interval = "10m"
      delay    = "15s"
      mode     = "fail"
    }

    task "serve" {
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image              = local.img_ollama
        network_mode       = "host"
        image_pull_timeout = "40m"
        # Volume docker nommé pour /root/.ollama : le modèle nomic-embed-text survit à tout redéploiement
        # (sinon chaque nouvel alloc le re-tire ~274 Mo sur l'internet lent de portable1). Posé le 23/12 :
        # un redéploiement ne doit plus JAMAIS couper l'embedder le temps d'un pull de modèle.
        mount {
          type   = "volume"
          target = "/root/.ollama"
          source = "ollama-embed-models"
        }
      }
      env {
        # Écoute sur l'adresse du maillage de portable1 (jamais 0.0.0.0 : pas d'exposition sur le LAN domestique).
        OLLAMA_HOST         = "100.64.0.4:11434"
        OLLAMA_KEEP_ALIVE   = "30m"
        OLLAMA_NUM_PARALLEL = "1"
      }
      resources {
        cpu        = 2000
        memory     = 1024
        memory_max = 2560
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    # Tire nomic-embed-text une fois le serveur prêt (poststart, s'arrête après).
    # L'image ollama/ollama n'a PAS « curl » : on teste la disponibilité du serveur avec « ollama list »
    # (le binaire ollama est dans l'image et parle au serveur via OLLAMA_HOST), pas avec curl.
    task "pull" {
      lifecycle {
        hook    = "poststart"
        sidecar = false
      }
      driver = "docker"
      config {
        image              = local.img_ollama
        network_mode       = "host"
        image_pull_timeout = "40m"
        entrypoint         = ["/bin/sh", "-c"]
        args               = ["until ollama list >/dev/null 2>&1; do sleep 2; done; ollama pull nomic-embed-text && ollama list"]
      }
      env {
        OLLAMA_HOST = "100.64.0.4:11434"
      }
      resources {
        cpu    = 200
        memory = 128
      }
      logs {
        max_files     = 1
        max_file_size = 3
      }
    }
  }
}
