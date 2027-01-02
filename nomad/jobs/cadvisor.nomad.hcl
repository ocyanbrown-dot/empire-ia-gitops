# 368 cAdvisor (google/cadvisor, Apache-2.0) en job Nomad de type system : un par client Linux du cluster (vps, tour,
# portable_linux = Ubuntu de WSL2 sur le portable). Ocyan 19/12 06:14Z : « Je dis oui pour C Advisor ».
# Ce qu'il fait : il lit les cgroups de la machine et publie pour Prometheus le CPU, la mémoire et le swap de CHAQUE
# conteneur et de CHAQUE unité systemd (système et utilisateur : Hermes, LiteLLM, Gatus, pièces maison comprises),
# --docker_only=false. Lu par le job Prometheus « nomad-services » (service Nomad, étiquette prometheus), étiquette
# machine posée par l'étiquette de service machine=<nom du client Nomad>. Règles service_systemd:* dans
# roles/verite/templates/regles_verite.yml.j2 (qui tient le swap et le CPU, par unité et par machine).
#
# Trois groupes, un seul job : Nomad place chacun sur les clients qui le peuvent.
# - groupe docker (chaque machine avec Docker, sauf le VPS) : image officielle ghcr.io/google/cadvisor (depuis v0.53.0 ;
#   avant, gcr.io/cadvisor/cadvisor, gelé) avec les options de lancement du README officiel : montages en lecture seule de
#   /, /var/run, /sys, /var/lib/docker et /dev/disk, --privileged, périphérique /dev/kmsg. Le client Docker de Nomad le
#   permet (roles/nomad/templates/nomad.hcl.j2, plugin docker : allow_privileged et volumes, avec leur raison).
# - groupe docker_vps (VPS) : le même, avec une part de CPU qui tient dans la place libre du VPS (#723).
# - groupe binaire (machine sans Docker) : binaire officiel cadvisor-<version>-linux-amd64 de la release
#   GitHub, raw_exec, somme SHA-256 vérifiée par Nomad avant de le lancer.
# Le portable Windows n'en a pas : cAdvisor ne lit que les cgroups de Linux (aucune version Windows dans les releases ;
# le portable est mesuré par windows_exporter, collecteur process, rôle portable_windows).
#
# Son propre coût (plafond du VPS 55 %, [F-18]) : relevé toutes les 30 s (= intervalle de collecte de Prometheus) au lieu
# de 1 s par défaut, mesures lourdes coupées une par une avec leur raison ci-dessous (cAdvisor 2523 : 7 % d'un cœur à 1 s).
# Aucun bloc check : hashicorp/nomad #28813 (comme node-exporter). Pannes connues : docs/erreurs_connues/cadvisor.md.
# vps : agent de mesure de la machine elle-même ; il lit les cgroups du VPS, il ne peut pas tourner ailleurs.

locals {
  # renovate: datasource=docker depName=ghcr.io/google/cadvisor
  cadvisor_image = "0.62.0@sha256:9147ad910480c9e00cc47cd5519b9477de2e91c643faa9f85f1226cb3a23d8f3"
  # renovate: datasource=github-releases depName=google/cadvisor extractVersion=^v(?<version>.+)$
  cadvisor_version = "0.62.0"
  # Somme SHA-256 de cadvisor-v0.62.0-linux-amd64, calculée le 31/12 22:30Z sur le fichier de la release officielle
  # (la release ne publie pas de fichier de sommes à part) ; cadvisor_sha256_version dit pour quelle version.
  cadvisor_sha256_version = "0.62.0"
  cadvisor_sha256         = "3c955ab8eb96acd1bb047feaa1c59481e140c027520b718e2a7c9610e308263f"

  # Options communes à tous les groupes (cAdvisor docs/runtime_options.md).
  cadvisor_args = [
    # Écoute sur l'adresse du maillage seulement, jamais sur l'IP publique du VPS ; port choisi par Nomad.
    "--listen_ip=${meta.maillage_ip}",
    "--port=${NOMAD_PORT_http}",
    # Unités systemd comprises (Hermes, LiteLLM, pièces maison) : c'est le but du module.
    "--docker_only=false",
    # Relevé de chaque cgroup toutes les 30 s (défaut 1 s), au plus 60 s quand rien ne bouge (relevé dynamique, défaut).
    "--housekeeping_interval=30s",
    "--max_housekeeping_interval=60s",
    # Mesures coupées, chacune avec sa raison (toutes les autres restent allumées : cpu, cpuLoad, memory, diskIO,
    # network, oom_event, app, perf_event) :
    # - liste par défaut de cAdvisor (advtcp, cpu_topology, cpuset, hugetlb, memory_numa, process, referenced_memory,
    #   resctrl, sched, tcp, udp) gardée : process lit /proc de chaque cgroup à chaque relevé (cAdvisor 3233, CPU élevé),
    #   referenced_memory remet à zéro les bits de page du noyau (coûteux, déconseillé par cAdvisor), resctrl et
    #   cpu_topology demandent un matériel ou un montage absents ici, tcp/udp/advtcp lisent /proc/net de chaque cgroup ;
    # - disk : du et find sur chaque couche de conteneur (cAdvisor 2212, 13 s par conteneur) sur le disque dur de la tour ;
    #   la place disque de chaque machine reste lue par node_exporter (machine:disque_libre:pourcent) ;
    # - percpu : une série par cœur et par cgroup (4 cœurs sur la tour, 8 sur le portable) ; le total par cgroup reste.
    "--disable_metrics=advtcp,cpu_topology,cpuset,disk,hugetlb,memory_numa,percpu,process,referenced_memory,resctrl,sched,tcp,udp",
    # Étiquettes Docker coupées (docs/runtime_options.md, « Container labels ») : par défaut cAdvisor copie chaque
    # étiquette de chaque conteneur (container_label_*, union de tous les conteneurs, vides comprises) sur CHAQUE série.
    # 19/12 23:05Z sur la tour : ~100 étiquettes par série (compose de Langfuse, images), /metrics de 31,9 Mo pour
    # 9 797 séries, 18 à 27 s par collecte (délai 10 s), cAdvisor tué par OOM ; objectif prometheus-collecte en échec.
    # Rien ne lit container_label_* ; les étiquettes id, name et image restent.
    "--store_container_labels=false",
  ]
}

job "cadvisor" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # contrainte : matériel : cAdvisor lit les cgroups de Linux ; aucune version Windows (le portable Windows a windows_exporter)
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  # cAdvisor n'écoute que sur le maillage, jamais sur l'IP publique du VPS.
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
    # contrainte : matériel : Docker installé et sain sur la machine ; sans lui, le groupe binaire
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # contrainte : plafond : le VPS (55 %, [F-18]) a son groupe (docker_vps), il n'a pas 400 MHz libres (#723)
    constraint {
      attribute = "${node.unique.name}"
      operator  = "!="
      value     = "vps"
    }

    network {
      port "http" {}
    }

    service {
      name     = "cadvisor"
      provider = "nomad"
      port     = "http"
      address  = "${meta.maillage_ip}"
      tags     = ["verite", "prometheus", "machine=${node.unique.name}"]
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "cadvisor" {
      driver = "docker"

      config {
        # Plafond dur du pilote docker : cAdvisor ne dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        image          = "ghcr.io/google/cadvisor:${local.cadvisor_image}"
        # Réseau de la machine : cAdvisor écoute lui-même sur l'adresse du maillage (--listen_ip), aucune publication
        # de port par Docker (qui la ferait sur l'adresse de la route par défaut, l'IP publique du VPS).
        network_mode = "host"
        # Espace de noms cgroup de la machine : cAdvisor doit voir chaque cgroup (unités systemd), pas seulement le sien.
        cgroupns = "host"
        # Options du README officiel de cAdvisor (docker run) : --privileged et --device=/dev/kmsg (événements OOM).
        privileged = true
        devices = [
          {
            host_path = "/dev/kmsg"
          }
        ]
        # Montages du README officiel, tous en lecture seule.
        volumes = [
          "/:/rootfs:ro",
          "/var/run:/var/run:ro",
          "/sys:/sys:ro",
          "/var/lib/docker/:/var/lib/docker:ro",
          "/dev/disk/:/dev/disk:ro",
        ]
        args = local.cadvisor_args
        # La vérification de santé de l'image interroge localhost:<port> ; cAdvisor écoute sur le maillage seulement.
        # Nomad ne lit pas cette vérification (état des tâches) : coupée pour ne pas marquer le conteneur malade à tort.
        healthchecks {
          disable = true
        }
      }

      # Part du groupe docker : 400 MHz. Mesure du 19/12 17:58Z (etat/garde_derive.txt, PR 559) : à 100 MHz,
      # cAdvisor tournait au plafond (VPS 108,7 MHz en moyenne, tour 145,5 MHz) et le noyau le freinait (1 553 s freinées
      # en 1 h sur le VPS, 10 168 s sur la tour) ; la collecte dépassait ses 10 s (55 % réussies sur le VPS, 0 % sur la
      # tour). Le portable (groupe binaire, 2 588 séries) passe à 99 % avec 100 MHz.
      resources {
        cpu        = 200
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

  group "docker_vps" {
    # contrainte : matériel : Docker installé et sain sur la machine ; sans lui, le groupe binaire
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # contrainte : plafond : VPS seulement (55 %, [F-18]) : presque tout son CPU est déjà réservé, part réduite (#723)
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    network {
      port "http" {}
    }

    service {
      name     = "cadvisor"
      provider = "nomad"
      port     = "http"
      address  = "${meta.maillage_ip}"
      tags     = ["verite", "prometheus", "machine=${node.unique.name}"]
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "cadvisor" {
      driver = "docker"

      # Mêmes réglages que le groupe docker, raisons écrites là-bas (tests/test_cadvisor_part_vps.py les compare).
      config {
        cpu_hard_limit = true
        image          = "ghcr.io/google/cadvisor:${local.cadvisor_image}"
        # Réseau de la machine : écoute sur le maillage seulement, jamais sur l'IP publique du VPS.
        network_mode = "host"
        # Espace de noms cgroup de la machine : chaque unité systemd du VPS, pas seulement ce conteneur.
        cgroupns = "host"
        # Options du README officiel de cAdvisor.
        privileged = true
        devices = [
          {
            host_path = "/dev/kmsg"
          }
        ]
        # Montages du README officiel, tous en lecture seule.
        volumes = [
          "/:/rootfs:ro",
          "/var/run:/var/run:ro",
          "/sys:/sys:ro",
          "/var/lib/docker/:/var/lib/docker:ro",
          "/dev/disk/:/dev/disk:ro",
        ]
        args = local.cadvisor_args
        # Vérification de l'image coupée : elle lit localhost, cAdvisor écoute sur le maillage.
        healthchecks {
          disable = true
        }
      }

      # 80 MHz : part en service sur le VPS le 28/12, 99,9 % de collectes réussies sur 12 h, 2,2 s au plus pour 10 s
      # permis (depuis --store_container_labels=false, la collecte est bien plus légère que le 19/12). À 400 MHz, aucune
      # copie ne tenait sur le VPS le 29/12 : 200 MHz non alloués (#723).
      resources {
        cpu        = 80
        memory     = 128
        memory_max = 256
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }

      # Route naturelle (FOCUS point 3, issue #635) : voir le groupe docker.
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
      port "http" {}
    }

    service {
      name     = "cadvisor"
      provider = "nomad"
      port     = "http"
      address  = "${meta.maillage_ip}"
      tags     = ["verite", "prometheus", "machine=${node.unique.name}"]
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "cadvisor" {
      # raw_exec, en root (agent Nomad) : cAdvisor lit /dev/kmsg (OOM) et les cgroups de tous les utilisateurs.
      driver = "raw_exec"

      artifact {
        source      = "https://github.com/google/cadvisor/releases/download/v${local.cadvisor_version}/cadvisor-v${local.cadvisor_version}-linux-amd64"
        destination = "local/cadvisor"
        mode        = "file"
        options {
          checksum = "sha256:${local.cadvisor_sha256}"
        }
      }

      config {
        command = "/bin/sh"
        args    = concat(["-c", "chmod 0755 local/cadvisor && exec local/cadvisor -logtostderr \"$@\"", "cadvisor"], local.cadvisor_args)
      }

      resources {
        cpu        = 100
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
}
