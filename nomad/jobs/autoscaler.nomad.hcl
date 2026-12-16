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
