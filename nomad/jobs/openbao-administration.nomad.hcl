# Administration d'OpenBao (fiche 590, SSH par OpenBao sur chaque appareil ; chantier « fin du favoritisme d'accès »,
# Ocyan 24/12). OpenBao est DÉJÀ initialisé et descellé (le bloc initialize du job openbao ne rejoue pas sur un stockage
# plein, GH-2908) : la configuration post-init passe par le SEUL job openbao-administration, lié au rôle « administration »
# de la méthode jwt-nomad (identité de charge Nomad, aucun mot de passe, aucun jeton posé à la main). C'est la route
# prévue par le job openbao (« l'administration passe par le rôle administration, lié au seul job openbao-administration »).
#
# Ce que ce job met en place, de façon idempotente (rejoué sans effet) :
#   - moteur ssh-client-signer (CA SSH) ; la clé du CA est générée UNE seule fois (jamais régénérée, sinon tous les hôtes
#     perdraient la confiance) ;
#   - rôle de signature « ocyan » (certificat utilisateur pour godadmin/ocyan/root/ubuntu) et rôle « canari-acces »
#     (principal canari-acces, TTL court) pour la preuve ;
#   - méthode userpass + utilisateur « ocyan » (politique acces-ssh) : son mot de passe vient de la variable Nomad
#     nomad/jobs/openbao-administration (posée UNE fois par Ocyan, jamais dans le dépôt) ; absente, le mot de passe
#     existant n'est pas touché ;
#   - rôle jwt-nomad « canari-acces » (politique signer-canari) pour que le canari signe par sa seule identité de charge.
# Pannes connues : docs/erreurs_connues/openbao.md.

locals {
  # renovate: datasource=docker depName=openbao/openbao
  openbao_image = "2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"
}

job "openbao-administration" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  # Rejoué toutes les 6 h pour réparer une dérive de configuration (idempotent). Au déploiement, le lancer tout de suite :
  #   nomad job periodic force openbao-administration
  periodic {
    crons            = ["41 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "administration" {
    count = 1

    # Plafond du VPS ([F-18]) : jamais sur la classe « leger ».
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    restart {
      attempts = 2
      interval = "10m"
      delay    = "20s"
      mode     = "fail"
    }

    reschedule {
      attempts  = 1
      interval  = "1h"
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "configurer" {
      driver = "docker"

      # Identité de charge pour OpenBao : audience « openbao ». Le rôle « administration » de jwt-nomad n'accepte que le
      # job nommé openbao-administration (bound_claims nomad_job_id), et rend un jeton à politique « administration ».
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
        # Réseau de l'hôte : OpenBao écoute sur l'adresse du maillage de la tour (docs/erreurs_connues/nomad.md R4).
        network_mode   = "host"
        args = ["-c", <<-EOF
          set -eu
          export BAO_TOKEN="$(bao write -field=token auth/jwt-nomad/login role=administration jwt=@/secrets/nomad_openbao.jwt)"

          # 1. Moteur CA SSH (clients) : monté une fois.
          if ! bao secrets list -format=json | grep -q '"ssh-client-signer/"'; then
            bao secrets enable -path=ssh-client-signer ssh
          fi

          # 2. Clé du CA : générée UNE seule fois. Jamais régénérée (sinon la confiance de tous les hôtes casserait).
          if ! bao read ssh-client-signer/config/ca >/dev/null 2>&1; then
            bao write ssh-client-signer/config/ca generate_signing_key=true key_type=ssh-ed25519
          fi

          # 3. Rôle de signature humain (Ocyan) : un certificat qui ouvre godadmin/ocyan/root/ubuntu sur chaque machine.
          bao write ssh-client-signer/roles/ocyan - <<'JSON'
          { "key_type": "ca", "allow_user_certificates": true,
            "allowed_users": "godadmin,ocyan,root,ubuntu", "allowed_users_template": false,
            "default_user": "godadmin", "allow_empty_principals": false,
            "allowed_extensions": "permit-pty,permit-user-rc",
            "default_extensions": { "permit-pty": "" },
            "ttl": "8h", "max_ttl": "24h" }
          JSON

          # 4. Rôle de signature du canari : principal canari-acces seul, TTL court, aucun pouvoir.
          bao write ssh-client-signer/roles/canari-acces - <<'JSON'
          { "key_type": "ca", "allow_user_certificates": true,
            "allowed_users": "canari-acces", "default_user": "canari-acces",
            "allow_empty_principals": false, "default_extensions": { "permit-pty": "" },
            "ttl": "5m", "max_ttl": "10m" }
          JSON

          # 5. Politiques : signer la clé d'Ocyan ; signer la clé du canari.
          bao policy write acces-ssh - <<'HCL'
          path "ssh-client-signer/sign/ocyan" { capabilities = ["update"] }
          path "ssh-client-signer/public_key" { capabilities = ["read"] }
          HCL
          bao policy write signer-canari - <<'HCL'
          path "ssh-client-signer/sign/canari-acces" { capabilities = ["update"] }
          HCL

          # 6. Méthode userpass + utilisateur « ocyan ». Mot de passe pris de la variable Nomad (posée une fois par Ocyan) ;
          #    absent, on ne touche QUE la politique de l'utilisateur, jamais son mot de passe en place.
          if ! bao auth list -format=json | grep -q '"userpass/"'; then
            bao auth enable userpass
          fi
          if [ -n "$${MOT_DE_PASSE_OCYAN:-}" ]; then
            bao write auth/userpass/users/ocyan password="$MOT_DE_PASSE_OCYAN" token_policies=acces-ssh token_ttl=8h token_max_ttl=24h
          else
            bao write auth/userpass/users/ocyan/policies token_policies=acces-ssh || true
          fi

          # 7. Rôle jwt-nomad du canari : il signe sa clé par sa seule identité de charge (job canari-acces-ssh).
          bao write auth/jwt-nomad/role/canari-acces - <<'JSON'
          { "role_type": "jwt", "bound_audiences": ["openbao"],
            "bound_claims": { "nomad_job_id": "canari-acces-ssh" },
            "user_claim": "/nomad_job_id", "user_claim_json_pointer": true,
            "token_type": "service", "token_policies": ["signer-canari"], "token_ttl": "10m" }
          JSON

          echo "openbao-administration : moteur CA SSH, rôles ocyan/canari-acces, userpass ocyan et rôle jwt canari posés."
          EOF
        ]
      }

      # Adresse d'OpenBao par la découverte intégrée de Nomad (service « openbao »), rien d'écrit en dur.
      template {
        destination     = "secrets/bao.env"
        env             = true
        change_mode     = "restart"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        BAO_ADDR=[[ range nomadService "openbao" ]]http://[[ .Address ]]:[[ .Port ]][[ end ]]
        EOT
      }

      # Mot de passe d'Ocyan : rendu seulement si la variable existe (gabarit vide sinon, pas d'erreur).
      template {
        destination = "secrets/admin.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/openbao-administration" }}{{ with nomadVar "nomad/jobs/openbao-administration" }}MOT_DE_PASSE_OCYAN={{ .mot_de_passe_ocyan }}{{ end }}{{ end }}
        EOT
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
