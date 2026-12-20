# Construction de l'image de Backstage avec ses plugins (110, Tech Insights 227, plugin Prometheus de Roadie 393) :
# job Nomad batch, placé par Nomad, jamais sur le VPS. Ocyan 18/12 18:13Z « Donc, j'ai dit oui à tout. » ; 19/12 02:32Z
# « c'est mieux d'être lancé avec Nomad. On veut pas loader encore une fois le VPS ».
#
# Pourquoi construire : l'image officielle ghcr.io/backstage/backstage n'accepte aucun plugin et n'est plus publiée
# depuis 1.55.2 (backstage #37229). L'application backstage/app du dépôt est la sortie de « npx @backstage/create-app »
# avec les plugins branchés ; elle est construite exactement comme le dit la doc officielle « Building a Docker image »
# (construction sur l'hôte) et le Dockerfile officiel packages/backend/Dockerfile :
#   1. tâche « application » (prestart) : image officielle node (même Node 24 que le FROM du Dockerfile, version complète
#      avec les outils de compilation des modules natifs), « yarn install --immutable », « yarn tsc », « yarn build:backend »
#      dans le dossier de l'allocation ;
#   2. tâche « image » : « docker buildx build -f packages/backend/Dockerfile --push » vers le registre local
#      (job registre-images, 127.0.0.1:5000), par le CLI Docker de la tour (pilote raw_exec : le pilote docker de Nomad
#      ne monte pas la socket Docker sans le réglage volumes du client, et BuildKit sans privilèges demande des options
#      de sécurité que le client refuse). Les étapes RUN du Dockerfile s'exécutent dans le BuildKit du démon Docker.
#
# Quand : le job change quand backstage/app change (NOMAD_VAR_app_commit, posé par le play « Jobs Nomad » de site.yml
# au dernier commit qui a touché backstage/app) ; Nomad relance alors la construction une fois. Rien d'autre ne la lance.
# L'empreinte de l'image poussée est relue au registre par le play « Jobs Nomad » et écrite dans
# ~/empire-ia/etat/backstage_image.txt (VPS) ; le job backstage passe à cette image figée « commit@sha256 » dans un
# changement suivant, une fois l'image prouvée (l'image officielle 1.55.2 sert le catalogue d'ici là).
# Pannes connues : docs/erreurs_connues/backstage.md (lignes 17 et suivantes).

variable "app_commit" {
  type        = string
  default     = "main"
  description = "Commit du dépôt public qui a changé backstage/app en dernier (posé par site.yml)."
}

locals {
  # renovate: datasource=docker depName=node
  node_image = "24.24.0-trixie@sha256:a9ccfa0a937cdfbe4d6ffe4ed62802b88bdb2fcaf3d4ab7ac300e6d3f006c70d"
  # Archive du dépôt public au commit donné ; « // » = sous-dossier de l'archive (go-getter), le dossier racine de
  # l'archive de GitHub est « <dépôt>-<commit> ».
  depot    = "https://github.com/ocyanbrown-dot/empire-ia-gitops"
  registre = "127.0.0.1:5000"
}

job "backstage-image" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 40

  group "construction" {
    count = 1

    # contrainte : plafond du VPS (CPU sous 30 %, [F-18]) : la construction n'y va jamais.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # Le registre local n'écoute que sur 127.0.0.1:5000 de la machine de son volume (Docker refuse un registre HTTP
    # ailleurs que sur 127.0.0.0/8) : la poussée doit partir de cette machine, celle qui a aussi le moteur Docker.
    # contrainte : volume registre-images (images sur le disque de la tour) et moteur Docker, absents du portable
    constraint {
      attribute = "${meta.appareil}"
      value     = "tour"
    }

    # Un échec ne relance pas en boucle : un essai de plus 30 min plus tard, au plus deux par jour.
    restart {
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 1
      interval  = "24h"
      delay     = "30m"
      unlimited = false
    }

    task "application" {
      driver = "docker"

      lifecycle {
        hook    = "prestart"
        sidecar = false
      }

      # Le dossier de l'allocation (/alloc) est partagé avec la tâche « image ».
      artifact {
        source      = "${local.depot}/archive/${var.app_commit}.tar.gz//empire-ia-gitops-${var.app_commit}/backstage/app"
        destination = "../alloc/app"
      }

      config {
        image          = "node:${local.node_image}"
        cpu_hard_limit = true
        command        = "sh"
        # Les trois commandes de la doc officielle, dans l'ordre (en tête de packages/backend/Dockerfile).
        args = ["-c", "cd /alloc/app && yarn install --immutable && yarn tsc && yarn build:backend"]
      }

      env {
        NODE_OPTIONS = "--max-old-space-size=3072"
        # Cache de Yarn dans l'allocation, jeté avec elle (aucune donnée gardée sur la tour).
        YARN_ENABLE_GLOBAL_CACHE = "false"
      }

      # Mesuré le 19/12 (essai local, même application) : installation, tsc et build:backend tiennent sous 3 Gio.
      resources {
        cpu        = 2000
        memory     = 3072
        memory_max = 4608
      }

      logs {
        max_files     = 3
        max_file_size = 20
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

    task "image" {
      driver = "raw_exec"
      # Compte qui pilote déjà Docker sur la tour (ansible-pull, rôles graphiti_tour et langfuse_tour).
      user = "godadmin"

      config {
        command = "docker"
        args = ["buildx", "build",
                "--file", "${NOMAD_ALLOC_DIR}/app/packages/backend/Dockerfile",
                "--tag", "${local.registre}/empire-ia/backstage:${var.app_commit}",
                "--push",
                "--metadata-file", "${NOMAD_TASK_DIR}/image.json",
                "${NOMAD_ALLOC_DIR}/app"]
      }

      # Panne connue 31 : raw_exec garde le HOME de l'agent Nomad (root) ; le CLI Docker lancé en godadmin ne peut pas lire
      # /root/.docker, ne charge plus le greffon buildx et refuse « --file » (code 125, vu le 19/12 23:37Z).
      env {
        HOME          = "/home/godadmin"
        DOCKER_CONFIG = "/home/godadmin/.docker"
      }

      kill_timeout = "60s"

      # Le CLI attend ; le travail est fait par le démon Docker (BuildKit), hors de la mesure de Nomad.
      resources {
        cpu    = 200
        memory = 256
      }

      logs {
        max_files     = 3
        max_file_size = 20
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
