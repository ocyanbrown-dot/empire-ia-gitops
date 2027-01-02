# One-shot MANUEL (brouillon : JAMAIS dans nomad/jobs/, donc jamais auto-soumis par ansible-pull) qui applique sur le
# vault VIVANT le rôle jwt-nomad « coffre-web » déclaré dans nomad/jobs/openbao.nomad.hcl. Le bloc initialize d'OpenBao
# ne rejoue qu'au bootstrap d'un stockage vide ; un rôle ajouté après coup n'existe donc pas tant qu'on ne l'écrit pas.
#
# Réutilise le patron d'identité admin DÉJÀ bootstrappé : le job_id « openbao-administration » matche bound_claims du
# rôle jwt-nomad « administration » (openbao.nomad.hcl), policy administration (path "*"). bao agent s'authentifie par
# l'identité de charge Nomad (aucun jeton racine, aucun secret dans le job), puis écrit UNE SEULE chose : le rôle
# coffre-web (role_type jwt, bound_claims nomad_job_id=coffre-web, MÊME policy depot-cles que le dépôt). Idempotent.
#
# Lancer une fois (depuis un nœud du maillage) :
#   export NOMAD_ADDR=http://100.64.0.2:4646 ; env -u NOMAD_TOKEN nomad job run nomad/brouillons/openbao-administration.nomad.hcl
#   env -u NOMAD_TOKEN nomad alloc logs -job openbao-administration   # doit afficher ROLE_COFFRE_WEB_APPLIQUE
#   env -u NOMAD_TOKEN nomad job stop -purge openbao-administration   # ranger (ne reste pas un minteur de jeton admin)
# Réversible : bao delete auth/jwt-nomad/role/coffre-web (via ce même job, ou re-bootstrap DR qui le recrée).
#
# Gotcha corrigé 02/01 : bound_claims est un champ MAP. Passé en argument CLI « bound_claims='{...}' » il est reçu
# comme une CHAINE et OpenBao repond 500 (« Field canonicalization failed ... expected type map[string]interface {},
# got unconvertible type 'string' »). On passe donc le corps de la requete en JSON par stdin (« bao write <path> - »),
# qui type bound_claims comme une vraie map. Le bloc initialize d'openbao.nomad.hcl (HCL natif bound_claims = {...})
# etait deja correct ; seule cette version CLI etait buggee. Role applique et prouve vivant le 02/01 : la page
# coffre-web est passee de « coffre injoignable (HTTP 400) » a « pas encore pose ».
locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
}

job "openbao-administration" {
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
          # bound_claims est une MAP : on envoie le corps en JSON par stdin (bao write <path> -) plutot qu'en
          # arguments CLI « cle='{...}' », sinon OpenBao recoit une chaine et refuse (500, expected type map).
          echo '{"role_type":"jwt","bound_audiences":["openbao"],"bound_claims":{"nomad_job_id":"coffre-web"},"user_claim":"/nomad_job_id","user_claim_json_pointer":true,"token_type":"service","token_policies":["depot-cles"],"token_ttl":"10m"}' > /local/role.json
          if bao write auth/jwt-nomad/role/coffre-web - < /local/role.json ; then
            echo ROLE_COFFRE_WEB_APPLIQUE
            bao read auth/jwt-nomad/role/coffre-web 2>&1 | grep -iE 'bound_claims|token_policies|role_type' || true
          else
            echo ROLE_COFFRE_WEB_ECHEC; exit 1
          fi
          EOF
        ]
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
