# One-shot MANUEL d'administration d'OpenBao (brouillon : JAMAIS dans nomad/jobs/, donc jamais auto-soumis par
# ansible-pull). Generalise l'ancienne version (qui n'ecrivait que le seul role « coffre-web ») : il applique au vault
# VIVANT, en UN lancement, TOUTES les requetes idempotentes du bloc initialize d'openbao.nomad.hcl, c.-a-d. toutes les
# policies ACL (sys/policies/acl/*) et tous les roles jwt-nomad (auth/jwt-nomad/role/*). Ainsi coffre-web, shopify-mcp et
# les prochains consommateurs ARGENT (instagram/postiz/amazon) sont cables cote coffre par ce seul bouton. Le bloc
# initialize ne rejoue qu'au bootstrap d'un stockage vide (#13) ; un role/policy ajoute apres coup n'existe donc pas tant
# qu'on ne l'ecrit pas ici.
#
# SOURCE UNIQUE, ZERO DUPLICATION (directive DRY) : les requetes ne sont PAS recopiees ici. Elles vivent dans
# nomad/brouillons/openbao-roles.json, projection mecanique du bloc initialize, regeneree par
# ci/regenere_openbao_roles.py et verrouillee par tests/test_openbao_admin_roles.py (garde-fou anti-derive : le JSON doit
# couvrir EXACTEMENT les sys/policies/acl/* + auth/jwt-nomad/role/* du bloc initialize, corps compris). On NE modifie PAS
# openbao.nomad.hcl (un changement la-bas = redeploiement/rescellage d'OpenBao) : ce chantier reste un BROUILLON pur.
#
# POURQUOI un JSON transforme en TSV au submit plutot qu'un parsing HCL dans le conteneur : l'image openbao n'a que
# /bin/sh (ni jq ni python) ; parser du HCL imbrique (guillemets echappes des policies, accolades) en sh seul est
# fragile. On committe donc le JSON consolide (lisible par le garde-fou Python), et HCL2 le transforme AU SUBMIT
# (jsondecode + file + for + join) en lignes « <path>\t<corps-json-compact> » que sh boucle nativement, sans jq.
#
# Lancer une fois, DEPUIS LA RACINE DU DEPOT (file() se resout par rapport au repertoire courant) :
#   export NOMAD_ADDR=http://100.64.0.2:4646
#   env -u NOMAD_TOKEN nomad job run nomad/brouillons/openbao-administration.nomad.hcl
#   env -u NOMAD_TOKEN nomad alloc logs -job openbao-administration   # une ligne APPLIQUE:<path> par requete, puis ADMINISTRATION_TERMINEE
#   env -u NOMAD_TOKEN nomad job stop -purge openbao-administration   # ranger (ne reste pas un minteur de jeton admin)
# Idempotent : operation update ; reappliquer un role/policy existant (coffre-web, administration...) ne casse rien.
# Reversible : ACL seulement, aucune donnee, aucun secret ; bao delete auth/jwt-nomad/role/<x> (ou sys/policies/acl/<x>)
# reverse un ajout, ou un re-bootstrap DR recree tout.
#
# Gotcha MAP (corrige 02/01, vu sur coffre-web) : bound_claims est un champ MAP. Passe en argument CLI
# « bound_claims='{...}' » il arrive comme une CHAINE et OpenBao repond 500 (« expected type map, got string »). On
# envoie donc le corps en JSON par STDIN (bao write <path> -), qui type bound_claims comme une vraie map. jsonencode
# produit ce JSON compact ; le bloc initialize (HCL natif) etait deja correct.
locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"

  # Source unique -> lignes « <path>\t<corps-json-compact> », une par requete (policies puis roles). file() est relatif
  # au repertoire courant du « nomad job run » (d'ou : lancer depuis la racine du depot). L'acces .requetes ignore le
  # champ _commentaire du JSON.
  roles_tsv = "${join("\n", [for r in jsondecode(file("nomad/brouillons/openbao-roles.json")).requetes : "${r.path}\t${jsonencode(r.body)}"])}\n"
}

job "openbao-administration" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  group "admin" {
    # contrainte : la tour (OpenBao ecoute sur le maillage 100.64.0.2) et Docker sain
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
          # Une ligne = un path + un corps JSON compact (separes par une tabulation). bound_claims reste une MAP car
          # le corps part en JSON par STDIN (bao write <path> -), jamais en argument CLI.
          rc=0
          while IFS="$(printf '\t')" read -r p b || [ -n "$p" ]; do
            [ -z "$p" ] && continue
            if printf '%s' "$b" | bao write "$p" - >/dev/null; then
              echo "APPLIQUE:$p"
            else
              echo "ECHEC:$p"; rc=1
            fi
          done < /local/roles.tsv
          if [ "$rc" -eq 0 ]; then
            echo ADMINISTRATION_TERMINEE
          else
            echo "ADMINISTRATION_ECHEC: au moins une ecriture a echoue"; exit 1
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

      # Projection sh-lisible de la source unique (openbao-roles.json), rendue au submit par HCL2 (local.roles_tsv).
      # Delimiteurs [[ ]] (absents des donnees) : consul-template ne doit pas toucher aux accolades du JSON au runtime.
      template {
        destination     = "local/roles.tsv"
        change_mode     = "noop"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = local.roles_tsv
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
