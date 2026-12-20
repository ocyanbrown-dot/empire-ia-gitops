# 359 blackbox_exporter (prometheus/blackbox_exporter) : les canaris HTTP, TCP et ICMP du vérificateur. Ocyan 19/12
# 02:32Z : « c'est mieux d'être lancé avec Nomad. On veut pas loader encore une fois le VPS ». [R-21], [F-25] : lancé par
# Nomad, qui le garde, le relance et compte sa place sous le plafond de la machine. L'ancienne unité systemd
# verite-blackbox.service est arrêtée juste avant la soumission (même port 127.0.0.1:9115, jamais deux en même temps),
# puis masquée quand ce job sert (play « Jobs Nomad » de site.yml, nomad_unites_remplacees de group_vars/all.yml).
#
# Pilote raw_exec sur le binaire officiel que le rôle verite télécharge et vérifie (somme sha256sums.txt publiée avec la
# version) dans ~/.local/share/verite/opt de la tour, et sur la configuration qu'il y pose (0600, accès ntfy et clés
# Langfuse, jamais dans Git ni dans Nomad). Version figée ici ET dans roles/verite/defaults/main.yml (même dépendance
# pour Renovate, une seule PR ; tests/test_verite_nomad.py exige les deux égales).
#
# Mêmes adresse et port qu'avant (127.0.0.1:9115) : Prometheus (job blackbox et toutes les sondes /probe) et les
# diagnostics du rôle verite le lisent là sans changer. Service Nomad « verite-blackbox » pour le voir dans Nomad.
# Aucun bloc check : hashicorp/nomad #28813 (Nomad 2.1.1). Pannes connues : docs/erreurs_connues/verite.md.

locals {
  # renovate: datasource=github-releases depName=prometheus/blackbox_exporter
  blackbox_version = "0.30.0"
  verite_opt       = "/home/godadmin/.local/share/verite/opt"
  verite_conf      = "/home/godadmin/.config/verite"
}

job "verite-blackbox" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 70

  group "blackbox" {
    count = 1

    # Détail : la configuration de blackbox (~/.config/verite/blackbox.yml, 0600) porte l'accès ntfy et les clés
    # Langfuse, gardés sur la tour seulement (jamais Git, jamais Nomad) ; les canaris ntfy sortent par l'extrémité locale
    # du tunnel ntfy-vers-tour (127.0.0.1:18081 de la tour) : la route du maillage vers ntfy échoue (certificat Traefik,
    # etat/diag_ntfy_tour.txt du 19/12 02:28 UTC), et la fiche ntfy de la charte exige un vérificateur hors du VPS
    # (docs/SLO_MODULES.json, « publie de l'extérieur du VPS »).
    # contrainte : fichiers de la tour : config secrète blackbox.yml et bout local du tunnel ntfy-vers-tour (détail ci-dessus)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe réservé dans Nomad : aucun autre job ne le prend ; tous les lecteurs gardent 127.0.0.1:9115.
    network {
      port "http" {
        static = 9115
      }
    }

    service {
      name     = "verite-blackbox"
      provider = "nomad"
      port     = "http"
      address  = "127.0.0.1"
      tags     = ["verite"]
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "10s"
      healthy_deadline = "3m"
      auto_revert      = true
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "10s"
      mode     = "delay"
    }

    task "blackbox" {
      driver = "raw_exec"
      # Même compte qu'avant : ping sans root (net.ipv4.ping_group_range d'Ubuntu) et lecture de la config 0600.
      user = "godadmin"

      env {
        HOME = "/home/godadmin"
      }

      # Toutes les fonctions (Ocyan 18/12 17:42Z) : relecture seule de la configuration quand le rôle la change
      # (--config.enable-auto-reload, 30 s), adresse externe ; éteintes avec leur raison : verite_fonctions_eteintes.
      config {
        command = "${local.verite_opt}/blackbox_exporter-${local.blackbox_version}.linux-amd64/blackbox_exporter"
        args = ["--config.file=${local.verite_conf}/blackbox.yml",
                "--web.listen-address=127.0.0.1:${NOMAD_PORT_http}",
                "--web.external-url=http://127.0.0.1:${NOMAD_PORT_http}",
                "--config.enable-auto-reload",
                "--config.auto-reload-interval=30"]
      }

      resources {
        cpu        = 100
        memory     = 64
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
