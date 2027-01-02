# vps : litestream réplique en continu des bases SQLite qui vivent sur le VPS (ottoo.db de Hermes et data.db
#        d'agentgateway, la passerelle GLM) ; il doit tourner là où elles sont. La réplique part en SFTP vers la
#        tour (10.77.0.5, maillage WireGuard, clé id_ed25519_tour), durabilité hors-site (module 269).
#        Consentement d'Ocyan 29/12 (« active tout »).
#
# Module 269 « Litestream (SQLite sans perte) », issue #326. litestream 0.5.21 (binaire posé par outils_utilisateur).
# Effet connu et assumé : à l'attache, litestream crée deux tables de service (_litestream_seq, _litestream_lock)
# DANS la base source (le journal reste en WAL, déjà le cas pour les deux). agentgateway n'y touche pas. L'état local
# de litestream (chaîne LTX non encore envoyée) est rangé en meta-path HORS des dossiers de Hermes et d'agentgateway
# (litestream-meta/<base>), pour ne rien écrire dans le dossier de données de la passerelle GLM.
# Preuve du travail : le canari canari-litestream restaure chaque réplique (integrity_check full), lit la validation
# LTX récente et vérifie l'absence de nouvelles erreurs de sync ; il pousse le battement Gatus
# modules_litestream-restauration -> SLO litestream-travail (slo/litestream.yaml).
job "litestream" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "replication" {
    count = 1

    # contrainte : VPS seul, là où vivent les deux bases SQLite ; la réplique part de là en SFTP vers la tour.
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    restart {
      attempts = 3
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    network {
      port "metrics" {
        static = 9513
      }
    }

    # Prépare les dossiers : meta-path en local sur le VPS (hors dossiers Hermes/GLM) et les dossiers de réplique sur
    # la tour par SFTP (litestream ne les crée pas toujours). Idempotent ; même clé/cible que la config ci-dessous.
    task "prepare" {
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
      driver = "raw_exec"
      user   = "godadmin"
      lifecycle {
        hook    = "prestart"
        sidecar = false
      }
      env {
        HOME = "/home/godadmin"
      }
      config {
        command = "/bin/bash"
        args = [
          "-c",
          "mkdir -p /home/godadmin/litestream-meta/ottoo /home/godadmin/litestream-meta/agentgateway && /usr/bin/ssh -o BatchMode=yes -o ConnectTimeout=15 -o StrictHostKeyChecking=accept-new -i /home/godadmin/.ssh/id_ed25519_tour godadmin@10.77.0.5 'mkdir -p /home/godadmin/litestream-replicas/ottoo /home/godadmin/litestream-replicas/agentgateway'",
        ]
      }
      resources {
        cpu    = 15
        memory = 32
      }
    }

    task "replique" {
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
      driver = "raw_exec"
      user   = "godadmin"
      env {
        HOME = "/home/godadmin"
      }
      config {
        command = "/home/godadmin/.local/bin/litestream"
        args    = ["replicate", "-config", "${NOMAD_TASK_DIR}/litestream.yml"]
      }
      template {
        destination = "local/litestream.yml"
        change_mode = "restart"
        # 0644 : l'agent Nomad (root) rend le gabarit ; la tâche tourne en godadmin et doit le lire.
        # Aucun secret en clair ici (chemins + clé d'hôte SSH publique seulement).
        perms       = "0644"
        data        = <<-EOT
        addr: ":9513"
        validation:
          interval: 15m
        dbs:
          - path: /home/godadmin/.hermes/scripts/ottoo/state/ottoo.db
            meta-path: /home/godadmin/litestream-meta/ottoo
            replica:
              type: sftp
              host: 10.77.0.5:22
              user: godadmin
              key-path: /home/godadmin/.ssh/id_ed25519_tour
              host-key: "ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTYAAAAIbmlzdHAyNTYAAABBBA7OdAaZTBGw4DkD3aQ57Wur/HMa2i0S/RJbSZMiFjP244NtwHtcvCl7Dti4nIKCrS2/3niWcQQNhIklpF83/l8="
              path: /home/godadmin/litestream-replicas/ottoo
          - path: /home/godadmin/.local/share/agentgateway/data.db
            meta-path: /home/godadmin/litestream-meta/agentgateway
            replica:
              type: sftp
              host: 10.77.0.5:22
              user: godadmin
              key-path: /home/godadmin/.ssh/id_ed25519_tour
              host-key: "ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTYAAAAIbmlzdHAyNTYAAABBBA7OdAaZTBGw4DkD3aQ57Wur/HMa2i0S/RJbSZMiFjP244NtwHtcvCl7Dti4nIKCrS2/3niWcQQNhIklpF83/l8="
              path: /home/godadmin/litestream-replicas/agentgateway
        EOT
      }
      resources {
        # Mesuré le 30/12 (Prometheus, 03:41Z à 05:31Z) : 2 à 6 MHz. À 55, il ne restait que 65 MHz sur le VPS et le
        # canari-falco (100 MHz) n'y trouvait plus de place (#880).
        cpu        = 15
        memory     = 96
        memory_max = 192
      }
    }
  }
}
