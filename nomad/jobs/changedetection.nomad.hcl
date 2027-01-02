# Module 338 changedetection.io (dgtlmoon/changedetection.io, Apache-2.0) en job Nomad sur la tour : surveille les
# pages de nouveautés qui n'ont pas de flux (Z.ai/GLM, OpenAI, Anthropic, NousResearch) et détecte leurs changements,
# pour Horizon. Image officielle, moteur de récupération par défaut html_requests (requests pur, PAS de navigateur :
# le side-car Playwright/Chromium est optionnel et non déployé — la relecture sans erreur n'exige pas le rendu JS).
# Port 5338 (et NON 5000 : le registre Docker local de la tour écoute déjà 127.0.0.1:5000 — répétition 31/12). Réseau
# host sur la tour, confiné à 127.0.0.1 par LISTEN_HOST (répétition : mesh 100.64.0.2:5338 -> connexion refusée,
# loopback / -> 200) : instance privée, la sonde de travail changedetection-releve
# (nomad/jobs/changedetection-releve.nomad.hcl, même machine) la lit en 127.0.0.1:5338 via l'API v1 (header x-api-key).
#
# Datastore PERSISTANT monté sur l'hôte (/var/lib/changedetection-nomad:/datastore, patron netdata) : le jeton d'API est
# AUTO-GÉNÉRÉ par l'app au 1er démarrage (secrets.token_hex(16)) dans changedetection.json et doit survivre aux
# re-planifications, sinon chaque redémarrage régénère un jeton et re-télécharge tout. Le conteneur tourne en root
# (image sans USER) : docker crée le dossier hôte en root:root, l'app y écrit, et la sonde changedetection-releve
# (raw_exec root) y lit le jeton. Aucune pré-création Ansible nécessaire.
#
# Soumis par le play « Jobs Nomad » de site.yml. Fiche : docs/SLO_MODULES.json #338. Apache-2.0 : image non modifiée,
# usage interne.
locals {
  # recon 31/12 : tag stable 0.71.5, empreinte de l'index multi-architecture figée (docker pull : amd64 résolu).
  changedetection_image = "docker.io/dgtlmoon/changedetection.io:0.71.5@sha256:ec6510a6f983c9e472f88ab063c2b74b50d498b39ca57d0a1dd9c6051222b9be"
}

job "changedetection" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 40

  group "changedetection" {
    count = 1

    # contrainte : tour seule (sonde changedetection-releve en 127.0.0.1:5338 réseau host + datastore hôte sur la tour ; plafond VPS 55 % écarte le VPS)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Aucun bloc network : réseau host, l'app écoute 127.0.0.1:5338 (LISTEN_HOST). Gatus (check) et la sonde la joignent
    # sur la tour par cette adresse ; rien n'est publié sur le maillage.
    service {
      name     = "changedetection"
      provider = "nomad"
      port     = "5338"
      address  = "127.0.0.1"
      tags     = ["module-338"]

      # / (tableau de bord) répond 200 dès que le serveur est prêt (répétition 31/12 : 200 en 3 s). La preuve du TRAVAIL
      # (les 4 pages relues sans erreur) reste la sonde cadencée changedetection-releve, pas ce check de vie.
      check {
        type     = "http"
        path     = "/"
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
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "changedetection" {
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
      driver       = "docker"
      kill_timeout = "20s"

      # PAS de cpu_hard_limit (patron rsshub) : la récupération d'une page est synchrone côté worker ; étranglé dur, un
      # relevé pourrait faire expirer le check / et Nomad tuerait le service. Débridé, il emprunte le CPU libre.
      config {
        image        = local.changedetection_image
        network_mode = "host"
        volumes      = ["/var/lib/changedetection-nomad:/datastore"]
      }

      env {
        PORT                  = "5338"
        LISTEN_HOST           = "127.0.0.1"
        BASE_URL              = "http://127.0.0.1:5338"
        FETCH_WORKERS         = "4"
        DISABLE_VERSION_CHECK = "true"
        TZ                    = "America/Toronto"
      }

      resources {
        cpu        = 200
        memory     = 256
        memory_max = 512
      }

      logs {
        max_files     = 2
        max_file_size = 10
      }
    }
  }
}
