# Canari de bout en bout du registre 5 (Remote Control en job Nomad, fiche 5, charte niveau 5 condition d) : toutes les
# 6 h, si aucune session de l'hôte n'est en plein travail (occupees=0 dans la variable nomad/jobs/claude-rc/etat, écrite
# par la tâche « etat » du job claude-rc), la tâche claude-rc est relancée exprès par la commande officielle
# « nomad alloc restart » ; l'hôte doit se revoir « Connected » en moins de 5 min (même variable, horodatage plus récent
# que la relance). Une session au repos reprend à son prochain message (doc officielle, mode serveur). Sessions au
# travail : le canari passe son tour (sortie 0, aucune relance), la fenêtre suivante réessaie.
# Mesure : la relance incrémente nomad_client_allocs_restart{exported_job="claude-rc"} (Prometheus de la tour) ; la
# reconnexion se lit dans la sonde Gatus claude-rc-connecte. Échec (pas reconnecté en 5 min) : sortie 1, visible dans
# l'état du job périodique.
# Pilote docker, image officielle hashicorp/nomad (busybox et la commande nomad), limites dures gardées (Ocyan 19/12
# 10:16 PM ET) : un cœur à lui (resources.cores, cpuset) et mémoire plafonnée (sans memory_max). Avant le 29/12, pilote
# exec : son chroot recopiait environ 14 Go sur le portable WSL2 à chaque passage, ce qui remplissait la mémoire de
# Windows et prenait 10 Go sur C: (#821, #885). ephemeral_disk : pour le placement seulement, Nomad ne l'impose pas à
# l'exécution (doc officielle, mesure du 19/12). Il ne lit que l'API de Nomad (socket de l'allocation) : aucun volume hôte.
# Heure de l'état : ModifyTime de la variable (posé par Nomad), car le date de busybox ignore le fuseau de horodatage.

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

  # contrainte : matériel : image Linux (le client Windows du portable n'a pas de Docker Linux).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  group "canari" {
    # Placement seulement : journaux d'une tâche (10 x 10 Mo au plus) et marge.
    ephemeral_disk {
      size = 200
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
      driver = "docker"
      user   = "nobody"

      identity {
        env = true
      }

      template {
        destination     = "local/canari.sh"
        perms           = "0755"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        #!/bin/sh
        set -u
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        lire() { nomad var get -item="$1" nomad/jobs/claude-rc/etat 2>/dev/null; }
        ecrit() { nomad var get -out=go-template -template='{{.ModifyTime}}' nomad/jobs/claude-rc/etat 2>/dev/null; }
        [ "$(lire occupees)" = "0" ] || { echo "sessions au travail : canari remis à la fenêtre suivante"; exit 0; }
        a=$(nomad job allocs -t '{{range .}}{{if eq .ClientStatus "running"}}{{.ID}} {{end}}{{end}}' claude-rc | cut -d' ' -f1)
        [ -n "$a" ] || { echo "aucune allocation claude-rc en cours"; exit 1; }
        avant=$(date +%s)
        nomad alloc restart "$a" claude-rc || exit 1
        for i in $(seq 1 30); do
          sleep 10
          h=$(ecrit | tr -cd 0-9)
          if [ "$(lire connecte)" = true ] && [ "$${h:-0}" -gt "$${avant}000000000" ]; then
            echo "reconnecté en $(( $(date +%s) - avant )) s"; exit 0
          fi
        done
        echo "pas reconnecté en 5 min"; exit 1
        EOT
      }

      config {
        # renovate: datasource=docker depName=hashicorp/nomad
        image      = "hashicorp/nomad:2.1.1@sha256:1a9a0a9ab149a6dd05fd5219e11273a20507a108ab191db26360f0843359ddf7"
        entrypoint = ["/bin/sh"]
        args       = ["/local/canari.sh"]
      }

      resources {
        cores  = 1
        memory = 128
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
