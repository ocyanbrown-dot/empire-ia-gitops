# 29 Netdata (netdata/netdata) en job Nomad de type system, enfant qui pousse ses mesures vers son parent.
# Ocyan 19/12 03:38Z : « pourquoi TOUT TOUT TOUT n'est pas un job nomad? » ([F-27], docs/NOMAD_PARTOUT.md, lot B).
# Image officielle netdata/netdata, tenue à sa part de CPU par le pilote docker (cpu_hard_limit), ce que l'unité
# systemd posée à la main ne faisait pas ([F-25] point 6). Même chemin que node-exporter et falcosidekick.
#
# Config recopiée de celle qui tournait, lue par le rôle netdata le 19/12 13:52Z (etat/netdata_config.txt, v2.13.1) :
# base en mémoire de 120 s, sans ML ni alarmes (le parent les tient), plugins externes coupés, poussée vers le parent.
# Seul ajout : le tableau de bord écoute sur 127.0.0.1 (il était coupé, web mode = none) ; c'est la preuve que le job sert,
# lue par le rôle avant d'arrêter l'unité. Rien n'écoute sur le maillage ni sur l'IP publique.
# Clé d'API et adresse du parent : variable Nomad nomad/jobs/netdata (cle_<nœud>, destination_<nœud>), posée par le rôle
# netdata depuis /etc/netdata/stream.conf, rendue dans secrets/ (0640, utilisateur netdata 201 de l'image), jamais dans Git.
# Options du lancement officiel (docker run de learn.netdata.cloud) gardées pour ce que la config lit : --pid=host,
# --network=host, /proc, /sys, /etc/os-release, /etc/passwd, /etc/group et /run/dbus de la machine en lecture seule, AppArmor coupé
# (même panne que node-exporter, docs/erreurs_connues/node_exporter.md ligne 9). SYS_PTRACE et SYS_ADMIN ne servent
# qu'aux plugins apps et ebpf, coupés ici : non demandés.
# Identité gardée auprès du parent : /var/lib/netdata-nomad de la machine, où le rôle recopie l'identifiant de l'unité.
# Aucun bloc check : hashicorp/nomad #28813. Pannes connues : docs/erreurs_connues/netdata.md.
# vps : agent de mesure de la machine elle-même ; il lit /proc et /sys du VPS, il ne peut pas tourner ailleurs
#       (1,31 % du VPS lu le 18/12 23:05 ET, etat/eau_cause_vps.txt).

locals {
  # Empreinte de l'index multi-architecture, lue le 19/12 (même image sur mirror.gcr.io et Docker Hub).
  # renovate: datasource=docker depName=netdata/netdata
  netdata_image = "v2.13.1@sha256:96e3d6db1ccef717ce4e9e3c1a48b842e548c00ec2d108c05237a429e3eafa64"
}

job "netdata" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # Le rôle netdata pose meta.netdata = "enfant" sur le client Nomad de chaque machine dont Netdata pousse vers un parent.
  # contrainte : machine dont Netdata est un enfant (config lue par le rôle), aucune machine nommée
  constraint {
    attribute = "${meta.netdata}"
    value     = "enfant"
  }

  # contrainte : matériel : image Linux ; le portable Windows a windows_exporter
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  update {
    max_parallel     = 1
    health_check     = "task_states"
    min_healthy_time = "15s"
    healthy_deadline = "3m"
    auto_revert      = true
  }

  group "docker" {
    # contrainte : matériel : Docker installé et sain ; sans lui, l'unité netdata de la machine reste
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "netdata" {
      driver = "docker"

      # netdata.conf : la config lue sur la machine, plus le nom de la machine et le tableau de bord local.
      template {
        destination = "local/netdata.conf"
        perms       = "0644"
        change_mode = "restart"
        data        = <<-EOT
        [global]
            hostname = {{ env "attr.unique.hostname" }}
        [db]
            mode = ram
            retention = 120
        [ml]
            enabled = no
        [health]
            enabled = no
        [web]
            bind to = 127.0.0.1
        [plugins]
            apps = no
            ebpf = no
            python.d = no
            charts.d = no
            otel = no
            systemd-journal = no
            network-viewer = no
            debugfs = no
            go.d = no
            dem = no
            ebpf-go = no
            scripts.d = no
            nfacct = no
            tc = no
            systemd-units = no
            freeipmi = no
            perf = no
            slabinfo = no
            statsd = no
        EOT
      }

      # stream.conf : clé d'API et parent de cette machine, lus dans la variable du job.
      template {
        destination = "secrets/stream.conf"
        perms       = "0640"
        uid         = 201
        gid         = 201
        change_mode = "restart"
        data        = <<-EOT
        {{- with nomadVar "nomad/jobs/netdata" }}
        {{- $v := . }}
        {{- $nom := env "node.unique.name" }}
        {{- with index $v (printf "cle_%s" $nom) }}
        {{- $cle := . }}
        [stream]
            enabled = yes
            destination = {{ index $v (printf "destination_%s" $nom) }}
            api key = {{ $cle }}
        {{- end }}
        {{- end }}
        EOT
      }

      config {
        # Plafond dur du pilote docker : Netdata ne dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        image          = "netdata/netdata:${local.netdata_image}"
        network_mode = "host"
        pid_mode     = "host" # permis par allowed_modes du plugin docker (roles/nomad, nomad.hcl.j2)
        security_opt = ["apparmor=unconfined"]
        volumes = [
          "local/netdata.conf:/etc/netdata/netdata.conf:ro",
          "secrets/stream.conf:/etc/netdata/stream.conf:ro",
          "/var/lib/netdata-nomad:/var/lib/netdata",
          "/proc:/host/proc:ro",
          "/sys:/host/sys:ro",
          "/etc/os-release:/host/etc/os-release:ro",
          "/etc/passwd:/host/etc/passwd:ro",
          "/etc/group:/host/etc/group:ro",
          # Bus D-Bus de la machine (lancement officiel) : sans lui, « SYSTEMD DBUS: Failed to connect to system bus ».
          "/run/dbus:/run/dbus:ro",
        ]
      }

      # 100 MHz comme cAdvisor et node-exporter ; la part se règle ensuite sur la mesure (tache_nomad:cpu_mhz:pic_1j,
      # alerte TacheNomadAuBoutDeSaPart).
      resources {
        cpu        = 100
        memory     = 192
        memory_max = 384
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
