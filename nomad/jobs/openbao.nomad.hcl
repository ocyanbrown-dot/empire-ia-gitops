# OpenBao (openbao/openbao, coffre des secrets, fiche 277 ; lot 6, chantier ROUTE NATURELLE pièce 2, issue #643).
# Ocyan 20/12 00:42Z : « il faut pas que ça rentre dans des murs ». Les clés des fournisseurs vivent ici et dans la
# passerelle seulement ; aucun programme ne les reçoit. Chaque job se connecte avec son identité de charge Nomad (JWT
# signé par Nomad, vérifié par la clé publique /.well-known/jwks.json) : aucun jeton, aucune clé posée à la main.
#
# Aucune étape à la main (Ocyan [F-07]) :
#   - scellement par clé statique (seal "static") : la clé de 32 octets est tirée une seule fois par le play « Jobs
#     Nomad » (nomad var put -check-index 0) dans la variable Nomad nomad/jobs/openbao, que seul ce job lit ; OpenBao
#     se descelle seul à chaque redémarrage ;
#   - auto-initialisation déclarative (bloc initialize, forme HCL, openbao#4202) : moteur KV v2 secret/, méthode JWT
#     jwt-nomad, politiques et rôles, secret canari ; jouée une seule fois sur un stockage vide. Le jeton racine est
#     révoqué par OpenBao à la fin : l'administration passe par le rôle « administration », lié au seul job
#     openbao-administration (identité de charge, pas de mot de passe).
# Toutes les fonctions allumées : interface web, mesures Prometheus (/v1/sys/metrics), journal d'audit sur la sortie.
# Pannes connues : docs/erreurs_connues/openbao.md.

locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
}

job "openbao" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 70

  group "coffre" {
    count = 1

    # contrainte : plafond du VPS ([F-18]) : le coffre n'y va jamais ; le volume openbao-donnees fixe la tour.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    volume "donnees" {
      type            = "host"
      source          = "openbao-donnees"
      access_mode     = "single-node-writer"
      attachment_mode = "file-system"
    }

    network {
      port "api" {
        static = 8200
      }
      port "grappe" {
        static = 8201
      }
    }

    # Découverte intégrée (provider nomad), étiquette prometheus : Prometheus lit /v1/sys/metrics par son job openbao.
    # Aucun bloc check : hashicorp/nomad #28813 (sonde provider nomad trop fréquente, Nomad 2.1.1).
    service {
      name     = "openbao"
      provider = "nomad"
      port     = "api"
      address  = "${meta.maillage_ip}"
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "openbao" {
      driver = "docker"

      volume_mount {
        volume      = "donnees"
        destination = "/openbao/data"
      }

      config {
        image          = "openbao/openbao:${local.openbao_image}"
        # Réseau de l'hôte : écoute sur l'adresse du maillage de la tour, joignable des autres machines et des
        # conteneurs en réseau hôte (docs/erreurs_connues/nomad.md R4 : le pont Docker ne joint pas 100.64.0.2).
        network_mode   = "host"
        entrypoint     = ["bao"]
        args           = ["server", "-config=/local/openbao.hcl"]
        cpu_hard_limit = true
      }

      env {
        BAO_ADRESSE = "${meta.maillage_ip}"
      }

      resources {
        cpu    = 200
        memory     = 64
        memory_max = 256
      }

      # Clé de scellement : rendue seulement si la variable existe (gabarit bloqué sinon, le job attend sans erreur).
      template {
        destination = "secrets/scellement.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/openbao" }}BAO_CLE_SCELLEMENT={{ .cle_scellement }}{{ end }}
        EOT
      }

      template {
        destination = "local/openbao.hcl"
        change_mode = "restart"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data        = <<-EOT
        ui           = true
        log_level    = "info"
        api_addr     = "http://[[ env "BAO_ADRESSE" ]]:8200"
        cluster_addr = "http://[[ env "BAO_ADRESSE" ]]:8201"

        storage "raft" {
          path    = "/openbao/data"
          node_id = "tour"
        }

        listener "tcp" {
          address         = "[[ env "BAO_ADRESSE" ]]:8200"
          cluster_address = "[[ env "BAO_ADRESSE" ]]:8201"
          tls_disable     = true
          telemetry {
            unauthenticated_metrics_access = true
          }
        }

        seal "static" {
          current_key_id = "empire-1"
          current_key    = "env://BAO_CLE_SCELLEMENT"
        }

        telemetry {
          prometheus_retention_time = "24h"
          disable_hostname          = true
        }

        # Journal d'audit déclaratif (la création par l'API est refusée par défaut dans OpenBao) : sortie standard,
        # lue par les journaux de Nomad.
        audit "file" "sortie" {
          description = "Journal d'audit vers la sortie standard"
          options {
            file_path = "stdout"
          }
        }

        initialize "moteurs" {
          request "kv" {
            operation = "update"
            path      = "sys/mounts/secret"
            data = {
              type    = "kv"
              options = { version = "2" }
            }
          }
          request "jwt" {
            operation = "update"
            path      = "sys/auth/jwt-nomad"
            data = { type = "jwt" }
          }
        }

        initialize "politiques" {
          request "taches" {
            operation = "update"
            path      = "sys/policies/acl/nomad-taches"
            data = {
              policy = "path \"secret/data/canari\" { capabilities = [\"read\"] }"
            }
          }
          request "passerelle" {
            operation = "update"
            path      = "sys/policies/acl/passerelle"
            data = {
              policy = "path \"secret/data/fournisseurs/*\" { capabilities = [\"read\"] }"
            }
          }
          request "depot" {
            operation = "update"
            path      = "sys/policies/acl/depot-cles"
            data = {
              policy = "path \"secret/data/fournisseurs/*\" { capabilities = [\"create\", \"update\", \"read\"] }"
            }
          }
          request "shopify_lecture" {
            operation = "update"
            path      = "sys/policies/acl/shopify-lecture"
            data = {
              policy = "path \"secret/data/fournisseurs/shopify\" { capabilities = [\"read\"] }"
            }
          }
          request "administration" {
            operation = "update"
            path      = "sys/policies/acl/administration"
            data = {
              policy = "path \"*\" { capabilities = [\"create\", \"read\", \"update\", \"delete\", \"list\", \"sudo\"] }"
            }
          }
        }

        # Clés publiques de Nomad : skip_jwks_validation, car une écriture de config qui échoue (Nomad pas encore
        # joignable au premier démarrage) bloque le descellement de ce stockage pour toujours (marqueur GH-2908).
        # Pas de bound_issuer : un jeton signé avant oidc_issuer n'a pas de claim iss, et le refuser ferait un mur ; la
        # signature par la clé de Nomad et l'audience suffisent.
        initialize "nomad" {
          request "config" {
            operation = "update"
            path      = "auth/jwt-nomad/config"
            data = {
              jwks_url             = "http://100.64.0.2:4646/.well-known/jwks.json"
              jwt_supported_algs   = ["RS256", "EdDSA"]
              skip_jwks_validation = true
              default_role         = "nomad-taches"
            }
          }
          request "role_taches" {
            operation = "update"
            path      = "auth/jwt-nomad/role/nomad-taches"
            data = {
              role_type               = "jwt"
              bound_audiences         = ["openbao"]
              user_claim              = "/nomad_job_id"
              user_claim_json_pointer = true
              claim_mappings = {
                nomad_namespace = "nomad_namespace"
                nomad_job_id    = "nomad_job_id"
                nomad_task      = "nomad_task"
              }
              token_type     = "service"
              token_policies = ["nomad-taches"]
              token_period   = "30m"
            }
          }
          request "role_passerelle" {
            operation = "update"
            path      = "auth/jwt-nomad/role/passerelle"
            data = {
              role_type               = "jwt"
              bound_audiences         = ["openbao"]
              bound_claims            = { nomad_job_id = "agentgateway" }
              user_claim              = "/nomad_job_id"
              user_claim_json_pointer = true
              token_type              = "service"
              token_policies          = ["nomad-taches", "passerelle"]
              token_period            = "30m"
            }
          }
          request "role_depot" {
            operation = "update"
            path      = "auth/jwt-nomad/role/depot-cles"
            data = {
              role_type               = "jwt"
              bound_audiences         = ["openbao"]
              bound_claims            = { nomad_job_id = "openbao-depot-cles" }
              user_claim              = "/nomad_job_id"
              user_claim_json_pointer = true
              token_type              = "service"
              token_policies          = ["depot-cles"]
              token_ttl               = "10m"
            }
          }
          # Page web coffre-web (#229/#179) : MÊME policy depot-cles (create/update/read sur secret/data/fournisseurs/*),
          # rôle distinct lié à son propre job_id. On NE mute PAS depot-cles (réservé au wizard SSH) : un rôle neuf évite
          # tout risque de divergence sur le rôle vivant. Rappel : ce bloc initialize ne rejoue qu'au bootstrap d'un
          # stockage vide ; sur le vault vivant, appliquer ce rôle UNE fois via le job openbao-administration
          # (docs/COFFRE_META_OAUTH.md, étape « rôle »). Tant qu'il n'existe pas, la page sert mais l'écriture échoue proprement.
          request "role_coffre_web" {
            operation = "update"
            path      = "auth/jwt-nomad/role/coffre-web"
            data = {
              role_type               = "jwt"
              bound_audiences         = ["openbao"]
              bound_claims            = { nomad_job_id = "coffre-web" }
              user_claim              = "/nomad_job_id"
              user_claim_json_pointer = true
              token_type              = "service"
              token_policies          = ["depot-cles"]
              token_ttl               = "10m"
            }
          }
          # Serveur shopify-mcp (#176) : policy shopify-lecture (read secret/data/fournisseurs/shopify seulement),
          # role distinct lie a son propre job_id. Comme coffre-web : bloc initialize rejoue au bootstrap ; sur le vault
          # vivant, appliquer ce role UNE fois via le job openbao-administration (docs/erreurs_connues/shopify_mcp.md).
          request "role_shopify_mcp" {
            operation = "update"
            path      = "auth/jwt-nomad/role/shopify-mcp"
            data = {
              role_type               = "jwt"
              bound_audiences         = ["openbao"]
              bound_claims            = { nomad_job_id = "shopify-mcp" }
              user_claim              = "/nomad_job_id"
              user_claim_json_pointer = true
              token_type              = "service"
              token_policies          = ["shopify-lecture"]
              token_ttl               = "10m"
            }
          }
          request "role_administration" {
            operation = "update"
            path      = "auth/jwt-nomad/role/administration"
            data = {
              role_type               = "jwt"
              bound_audiences         = ["openbao"]
              bound_claims            = { nomad_job_id = "openbao-administration" }
              user_claim              = "/nomad_job_id"
              user_claim_json_pointer = true
              token_type              = "service"
              token_policies          = ["administration"]
              token_ttl               = "1h"
            }
          }
        }

        initialize "canari" {
          request "secret" {
            operation = "update"
            path      = "secret/data/canari"
            data = { data = { valeur = "route-naturelle" } }
          }
        }
        EOT
      }

      logs {
        max_files     = 3
        max_file_size = 10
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
