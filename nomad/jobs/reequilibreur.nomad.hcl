# Rééquilibreur du cluster : donne à spread le pouvoir qui lui manque (re-placer une allocation DÉJÀ en cours).
#
# Nomad place avec spread mais ne REdéplace jamais un job en cours (manque reconnu de Nomad ; aucun rééquilibreur natif,
# l'Enterprise DAS ne fait que du right-size). Le seul geste OFFICIEL pour re-placer un alloc en cours est
# `nomad alloc stop <id>` -> nouvelle évaluation -> spread le repose sur le nœud le plus libre. Ce job automatise ce
# geste, prudemment : il lit la réservation CPU de chaque nœud éligible, et si l'écart (plus chargé − moins chargé)
# dépasse le seuil, il choisit UN alloc vraiment déplaçable sur le nœud le plus chargé et l'arrête pour que spread le
# repose ailleurs. Logique + garde-fous : roles/verite/files/reequilibreur.py (testé, tests/test_reequilibreur.py).
#
# GARDE-FOUS DURS (jamais déplacé) : TABOU (claude-rc, agentgateway/GLM, traefik, Hermes, porte-litellm) ; tout job
# non-service (system/batch/sysbatch) ; tout job épinglé dur (node.unique.name) ; tout job montant un volume ou à
# disque éphémère collant ; tout job en déploiement ou aux comptes incohérents ; toute alloc non saine ou trop jeune ;
# un seul déplacement par passage ; refroidissement par job. Entièrement RÉVERSIBLE : ne modifie aucune spec, ne fait
# que déclencher le reschedule que spread était censé faire. (Modèle de sûreté inspiré de nomad-descheduler, MIT.)
#
# MODE : REEQ_ACTIF=oui (ACTIF depuis 01/01 : après ~2 j d'observation, écart de réservation mesuré à ~80 % >> seuil
# de 25 %, il re-place vraiment UN alloc déplaçable par passage). Pour revenir à l'observation : REEQ_ACTIF=non (il ne
# fait alors que NOMMER dans ses logs l'alloc qu'il déplacerait, sans rien bouger). Toutes les 15 min, sur la tour (serveur
# Nomad local). raw_exec user=godadmin, Python de la bibliothèque standard ; script posé dans la variable Nomad
# nomad/jobs/reequilibreur par taches/reequilibreur_jeton.yml (un gabarit ne lit aucun fichier de l'hôte, nomad #11902).
# Chemin du script en args RELATIF ("local/…") : un chemin absolu casse raw_exec.
job "reequilibreur" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["*/15 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "reequilibreur" {
    count = 1

    # contrainte : la tour est le serveur Nomad local (API 100.64.0.2:4646) et le point d'observation du cluster.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }
    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "reequilibreur" {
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

      template {
        destination = "local/reequilibreur.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/reequilibreur" }}{{ .script }}{{ end }}
        EOT
      }

      env {
        NOMAD_ADDR        = "http://100.64.0.2:4646"
        REEQ_ACTIF        = "oui"   # ACTIF : re-place vraiment un alloc déplaçable par passage. "non" = observation seule.
        REEQ_SEUIL_ECART  = "25"    # agir seulement si (nœud le plus chargé − le moins chargé) > 25 points de %
        REEQ_MARGE_CIBLE  = "10"    # le nœud d'accueil doit rester sous 90 % de réservation après l'accueil
        REEQ_COOLDOWN_S   = "3600"  # un même job pas redéplacé avant 1 h (anti-ballottage)
        REEQ_MIN_AGE_S    = "900"   # une alloc plus jeune que 15 min n'est pas touchée (laisser spread se stabiliser)
        REEQ_TEXTFILE     = "/var/lib/prometheus/node-exporter/empire_reequilibreur.prom"  # jauges lues par node_exporter
        REEQ_ETAT         = "/home/godadmin/.cache/reequilibreur-cooldown.json"
        HOME              = "/tmp"
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-u", "local/reequilibreur.py"]
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 3
        max_file_size = 5
      }
    }
  }
}
