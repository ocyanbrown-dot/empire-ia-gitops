# Embedder nomic-embed-text SUR CHAQUE APPAREIL Linux toujours allumé (job système) : sort les embeddings du CPU
# saturé de la tour. Un embedder par nœud, écoutant sur SON adresse de maillage ${meta.maillage_ip}:11434 (jamais
# 0.0.0.0 : pas d'exposition sur le LAN domestique). Graphiti (serveur MCP sur la tour) atteint portable1 à
# http://100.64.0.4:11434 (graphiti_tour_ollama_url_forcee) ; les autres servent les charges locales de leur nœud.
# Même modèle partout (nomic-embed-text, 768 dims) → vecteurs déjà enregistrés valides. Prouvé en direct le 23/12 :
# embed ~3,8 s à chaud sur portable1. Soumis par le play « Jobs Nomad » de site.yml (tout fichier de nomad/jobs).
#
# Nœuds visés (Ocyan 23/12 « un embedder par appareil + elitebook ×2 ») : portable1-4 + portable_linux (elitebook).
# EXCLUS : la tour (classe calcul, saturée — c'est elle qu'on décharge) et le VPS (classe leger, plafond 55 %, F-18),
# écartés par la contrainte de nom ci-dessous. Volume docker nommé par nœud → le modèle survit aux redéploiements.
locals {
  # Digest figé = celui que la tour et portable1 font déjà tourner le 23/12. Pré-pull sur les nouveaux nœuds avant bascule.
  img_ollama = "ollama/ollama:latest@sha256:d7edb5650ebf7affccf385e66c64dd65c73bb4d49b8d56f9d1250f5873ffcc06"
}

job "ollama-embed" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 50

  # contrainte : Linux (l'image ollama est un binaire Linux).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  # contrainte : le nœud annonce son adresse de maillage (sinon on ne saurait pas sur quelle IP écouter).
  constraint {
    attribute = "${meta.maillage_ip}"
    operator  = "is_set"
  }

  # contrainte : hors du VPS (classe « leger ») — l'embedder ne doit jamais peser sur le VPS (plafond 55 %, F-18).
  # Redondant avec le regexp ci-dessous (qui ne retient que les portables + elitebook), mais explicite pour la charte.
  constraint {
    attribute = "${node.class}"
    operator  = "!="
    value     = "leger"
  }

  # contrainte : seulement les 5 appareils de travail toujours allumés — jamais la tour (saturée) ni le VPS (plafond).
  constraint {
    attribute = "${node.unique.name}"
    operator  = "regexp"
    value     = "^(empire-ia-portable[1-4]|portable_linux)$"
  }

  # Premier pull sur un nœud neuf peut être lent (image ~3 Go) : deadline large. Sans effet quand l'image est en cache.
  update {
    max_parallel      = 2
    health_check      = "task_states"
    healthy_deadline  = "45m"
    progress_deadline = "50m"
    min_healthy_time  = "10s"
  }

  group "embed" {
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
        # (par nœud ; sinon chaque nouvel alloc le re-tire ~274 Mo). Un redéploiement ne coupe plus l'embedder.
        mount {
          type   = "volume"
          target = "/root/.ollama"
          source = "ollama-embed-models"
        }
      }
      env {
        # Écoute sur l'adresse de maillage DU NŒUD (jamais 0.0.0.0 : pas d'exposition sur le LAN domestique).
        OLLAMA_HOST       = "${meta.maillage_ip}:11434"
        OLLAMA_KEEP_ALIVE = "30m"
        # ×2 (Ocyan 23/12) : chaque appareil sert 2 embeddings simultanés ; l'elitebook (8 cœurs logiques) comme les
        # portables (embeds courts, modèle minuscule). Un seul serveur par IP:11434 ; le parallélisme se règle ici.
        OLLAMA_NUM_PARALLEL = "2"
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

    # Tire nomic-embed-text une fois le serveur prêt (poststart, s'arrête après). L'image ollama n'a PAS « curl » :
    # on teste la disponibilité du serveur avec « ollama list » (binaire ollama dans l'image, parle via OLLAMA_HOST).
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
        OLLAMA_HOST = "${meta.maillage_ip}:11434"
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
