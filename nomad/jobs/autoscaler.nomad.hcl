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

    # Découverte de services intégrée à Nomad (provider nomad, sans Consul, rejeté). check_restart : 3 échecs de
    # /v1/health d'affilée et Nomad relance la tâche seul, selon le bloc restart ci-dessous.
    service {
      name     = "nomad-autoscaler"
      provider = "nomad"
      port     = "http"

      check {
        type     = "http"
        path     = "/v1/health"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "60s"
        }
      }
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
  address = "http://{{ env "attr.unique.network.ip-address" }}:4646"
}
http {
  bind_address = "{{ env "NOMAD_IP_http" }}"
  bind_port    = {{ env "NOMAD_PORT_http" }}
}
apm "nomad-apm" {
  driver = "nomad-apm"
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
    }
  }
}
