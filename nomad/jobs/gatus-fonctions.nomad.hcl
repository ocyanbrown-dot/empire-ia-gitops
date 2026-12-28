# Fonctions de Gatus (fiches 55 et 108 de docs/SLO_MODULES.json ; Ocyan 20/12 00:30Z : un module et ses fonctions
# jusqu'à PROBATION EN SERVICE, « tout sur Nomad, c'est tout »).
#   * fiche 108, sondes fonctionnelles : compte en continu les fiches décidées sans sonde Gatus au corps ni battement
#     (API officielle de Gatus), publié sur /metrics ; objectif de Sloth slo/sondes-corps.yaml (cliquet, oui d'Ocyan du
#     20/12 : le compte ne remonte jamais, il descend jusqu'à 0 avec la session de chaque module).
#   * fiche 55, battements : pousse le battement témoin canari-battement-manque (heartbeat de 10 min) une fois sur deux ;
#     Gatus doit le marquer rouge à chaque manque. Objectif de Sloth slo/battements.yaml.
# Script : roles/verite/files/gatus_fonctions.py (tests/test_gatus_fonctions.py), posé avec le plan des sondes
# et le jeton Gatus dans la variable Nomad nomad/jobs/gatus-fonctions par taches/gatus_fonctions.yml (play « Jobs Nomad »).
# Pannes connues : docs/erreurs_connues/verite.md (lignes G1 à G7).

locals {
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "gatus-fonctions" {
  datacenters = ["empire"]
  type        = "service"
  # 28/12 : évincé 15 fois entre 06:17Z et 06:48Z, dont 14 par session-commande-* (priorité 60) ; chaque départ repousse
  # le témoin et masque le manque attendu (#722). Nomad n'évince que les jobs d'une priorité inférieure d'au moins 10.
  priority = 55

  group "fonctions" {
    # Gatus n'est lisible que par le tunnel gatus-vers-tour (127.0.0.1:18090 de la tour seulement).
    # contrainte : tunnel gatus-vers-tour sur la tour seulement ; plafond : VPS 55 % ([F-18]), rien de plus n'y tourne
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    network {
      port "metrics" {}
    }

    # Découverte de services intégrée à Nomad (provider nomad) ; l'étiquette « prometheus » fait lire /metrics par
    # Prometheus de la tour (nomad_sd_configs du rôle verite), sous job="gatus-fonctions".
    service {
      name     = "gatus-fonctions"
      provider = "nomad"
      port     = "metrics"
      address  = "127.0.0.1"
      tags     = ["prometheus", "verite"]
    }

    # Santé du déploiement par l'état de la tâche (aucun bloc check, hashicorp/nomad #28813).
    update {
      max_parallel      = 1
      health_check      = "task_states"
      min_healthy_time  = "20s"
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "fonctions" {
      driver = "docker"

      config {
        image = "python:${local.python_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : quota CFS, option officielle du pilote docker.
        cpu_hard_limit = true
        # Réseau de l'hôte : Gatus par le tunnel en 127.0.0.1:18090, /metrics sur 127.0.0.1 (Prometheus est sur la tour).
        network_mode = "host"
        args         = ["python3", "-u", "/local/gatus_fonctions.py", "servir"]
      }

      env {
        GATUS_URL   = "http://127.0.0.1:18090"
        PLAN_SONDES = "/local/plan_sondes.json"
        CLE_TEMOIN  = "verite_canari-battement-manque"
      }

      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/gatus-fonctions" }}{{ .script }}{{ end }}
        EOT
        destination = "local/gatus_fonctions.py"
        perms       = "0755"
        change_mode = "restart"
      }

      # Plan relu à chaque cycle de 5 min : un plan changé (fiche ajoutée) sert sans redémarrage.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/gatus-fonctions" }}{{ .plan_sondes }}{{ end }}
        EOT
        destination = "local/plan_sondes.json"
        change_mode = "noop"
      }

      # GATUS_TOKEN passe par l'environnement, jamais par les arguments.
      template {
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/gatus-fonctions" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "restart"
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
