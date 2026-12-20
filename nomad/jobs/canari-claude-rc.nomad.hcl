# Canari de bout en bout du registre 5 (Remote Control en job Nomad, fiche 5, charte niveau 5 condition d) : toutes les
# 6 h, si aucune session de l'hôte n'est en plein travail (occupees=0 dans la variable nomad/jobs/claude-rc/etat, écrite
# par la tâche « etat » du job claude-rc), la tâche claude-rc est relancée exprès par la commande officielle
# « nomad alloc restart » ; l'hôte doit se revoir « Connected » en moins de 5 min (même variable, horodatage plus récent
# que la relance). Une session au repos reprend à son prochain message (doc officielle, mode serveur). Sessions au
# travail : le canari passe son tour (sortie 0, aucune relance), la fenêtre suivante réessaie.
# Mesure : la relance incrémente nomad_client_allocs_restart{exported_job="claude-rc"} (Prometheus de la tour) ; la
# reconnexion se lit dans la sonde Gatus claude-rc-connecte. Échec (pas reconnecté en 5 min) : sortie 1, visible dans
# l'état du job périodique.

job "canari-claude-rc" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["23 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  # contrainte : plafond du VPS (55 %, [F-18]) : Hermes y garde sa place ; le canari va ailleurs.
  constraint {
    attribute = "${node.class}"
    operator  = "!="
    value     = "leger"
  }

  # contrainte : matériel : commande nomad de l'hôte (raw_exec Linux).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  group "canari" {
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
      user   = "nobody"

      identity {
        env = true
      }

      template {
        destination = "local/canari.sh"
        perms       = "0755"
        data        = <<-EOT
        #!/bin/bash
        set -u
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        lire() { nomad var get -item="$1" nomad/jobs/claude-rc/etat 2>/dev/null; }
        [ "$(lire occupees)" = "0" ] || { echo "sessions au travail : canari remis à la fenêtre suivante"; exit 0; }
        a=$(nomad job allocs -json claude-rc | python3 -c 'import json,sys; print(next((x["ID"] for x in json.load(sys.stdin) if x["ClientStatus"] == "running"), ""))')
        [ -n "$a" ] || { echo "aucune allocation claude-rc en cours"; exit 1; }
        avant=$(date +%s)
        nomad alloc restart "$a" claude-rc || exit 1
        for i in $(seq 1 30); do
          sleep 10
          h=$(date -d "$(lire horodatage)" +%s 2>/dev/null || echo 0)
          if [ "$(lire connecte)" = true ] && [ "$h" -gt "$avant" ]; then
            echo "reconnecté en $(( $(date +%s) - avant )) s"; exit 0
          fi
        done
        echo "pas reconnecté en 5 min"; exit 1
        EOT
      }

      config {
        command = "local/canari.sh"
      }

      resources {
        cpu    = 20
        memory = 32
      }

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
