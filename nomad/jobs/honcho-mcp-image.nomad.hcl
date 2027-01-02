# Construction de l'image honcho-mcp (serveur MCP d'Honcho : sous-dossier mcp de plastic-labs/honcho, bun/TypeScript).
# Honcho api/deriver ont une image officielle (ghcr.io/plastic-labs/honcho) mais son MCP n'en a PAS (vérifié le 22/12 :
# ghcr.io/plastic-labs/honcho-mcp, .../mcp et docker.io/plasticlabs/honcho-mcp absents). Ocyan 22/12 : le construire et
# l'héberger dans le registre maison, comme Backstage (job registre-images, 127.0.0.1:5000). Pas une pièce maison : code
# tiers officiel (plastic-labs), seulement pas publié en image.
#
# Job batch, placé par Nomad, jamais sur le VPS. Tâche raw_exec : le CLI Docker de la tour fait « docker buildx build
# --push » (le pilote docker de Nomad ne monte pas la socket Docker sans le réglage volumes du client) — même motif que
# backstage-image. Source = archive du dépôt public au commit figé (celui déployé sur la tour), sous-dossier mcp ; le
# Dockerfile du dépôt fait tout (bun install --frozen-lockfile --production). L'empreinte poussée est relue au registre
# par le play « Jobs Nomad » et écrite dans ~/empire-ia/etat/honcho_mcp_image.txt (VPS) ; honcho.nomad.hcl tire ensuite
# l'image figée « commit@sha256 ». Rien d'autre ne lance ce job.
# Quand : ce job change quand mcp_commit change (le commit d'Honcho déployé). Pannes connues : docs/erreurs_connues/registre_images.md.

variable "mcp_commit" {
  type        = string
  default     = "0be37c2f0b4c4b1b9ee331914259e1ef90ef11c4"
  description = "Commit de plastic-labs/honcho dont on construit le sous-dossier mcp (celui déployé sur la tour)."
}

locals {
  depot_honcho = "https://github.com/plastic-labs/honcho"
  registre     = "127.0.0.1:5000"
}

job "honcho-mcp-image" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 40

  group "construction" {
    count = 1

    # Un échec ne relance pas en boucle : un essai de plus 30 min plus tard, au plus deux par jour (comme backstage-image).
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

    # Le registre local n'écoute que sur 127.0.0.1:5000 de la machine de son volume (Docker refuse un registre HTTP
    # ailleurs que sur 127.0.0.0/8) : la poussée doit partir de cette machine, celle qui a aussi le moteur Docker.
    # contrainte : volume registre-images (sur le disque de la tour) et moteur Docker, absents du portable
    constraint {
      attribute = "${meta.appareil}"
      value     = "tour"
    }

    task "image" {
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
      # Compte qui pilote déjà Docker sur la tour (ansible-pull, rôles graphiti_tour et langfuse_tour, backstage-image).
      user = "godadmin"

      artifact {
        source      = "${local.depot_honcho}/archive/${var.mcp_commit}.tar.gz//honcho-${var.mcp_commit}/mcp"
        destination = "local/mcp"
      }

      config {
        command = "docker"
        args = ["buildx", "build",
                "--file", "${NOMAD_TASK_DIR}/mcp/Dockerfile",
                "--tag", "${local.registre}/empire-ia/honcho-mcp:${var.mcp_commit}",
                "--push",
                "--metadata-file", "${NOMAD_TASK_DIR}/image.json",
                "${NOMAD_TASK_DIR}/mcp"]
      }

      kill_timeout = "60s"

      # Le CLI attend ; le travail est fait par le démon Docker (BuildKit), hors de la mesure de Nomad.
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
