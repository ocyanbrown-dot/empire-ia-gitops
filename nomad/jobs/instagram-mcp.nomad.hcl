# Module 229 — serveur MCP Instagram (compte pro), CONSOMMATEUR ARGENT phare (registre ligne 229, Ocyan 23:50 « je dis OK »).
# Sert, par l'API officielle Meta Graph, la PUBLICATION réelle (image, reel, carrousel), la lecture des statistiques et la
# réponse aux commentaires pour les 3 personas. C'est le cœur qui fait l'argent. Patron des 5 autres consommateurs ARGENT
# (Postiz, Shopify, DSers, Instaloader, Amazon) : serveur mince sur l'API officielle + clés LUES d'OpenBao au runtime.
#
# DORMANT (count = 0) tant qu'Ocyan n'a pas déposé les clés Meta dans le coffre (docs/COFFRE_META_OAUTH.md) : le métier
# (un Reel qui part et produit de l'engagement) n'est prouvable qu'avec de vraies clés. Le câblage, lui, est prouvé
# maintenant (tests hors ligne tests/test_instagram_mcp.py + smoke --selftest au build de l'image). La fiche #229 reste à
# preuve.travail = a_poser : plafond honnête tant que la fonction métier est illisible. Mise EN SERVICE = dépôt des clés
# par Ocyan, puis count = 1 (un geste).
#
# Clés LUES au runtime depuis OpenBao, JAMAIS en dur, jamais dans le dépôt : une tâche prestart « coffre » (OpenBao Agent
# officiel, image openbao/openbao, même route naturelle que canari-openbao) se connecte avec l'identité de charge du job
# (JWT signé par Nomad, méthode jwt-nomad, rôle « instagram-mcp » lié à ce job, politique « passerelle » = lecture
# secret/data/fournisseurs/*), rend les clés des personas dans un fichier du dossier partagé de l'alloc (/alloc/data),
# puis sort. Le serveur lit ce fichier (IG_ENV_FILE) au démarrage. Un persona sans clé = cet outil répond « clés pas
# déposées », jamais un plantage.
#
# ⚠️ Rôle OpenBao « instagram-mcp » : le bloc initialize d'openbao.nomad.hcl ne rejoue QU'au bootstrap d'un stockage vide
# (docs/erreurs_connues/openbao.md, panne 13). Sur le vault vivant, appliquer ce rôle UNE fois via le job
# openbao-administration avant de passer count = 1. Tant qu'il n'existe pas, la tâche prestart échoue proprement (le job
# reste dormant). Image maison 127.0.0.1:5000/empire-ia/instagram-mcp (registre HTTP tour, comme honcho/backstage) : d'où
# la contrainte tour. Pannes connues : docs/erreurs_connues/openbao.md.

locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
  # Image maison (serveur MCP Instagram) construite par instagram-mcp-image.nomad.hcl, poussée au registre HTTP de la tour.
  mcp_image = "127.0.0.1:5000/empire-ia/instagram-mcp:courant"
}

job "instagram-mcp" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  group "instagram-mcp" {
    # DORMANT : 0 tant que les clés Meta ne sont pas déposées (voir l'en-tête). Mise EN SERVICE = count = 1 (un geste).
    count = 0

    # contrainte : image maison au registre HTTP 127.0.0.1:5000 (tour seulement, comme honcho) ; Docker y est.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port dynamique en réseau hôte : Nomad réserve un port libre ; le serveur écoute sur NOMAD_PORT_mcp ; les clients
    # (Hermes) résolvent l'adresse réelle par la découverte de services de Nomad (nomadService, any-to-any).
    network {
      mode = "host"
      port "mcp" {}
    }

    service {
      name     = "instagram-mcp"
      provider = "nomad"
      port     = "mcp"
      address  = "${meta.maillage_ip}"

      check {
        type     = "tcp"
        port     = "mcp"
        interval = "30s"
        timeout  = "5s"
        check_restart {
          limit = 5
          grace = "120s"
        }
      }
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "8m"
      progress_deadline = "12m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "30s"
      mode     = "delay"
    }

    ephemeral_disk {
      size = 64
    }

    # ---------- prestart : lecture des clés dans OpenBao par l'identité de charge du job ----------
    task "coffre" {
      driver = "docker"

      lifecycle {
        hook    = "prestart"
        sidecar = false
      }

      # Identité de charge pour OpenBao : audience « openbao », rôle « instagram-mcp » lié à ce job (politique passerelle).
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        cpu_hard_limit = true
        image          = "openbao/openbao:${local.openbao_image}"
        entrypoint     = ["/bin/sh"]
        network_mode   = "host"
        args = ["-c", "bao agent -config=/local/agent.hcl"]
      }

      # Délimiteurs [[ ]] : le gabarit de l'Agent garde ses {{ }} pour OpenBao.
      template {
        destination     = "local/agent.hcl"
        change_mode     = "noop"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        exit_after_auth = true
        pid_file        = "/tmp/agent.pid"

        vault {
          address = "[[ range nomadService "openbao" ]]http://[[ .Address ]]:[[ .Port ]][[ end ]]"
          retry {
            num_retries = 3
          }
        }

        auto_auth {
          method "jwt" {
            mount_path = "auth/jwt-nomad"
            config = {
              path                     = "/secrets/nomad_openbao.jwt"
              role                     = "instagram-mcp"
              remove_jwt_after_reading = false
            }
          }
        }

        template_config {
          exit_on_retry_failure = true
        }

        # Clés des 3 personas rendues dans le dossier partagé de l'alloc (/alloc/data), lu par le serveur (IG_ENV_FILE).
        # Un persona dont le secret n'existe pas encore : son bloc « with secret » est sauté, le serveur le voit « en
        # attente de clés ». error_on_missing_key = false : une clé manquante dans un secret présent ne casse pas le rendu.
        # Délimiteurs {{ }} : ce sont les directives de l'OpenBao Agent (fonction « secret »), laissées intactes par le
        # gabarit Nomad externe en [[ ]] et résolues par l'Agent au runtime — comme canari-openbao.
        template {
          destination          = "/alloc/data/personas.env"
          error_on_missing_key = false
          perms                = "0600"
          contents             = <<-EOH
          {{ with secret "secret/data/fournisseurs/instagram-meta/grace-blair" }}IG_GRACE_BLAIR_ACCESS_TOKEN={{ .Data.data.access_token }}
          IG_GRACE_BLAIR_BUSINESS_ID={{ .Data.data.ig_business_id }}
          IG_GRACE_BLAIR_PAGE_ID={{ .Data.data.page_id }}{{ end }}
          {{ with secret "secret/data/fournisseurs/instagram-meta/nicole-jacques" }}IG_NICOLE_JACQUES_ACCESS_TOKEN={{ .Data.data.access_token }}
          IG_NICOLE_JACQUES_BUSINESS_ID={{ .Data.data.ig_business_id }}
          IG_NICOLE_JACQUES_PAGE_ID={{ .Data.data.page_id }}{{ end }}
          {{ with secret "secret/data/fournisseurs/instagram-meta/wowproductsclub" }}IG_WOWPRODUCTSCLUB_ACCESS_TOKEN={{ .Data.data.access_token }}
          IG_WOWPRODUCTSCLUB_BUSINESS_ID={{ .Data.data.ig_business_id }}
          IG_WOWPRODUCTSCLUB_PAGE_ID={{ .Data.data.page_id }}{{ end }}
          EOH
        }
        EOT
      }

      resources {
        cpu    = 50
        memory = 64
      }

      logs {
        max_files     = 1
        max_file_size = 1
      }
    }

    # ---------- serveur MCP (cœur argent) ----------
    task "serveur" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image        = local.mcp_image
        network_mode = "host"
        # L'image a pour entrypoint python /app/serveur.py ; il écoute en Streamable HTTP sur IG_MCP_HOST:NOMAD_PORT_mcp.
      }

      env {
        IG_ENV_FILE = "/alloc/data/personas.env"
        IG_MCP_HOST = "0.0.0.0"
        # IG_GRAPH_VERSION réglable ici quand Meta déprécie la version par défaut du serveur (v23.0).
      }

      resources {
        cpu        = 100
        memory     = 128
        memory_max = 256
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
