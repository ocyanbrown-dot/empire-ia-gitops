# 114 Trivy (aquasecurity/trivy, officiel) : DÉCIDÉ au registre. Cherche chaque faille connue (CVE) dans ce qui est
# installé sur une machine : paquets du système (dpkg d'Ubuntu), bibliothèques des venvs Python et des node_modules,
# binaires Go et Rust. [R-18] et [F-25] : Nomad place le travail, aucune machine imposée ; les seules contraintes sont
# celles du binaire (Linux amd64), écrites avec leur raison au-dessus de chaque bloc.
#
# Type « sysbatch » périodique : une exécution par machine éligible, chaque jour à 04:15 (heure de Toronto, la plus
# calme), jamais deux à la fois (prohibit_overlap). Priorité basse (20) : tout autre travail passe avant, et la
# préemption du sysbatch (rôle nomad, preemption_config) peut l'arrêter si la place manque.
#
# Plafonds [F-18] (VPS sous 30 %, tour 85 %) : GOMAXPROCS = 1 et --parallel 1, Trivy ne prend jamais plus d'un cœur.
# Sur le VPS (2 cœurs), un cœur fait 50 % pendant la durée du scan (quelques minutes, à 04:15) : c'est le seul
# dépassement possible, court, à l'heure creuse, lu dans etat/eau.txt ; s'il se voit, le remède officiel est de passer
# le scan du VPS en --pkg-types os (sans parcours du disque, doc « rootfs », Performance Optimization).
#
# Résultat : rapport JSON officiel de Trivy dans le dossier partagé de l'allocation (alloc/data/trivy.json). Le premier
# play de site.yml le lit par l'API officielle de Nomad (/v1/client/fs/cat) et en fait etat/trivy.txt sur le VPS.
# Pannes connues : docs/erreurs_connues/trivy.md.

locals {
  # renovate: datasource=github-releases depName=aquasecurity/trivy extractVersion=^v(?<version>.+)$
  trivy_version = "0.77.0"
  trivy_depot   = "https://github.com/aquasecurity/trivy/releases/download/v${local.trivy_version}"
}

# vps : Trivy scanne la machine elle-même (rootfs) ; un cœur au plus, une fois par jour à 04:15 ([F-18]).
job "trivy" {
  datacenters = ["empire"]
  type        = "sysbatch"
  priority    = 20

  periodic {
    crons            = ["15 4 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "linux" {
    # Le binaire officiel est celui de Linux (trivy_<version>_Linux-64bit.tar.gz). Le portable (Windows) est écarté
    # exprès : Trivy ne connaît aucun paquet du système Windows (doc coverage/os, aucune entrée Windows), il n'y verrait
    # que Prefect, TruffleHog et Nomad, aux mêmes versions que sur la tour, déjà scannées ; et chaque exécution
    # quotidienne y ouvrirait une allocation raw_exec, exposée aux pannes 5 à 7 de docs/erreurs_connues/nomad.md
    # (#28775, #26824, #11939).
    # contrainte : binaire officiel Linux seulement ; Windows sans couverture de ses paquets par Trivy (voir plus haut)
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : archive officielle compilée pour amd64 (64bit), illisible par une machine ARM qui rejoindrait Nomad
    constraint {
      attribute = "${attr.cpu.arch}"
      value     = "amd64"
    }

    restart {
      attempts = 1
      interval = "1h"
      delay    = "5m"
      mode     = "fail"
    }

    # Archive (environ 60 Mo) et binaire décompressé (environ 180 Mo) dans le dossier de l'allocation.
    ephemeral_disk {
      size = 600
    }

    task "trivy" {
      driver = "raw_exec"
      # Utilisateur sans droits root (comme le worker Prefect) : Trivy lit ce que godadmin peut lire (dpkg, /usr, /opt,
      # les venvs de /home/godadmin) ; les dossiers refusés sont sautés sans erreur (walker de Trivy, os.IsPermission).
      user = "godadmin"

      # Somme SHA-256 officielle : Nomad (go-getter) télécharge trivy_<version>_checksums.txt de la même version et
      # refuse l'archive si sa somme diffère. La forme « file: » suit la version : une montée de Renovate reste vérifiée
      # sans somme à recopier à la main.
      artifact {
        source = "${local.trivy_depot}/trivy_${local.trivy_version}_Linux-64bit.tar.gz"
        options {
          checksum = "file:${local.trivy_depot}/trivy_${local.trivy_version}_checksums.txt"
        }
      }

      env {
        HOME       = "/home/godadmin"
        GOMAXPROCS = "1"
        TMPDIR     = "${NOMAD_TASK_DIR}"
      }

      # Cache persistant de chaque machine (/home/godadmin/.cache/trivy) : la base des failles n'est retéléchargée
      # que quand elle est périmée (une fois par jour), depuis mirror.gcr.io, le dépôt par défaut sans limite de débit
      # (#7938). --scanners vuln seulement : les secrets sont le travail de TruffleHog.
      # /mnt/hdd/docker : nouveau dossier de Docker sur la tour (rôle docker_data_root, 19/12), sauté comme /var/lib/docker.
      config {
        command = "local/trivy"
        args = ["rootfs", "/",
                "--scanners", "vuln",
                "--severity", "HIGH,CRITICAL",
                "--format", "json",
                "--output", "${NOMAD_ALLOC_DIR}/data/trivy.json",
                "--cache-dir", "/home/godadmin/.cache/trivy",
                "--skip-dirs", "/run,/tmp,/var/tmp,/snap,/var/lib/docker,/mnt/hdd/docker,/var/lib/containerd,/mnt/hdd/containerd,/opt/nomad/data,/home/*/.cache",
                "--parallel", "1",
                "--timeout", "45m",
                "--no-progress",
                "--skip-version-check",
                "--disable-telemetry"]
      }

      resources {
        cpu        = 500
        memory     = 512
        memory_max = 2048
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
