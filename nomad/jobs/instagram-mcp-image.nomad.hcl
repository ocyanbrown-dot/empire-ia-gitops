# Construction de l'image maison du serveur MCP Instagram (module 229), poussée au registre HTTP de la tour
# (127.0.0.1:5000/empire-ia/instagram-mcp:courant), comme honcho-mcp-image et backstage-image. Aucun serveur MCP
# Instagram/Meta officiel n'existe en image (ni chez Meta, ni en communauté mûre pour des jetons « argent ») : on
# empaquette un wrapper MINCE et auditable sur l'API officielle Meta Graph + le SDK MCP OFFICIEL (paquet « mcp »).
#
# Le contexte de build (Dockerfile, requirements.txt, instagram_mcp_serveur.py) est RENDU depuis la variable Nomad
# nomad/jobs/instagram-mcp-image, posée par le play « Jobs Nomad » (taches/instagram_mcp_image.yml) depuis les fichiers
# du dépôt — le gabarit d'un job ne lit aucun fichier de l'hôte (hashicorp/nomad #11902), et la source reste DRY dans
# roles/verite/files. Après le push, un smoke test « docker run --selftest » prouve le CÂBLAGE de l'image (le serveur
# démarre, enregistre ses outils, sait bâtir une requête Graph) — sans réseau ni clés.
#
# Job batch, placé par Nomad, jamais sur le VPS. Tâche raw_exec : le CLI Docker de la tour fait « docker buildx build
# --push » (le pilote docker de Nomad ne monte pas la socket Docker) — même motif que honcho-mcp-image. Le registre HTTP
# n'écoute que sur 127.0.0.1:5000 de la tour : build et push partent de là (contrainte tour). Rien d'autre ne lance ce job.
# Chemins RELATIFs en args (« local/… ») : un chemin absolu « /local/… » casse raw_exec (docs/erreurs_connues/nomad.md).

job "instagram-mcp-image" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 40

  group "construction" {
    count = 1

    # Un échec ne relance pas en boucle : un essai de plus 30 min plus tard, au plus deux par jour (comme honcho-mcp-image).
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

    # contrainte : volume registre-images (disque de la tour) et moteur Docker ; le registre HTTP n'écoute qu'en 127.0.0.1.
    constraint {
      attribute = "${meta.appareil}"
      value     = "tour"
    }

    task "image" {
      driver = "raw_exec"
      user   = "godadmin"

      template {
        destination = "local/build/Dockerfile"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/instagram-mcp-image" }}{{ .Dockerfile }}{{ end }}
        EOT
      }

      template {
        destination = "local/build/requirements.txt"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/instagram-mcp-image" }}{{ .requirements }}{{ end }}
        EOT
      }

      template {
        destination = "local/build/instagram_mcp_serveur.py"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/instagram-mcp-image" }}{{ .serveur_py }}{{ end }}
        EOT
      }

      config {
        command = "/bin/sh"
        args = ["-c", <<-EOF
          set -e
          docker buildx build \
            --file local/build/Dockerfile \
            --tag 127.0.0.1:5000/empire-ia/instagram-mcp:courant \
            --push \
            --metadata-file local/image.json \
            local/build
          echo "image poussée ; smoke test du câblage :"
          docker run --rm --pull=never 127.0.0.1:5000/empire-ia/instagram-mcp:courant --selftest
          EOF
        ]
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
