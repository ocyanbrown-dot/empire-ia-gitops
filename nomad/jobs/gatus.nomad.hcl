# Gatus (ghcr.io/twin/gatus, le sondeur qui prouve que tout tourne : heartbeats, alertes vers la ruche) en job Nomad.
# Ocyan 19/12 : « pourquoi TOUT TOUT TOUT n'est pas un job nomad ? » ; 22/12 : « 0 module homemade ». Gatus était posé à la
# main (`docker run gatus`, aucun rôle, aucun job, hors Nomad) : exactement le bricolage maison à remplacer par l'image
# officielle dans un job propre. Mêmes image (empreinte), conf.d, volume de données et adresse d'écoute que l'ancien
# conteneur : rien d'autre ne change.
#
# vps : Gatus écoute sur 127.0.0.1:8090 (web.address/port de conf.d/00-base.yaml). Ce qui le lit est TOUT sur le VPS et
#       passe par cette boucle locale, donc le job ne peut pas tourner ailleurs sans casser ces chemins :
#         - tunnel gatus-vers-tour (host_vars/vps.yml : `-R 127.0.0.1:18090:127.0.0.1:8090`), d'où Prometheus de la tour
#           scrape Gatus (roles/verite/templates/prometheus.yml.j2, cible 127.0.0.1:18090) ;
#         - falcosidekick (roles/falco/defaults : falco_gatus_url = http://127.0.0.1:8090) ;
#         - le webhook d'alerte local de Gatus (conf.d/00-base.yaml : alerting.custom.url = http://127.0.0.1:9077/...).
#       Le réseau « host » garde ce 127.0.0.1:8090 tel quel : aucun de ces trois lecteurs ne change.
#
# Réseau host, PAS de bloc network : publier un port le mettrait sur l'IP publique du VPS. Gatus se lie lui-même à
# 127.0.0.1:8090 d'après sa conf ; la sonde Nomad le joint sur cette même boucle locale (le client Nomad tourne sur l'hôte).
#
# Variables d'env de l'ancien conteneur (docker inspect gatus, 22/12), triées :
#   GATUS_TOKEN         SECRET, seule variable réellement lue (substituée dans token: "${GATUS_TOKEN}" des sondes). Par la
#                       variable Nomad, jamais dans Git.
#   GATUS_CONFIG_PATH   /config (dossier des définitions), non secret : dans le bloc env.
#   GATUS_LOG_LEVEL     INFO, non secret : dans le bloc env.
#   NTFY_URL, NTFY_BASIC, PORT  RETIRÉS : inertes. La conf ne les référence nulle part (alerting passe par 127.0.0.1:9077,
#                       pas par ${NTFY_URL} ; web.port vient de la conf, pas de PORT). Restes morts d'un montage à la main,
#                       dégagés (l'ancien conteneur est gardé pour le retour arrière, rien d'effacé).
#
# Bascule : ce fichier est soumis seul par le play « Jobs Nomad » de site.yml (toutes les 30 min). Tant que la variable
# Nomad nomad/jobs/gatus n'existe pas, le gabarit reste vide : sources de montage et jeton non résolus, donc rien ne
# démarre et l'ancien conteneur sert toujours. Les deux ne doivent JAMAIS tourner ensemble (même port 127.0.0.1:8090,
# même base gatus.db). Étapes et retour en arrière : changements.d/gatus-nomad.md. Pannes connues : docs/erreurs_connues/gatus.md.

locals {
  # Étiquette « latest » car l'image officielle n'en porte pas d'autre (son label version = latest) : l'empreinte est le
  # vrai épinglage = exactement l'image qui tourne (docker inspect gatus, 22/12), aucune migration de gatus.db. Renovate
  # monte l'empreinte (customManager docker des .nomad.hcl, voir renovate.json). Comme ntfy : image qui garde des données.
  # La ligne « # renovate: » doit rester COLLÉE à la valeur (aucun commentaire entre les deux), sinon Renovate ne la voit pas.
  # renovate: datasource=docker depName=ghcr.io/twin/gatus
  gatus_image   = "latest@sha256:6bde4cf35335699e364655970f9d0d0c09eac35e4e7b2fdfe6919a5eaca73c44"
  # 127.0.0.1:8090 que le tunnel gatus-vers-tour, falcosidekick et Prometheus (via 18090) lisent déjà.
  gatus_adresse = "127.0.0.1"
  gatus_port    = "8090"
}

job "gatus" {
  datacenters = ["empire"]
  type        = "service"
  # 75 : sous porte-litellm (80) de moins de 10, donc non évinçable (issue #845, ntfy et gatus évincés le 28/12).
  priority    = 75

  group "gatus" {
    count = 1

    # contrainte : boucle locale 127.0.0.1:8090, volume gatus.db, tunnel vers la tour et webhook d'alerte, tous sur le VPS
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    # Un battement manqué du VPS (1 s le 28/12 à 14:00Z, de nouveau le 29/12 à 01:50Z) faisait remplacer l'allocation sur
    # place (#796) : Gatus redémarré, ses alertes en feu repartaient comme nouvelles.
    # L'allocation attend maintenant 10 min le retour du VPS ; aucun remplaçant, le job ne peut tourner que sur le VPS.
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    service {
      name     = "gatus"
      provider = "nomad"
      port     = "8090"
      address  = local.gatus_adresse

      # /health officiel de Gatus : 200 dès qu'il répond (relu en direct sur le conteneur le 22/12).
      check {
        type     = "http"
        path     = "/health"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "60s"
        }
      }
    }

    # Un seul écrivain sur gatus.db : l'ancienne allocation s'arrête avant la nouvelle ; une version qui ne devient pas
    # saine est remplacée par la précédente.
    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "gatus" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image          = "ghcr.io/twin/gatus:${local.gatus_image}"
        cpu_hard_limit = true
        network_mode   = "host"

        # conf.d de l'hôte, réécrit par le rôle gatus_preuves (ADR 0011) : monté en lecture seule. Gatus recharge seul
        # quand les fichiers changent (comme l'ancien conteneur).
        mount {
          type     = "bind"
          source   = "${BASCULE_SOURCE_CONFD}"
          target   = "/config"
          readonly = true
        }

        # gatus.db (historique d'uptime) : volume Docker nommé déjà existant. « type = volume » et non « volumes = [...] » :
        # une liste ferait un bind relatif qui crée une base vide sans rien dire (bug corrigé pour Graphiti, PR #707).
        mount {
          type     = "volume"
          source   = "${BASCULE_VOLUME_DATA}"
          target   = "/data"
          readonly = false
        }
      }

      env {
        TZ                = "America/Toronto"
        GATUS_CONFIG_PATH = "/config"
        GATUS_LOG_LEVEL   = "INFO"
      }

      # Retient la tâche tant que la variable n'est pas posée (sources de montage et jeton vides = rien ne démarre). Le
      # jeton GATUS_TOKEN (secret) arrive ici et jamais dans Git.
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/gatus" }}BASCULE_SOURCE_CONFD={{ .SOURCE_CONFD }}
        BASCULE_VOLUME_DATA={{ .VOLUME_DATA }}
        GATUS_TOKEN={{ .GATUS_TOKEN }}{{ end }}
        EOT
        destination = "secrets/bascule.env"
        env         = true
        change_mode = "restart"
      }

      # Mesuré en direct (docker stats gatus, 22/12) : 0,21 % de 2 cœurs ≈ 14 MHz, 71 MiB. Bornes larges (cpu ≈ 7× le pic
      # observé, cap dur) ; à régler sur tache_nomad:cpu_mhz:pic_1j. Place libérée en redimensionnant cAdvisor (400→150,
      # qui n'utilisait que 0,3 %) : le VPS était sur-réservé (2200/2200), pas plein.
      resources {
        cpu        = 100
        memory     = 96
        memory_max = 256
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }

      # Route naturelle (FOCUS point 3, issue #635) : jeton signé par Nomad et variables standard des SDK, comme chaque
      # tâche. Gatus n'appelle AUCUN modèle : il ne lit jamais ce jeton ni OPENAI_*/ANTHROPIC_*. change_mode = "noop" sur
      # identity ET passerelle.env (issue #913) : à chaque reconnexion du client Nomad le jeton est ré-émis et ces deux
      # blocs se re-rendraient ; en "restart" ils tuaient Gatus (exit 255), vidant gatus_results_endpoint_success en
      # mémoire → ~19 modules illisibles (sawtooth). noop = zéro effet fonctionnel ici (même idiome noop déjà employé
      # ailleurs dans nomad/jobs pour un template de secret que la tâche ne relit pas à chaud).
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "noop"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "noop"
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
