# 356 Sloth (slok/sloth), interface officielle « sloth server » : lit les SLO et les budgets d'erreur dans Prometheus
# et les montre. Ocyan 19/12 02:32Z : « lancer aussi la mise en service de Backstage et de Prometheus… c'est mieux
# d'être lancé avec Nomad. On veut pas loader encore une fois le VPS » ; « Ah oui, c'est ça, sloth ». [R-21], [F-25] :
# Nomad place Sloth où il y a de la place, aucune machine imposée. L'ancienne unité systemd verite-sloth.service de la
# tour est arrêtée juste avant la soumission, puis masquée quand ce job sert (play « Jobs Nomad » de site.yml,
# nomad_unites_remplacees de group_vars/all.yml).
#
# Pilote docker, image officielle ghcr.io/slok/sloth épinglée « étiquette@sha256 » (index multi-architecture) : Sloth ne
# publie qu'un binaire nu, et Nomad ne rend pas exécutable un artefact qui n'est pas une archive (hashicorp/nomad #2676,
# ouverte), donc raw_exec avec artefact ne démarrerait pas. Docker est sur la tour et le VPS ; le portable (Windows,
# sans Docker) n'a pas le pilote, Nomad l'écarte seul. Réseau de l'hôte : Sloth écoute sur l'adresse du maillage de la
# machine (meta.maillage_ip, posée par le play « Jobs Nomad »), jamais sur l'IP publique du VPS ni sur le réseau local.
# Sloth n'a aucune donnée : il ne lit que Prometheus (la compilation des règles reste faite par le rôle verite).
#
# Prometheus le trouve où qu'il soit : service « verite-sloth-statut » (provider nomad, étiquette prometheus), lu par
# nomad_sd_configs dans roles/verite/templates/prometheus.yml.j2 (mesures /metrics de Sloth).
# Aucun bloc check : hashicorp/nomad #28813 (ouverte, Nomad 2.1.1, notre version) : une sonde HTTP provider nomad tourne
# des centaines de fois plus souvent que son intervalle. La santé du déploiement vient de l'état de la tâche.
# Pannes connues : docs/erreurs_connues/verite.md.

locals {
  # renovate: datasource=docker depName=ghcr.io/slok/sloth
  sloth_image = "v0.16.0@sha256:f0f0075b0d45c1cf684e92947508cc1d5bf573925f785f803a439b2306c8b9a5"
  # Prometheus de la tour, par le maillage (il écoute aussi sur 100.64.0.2:9095, verite_url_depuis_vps du rôle verite).
  prometheus_url = "http://100.64.0.2:9095"
}

job "verite-sloth" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  group "sloth" {
    count = 1

    # Le 19/12 à 22:24 ET, Sloth placé sur le VPS (image tirée, serveur démarré) l'a mis à 39.9 %.
    # contrainte : plafond du VPS (CPU sous 30 %, [F-18]) : un service sans lien avec le VPS n'y va jamais.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : image officielle Linux (ghcr.io/slok/sloth, linux/amd64 et arm), aucune image Windows.
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # Sloth n'écoute que sur le maillage, jamais sur l'IP publique du VPS, qui n'a pas de pare-feu devant ses ports.
    # contrainte : machine qui annonce son adresse du maillage (meta.maillage_ip), aucune en particulier
    constraint {
      attribute = "${meta.maillage_ip}"
      operator  = "is_set"
    }

    # Ports choisis par Nomad : aucun conflit avec l'ancienne unité (127.0.0.1:8082 et 8083) ni avec un autre service.
    network {
      port "app" {}
      port "statut" {}
    }

    service {
      name     = "verite-sloth"
      provider = "nomad"
      port     = "app"
      address  = "${meta.maillage_ip}"
      tags     = ["verite", "interface"]
    }

    service {
      name     = "verite-sloth-statut"
      provider = "nomad"
      port     = "statut"
      address  = "${meta.maillage_ip}"
      tags     = ["verite", "prometheus"]
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "15s"
      healthy_deadline = "4m"
      auto_revert      = true
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "sloth" {
      driver = "docker"

      config {
        image        = "ghcr.io/slok/sloth:${local.sloth_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part
        # resources.cpu, même quand la machine a du CPU libre (quota CFS, option officielle du pilote docker).
        cpu_hard_limit = true
        network_mode = "host"
        args = ["server",
                "--prometheus-address=${local.prometheus_url}",
                "--app-listen-address=${meta.maillage_ip}:${NOMAD_PORT_app}",
                "--status-listen-address=${meta.maillage_ip}:${NOMAD_PORT_statut}"]
      }

      resources {
        cpu        = 50
        memory     = 64
        memory_max = 256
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
