# 357 Prometheus (prometheus/prometheus) : le vérificateur indépendant, qui mesure le résultat de chaque module. Ocyan
# 19/12 02:32Z : « lancer aussi la mise en service de Backstage et de Prometheus… c'est mieux d'être lancé avec Nomad.
# On veut pas loader encore une fois le VPS ». [R-21], [F-25] : lancé par Nomad, qui le garde, le relance et compte sa
# place sous le plafond de la machine. L'ancienne unité systemd verite-prometheus.service est arrêtée juste avant la
# soumission (même base TSDB, mêmes ports : jamais deux Prometheus sur les mêmes données), puis masquée quand ce job
# sert (play « Jobs Nomad » de site.yml, nomad_unites_remplacees de group_vars/all.yml).
#
# Pilote raw_exec sur le binaire officiel que le rôle verite télécharge et vérifie (somme sha256sums.txt publiée avec la
# version) dans ~/.local/share/verite/opt de la tour, et sur la configuration et les règles qu'il y pose (0600, validées
# par promtool avant d'être posées). Version figée ici ET dans roles/verite/defaults/main.yml (même dépendance pour
# Renovate, une seule PR ; tests/test_verite_nomad.py exige les deux égales).
#
# Mêmes drapeaux, mêmes adresses et ports qu'avant : 127.0.0.1:9095 (rôle verite, blackbox, Alertmanager) et
# 100.64.0.2:9095 (Gatus du VPS, Sloth, holmes_garde, eau_mesure.py, garde_derive). Le verrou de la base TSDB (fichier
# « lock », jamais --storage.tsdb.no-lockfile) refuse un 2e Prometheus sur les mêmes données (prometheus #8140).
# Aucun bloc check : hashicorp/nomad #28813 (Nomad 2.1.1). Pannes connues : docs/erreurs_connues/verite.md.

locals {
  # renovate: datasource=github-releases depName=prometheus/prometheus
  prometheus_version = "3.17.0"
  verite_opt         = "/home/godadmin/.local/share/verite/opt"
  verite_dossier     = "/home/godadmin/.local/share/verite"
  verite_conf        = "/home/godadmin/.config/verite"
  # Adresse de la tour dans le maillage (host_vars/tour.yml maillage_ip), lue par Gatus, Sloth et le VPS.
  maillage_tour = "100.64.0.2"
  retention     = "30d"
}

job "verite-prometheus" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 80

  group "prometheus" {
    count = 1

    # Détail : la base TSDB (~/.local/share/verite/prometheus-donnees, 30 jours de mesures) est sur le disque de la tour,
    # avec la configuration et les règles compilées par Sloth (~/.config/verite, 0600, accès ntfy et clés Langfuse,
    # jamais Git ni Nomad). Déplacer Prometheus perdrait l'historique et laisserait les lecteurs sur 100.64.0.2:9095.
    # contrainte : données prometheus-donnees sur la tour (base TSDB, config 0600 et règles de Sloth, détail ci-dessus)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe réservé dans Nomad : aucun autre job ne le prend ; tous les lecteurs gardent :9095.
    network {
      port "http" {
        static = 9095
      }
    }

    # Pas d'étiquette « prometheus » : il se mesure lui-même par son job statique (prometheus.yml.j2), pas deux fois.
    service {
      name     = "verite-prometheus"
      provider = "nomad"
      port     = "http"
      address  = "${local.maillage_tour}"
      tags     = ["verite"]
    }

    update {
      max_parallel = 1
      health_check = "task_states"
      # Relecture du WAL au démarrage : la base n'est prête qu'après (prometheus #6934, mémoire haute pendant ce temps).
      min_healthy_time  = "30s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    # Battement raté de la tour (CPU saturé) : Nomad déclarait l'allocation perdue et arrêtait un Prometheus sain au
    # retour du nœud (01/01 22:20Z, environ 2 min sans mesure, plus de 100 sondes rouges, #654). Il attend 10 min et
    # garde l'allocation d'origine ; replace = false : jamais deux Prometheus sur la même base.
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "prometheus" {
      driver = "raw_exec"
      # Même compte qu'avant : propriétaire de la base, de la configuration 0600 et des règles.
      user = "godadmin"

      env {
        HOME = "/home/godadmin"
      }

      # Toutes les fonctions (Ocyan 18/12 17:42Z) : relecture HTTP (/-/reload, --web.enable-lifecycle) et automatique
      # (30 s), récepteurs remote-write et OTLP, adresse externe, règles en parallèle, instantané mémoire à l'arrêt,
      # exemplaires ; éteintes avec leur raison : verite_fonctions_eteintes (roles/verite/defaults/main.yml).
      config {
        command = "${local.verite_opt}/prometheus-${local.prometheus_version}.linux-amd64/prometheus"
        args = ["--config.file=${local.verite_conf}/prometheus.yml",
                "--storage.tsdb.path=${local.verite_dossier}/prometheus-donnees",
                "--storage.tsdb.retention.time=${local.retention}",
                "--web.listen-address=127.0.0.1:${NOMAD_PORT_http}",
                "--web.listen-address=${local.maillage_tour}:${NOMAD_PORT_http}",
                "--web.enable-lifecycle",
                "--web.external-url=http://${local.maillage_tour}:${NOMAD_PORT_http}",
                "--enable-feature=concurrent-rule-eval,memory-snapshot-on-shutdown,exemplar-storage",
                "--config.auto-reload",
                "--config.auto-reload-interval=30s",
                "--web.enable-remote-write-receiver",
                "--web.enable-otlp-receiver"]
      }

      # memory-snapshot-on-shutdown écrit l'instantané à l'arrêt : SIGTERM puis jusqu'à 30 s (max_kill_timeout par
      # défaut des clients Nomad, hashicorp/nomad #10686) avant SIGKILL ; le WAL garde les données au-delà.
      kill_signal  = "SIGTERM"
      kill_timeout = "30s"

      resources {
        # Mesuré le 01/01 sur 15 h (compteur de Nomad, moyenne sur 15 min) : environ 1 070 MHz au repos, 1 210 avec 1 000
        # commandes de session en mémoire de Nomad, 240 de plus après chaque relecture de la configuration, 1 675 au plus.
        # 1700 met le seuil de TacheNomadAuBoutDeSaPart (90 %) à 1 530 (#836).
        cpu        = 1700
        memory     = 512
        memory_max = 2048
      }

      logs {
        max_files     = 3
        max_file_size = 10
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
