# 228 Nomad Autoscaler (hashicorp/nomad-autoscaler, version dans locals ci-dessous) : Ocyan 15/12 23:12, « partout où l'eau peut aller elle y va ».
# Binaire officiel de releases.hashicorp.com, somme SHA-256 vérifiée par Nomad avant de le lancer.
# Il lit les blocs « scaling » des jobs et ajoute ou retire des copies selon la charge réelle (nomad-apm).
# Version figée en un seul endroit (19/12, issue #21) : la ligne « # renovate: » juste au-dessus la fait voir à Renovate
# (renovate.json, gestionnaire des jobs Nomad). La somme SHA-256 est celle du fichier officiel
# nomad-autoscaler_<version>_SHA256SUMS de releases.hashicorp.com ; autoscaler_sha256_version dit pour quelle version
# elle a été lue : une PR qui monte la version sans relire la somme est rouge (tests/test_renovate_couverture.py).
locals {
  # renovate: datasource=github-releases depName=hashicorp/nomad-autoscaler extractVersion=^v(?<version>.+)$
  autoscaler_version        = "0.6.0"
  autoscaler_sha256_version = "0.6.0"
  autoscaler_sha256         = "1d404b456a36a477a8c8cf26de2f79c1ad13510d0b241036f056e0675addeb15"
}

job "autoscaler" {
  datacenters = ["empire"]
  type        = "service"

  # contrainte : classe « calcul » (tour et portable) : l'autoscaler ne prend pas le CPU du VPS, plafond 30 % ([F-18]).
  constraint {
    attribute = "${node.class}"
    value     = "calcul"
  }

  group "autoscaler" {
    count = 1

    # Couche 3 de l'anti-glissement (Ocyan 17/12 17:15 « Oui, tout », coordinateur 20:12Z) : port de l'API HTTP de
    # l'autoscaler (/v1/health), choisi par Nomad pour ne heurter aucun service de la tour.
    network {
      port "http" {}
    }

    # Découverte de services intégrée à Nomad (provider nomad, sans Consul, rejeté). Sans bloc check : hashicorp/nomad
    # #28813 (2.1.1, ouverte) lance une sonde HTTP du provider nomad bien plus souvent que son intervalle, de plus en plus
    # avec l'âge de l'allocation (même réglage que verite-sloth et verite-blackbox, docs/erreurs_connues/verite.md ligne 5).
    # Santé du déploiement par l'état des tâches ; un arrêt de l'autoscaler est relancé par le bloc restart, et lu hors
    # de Nomad par garde_derive (roles/verite, allocations du job autoscaler).
    service {
      name     = "nomad-autoscaler"
      provider = "nomad"
      port     = "http"
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "15s"
      healthy_deadline = "3m"
      auto_revert      = true
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "autoscaler" {
      driver = "raw_exec"
      user   = "calcul"

      artifact {
        source = "https://releases.hashicorp.com/nomad-autoscaler/${local.autoscaler_version}/nomad-autoscaler_${local.autoscaler_version}_linux_amd64.zip"
        options {
          checksum = "sha256:${local.autoscaler_sha256}"
        }
      }

      template {
        destination = "local/autoscaler.hcl"
        data        = <<EOT
nomad {
  # Rue principale du maillage (Ocyan 24/12 « maillage direct uniquement », #228) : l'API Nomad est servie sur
  # l'adresse mesh 100.64.0.2:4646, PAS sur l'IP LAN du nœud. attr.unique.network.ip-address résolvait vers
  # l'IP LAN (p.ex. 192.168.0.130 sur la tour), où l'agent ne tient pas son API → policy_manager en « connection
  # refused » en boucle, l'autoscaler n'évaluait aucune politique et ne scalait jamais. Le mesh est joignable de
  # tout nœud de classe calcul (tour comme portable).
  address = "http://100.64.0.2:4646"
}
http {
  bind_address = "{{ env "NOMAD_IP_http" }}"
  bind_port    = {{ env "NOMAD_PORT_http" }}
}
apm "nomad-apm" {
  driver = "nomad-apm"
}
# APM officiel prometheus (Ocyan 19/12 03:26Z « Nomad, il devrait être autonome. Puis respecter les limites ») : le
# Prometheus de la tour (roles/verite, même adresse que verite_url_depuis_vps), qui lit chaque agent Nomad (job nomad)
# et le CPU de chaque machine (machine:cpu_travail:pourcent, [F-26]) contre son plafond (machine:plafond_cpu:pourcent).
# Un bloc scaling d'un job peut s'y appuyer (source = "prometheus") ; aucun job n'a encore de copies à faire varier.
apm "prometheus" {
  driver = "prometheus"
  config = {
    address = "http://100.64.0.2:9095"
  }
}
strategy "target-value" {
  driver = "target-value"
}
EOT
      }

      config {
        command = "local/nomad-autoscaler"
        args    = ["agent", "-config", "local/autoscaler.hcl"]
      }

      resources {
        cpu    = 100
        memory = 128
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
