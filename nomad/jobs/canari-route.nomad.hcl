# Canari de la route naturelle (issue #635 ; Ocyan 20/12 00:42Z « Il faut juste que ça se fasse naturellement »).
# Toutes les heures, ce petit job vérifie de bout en bout ce que chaque job reçoit d'office : son jeton signé par Nomad
# (identité de charge « passerelle ») et les variables standard des SDK qui pointent vers la passerelle.
#
# Rien à lui : l'outil officiel step de Smallstep (smallstep/step-cli, image Alpine avec wget) vérifie la signature du
# jeton avec la clé publique de Nomad (/.well-known/jwks.json, choix par kid), son émetteur (oidc_issuer du rôle nomad)
# et son audience (empire-passerelle). Puis le shell vérifie que OPENAI_API_KEY et ANTHROPIC_AUTH_TOKEN portent ce jeton
# et que OPENAI_BASE_URL et ANTHROPIC_BASE_URL sont donnés par la variable Nomad nomad/jobs.
# Mesure : nomad_nomad_job_summary_complete et _failed avec parent_id="canari-route" (chef de Nomad, lus par Prometheus).
# Pannes connues : docs/erreurs_connues/nomad.md (lignes de la route naturelle).

job "canari-route" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["17 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : plafond du VPS (55 %, [F-18]) : le canari va sur la tour ou un portable, jamais sur la classe « leger »
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : Docker installé et sain sur la machine (image officielle, cpu_hard_limit)
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    # L'exécution suivante arrive dans une heure : un échec reste un échec, visible dans la mesure.
    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "verification" {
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

      driver = "docker"

      config {
        cpu_hard_limit = true
        image          = "smallstep/step-cli:0.31.1@sha256:e79867a9ea9053d70db0bd96bea9d652b2f02131b36ff08b4d14ec670ed8075a"
        entrypoint     = ["/bin/sh"]
        # Réseau de l'hôte : un conteneur en pont de la tour n'atteint pas l'adresse du maillage de la tour elle-même
        # (100.64.0.2, essai du 20/12 01:10Z ; celle du VPS répond), où Nomad sert sa clé publique.
        network_mode   = "host"
        args = ["-c", <<-EOF
          set -e
          etape=demarrage
          trap 'rc=$?; [ "$etape" = ok ] || { echo "CANARI-ROUTE ECHEC etape=$etape rc=$rc hote=$(hostname) $(date -u +%FT%TZ)" >&2; echo "OPENAI_BASE_URL=[$OPENAI_BASE_URL] ANTHROPIC_BASE_URL=[$ANTHROPIC_BASE_URL]" >&2; }' EXIT
          # Recuperation de la cle publique de Nomad : tolere un blip reseau transitoire du noeud (retry borne),
          # car la joignabilite du noeud n'est pas l'invariant de la route naturelle (jeton et variables livres).
          etape=jwks-injoignable
          i=1
          while [ $i -le 5 ]; do
            if wget -q -T 8 -O /tmp/jwks.json http://100.64.0.2:4646/.well-known/jwks.json; then break; fi
            i=$((i+1)); sleep 2
          done
          [ -s /tmp/jwks.json ] || exit 1
          etape=signature-emetteur-ou-audience
          step crypto jwt verify --jwks /tmp/jwks.json --iss http://100.64.0.2:4646 --aud empire-passerelle < /secrets/nomad_passerelle.jwt > /dev/null
          etape=jeton-absent-des-variables
          jeton=$(cat /secrets/nomad_passerelle.jwt)
          [ "$OPENAI_API_KEY" = "$jeton" ] && [ "$ANTHROPIC_AUTH_TOKEN" = "$jeton" ]
          etape=OPENAI_BASE_URL-absente
          case "$OPENAI_BASE_URL" in http://*/v1) ;; *) echo "OPENAI_BASE_URL absente"; exit 1 ;; esac
          etape=ANTHROPIC_BASE_URL-absente
          case "$ANTHROPIC_BASE_URL" in http://*) ;; *) echo "ANTHROPIC_BASE_URL absente"; exit 1 ;; esac
          etape=ok
          echo "route naturelle : jeton signé par Nomad et variables de la passerelle reçus"
          EOF
        ]
      }

      # 50 MHz et pas 20 : sous 1 ms de quota CFS, Docker refuse le conteneur (tests/test_nomad_plafonds.py).
      resources {
        cpu    = 50
        memory = 64
      }

      # Journaux sous le disque de 10 Mo du groupe.
      logs {
        max_files     = 1
        max_file_size = 1
      }
    }
  }
}
