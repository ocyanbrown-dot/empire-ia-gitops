# Canari de l'accès SSH par OpenBao (fiche 590 ; chantier « fin du favoritisme d'accès », Ocyan 24/12). Toutes les heures,
# de bout en bout, la VRAIE fonction métier : un certificat signé par le CA SSH d'OpenBao ouvre une session sur un sshd
# qui fait confiance à CE MÊME CA (exactement le réglage TrustedUserCAKeys posé sur chaque appareil par le rôle
# acces_ssh_openbao). Pas de maquillage : une vraie signature, une vraie porte sshd, une vraie session.
#
#   1. le job s'authentifie à OpenBao par sa SEULE identité de charge Nomad (rôle jwt-nomad « canari-acces ») ;
#   2. il fait signer une clé éphémère par le CA (rôle « canari-acces », principal canari-acces) ;
#   3. il lève un sshd qui fait confiance à la clé publique du CA (route non authentifiée /v1/ssh-client-signer/public_key) ;
#   4. il ouvre une session avec le certificat ; sshd impose « echo canari-acces-ok ». Le shell vérifie la sortie.
# Mesure : nomad_nomad_job_summary_complete et _failed avec parent_id="canari-acces-ssh" (chef de Nomad, lus par Prometheus).
# Pannes connues : docs/erreurs_connues/openbao.md.

locals {
  # renovate: datasource=docker depName=alpine
  alpine_image = "3.21.3@sha256:a8560b36e8b8210634f77d9f7f9efd7ffa463e380b75e2e74aff4511df3ef88c"
}

job "canari-acces-ssh" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["29 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # Plafond du VPS (55 %, [F-18]) : jamais sur la classe « leger ».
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
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 20
    }

    task "porte" {
      driver = "docker"

      # Identité de charge pour OpenBao : audience « openbao ». Le rôle jwt-nomad « canari-acces » n'accepte que ce job
      # (bound_claims nomad_job_id) et rend un jeton à politique « signer-canari » (signer la clé du canari, rien d'autre).
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        cpu_hard_limit = true
        image          = "alpine:${local.alpine_image}"
        entrypoint     = ["/bin/sh"]
        # Réseau de l'hôte : OpenBao écoute sur l'adresse du maillage de la tour (docs/erreurs_connues/nomad.md R4).
        network_mode   = "host"
        args = ["-c", <<-EOF
          set -eu
          i=0; while [ $i -lt 3 ]; do apk add --no-cache openssh jq curl >/dev/null 2>&1 && break; i=$((i+1)); sleep 5; done
          command -v sshd >/dev/null && command -v jq >/dev/null

          JWT="$(cat /secrets/nomad_openbao.jwt)"
          TOKEN="$(curl -s --fail -X POST "$BAO_ADDR/v1/auth/jwt-nomad/login" \
            -d "{\"role\":\"canari-acces\",\"jwt\":\"$JWT\"}" | jq -r .auth.client_token)"
          [ -n "$TOKEN" ] && [ "$TOKEN" != null ]

          # Clé publique du CA : celle à laquelle CHAQUE hôte fait confiance. Route non authentifiée.
          curl -s --fail "$BAO_ADDR/v1/$BAO_MOTEUR/public_key" > /etc/ssh/empire-ca.pub
          grep -q '^ssh-' /etc/ssh/empire-ca.pub

          # Clé éphémère, signée par le CA (principal canari-acces).
          ssh-keygen -t ed25519 -N '' -f /tmp/id -q
          curl -s --fail -X POST -H "X-Vault-Token: $TOKEN" "$BAO_ADDR/v1/$BAO_MOTEUR/sign/canari-acces" \
            -d "{\"public_key\":$(jq -Rs . < /tmp/id.pub),\"valid_principals\":\"canari-acces\"}" \
            | jq -r .data.signed_key > /tmp/id-cert.pub
          grep -q 'ssh-ed25519-cert' /tmp/id-cert.pub

          # Utilisateur de la porte (sans mot de passe : seule la clé par certificat compte ; l'auth par clé marche
          # sur un compte au mot de passe désactivé) + sshd qui fait confiance au CA et impose une commande. Tout est
          # local au conteneur (jamais sur l'hôte).
          adduser -D -s /bin/sh canari-acces
          ssh-keygen -A >/dev/null
          mkdir -p /run/sshd
          cat > /etc/ssh/sshd_config <<'CONF'
          Port 2222
          ListenAddress 127.0.0.1
          HostKey /etc/ssh/ssh_host_ed25519_key
          TrustedUserCAKeys /etc/ssh/empire-ca.pub
          UsePAM no
          PasswordAuthentication no
          Match User canari-acces
              ForceCommand /bin/echo canari-acces-ok
              PermitTTY no
          CONF
          /usr/sbin/sshd -f /etc/ssh/sshd_config
          sleep 1

          # Vraie session, par le seul certificat : sshd impose la sortie témoin.
          out="$(ssh -i /tmp/id -o CertificateFile=/tmp/id-cert.pub -o StrictHostKeyChecking=no \
                 -o UserKnownHostsFile=/dev/null -o BatchMode=yes -p 2222 canari-acces@127.0.0.1 2>/tmp/err)"
          echo "$out" | grep -q canari-acces-ok
          echo "acces-ssh : certificat du CA OpenBao accepté par un sshd de confiance, session ouverte."
          EOF
        ]
      }

      template {
        destination     = "secrets/bao.env"
        env             = true
        change_mode     = "noop"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        BAO_ADDR=[[ range nomadService "openbao" ]]http://[[ .Address ]]:[[ .Port ]][[ end ]]
        BAO_MOTEUR=ssh-client-signer
        EOT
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
