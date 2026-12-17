# 228 Nomad Autoscaler (hashicorp/nomad-autoscaler 0.6.0) : Ocyan 15/12 23:12, « partout où l'eau peut aller elle y va ».
# Binaire officiel de releases.hashicorp.com, somme SHA-256 vérifiée par Nomad avant de le lancer.
# Il lit les blocs « scaling » des jobs et ajoute ou retire des copies selon la charge réelle (nomad-apm).
job "autoscaler" {
  datacenters = ["empire"]
  type        = "service"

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
      tags     = ["sante=/v1/health", "metriques=/v1/metrics"]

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
        source = "https://releases.hashicorp.com/nomad-autoscaler/0.6.0/nomad-autoscaler_0.6.0_linux_amd64.zip"
        options {
          checksum = "sha256:1d404b456a36a477a8c8cf26de2f79c1ad13510d0b241036f056e0675addeb15"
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
# Métriques sur /v1/metrics?format=prometheus, lues par Prometheus de la tour qui trouve l'autoscaler par son nom
# dans Nomad (slo/nomad-autoscaler.yaml, Issue #47).
telemetry {
  prometheus_metrics = true
  disable_hostname   = true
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
