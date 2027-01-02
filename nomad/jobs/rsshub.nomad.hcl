# Module 337 RSSHub (DIYgod/RSSHub, AGPL-3.0) en job Nomad, DÉCOUPLÉ vers le maillage (any-to-any, motif #1027 prouvé par
# Prefect) : plus aucune épingle node.unique.name=tour. Image officielle NON-navigateur (sans Chromium), cache mémoire
# intégré : aucun Redis, un seul conteneur autonome et SANS ÉTAT (recon 30/12, docs.rsshub.app : CACHE_TYPE vaut « memory »
# par défaut), donc Nomad peut le placer sur n'importe quel appareil qui a Docker et annonce son adresse du maillage.
# Port 1200, santé /healthz. Réseau host, LISTEN_INADDR_ANY=true : RSSHub écoute 0.0.0.0:1200 sur l'appareil où il tourne,
# et le service Nomad « rsshub » annonce ${meta.maillage_ip} (l'adresse du maillage de cet appareil). Ainsi
# nomadService "rsshub" renvoie une adresse joignable de tout le cluster et SUIT RSSHub où qu'il soit placé. Consommateurs :
# la sonde cadencée rsshub-flux (nomad/jobs/rsshub-flux.nomad.hcl, nomadService) et le flux Horizon #336 (adresse injectée
# au worker Prefect par nomadService) lisent RSSHub par le maillage — plus aucune adresse 127.0.0.1 ni machine codée en dur.
# Soumis seul toutes les 30 min par le play « Jobs Nomad » de site.yml. Fiche : docs/SLO_MODULES.json #337.
# AGPL-3.0 : image non modifiée, usage interne -> aucune obligation de distribution de source.
locals {
  # recon 30/12 : tag daté non-navigateur + empreinte amd64 figée (docker manifest inspect ; un tag daté peut être
  # réécrit le même jour, l'empreinte non).
  rsshub_image = "docker.io/diygod/rsshub:2026-12-29@sha256:c8d60572926600c7ae7dcf4d31865919789fedc3719156c365797e92a57e74fa"
}

job "rsshub" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 40

  group "rsshub" {
    count = 1

    # contrainte : matériel : image Docker officielle, Docker installé et sain sur la machine
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # contrainte : machine qui annonce son adresse du maillage (meta.maillage_ip), aucune en particulier (any-to-any)
    constraint {
      attribute = "${meta.maillage_ip}"
      operator  = "is_set"
    }

    # contrainte : plafond du VPS (55 %, [F-18]) : RSSHub va sur la tour ou un portable, jamais sur la classe « leger »
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # Réseau host, port 1200 réservé dans Nomad (aucun autre job ne le prend). RSSHub écoute 0.0.0.0:1200
    # (LISTEN_INADDR_ANY=true) ; le service annonce ${meta.maillage_ip}:1200, joignable de tout le cluster par le maillage.
    network {
      port "http" {
        static = 1200
      }
    }

    # Mise à l'échelle horizontale pilotée par l'Autoscaler officiel (module 228, hashicorp/nomad-autoscaler, job
    # "autoscaler") : ce bloc est la PREMIÈRE vraie cible de l'Autoscaler — jusqu'ici il ne pilotait que son propre canari
    # (aucun workload réel). L'Autoscaler lit ce bloc et fait varier le NOMBRE de copies de RSSHub selon sa charge CPU
    # réelle, mesurée dans le Prometheus de la tour (APM "prometheus" du job autoscaler, http://100.64.0.2:9095).
    # Pourquoi RSSHub est la bonne cible (FOCUS point 3, « partout où l'eau peut aller elle y va », #1118) :
    #   - SANS ÉTAT (CACHE_TYPE=memory) : une copie de plus est sûre, rien à répliquer ni à perdre ;
    #   - déjà any-to-any : le service annonce ${meta.maillage_ip}, donc nomadService "rsshub" renvoie TOUTE copie saine,
    #     où qu'elle soit posée — les consommateurs (rsshub-flux, Horizon #336) la joignent sans rien changer ;
    #   - port http STATIQUE (1200, réseau hôte) : deux copies ne peuvent pas tenir sur la même machine, donc spread
    #     POSE OBLIGATOIREMENT la 2e copie sur un AUTRE nœud, le moins chargé (un portable oisif), jamais le VPS
    #     (contrainte node.class != leger). C'est littéralement « le nœud oisif absorbe la charge » : sous charge l'eau
    #     monte sur une machine libre, au repos elle redescend.
    # min 1 / max 2 : rayon d'action minimal (au plus UNE copie de plus) et réversible (retour à 1 dès que la charge tombe).
    scaling {
      enabled = true
      min     = 1
      max     = 2

      policy {
        evaluation_interval = "1m"
        cooldown            = "2m"

        check "charge_cpu" {
          source = "prometheus"
          # Part de CPU réellement consommée par les copies de RSSHub rapportée à leur réservation (même forme que le
          # canari 228, canari-autoscaler.nomad.hcl). Soutenue au-dessus de la cible -> l'Autoscaler ajoute une copie
          # (que spread pose sur un nœud libre) ; revenue au repos -> il revient à 1 après le refroidissement.
          query = "100 * sum(nomad_client_allocs_cpu_total_ticks{exported_job=\"rsshub\"}) / sum(nomad_client_allocs_cpu_allocated{exported_job=\"rsshub\"})"

          strategy "target-value" {
            target = 65
          }
        }
      }
    }

    service {
      name     = "rsshub"
      provider = "nomad"
      port     = "http"
      address  = "${meta.maillage_ip}"
      tags     = ["module-337"]

      # /healthz officiel (healthcheck du docker-compose amont) : 200 dès que le serveur répond. La preuve du TRAVAIL
      # (un flux daté et frais) reste la sonde cadencée rsshub-flux, pas ce /healthz.
      # timeout 10 s (et non 5) : RSSHub est mono-thread ; le rendu synchrone d'une route (ex. /hackernews, lu par la
      # sonde toutes les 30 min) bloque brièvement la boucle d'événements, donc /healthz peut mettre 1-2 s à répondre.
      # Sans cette marge + le CPU débridé ci-dessous, un rendu faisait expirer le check et Nomad tuait tout le service
      # (SIGTERM 143, boucle de redémarrage) — observé au déploiement du 30/12.
      check {
        type     = "http"
        path     = "/healthz"
        interval = "30s"
        timeout  = "10s"
        check_restart {
          limit = 5
          grace = "120s"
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

    task "rsshub" {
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

      # PAS de cpu_hard_limit : RSSHub rend ses routes de façon synchrone (parsing HTML). Plafonné dur à 100 MHz, un
      # rendu étranglait la boucle d'événements au point que /healthz expirait et Nomad tuait le service. Débridé, le
      # rendu emprunte le CPU libre de la machine et finit en ~1-2 s ; la réservation (cpu ci-dessous) reste la part garantie.
      config {
        image        = local.rsshub_image
        network_mode = "host"
      }

      env {
        NODE_ENV          = "production"
        PORT              = "1200"
        LISTEN_INADDR_ANY = "true"
        CACHE_TYPE        = "memory"
      }

      # Jeton GitHub : lève la limite anonyme de l'API GitHub pour les routes /github de RSSHub (tendances, releases,
      # issues) lues par Horizon. Déposé HORS dépôt, dans la variable Nomad « nomad/jobs/rsshub » (clé github_token) par
      # l'UI Nomad — jamais commité. Garde nomadVarExists : tant que la variable est absente ou vide, RSSHub démarre sans
      # jeton (limite anonyme) sans casser le rendu du template. change_mode=restart : dès que le jeton est collé, la
      # tâche redémarre et l'API GitHub est authentifiée.
      template {
        destination = "secrets/github.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/rsshub" }}{{ with nomadVar "nomad/jobs/rsshub" }}
        GITHUB_ACCESS_TOKEN={{ .github_token }}
        {{- end }}{{ end }}
        EOT
      }

      resources {
        cpu        = 250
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
