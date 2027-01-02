# Embedder nomic-embed-text SUR CHAQUE APPAREIL Linux toujours allumé (job système) : sort les embeddings du CPU
# saturé de la tour. Un embedder par nœud, écoutant sur SON adresse de maillage ${meta.maillage_ip} (jamais 0.0.0.0 :
# pas d'exposition sur le LAN domestique). Les clients (Honcho, Graphiti, BERTopic) ne pointent PLUS un portable en dur :
# ils passent par la porte LiteLLM porte-embeddings (nomad/jobs/porte-embeddings) qui répartit sur tous ces embedders
# et met à l'écart un appareil en échec. Même modèle partout (nomic-embed-text, 768 dims) → vecteurs déjà valides.
#
# PORT 11435 PARTOUT (pas 11434) : sur portable_linux (WSL2 sur l'hôte Windows « portable »), le 11434 est déjà pris par
# un processus Windows via le réseau miroir WSL2 → bind EADDRINUSE, invisible à `ss` Linux (vérifié en direct 28/12, c'est
# pourquoi l'alloc y échouait). Une étiquette de port Nomad ne peut pas varier par nœud (static n'accepte pas d'interpolation),
# donc on uniformise sur 11435, libre sur tous les nœuds. Aucun client ne vise un portable:11434 en dur : tout passe par LiteLLM.
#
# SANTÉ = VRAI VECTEUR : /api/tags répond 200 même quand l'embedder est figé (prouvé en direct 28/12 : .4 et .6 figés,
# /api/embed en timeout >30 s mais /api/tags 200). Le contrôle POST /api/embed ci-dessous + check_restart redémarre un
# embedder figé. La répartition LiteLLM contourne un appareil figé entre deux redémarrages ; les deux couches se cumulent.
#
# Nœuds visés : portable1-4 + portable_linux. EXCLUS : la tour (classe calcul, saturée — c'est elle qu'on décharge) et le
# VPS (classe leger, plafond 55 %, F-18), écartés par la contrainte de nom. Volume docker nommé par nœud → modèle persistant.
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

  # Redondant avec le regexp ci-dessous (qui ne retient que les portables + elitebook), mais explicite pour la charte.
  # contrainte : hors du VPS (classe « leger ») — l'embedder ne doit jamais peser sur le VPS (plafond 55 %, F-18).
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
    # Port d'étiquette Nomad réservé sur chaque nœud pour que le service/contrôle sache où taper. 11435 (pas 11434, pris
    # sur portable_linux). mode host : ollama lie lui-même ${meta.maillage_ip}:11435 via OLLAMA_HOST (jamais 0.0.0.0).
    network {
      mode = "host"
      port "api" {
        static = 11435
      }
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
      driver         = "docker"
      kill_timeout   = "30s"
      shutdown_delay = "5s"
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
        # Écoute sur l'adresse de maillage DU NŒUD, port 11435 (jamais 0.0.0.0 : pas d'exposition sur le LAN domestique).
        OLLAMA_HOST       = "${meta.maillage_ip}:11435"
        OLLAMA_KEEP_ALIVE = "30m"
        # 1 seul embed à la fois : les portables natifs n'ont que 2,6 Go de RAM et partaient en swap à ×2 sous les gros
        # lots (figeage /api/embed prouvé 28/12). La porte LiteLLM répartit entre nœuds, donc un seul slot par nœud suffit.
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

      # Santé = VRAI VECTEUR (Ocyan 28/12) : POST /api/embed demande un vrai embed. /api/tags ment (200 même figé).
      # check_restart redémarre l'embedder quand l'embed échoue/fige. Enregistré sur le maillage du nœud, à son port.
      service {
        name     = "ollama-embed"
        provider = "nomad"
        address  = "${meta.maillage_ip}"
        port     = "api"

        check {
          name     = "vrai-vecteur"
          type     = "http"
          method   = "POST"
          path     = "/api/embed"
          body     = "{\"model\":\"nomic-embed-text\",\"input\":\"canari-sante\"}"
          # timeout 30 s : un embed réel sous charge (lot en cours, 1 seul slot) tient sous 30 s ; un embedder VRAIMENT
          # figé dépasse (prouvé 28/12 : >30 s). 4 échecs consécutifs (~3 min) → check_restart. interval > timeout.
          interval = "45s"
          timeout  = "30s"

          header {
            Content-Type = ["application/json"]
          }

          check_restart {
            # grace large = premier pull (~274 Mo) + chargement du modèle sur un nœud froid (portable_linux surtout).
            limit = 4
            grace = "300s"
          }
        }
      }
    }

    # Tire nomic-embed-text une fois le serveur prêt (poststart, s'arrête après). L'image ollama n'a PAS « curl » :
    # on teste la disponibilité du serveur avec « ollama list » (binaire ollama dans l'image, parle via OLLAMA_HOST).
    task "pull" {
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
        OLLAMA_HOST = "${meta.maillage_ip}:11435"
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
