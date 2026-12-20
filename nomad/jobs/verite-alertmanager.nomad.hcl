# 358 Alertmanager (prometheus/alertmanager) : reçoit les alertes de Prometheus et prévient Ocyan sur ntfy, à
# l'instant (Ocyan 16/12 20:36). Ocyan 19/12 02:32Z : « c'est mieux d'être lancé avec Nomad. On veut pas loader encore
# une fois le VPS ». [R-21], [F-25] : lancé par Nomad, qui le garde et le relance. L'ancienne unité systemd
# verite-alertmanager.service est arrêtée juste avant la soumission (même port 127.0.0.1:9093, mêmes silences et même
# journal des envois), puis masquée quand ce job sert (play « Jobs Nomad » de site.yml, nomad_unites_remplacees de
# group_vars/all.yml).
#
# Pilote raw_exec sur le binaire officiel que le rôle verite télécharge et vérifie (somme sha256sums.txt publiée avec la
# version) dans ~/.local/share/verite/opt de la tour, et sur la configuration qu'il y pose (0600, accès ntfy, validée
# par amtool avant d'être posée ; relue par /-/reload quand elle change, Alertmanager n'a pas de relecture automatique,
# prometheus/alertmanager #5197). Version figée ici ET dans roles/verite/defaults/main.yml (même dépendance pour
# Renovate, une seule PR ; tests/test_verite_nomad.py exige les deux égales).
#
# Mêmes drapeaux, même adresse et même port qu'avant (127.0.0.1:9093) : Prometheus (alerting et job alertmanager), le
# canari blackbox /-/ready et le rôle verite le lisent là sans changer.
# Aucun bloc check : hashicorp/nomad #28813 (Nomad 2.1.1). Pannes connues : docs/erreurs_connues/verite.md.

locals {
  # renovate: datasource=github-releases depName=prometheus/alertmanager
  alertmanager_version = "0.35.1"
  verite_opt           = "/home/godadmin/.local/share/verite/opt"
  verite_dossier       = "/home/godadmin/.local/share/verite"
  verite_conf          = "/home/godadmin/.config/verite"
}

job "verite-alertmanager" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 80

  group "alertmanager" {
    count = 1

    # Détail : les silences et le journal des envois (~/.local/share/verite/alertmanager-donnees) sont sur le disque de
    # la tour, avec la configuration 0600 qui porte l'accès ntfy (jamais Git ni Nomad) ; les envois vers ntfy sortent
    # par le bout local du tunnel ntfy-vers-tour (127.0.0.1:18081 de la tour) ; Prometheus le joint sur 127.0.0.1:9093.
    # contrainte : données alertmanager-donnees sur la tour (silences, journal des envois, config 0600, détail ci-dessus)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe réservé dans Nomad : aucun autre job ne le prend ; tous les lecteurs gardent 127.0.0.1:9093.
    network {
      port "http" {
        static = 9093
      }
    }

    service {
      name     = "verite-alertmanager"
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

    task "alertmanager" {
      driver = "raw_exec"
      # Même compte qu'avant : propriétaire des données et de la configuration 0600.
      user = "godadmin"

      env {
        HOME = "/home/godadmin"
      }

      # Toutes les fonctions (Ocyan 18/12 17:42Z) : noms de récepteur, d'alerte et de groupe dans les mesures, mémoire
      # Go réglée sur la limite, adresse externe ; éteintes avec leur raison : verite_fonctions_eteintes (grappe, heures
      # calmes, modes classic et utf8-strict, event-recorder, muted-alerts-in-nflog).
      config {
        command = "${local.verite_opt}/alertmanager-${local.alertmanager_version}.linux-amd64/alertmanager"
        args = ["--config.file=${local.verite_conf}/alertmanager.yml",
                "--storage.path=${local.verite_dossier}/alertmanager-donnees",
                "--web.listen-address=127.0.0.1:${NOMAD_PORT_http}",
                "--cluster.listen-address=",
                "--web.external-url=http://127.0.0.1:${NOMAD_PORT_http}",
                "--enable-feature=receiver-name-in-metrics,alert-names-in-metrics,group-key-in-metrics",
                "--auto-gomemlimit"]
      }

      # Silences et journal des envois écrits sur disque à l'arrêt (SIGTERM) : 30 s avant SIGKILL.
      kill_signal  = "SIGTERM"
      kill_timeout = "30s"

      resources {
        cpu        = 50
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
