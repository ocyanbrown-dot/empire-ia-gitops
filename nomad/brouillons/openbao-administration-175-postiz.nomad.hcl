# One-shot MANUEL (brouillon : JAMAIS dans nomad/jobs/, donc jamais auto-soumis par ansible-pull) qui applique sur le
# vault VIVANT la policy et le rôle jwt-nomad « conso-postiz » déclarés dans nomad/jobs/openbao.nomad.hcl (consommateur
# ARGENT #175 Postiz). Le bloc initialize d'OpenBao ne rejoue qu'au bootstrap d'un stockage vide ; une policy et un rôle
# ajoutés après coup n'existent donc pas tant qu'on ne les écrit pas. MÊME patron que openbao-administration.nomad.hcl
# (coffre-web), non réinventé.
#
# Réutilise l'identité admin DÉJÀ bootstrappée : job_id « openbao-administration » matche bound_claims du rôle jwt-nomad
# « administration » (policy administration, path "*"). bao agent s'authentifie par l'identité de charge Nomad (aucun
# jeton racine, aucun secret dans le job), puis écrit DEUX choses : (1) la policy conso-postiz = lire UNIQUEMENT
# secret/data/fournisseurs/postiz ; (2) le rôle jwt-nomad conso-postiz (bound_claims nomad_job_id=conso-postiz,
# token_policies=conso-postiz). Idempotent.
#
# Lancer une fois (depuis un nœud du maillage) :
#   export NOMAD_ADDR=http://100.64.0.2:4646 ; env -u NOMAD_TOKEN nomad job run nomad/brouillons/openbao-administration-175-postiz.nomad.hcl
#   env -u NOMAD_TOKEN nomad alloc logs -job openbao-administration-175-postiz   # doit afficher ROLE_CONSO_POSTIZ_APPLIQUE
#   env -u NOMAD_TOKEN nomad job stop -purge openbao-administration-175-postiz   # ranger (ne reste pas un minteur de jeton admin)
# Réversible : bao delete auth/jwt-nomad/role/conso-postiz ; bao policy delete conso-postiz (via ce même job, ou re-bootstrap DR).
locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
}

job "openbao-administration-175-postiz" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  group "admin" {
    # contrainte : la tour (OpenBao écoute sur le maillage 100.64.0.2) et Docker sain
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
    ephemeral_disk {
      size = 10
    }

    task "agent" {
      driver = "docker"

      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        image        = "openbao/openbao:${local.openbao_image}"
        entrypoint   = ["/bin/sh"]
        network_mode = "host"
        args = ["-c", <<-EOF
          bao agent -config=/local/agent.hcl &
          i=0
          while [ ! -s /local/token ]; do
            i=$((i+1)); [ $i -gt 30 ] && { echo PUITS_VIDE; exit 1; }
            sleep 1
          done
          export BAO_ADDR=$(cat /local/addr)
          export BAO_TOKEN=$(cat /local/token)
          bao policy write conso-postiz /local/policy.hcl || { echo POLICY_CONSO_POSTIZ_ECHEC; exit 1; }
          if bao write auth/jwt-nomad/role/conso-postiz \
               role_type=jwt \
               bound_audiences=openbao \
               bound_claims='{"nomad_job_id":"conso-postiz"}' \
               user_claim=/nomad_job_id \
               user_claim_json_pointer=true \
               token_type=service \
               token_policies=conso-postiz \
               token_ttl=10m ; then
            echo ROLE_CONSO_POSTIZ_APPLIQUE
          else
            echo ROLE_CONSO_POSTIZ_ECHEC; exit 1
          fi
          EOF
        ]
      }

      template {
        destination = "local/policy.hcl"
        change_mode = "noop"
        data        = <<-EOT
        path "secret/data/fournisseurs/postiz" {
          capabilities = ["read"]
        }
        EOT
      }

      template {
        destination     = "local/agent.hcl"
        change_mode     = "noop"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        pid_file = "/tmp/agent.pid"

        vault {
          address = "[[ range nomadService "openbao" ]]http://[[ .Address ]]:[[ .Port ]][[ end ]]"
          retry {
            num_retries = 5
          }
        }

        auto_auth {
          method "jwt" {
            mount_path = "auth/jwt-nomad"
            config = {
              path                     = "/secrets/nomad_openbao.jwt"
              role                     = "administration"
              remove_jwt_after_reading = false
            }
          }
          sink "file" {
            config = {
              path = "/local/token"
            }
          }
        }
        EOT
      }

      template {
        destination     = "local/addr"
        change_mode     = "noop"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = "[[ range nomadService \"openbao\" ]]http://[[ .Address ]]:[[ .Port ]][[ end ]]"
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 1
        max_file_size = 2
      }
    }
  }
}
