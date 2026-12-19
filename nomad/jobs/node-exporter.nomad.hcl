# 332 node_exporter (prometheus/node_exporter) en job Nomad de type system : un par machine Linux du cluster.
# Ocyan 19/12 03:38Z : « pourquoi TOUT TOUT TOUT n'est pas un job nomad? » ([F-27], docs/NOMAD_PARTOUT.md, lot B).
# Le rôle node_exporter arrête l'unité du paquet Ubuntu (prometheus-node-exporter.service) seulement quand ce job sert
# sur la machine (127.0.0.1:9100 répond), sinon il la relance : jamais deux node_exporter, jamais aucun.
#
# raw_exec : node_exporter lit /proc, /sys et les systèmes de fichiers de l'hôte ; le pilote docker de nos clients n'a
# pas les montages de l'hôte (plugin docker sans « volumes { enabled = true } »). Binaire officiel de la release GitHub,
# somme SHA-256 vérifiée par Nomad avant de le lancer (sha256sums.txt de la release, relu le 19/12).
# Mêmes adresses que l'unité : 127.0.0.1:9100 et l'adresse du maillage de la machine (meta.maillage_ip), jamais l'IP
# publique du VPS. Mêmes cibles pour Prometheus (job node de roles/verite).
# En plus : collecteur systemd officiel (état de chaque unité), lu par l'alerte des services hors Nomad ([F-27]).
# Aucun bloc check : hashicorp/nomad #28813. Pannes connues : docs/erreurs_connues/node_exporter.md.
# vps : agent de mesure de la machine elle-même ; il lit le VPS, il ne peut pas tourner ailleurs (≈0,4 % du VPS lu le
#       18/12 23:05 ET, etat/eau_cause_vps.txt).

locals {
  # renovate: datasource=github-releases depName=prometheus/node_exporter extractVersion=^v(?<version>.+)$
  node_exporter_version        = "1.13.1"
  node_exporter_sha256_version = "1.13.1"
  node_exporter_sha256         = "5c00c5234f1ee45900b25539a5a0ab82146a098c15c16a4ec3bc855b597a6477"
  textfile                     = "/var/lib/prometheus/node-exporter"
}

job "node-exporter" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  group "node-exporter" {
    # contrainte : matériel : binaire Linux ; le portable Windows a windows_exporter (lot B, rôle portable_windows).
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # node_exporter n'écoute que sur le maillage et 127.0.0.1, jamais sur l'IP publique du VPS.
    # contrainte : machine qui annonce son adresse du maillage (meta.maillage_ip), aucune en particulier
    constraint {
      attribute = "${meta.maillage_ip}"
      operator  = "is_set"
    }

    # Port réservé dans Nomad : aucune autre allocation ne le prend.
    network {
      port "metrics" {
        static = 9100
      }
    }

    service {
      name     = "node-exporter"
      provider = "nomad"
      port     = "metrics"
      address  = "${meta.maillage_ip}"
      tags     = ["verite", "prometheus"]
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "15s"
      healthy_deadline = "3m"
      auto_revert      = true
    }

    # Tant que l'unité du paquet tient le port, la tâche sort ; elle reprend dès que le rôle arrête l'unité.
    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "node-exporter" {
      driver = "raw_exec"
      user   = "nobody"

      artifact {
        source = "https://github.com/prometheus/node_exporter/releases/download/v${local.node_exporter_version}/node_exporter-${local.node_exporter_version}.linux-amd64.tar.gz"
        options {
          checksum = "sha256:${local.node_exporter_sha256}"
        }
      }

      config {
        command = "local/node_exporter-${local.node_exporter_version}.linux-amd64/node_exporter"
        args = ["--web.listen-address=127.0.0.1:${NOMAD_PORT_metrics}",
                "--web.listen-address=${meta.maillage_ip}:${NOMAD_PORT_metrics}",
                "--collector.textfile.directory=${local.textfile}",
                "--collector.systemd"]
      }

      resources {
        cpu        = 50
        memory     = 64
        memory_max = 128
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
