# 176 shopify-mcp, sonde de travail canari. Toutes les 30 min (heure de Toronto), sur la tour, avec le Python systeme.
# Elle prouve le VRAI metier du module : une lecture temoin de la boutique Shopify passee par le chemin MCP du serveur
# (GeLi2001/shopify-mcp expose en Streamable HTTP par supergateway, /mcp) rend un produit. Elle ouvre une session MCP
# (initialize + notifications/initialized), appelle l'outil de lecture des produits (get-product-by-id sur le GID temoin
# SHOPIFY_PRODUIT_GID si pose, sinon get-products limit 1), et ne pousse le battement Gatus modules_canari-shopify-mcp en
# vert que si un vrai produit revient ; sinon rouge tout de suite avec la raison. Gatus (VPS) le lit, Prometheus le scrape
# -> SLO shopify-mcp-travail (slo/shopify-mcp.yaml). 70 min sans battement = rouge (dead-man, fenetre de la fiche > cadence
# 30 min). Pannes connues : docs/erreurs_connues/shopify_mcp.md.
#
# DORMANT (count = 0) tant que le service shopify-mcp l'est (cles Shopify en attente d'Ocyan dans OpenBao). Sans serveur a
# joindre, le canari ne peut que pousser du rouge : on le garde dormant pour ne pas allumer une alerte dead-man permanente
# sur un module connu en attente (anti-spam). BASCULE avec le service : poser slo/shopify-mcp.yaml + shopify-mcp dans
# verite_slo + la sonde external-endpoint canari-shopify-mcp (56-modules), importer taches/shopify_mcp_canari_jeton.yml,
# puis count = 1. Details et extraits prets : docs/erreurs_connues/shopify_mcp.md.
#
# raw_exec user=godadmin : HOME=/tmp (dossier inscriptible). Script et jeton Gatus passent par la variable Nomad
# nomad/jobs/canari-shopify-mcp (taches/shopify_mcp_canari_jeton.yml, play « Jobs Nomad ») : le gabarit d'un job ne lit
# aucun fichier de l'hote (hashicorp/nomad #11902). Chemin du script en args RELATIF ("local/…") : un chemin absolu
# "/local/…" casse raw_exec. L'adresse du serveur est resolue au runtime par nomadService (liaison any-to-any #1027).
job "canari-shopify-mcp" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["11,41 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # DORMANT : 0 tant que le service shopify-mcp est dormant (voir l'entete). Passer a 1 a la bascule.
    count = 1

    # contrainte : le serveur MCP (service shopify-mcp, tour) et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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

    task "canari" {
      driver = "raw_exec"
      user   = "godadmin"

      template {
        destination = "local/shopify_mcp_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-shopify-mcp" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-shopify-mcp" }}{{ .GATUS_TOKEN }}{{ end }}
        SHOPIFY_PRODUIT_GID={{ with nomadVar "nomad/jobs/canari-shopify-mcp" }}{{ .SHOPIFY_PRODUIT_GID }}{{ end }}
        EOT
      }

      # Adresse du serveur shopify-mcp par le maillage (nomadService) : /mcp sur l'adresse et le port rendus au runtime.
      template {
        destination = "secrets/cible.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        MCP_URL={{ range nomadService "shopify-mcp" }}http://{{ .Address }}:{{ .Port }}/mcp{{ end }}
        EOT
      }

      env {
        GATUS_URL = "http://127.0.0.1:18090"
        GATUS_CLE = "modules_canari-shopify-mcp"
        HOME      = "/tmp"
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-u", "local/shopify_mcp_canari.py"]
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
