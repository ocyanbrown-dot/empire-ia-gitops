# Module 173 MoneyPrinterTurbo (« Montage MPT », harry0703/MoneyPrinterTurbo) : moteur de montage vidéo automatique pour
# la machine à argent UGC — un sujet devient un court vertical (script écrit par la passerelle LLM interne, voix Edge-TTS,
# sous-titres, assemblage ffmpeg). Service API FastAPI (python3 main.py), pilote docker, image officielle GHCR figée par
# empreinte. AUCUNE donnée persistante : les rendus vivent dans le disque éphémère de l'alloc, récupérés par l'API ; le
# service n'est épinglé à aucun nœud précis (seule contrainte : hors du VPS, classe « leger », pour protéger Hermes) —
# spread le place sur le nœud non-VPS le plus libre (FOCUS point 3, « l'eau coule » : un nouveau module sans état va là
# où il y a de la place, pas d'office sur la tour). Le canari le retrouve par la découverte
# de services de Nomad (provider nomad), donc le placement reste libre.
#
# LLM : route naturelle (identité « passerelle », comme chaque tâche). La config pointe openai_base_url sur la passerelle
# (nomadVar nomad/jobs, http://100.64.0.1:5798/v1), le jeton signé par Nomad comme clé, l'alias glm-flash. ZÉRO coût LLM
# externe. Voix : Edge-TTS (gratuit, sans clé). Sous-titres : fournisseur edge (pas de Whisper, aucun modèle à télécharger).
# ffmpeg : fourni par l'image (/usr/bin/ffmpeg).
#
# Pexels (vidéos stock, source "pexels" du flux /videos de production) : une clé GRATUITE, OPTIONNELLE, dans la variable
# Nomad nomad/jobs/montage-mpt (clé pexels_api_key). SANS elle le service tourne et le canari prouve le métier avec une
# source "local" (clip synthétique) ; AVEC elle le flux de production va chercher du vrai stock. Le canari NE dépend PAS
# de cette clé.
# Pannes connues : docs/erreurs_connues/montage_mpt.md.

locals {
  # renovate: datasource=docker depName=ghcr.io/harry0703/moneyprinterturbo
  montage_mpt_image = "1.3.14@sha256:ff4d674e1d8170c633b5ad23c0799db0028ae91adf54793151afe46a6fb9024d"
}

job "montage-mpt" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  group "montage" {
    count = 1

    # Service sans état (rendus éphémères) : placement libre par spread sur le nœud non-VPS le plus libre (FOCUS point 3,
    # « l'eau coule »). Seule exclusion : le VPS, pour protéger Hermes.
    # contrainte : hors du VPS (classe « leger », plafond 30 % [F-18]) ; tout autre nœud (tour, portables) est permis.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # Port dynamique en réseau hôte : Nomad réserve un port libre sur le nœud choisi (aucun conflit, placement libre) ;
    # l'app lit NOMAD_PORT_api et écoute dessus ; le canari résout l'adresse réelle par la découverte de services.
    network {
      mode = "host"
      port "api" {}
    }

    ephemeral_disk {
      size = 6000
    }

    service {
      name     = "montage-mpt"
      provider = "nomad"
      port     = "api"

      check {
        type     = "http"
        path     = "/docs"
        interval = "30s"
        timeout  = "10s"

        check_restart {
          limit = 5
          grace = "180s"
        }
      }
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "8m"
      progress_deadline = "12m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "30s"
      mode     = "delay"
    }

    task "montage-mpt" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image        = "ghcr.io/harry0703/moneyprinterturbo:${local.montage_mpt_image}"
        network_mode = "host"
        command      = "python3"
        args         = ["main.py"]
        # L'image démarre la WebUI Streamlit par défaut : on force l'API (main.py -> uvicorn sur listen_port).
        # Config rendue par Nomad, montée à l'emplacement que l'app lit (racine du projet).
        volumes = [
          "local/config.toml:/MoneyPrinterTurbo/config.toml",
        ]
      }

      env {
        IMAGEIO_FFMPEG_EXE = "/usr/bin/ffmpeg"
      }

      # Route naturelle (FOCUS point 3, issue #635) : jeton signé par Nomad (identité « passerelle »), disponible comme
      # NOMAD_TOKEN_passerelle, sert de clé OpenAI vers la passerelle.
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      # config.toml de MoneyPrinterTurbo (clés officielles app/config/config.py). LLM = passerelle interne (base_url +
      # jeton signé + alias glm-flash) ; voix et sous-titres Edge (gratuit) ; ffmpeg de l'image. La clé Pexels (gratuite,
      # optionnelle) n'est injectée QUE si la variable nomad/jobs/montage-mpt existe ; sinon la liste reste vide et le
      # flux de production "pexels" attend la clé (le canari, lui, passe par une source "local").
      template {
        destination = "local/config.toml"
        change_mode = "restart"
        data        = <<-EOT
        listen_host = "0.0.0.0"
        listen_port = {{ env "NOMAD_PORT_api" }}

        [app]
        llm_provider = "openai"
        openai_api_key = "{{ env "NOMAD_TOKEN_passerelle" }}"
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        openai_base_url = "{{ .openai_base_url }}"
        {{- end }}{{ end }}
        openai_model_name = "glm-flash"

        video_source = "pexels"
        {{- if nomadVarExists "nomad/jobs/montage-mpt" }}{{ with nomadVar "nomad/jobs/montage-mpt" }}
        pexels_api_keys = ["{{ .pexels_api_key }}"]
        {{- end }}{{ end }}

        subtitle_provider = "edge"
        ffmpeg_path = "/usr/bin/ffmpeg"
        tls_verify = true
        api_key = ""

        [ui]
        hide_config = false

        [whisper]
        model_size = "large-v3"
        device = "cpu"
        compute_type = "int8"
        EOT
      }

      resources {
        cpu        = 3000
        memory     = 3072
        memory_max = 4096
      }

      logs {
        max_files     = 3
        max_file_size = 15
      }
    }
  }
}
