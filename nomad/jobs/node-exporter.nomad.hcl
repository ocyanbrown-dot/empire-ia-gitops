# 332 node_exporter (prometheus/node_exporter) en job Nomad de type system : un par machine Linux du cluster.
# Ocyan 19/12 03:38Z : « pourquoi TOUT TOUT TOUT n'est pas un job nomad? » ([F-27], docs/NOMAD_PARTOUT.md, lot B).
# Le rôle node_exporter arrête l'unité du paquet Ubuntu (prometheus-node-exporter.service) seulement quand ce job sert
# sur la machine (127.0.0.1:9100 répond), sinon il la relance : jamais deux node_exporter, jamais aucun.
#
# Deux groupes, un seul job, comme cAdvisor : Nomad place chacun sur les clients qui le peuvent.
# - groupe docker (tour, VPS : Docker y est installé) : image officielle prom/node-exporter, tenue à sa part de CPU par
#   le pilote docker (cpu_hard_limit), ce que raw_exec ne fait pas ([F-25] point 6 ; décision de la coordination du
#   19/12 09:21Z après la comparaison de #239). Options de lancement du README officiel : --net=host, --pid=host,
#   / monté en lecture seule sur /host avec la propagation rslave, --path.rootfs=/host. Le client Docker de Nomad
#   permet les montages (roles/nomad/templates/nomad.hcl.j2, plugin docker, volumes, avec sa raison).
# - groupe binaire (portable_linux : Docker absent) : binaire officiel de la release GitHub, raw_exec en nobody, somme
#   SHA-256 vérifiée par Nomad avant de le lancer (sha256sums.txt de la release, relu le 19/12).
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
  # Image officielle publiée par le projet (Docker Hub prom/node-exporter, même image que quay.io/prometheus/node-exporter).
  # Empreinte de l'index multi-architecture lue le 19/12 sur registry-1.docker.io (docker-content-digest).
  # renovate: datasource=docker depName=prom/node-exporter
  node_exporter_image = "v1.13.1@sha256:7296504d4ada44b7d7ab4431e27e9f9900d8488f8d55842f4b12ae2704e16dfe"
  textfile            = "/var/lib/prometheus/node-exporter"

  # Options communes aux deux groupes.
  node_exporter_args = [
    "--web.listen-address=127.0.0.1:${NOMAD_PORT_metrics}",
    "--web.listen-address=${meta.maillage_ip}:${NOMAD_PORT_metrics}",
    "--collector.systemd",
    # Collecteur swap (officiel depuis 1.10.0, éteint par défaut, /proc/swaps) : taille et usage de CHAQUE swap
    # (node_swap_size_bytes et node_swap_used_bytes, étiquettes device et swap_type). Preuve du module 586 zram-generator :
    # /dev/zram0 en service à côté du swap disque (Ocyan 19/12 16:01Z, swap plein de la tour : « tu vas réglé ça »).
    "--collector.swap",
  ]
}

job "node-exporter" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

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

  update {
    max_parallel     = 1
    health_check     = "task_states"
    min_healthy_time = "15s"
    healthy_deadline = "3m"
    auto_revert      = true
  }

  group "docker" {
    # contrainte : matériel : Docker installé et sain sur la machine (tour, VPS) ; sans lui, le groupe binaire
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # contrainte : matériel : les processeurs basse consommation ont leur groupe (docker_cpu_lent)
    constraint {
      attribute = "${attr.cpu.modelname}"
      operator  = "!="
      value     = "Intel(R) Pentium(R) CPU  N3540  @ 2.16GHz"
    }

    # contrainte : matériel : la tour a son groupe (docker_tour), des milliers de montages à lire
    constraint {
      attribute = "${attr.cpu.modelname}"
      operator  = "!="
      value     = "Intel(R) Core(TM) i5-3470 CPU @ 3.20GHz"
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

    # Tant que l'unité du paquet tient le port, la tâche sort ; elle reprend dès que le rôle arrête l'unité.
    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "node-exporter" {
      driver = "docker"

      config {
        # Plafond dur du pilote docker : node_exporter ne dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        image          = "prom/node-exporter:${local.node_exporter_image}"
        # README officiel : réseau et processus de la machine (mesures réseau et /proc de l'hôte). node_exporter
        # écoute lui-même sur 127.0.0.1 et le maillage, aucune publication de port par Docker.
        network_mode = "host"
        pid_mode     = "host"  # permis par allowed_modes du plugin docker (roles/nomad, nomad.hcl.j2)
        # README officiel : -v "/:/host:ro,rslave". rslave : un disque monté plus tard sur la machine se voit aussi.
        mount {
          type     = "bind"
          source   = "/"
          target   = "/host"
          readonly = true
          bind_options {
            propagation = "rslave"
          }
        }
        # Collecteur systemd : le profil AppArmor docker-default d'Ubuntu refuse au conteneur de parler à D-Bus
        # (« An AppArmor policy prevents this sender from sending this message », lu sur le VPS le 19/12 10:30Z ;
        # prometheus/node_exporter#3117, même résolution). Sans confinement AppArmor, comme le binaire en raw_exec
        # qu'il remplace ; le reste tient : utilisateur nobody, / en lecture seule, aucun privilège ajouté.
        security_opt = ["apparmor=unconfined"]
        args = concat([
          "--path.rootfs=/host",
          "--collector.textfile.directory=/host${local.textfile}",
          # Propriétés udev des disques (diskstats) : l'image n'a pas /run/udev, celui de la machine est sous /host.
          "--path.udev.data=/host/run/udev/data",
        ], local.node_exporter_args)
      }

      # Collecteur systemd : il parle au bus D-Bus de la machine, lu dans le montage /host (l'image n'a pas le sien).
      env {
        DBUS_SYSTEM_BUS_ADDRESS = "unix:path=/host/run/dbus/system_bus_socket"
      }

      # 100 MHz (comme cAdvisor) : avec la limite dure, 50 étirerait chaque collecte du collecteur systemd ; la part se
      # règle ensuite sur la mesure (tache_nomad:cpu_mhz:pic_1j, alerte TacheNomadAuBoutDeSaPart).
      resources {
        cpu        = 100
        memory     = 64
        memory_max = 128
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

  group "docker_cpu_lent" {
    # contrainte : matériel : Docker installé et sain sur la machine (tour, VPS) ; sans lui, le groupe binaire
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # contrainte : matériel : processeur basse consommation (Pentium N3540, portable4), lent à MHz égal
    constraint {
      attribute = "${attr.cpu.modelname}"
      value     = "Intel(R) Pentium(R) CPU  N3540  @ 2.16GHz"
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

    # Tant que l'unité du paquet tient le port, la tâche sort ; elle reprend dès que le rôle arrête l'unité.
    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "node-exporter" {
      driver = "docker"

      config {
        # Plafond dur du pilote docker : node_exporter ne dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        image          = "prom/node-exporter:${local.node_exporter_image}"
        # README officiel : réseau et processus de la machine (mesures réseau et /proc de l'hôte). node_exporter
        # écoute lui-même sur 127.0.0.1 et le maillage, aucune publication de port par Docker.
        network_mode = "host"
        pid_mode     = "host"  # permis par allowed_modes du plugin docker (roles/nomad, nomad.hcl.j2)
        # README officiel : -v "/:/host:ro,rslave". rslave : un disque monté plus tard sur la machine se voit aussi.
        mount {
          type     = "bind"
          source   = "/"
          target   = "/host"
          readonly = true
          bind_options {
            propagation = "rslave"
          }
        }
        # Collecteur systemd : le profil AppArmor docker-default d'Ubuntu refuse au conteneur de parler à D-Bus
        # (« An AppArmor policy prevents this sender from sending this message », lu sur le VPS le 19/12 10:30Z ;
        # prometheus/node_exporter#3117, même résolution). Sans confinement AppArmor, comme le binaire en raw_exec
        # qu'il remplace ; le reste tient : utilisateur nobody, / en lecture seule, aucun privilège ajouté.
        security_opt = ["apparmor=unconfined"]
        args = concat([
          "--path.rootfs=/host",
          "--collector.textfile.directory=/host${local.textfile}",
          # Propriétés udev des disques (diskstats) : l'image n'a pas /run/udev, celui de la machine est sous /host.
          "--path.udev.data=/host/run/udev/data",
        ], local.node_exporter_args)
      }

      # Collecteur systemd : il parle au bus D-Bus de la machine, lu dans le montage /host (l'image n'a pas le sien).
      env {
        DBUS_SYSTEM_BUS_ADDRESS = "unix:path=/host/run/dbus/system_bus_socket"
      }

      # 600 MHz : sur ce processeur, 100 MHz (5 % d'un cœur) et même 300 laissaient des collectes depasser les 10 s de
      # Prometheus (24/12, issue #730) ; à 600, 1,1 à 2,9 s. Le VPS garde 100 : il n'a aucun MHz libre.
      resources {
        cpu        = 600
        memory     = 64
        memory_max = 128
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

  group "docker_tour" {
    # contrainte : matériel : Docker installé et sain sur la machine (tour, VPS) ; sans lui, le groupe binaire
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # contrainte : matériel : processeur de la tour, seule machine avec des milliers de montages tmpfs de Nomad (#797)
    constraint {
      attribute = "${attr.cpu.modelname}"
      value     = "Intel(R) Core(TM) i5-3470 CPU @ 3.20GHz"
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

    # Tant que l'unité du paquet tient le port, la tâche sort ; elle reprend dès que le rôle arrête l'unité.
    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "node-exporter" {
      driver = "docker"

      config {
        # Plafond dur du pilote docker : node_exporter ne dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        image          = "prom/node-exporter:${local.node_exporter_image}"
        # README officiel : réseau et processus de la machine (mesures réseau et /proc de l'hôte). node_exporter
        # écoute lui-même sur 127.0.0.1 et le maillage, aucune publication de port par Docker.
        network_mode = "host"
        pid_mode     = "host"  # permis par allowed_modes du plugin docker (roles/nomad, nomad.hcl.j2)
        # README officiel : -v "/:/host:ro,rslave". rslave : un disque monté plus tard sur la machine se voit aussi.
        mount {
          type     = "bind"
          source   = "/"
          target   = "/host"
          readonly = true
          bind_options {
            propagation = "rslave"
          }
        }
        # Collecteur systemd : le profil AppArmor docker-default d'Ubuntu refuse au conteneur de parler à D-Bus
        # (« An AppArmor policy prevents this sender from sending this message », lu sur le VPS le 19/12 10:30Z ;
        # prometheus/node_exporter#3117, même résolution). Sans confinement AppArmor, comme le binaire en raw_exec
        # qu'il remplace ; le reste tient : utilisateur nobody, / en lecture seule, aucun privilège ajouté.
        security_opt = ["apparmor=unconfined"]
        args = concat([
          "--path.rootfs=/host",
          "--collector.textfile.directory=/host${local.textfile}",
          # Propriétés udev des disques (diskstats) : l'image n'a pas /run/udev, celui de la machine est sous /host.
          "--path.udev.data=/host/run/udev/data",
          # Valeur par défaut de node_exporter 1.13.1, plus les tmpfs des allocations Nomad (2 887 montages le 29/12, #797).
          "--collector.filesystem.mount-points-exclude=^/(dev|proc|run/credentials/.+|sys|var/lib/docker/.+|var/lib/containers/storage/.+|opt/nomad/data/alloc/.+)($|/)",
        ], local.node_exporter_args)
      }

      # Collecteur systemd : il parle au bus D-Bus de la machine, lu dans le montage /host (l'image n'a pas le sien).
      env {
        DBUS_SYSTEM_BUS_ADDRESS = "unix:path=/host/run/dbus/system_bus_socket"
      }

      # 600 MHz et 256 Mo : à 100 MHz et 128 Mo, bridé 97 % du temps, plus de 25 s par collecte et tué deux fois par
      # manque de mémoire (« OOM Killed », 29/12 03:02Z et 03:13Z, issue #797). La tour a 3 368 MHz libres ce jour-là.
      resources {
        cpu        = 600
        memory     = 128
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

  group "binaire" {
    # contrainte : matériel : Docker absent sur la machine (portable_linux, Ubuntu de WSL2) ; binaire officiel à la place
    constraint {
      attribute = "${attr.driver.docker}"
      operator  = "is_not_set"
    }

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
        args    = concat(["--collector.textfile.directory=${local.textfile}"], local.node_exporter_args)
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
