# Registre local d'images (distribution/distribution, image officielle Docker « registry ») : dépendance directe de
# Backstage étape 2 (110, avec Tech Insights 227 et le plugin Prometheus 393 ; Ocyan 18/12 01:48Z « si le module, il
# demande un autre module, ben c'est correct »). L'image de Backstage avec ses plugins est construite sur la tour par le
# job backstage-image et poussée ici ; le job backstage la tire par « étiquette@sha256 » (empreinte donnée par le
# registre à la poussée, seule façon de figer une image construite chez nous : une image locale n'a pas d'empreinte de
# dépôt tant qu'elle n'a pas été poussée). Pousser vers ghcr.io demanderait un workflow GitHub Actions (interdit ici).
#
# Pourquoi 127.0.0.1:5000 : Docker n'accepte un registre en HTTP (sans certificat) que sur 127.0.0.0/8 sans réglage
# « insecure-registries » du démon ; un réglage du démon Docker de la tour redémarrerait tous ses conteneurs. Le volume
# registre-images (tour) fixe la machine ; la construction (backstage-image) et Backstage tournent sur la même.
# Aucune fonction éteinte sans raison : métriques Prometheus du serveur de débogage allumées (127.0.0.1:5001/metrics) ;
# suppression d'images éteinte (REGISTRY_STORAGE_DELETE_ENABLED reste false) : règle « jamais effacer de données ».
# Pannes connues : docs/erreurs_connues/registre_images.md.

locals {
  # renovate: datasource=docker depName=registry
  registre_image = "3.1.4@sha256:5899cc96578f6bebce9d7cf8a910ced5f15b42ca5914544d2552ba8e89cfb92a"
}

job "registre-images" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  group "registre" {
    count = 1

    # contrainte : plafond du VPS (CPU sous 30 %, [F-18]) : le registre n'y va jamais.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    volume "images" {
      type            = "host"
      source          = "registre-images"
      access_mode     = "single-node-writer"
      attachment_mode = "file-system"
    }

    network {
      # Port officiel du registre, fixe : le job backstage-image y pousse et le job backstage y tire par cette adresse.
      port "registre" {
        static = 5000
      }
      port "debogage" {
        static = 5001
      }
    }

    # Découverte de services intégrée à Nomad (provider nomad). Aucun bloc check : hashicorp/nomad #28813 (ouverte,
    # Nomad 2.1.1, notre version) fait tourner une sonde HTTP provider nomad des centaines de fois plus souvent que son
    # intervalle. La santé vient de l'état de la tâche ; la preuve du résultat est la lecture de l'empreinte par le play
    # « Jobs Nomad » (etat/backstage_image.txt).
    service {
      name     = "registre-images"
      provider = "nomad"
      port     = "registre"
      address  = "127.0.0.1"
    }

    service {
      name     = "registre-images-metriques"
      provider = "nomad"
      port     = "debogage"
      address  = "127.0.0.1"
      tags     = ["prometheus"]
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "30s"
      mode     = "delay"
    }

    task "registre" {
      driver = "docker"

      volume_mount {
        volume      = "images"
        destination = "/var/lib/registry"
      }

      config {
        image          = "registry:${local.registre_image}"
        network_mode   = "host"
        cpu_hard_limit = true
      }

      # Configuration officielle par variables d'environnement (REGISTRY_<section>_<clé>, doc « Configuring a registry »).
      env {
        REGISTRY_HTTP_ADDR                      = "127.0.0.1:${NOMAD_PORT_registre}"
        REGISTRY_HTTP_DEBUG_ADDR                = "127.0.0.1:${NOMAD_PORT_debogage}"
        REGISTRY_HTTP_DEBUG_PROMETHEUS_ENABLED  = "true"
        REGISTRY_HTTP_DEBUG_PROMETHEUS_PATH     = "/metrics"
        REGISTRY_STORAGE_FILESYSTEM_ROOTDIRECTORY = "/var/lib/registry"
        # distribution #4270 : traces OpenTelemetry exportées vers localhost:4318 par défaut en 3.0 (erreurs dans le
        # journal à chaque requête) ; aucun collecteur OpenTelemetry ici.
        OTEL_TRACES_EXPORTER = "none"
      }

      kill_timeout = "30s"

      resources {
        cpu        = 100
        memory     = 64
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
