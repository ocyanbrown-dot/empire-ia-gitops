# Construction de l'image du module 176 shopify-mcp (serveur MCP tiers GeLi2001/shopify-mcp + pont supergateway). Ni
# shopify-mcp ni supergateway n'ont d'image publiee : on la construit et on l'heberge dans le registre local
# 127.0.0.1:5000, comme honcho-mcp-image/backstage-image (Ocyan 22/12). Pas une piece maison : code tiers empaquete.
#
# Job batch, place sur la tour, raw_exec : le CLI Docker de la tour fait « docker buildx build --push » (le pilote docker
# de Nomad ne monte pas la socket Docker) — meme motif que honcho-mcp-image. Le Dockerfile est rendu inline (un job
# raw_exec ne lit aucun fichier de l'hote, hashicorp/nomad #11902) ; sa SOURCE DE VERITE lisible est
# nomad/images/shopify-mcp/Dockerfile (garder les deux en phase). Le contexte de build ne contient que le Dockerfile :
# il n'installe que des paquets npm (aucun fichier local requis). L'empreinte poussee est relue au registre par le play
# « Jobs Nomad » et ecrite dans ~/empire-ia/etat/shopify_mcp_image.txt (VPS) ; shopify-mcp.nomad.hcl tire ensuite l'image
# figee. Rien d'autre ne lance ce job. Quand : il change quand la version de shopify-mcp ou supergateway change.
# Pannes connues : docs/erreurs_connues/shopify_mcp.md (et registre_images.md pour la poussee).
variable "etiquette" {
  type        = string
  default     = "1.0.8-sg4.5.0"
  description = "Etiquette de l'image (version shopify-mcp + version supergateway) ; doit suivre le Dockerfile."
}

locals {
  registre = "127.0.0.1:5000"
}

job "shopify-mcp-image" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 40

  group "construction" {
    count = 1

    # Un echec ne relance pas en boucle : un essai de plus 30 min plus tard, au plus deux par jour (comme honcho-mcp-image).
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

    # Le registre local n'ecoute que sur 127.0.0.1:5000 de la tour (Docker refuse un registre HTTP ailleurs que sur
    # 127.0.0.0/8) : la poussee doit partir de la tour, qui a aussi le moteur Docker.
    # contrainte : volume registre-images (disque de la tour) et moteur Docker, absents du portable
    constraint {
      attribute = "${meta.appareil}"
      value     = "tour"
    }

    task "image" {
      driver = "raw_exec"
      env {
        HOME = "${NOMAD_TASK_DIR}"
      }
      # Compte qui pilote deja Docker sur la tour (ansible-pull, honcho-mcp-image, backstage-image).
      user = "godadmin"

      # Dockerfile rendu inline (copie de nomad/images/shopify-mcp/Dockerfile). Delimiteurs [[[ ]]] : le Dockerfile n'en
      # contient aucun, donc il est copie verbatim.
      template {
        destination     = "local/ctx/Dockerfile"
        change_mode     = "noop"
        left_delimiter  = "[[["
        right_delimiter = "]]]"
        data            = <<DOCKERFILE
# renovate: datasource=docker depName=node
FROM node:22-bookworm-slim
# renovate: datasource=npm depName=shopify-mcp
# renovate: datasource=npm depName=supergateway
RUN npm install -g shopify-mcp@1.0.8 supergateway@4.5.0 \
 && npm cache clean --force
DOCKERFILE
      }

      config {
        command = "docker"
        args = ["buildx", "build",
                "--file", "${NOMAD_TASK_DIR}/ctx/Dockerfile",
                "--tag", "${local.registre}/empire-ia/shopify-mcp:${var.etiquette}",
                "--push",
                "--metadata-file", "${NOMAD_TASK_DIR}/image.json",
                "${NOMAD_TASK_DIR}/ctx"]
      }

      kill_timeout = "60s"

      # Le CLI attend ; le travail est fait par le demon Docker (BuildKit), hors de la mesure de Nomad.
      resources {
        cpu    = 300
        memory = 300
      }

      logs {
        max_files     = 3
        max_file_size = 20
      }
    }
  }
}
