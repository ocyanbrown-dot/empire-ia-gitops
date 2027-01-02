# 74 ntfy (binwiederhier/ntfy, alertes immédiates vers le téléphone d'Ocyan, issue #239 / lot D de docs/NOMAD_PARTOUT.md)
# en job Nomad. Ocyan 19/12 : « pourquoi TOUT TOUT TOUT n'est pas un job nomad ? » ([F-27], [R-23]). Mêmes image, adresse,
# dossiers et étiquettes Traefik que l'ancien conteneur docker compose de ~/empire-ia/ntfy : rien d'autre ne change :
# ntfy-vers-tour, Gatus (canari-ntfy) et ntfy.env lisent toujours 172.16.4.2, Traefik publie toujours le même nom.
#
# vps : les données de ntfy (cache.db des messages, user.db des comptes), Traefik qui le publie et le départ du tunnel
#       ntfy-vers-tour sont tous sur cette machine. Le job ne peut pas tourner ailleurs sans casser ces chemins.
#
# Bascule : ce fichier est soumis tout seul par le play « Jobs Nomad » de site.yml (toutes les 30 min). Tant que la
# variable Nomad nomad/jobs/ntfy n'existe pas, le gabarit bascule.env reste vide : réseau et montages non résolus, donc
# rien ne démarre et l'ancien conteneur sert toujours. Les deux ne doivent JAMAIS tourner ensemble (même adresse Docker,
# mêmes bases SQLite). Clés de la variable, à lire sur l'ancien conteneur (docker inspect), jamais dans Git :
#   RESEAU             réseau Docker de l'ancien conteneur (sous-réseau choisi, pour l'adresse fixe)
#   SOURCE_SERVERYML   fichier de l'hôte monté en lecture seule sur /etc/ntfy/server.yml (config, auth-default-access)
#   SOURCE_DATA        dossier de l'hôte monté sur /var/lib/ntfy (cache.db des messages, user.db des comptes)
#   HOTE, ENTREE, CERTIFICAT  nom public, point d'entrée et résolveur de certificat du routeur Traefik
# Étapes et retour en arrière : changements.d/ntfy-nomad.md. Pannes connues : docs/erreurs_connues/ntfy.md.

locals {
  # renovate: datasource=docker depName=binwiederhier/ntfy
  ntfy_image = "v2.41.0@sha256:08ef0c00ff7d0d6b2bbd706944fdd3e0da30f317905426ffbc76c3d73d33cb90"
  # Adresse que Gatus (canari-ntfy) et le tunnel ntfy-vers-tour lisent déjà (ntfy_local_url, host_vars/vps.yml).
  ntfy_adresse = "172.16.4.2"
}

job "ntfy" {
  datacenters = ["empire"]
  type        = "service"
  # 75 : sous porte-litellm (80) de moins de 10, donc non évinçable (issue #845, ntfy et gatus évincés le 28/12).
  priority    = 75

  group "ntfy" {
    count = 1

    # contrainte : données et adresses du VPS seulement : bases SQLite de ntfy, Traefik et départ du tunnel ntfy-vers-tour
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    # Coupure courte du cluster Nomad (#796) : sans ce bloc, ntfy était remplacé sur place et une alerte envoyée pendant
    # le remplacement était perdue (01/01 18:17Z, témoin Prefect, #423). L'allocation attend 10 min le retour du VPS ;
    # aucun remplaçant, le job ne peut tourner que sur le VPS.
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    # Aucun port publié sur l'hôte (pas de bloc network) : Nomad le publierait sur l'adresse de la route par défaut, l'IP
    # publique du VPS. Le port 80 est celui du conteneur, joint par son adresse fixe dans le réseau Docker (Traefik en
    # réseau host l'atteint par la passerelle du bridge ; le tunnel et Gatus la lisent déjà).
    service {
      name     = "ntfy"
      provider = "nomad"
      port     = "80"
      address  = local.ntfy_adresse

      # /v1/health officiel : 200 dès que le serveur répond. Il ne lit pas la base (docs.ntfy.sh/config, « Health
      # checks ») : la preuve qu'un message passe reste le canari canari-ntfy, lancé de la tour.
      check {
        type     = "http"
        path     = "/v1/health"
        interval = "30s"
        timeout  = "5s"

        check_restart {
          limit = 3
          grace = "60s"
        }
      }
    }

    # Une seule copie sur les bases : l'ancienne allocation s'arrête avant la nouvelle ; une version qui ne devient pas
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

    task "ntfy" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image = "binwiederhier/ntfy:${local.ntfy_image}"
        # --config explicite : sans server.yml, ntfy refuse de démarrer. Sans cette option il démarrerait avec ses valeurs
        # par défaut, où chacun peut lire et écrire partout (auth-default-access: read-write).
        args           = ["serve", "--config", "/etc/ntfy/server.yml"]
        cpu_hard_limit = true
        network_mode   = "${BASCULE_RESEAU}"
        ipv4_address   = local.ntfy_adresse

        # Dossiers de l'ancien conteneur, jamais recréés. « mount » et non « volumes » : Docker refuse une source absente
        # au lieu d'en créer une vide, qui ferait perdre les comptes et les messages sans rien dire.
        mount {
          type     = "bind"
          source   = "${BASCULE_SOURCE_SERVERYML}"
          target   = "/etc/ntfy/server.yml"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "${BASCULE_SOURCE_DATA}"
          target   = "/var/lib/ntfy"
          readonly = false
        }

        # Route publique (téléphone d'Ocyan) : Traefik lit ces étiquettes sur le conteneur, comme sur l'ancien.
        labels = [{
          "traefik.enable"                                      = "true"
          "traefik.http.routers.ntfy.rule"                      = "Host(`${BASCULE_HOTE}`)"
          "traefik.http.routers.ntfy.entrypoints"               = "${BASCULE_ENTREE}"
          "traefik.http.routers.ntfy.tls.certresolver"          = "${BASCULE_CERTIFICAT}"
          "traefik.http.services.ntfy.loadbalancer.server.port" = "80"
        }]
      }

      env {
        TZ = "America/Toronto"
      }

      # Retient la tâche tant que la variable n'est pas posée (réseau et montages vides = rien ne démarre).
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/ntfy" }}BASCULE_RESEAU={{ .RESEAU }}
        BASCULE_SOURCE_SERVERYML={{ .SOURCE_SERVERYML }}
        BASCULE_SOURCE_DATA={{ .SOURCE_DATA }}
        BASCULE_HOTE={{ .HOTE }}
        BASCULE_ENTREE={{ .ENTREE }}
        BASCULE_CERTIFICAT={{ .CERTIFICAT }}{{ end }}
        EOT
        destination = "secrets/bascule.env"
        env         = true
        change_mode = "restart"
      }

      # cpu redimensionné 200 -> 100 le 22/12 : mesuré en direct (docker stats ntfy) 0,28 % de 2 cœurs ≈ 14 MHz. 100 = 7×
      # le pic observé, cap dur. Les 100 MHz libérés placent gatus sur le VPS (réservations à 2200/2200, plafond 55 % qui
      # garde Hermes : intouchable ; cAdvisor 400 justifié par ses pics de collecte : intouchable). À régler sur
      # tache_nomad:cpu_mhz:pic_1j. memory : bornes de verite-alertmanager, l'autre service d'alertes.
      resources {
        cpu        = 100
        memory     = 64
        memory_max = 256
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }

      # Route naturelle (FOCUS point 3, issue #635) : jeton signé par Nomad et variables standard des SDK, comme
      # chaque tâche (ntfy n'appelle aucun modèle ; le bloc est le même partout).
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
