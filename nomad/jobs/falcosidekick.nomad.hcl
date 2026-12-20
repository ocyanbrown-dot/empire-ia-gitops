# 327 falcosidekick (falcosecurity/falcosidekick) en job Nomad de type system : un par machine où Falco tourne.
# Ocyan 19/12 03:38Z : « pourquoi TOUT TOUT TOUT n'est pas un job nomad? » ([F-27], docs/NOMAD_PARTOUT.md, lot B).
# Falco (config du rôle falco) envoie ses alertes à http://127.0.0.1:2801 ; falcosidekick met le point externe
# garde_falco-alerte-<machine> de Gatus au rouge pour toute alerte WARNING ou plus, comme l'unité qu'il remplace.
# Le rôle falco arrête l'unité falcosidekick.service seulement quand ce job sert sur la machine (127.0.0.1:2801/healthz
# répond), sinon il la relance : jamais deux relais sur le port, jamais aucun.
#
# Deux groupes, un seul job, comme node-exporter et cAdvisor : Nomad place chacun sur les clients qui le peuvent.
# - groupe docker (machines avec Docker, le VPS aujourd'hui) : image officielle falcosecurity/falcosidekick, tenue à sa
#   part de CPU par le pilote docker (cpu_hard_limit), ce que raw_exec ne fait pas ([F-25] point 6 ; décision de la
#   coordination du 19/12 09:21Z : node-exporter d'abord, falcosidekick ensuite). Réseau de la machine : Falco écrit sur
#   127.0.0.1:2801 et falcosidekick écrit à Gatus sur l'adresse de la variable, comme l'unité.
# - groupe binaire (machine de Falco sans Docker) : même binaire officiel que l'unité (archive de la release GitHub),
#   somme SHA-256 vérifiée par Nomad avant de le lancer (checksums.txt de la release, relu le 19/12).
# Jeton Gatus : variable Nomad nomad/jobs/falcosidekick (posée par le rôle falco depuis l'environnement d'ansible-pull),
# rendue dans secrets/ de l'allocation (0600), jamais dans Git ni dans un fichier de l'hôte. Adresse de Gatus de chaque
# machine dans la même variable (gatus_<nom du nœud> : le VPS en direct, la tour par son tunnel), lue avec node.unique.name.
# Aucun bloc check : hashicorp/nomad #28813. Pannes connues : docs/erreurs_connues/falco.md.
# vps : relais des alertes de Falco de la machine elle-même ; Falco écrit sur 127.0.0.1, le relais ne peut pas tourner
#       ailleurs (unité falcosidekick comprise dans le 1,37 % de Falco lu le 18/12 23:05 ET, etat/eau_cause_vps.txt).

locals {
  # renovate: datasource=github-releases depName=falcosecurity/falcosidekick
  falcosidekick_version        = "2.35.1"
  falcosidekick_sha256_version = "2.35.1"
  falcosidekick_sha256         = "6dac7b981ac1a7ff594e290896abc63d4622d49da47e44aceb3bef016ac565a7"
  # Image officielle du projet (Docker Hub). Empreinte de l'index multi-architecture lue le 19/12 sur registry-1.docker.io
  # (docker-content-digest), la même sur mirror.gcr.io.
  # renovate: datasource=docker depName=falcosecurity/falcosidekick
  falcosidekick_image = "2.35.1@sha256:a9bb60d2c7742febd912315ca1155839abc0199bf322c58d3adbb8b0849fadb9"

  # Mêmes clés officielles que roles/falco/templates/falcosidekick.yaml.j2 (listenaddress, listenport, webhook).
  falcosidekick_config = <<-EOT
  listenaddress: "127.0.0.1"
  listenport: {{ env "NOMAD_PORT_http" }}
  {{- with nomadVar "nomad/jobs/falcosidekick" }}
  {{- $v := . }}
  {{- $nom := env "node.unique.name" }}
  {{- with index $v (printf "gatus_%s" $nom) }}
  webhook:
    address: "{{ . }}/api/v1/endpoints/garde_falco-alerte-{{ $nom }}/external?success=false&error=alerte-falco"
    method: POST
    customHeaders:
      Authorization: "Bearer {{ $v.jeton }}"
    minimumpriority: warning
  {{- end }}
  {{- end }}
  EOT
}

job "falcosidekick" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # Le rôle falco pose meta.falco = "oui" sur le client Nomad de chaque machine où il installe Falco.
  # contrainte : matériel : machine où Falco (pilote modern_ebpf) tourne, aucune machine nommée
  constraint {
    attribute = "${meta.falco}"
    value     = "oui"
  }

  # contrainte : matériel : binaire et image Linux (falcosidekick_linux_amd64)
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
    # contrainte : matériel : Docker installé et sain sur la machine ; sans lui, le groupe binaire
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # Port réservé dans Nomad : aucune autre allocation ne le prend. Falco écrit sur 127.0.0.1:2801.
    network {
      port "http" {
        static = 2801
      }
    }

    # Tant que l'unité tient le port (ou que la variable manque), la tâche attend ; elle reprend dès que le rôle
    # arrête l'unité et pose la variable.
    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "falcosidekick" {
      driver = "docker"

      # Rendue dans secrets/ de l'allocation (monté sur /secrets du conteneur), 0600 à l'utilisateur 1234 de l'image.
      template {
        destination = "secrets/config.yaml"
        perms       = "0600"
        uid         = 1234
        gid         = 1234
        change_mode = "restart"
        data        = local.falcosidekick_config
      }

      config {
        # Plafond dur du pilote docker : falcosidekick ne dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        image          = "falcosecurity/falcosidekick:${local.falcosidekick_image}"
        # Réseau de la machine : écoute sur 127.0.0.1:2801 (listenaddress), aucune publication de port par Docker.
        network_mode = "host"
        args         = ["-c", "/secrets/config.yaml"]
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

  group "binaire" {
    # contrainte : matériel : Docker absent sur la machine de Falco ; binaire officiel à la place
    constraint {
      attribute = "${attr.driver.docker}"
      operator  = "is_not_set"
    }

    network {
      port "http" {
        static = 2801
      }
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "falcosidekick" {
      driver = "raw_exec"

      artifact {
        source = "https://github.com/falcosecurity/falcosidekick/releases/download/${local.falcosidekick_version}/falcosidekick_${local.falcosidekick_version}_linux_amd64.tar.gz"
        options {
          checksum = "sha256:${local.falcosidekick_sha256}"
        }
      }

      template {
        destination = "secrets/config.yaml"
        perms       = "0600"
        change_mode = "restart"
        data        = local.falcosidekick_config
      }

      config {
        command = "local/falcosidekick"
        args    = ["-c", "secrets/config.yaml"]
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
