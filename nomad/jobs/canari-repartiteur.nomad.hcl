# Canari du répartiteur des sessions : toutes les 30 min, une fausse commande de session suit la route dorée de bout en
# bout, comme une vraie : le hook PreToolUse (route-nomad hook) la réécrit, bash lance la réécriture, route-nomad lance la
# confie à session-commande-<origine> (une allocation de plus), la sortie, le code de sortie (7) et le dossier final
# reviennent. Résultat écrit pour node_exporter (empire_repartiteur_canari_ok, empire_repartiteur_canari_horodatage).
# Code : roles/repartiteur/files/route_nomad.py, rangé par le rôle repartiteur dans la variable nomad/jobs/canari-repartiteur.
job "canari-repartiteur" {
  datacenters = ["empire"]
  type        = "batch"

  periodic {
    crons            = ["17,47 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  # Le dossier des sessions n'est jamais partagé avec le VPS (Ocyan 20/12 1:54 AM ET).
  # contrainte : plafond du VPS (55 %, [F-18]) : Hermes y garde sa place.
  constraint {
    attribute = "${node.class}"
    operator  = "!="
    value     = "leger"
  }

  # contrainte : origine : le canari passe par le hook et le job session-commande d'une machine des sessions.
  constraint {
    attribute = "${meta.sessions_claude}"
    value     = "oui"
  }

  # contrainte : origine : route-nomad vise session-commande-<hostname>, posé pour la tour seulement (variable origine de
  # session-commande). Placé sur l'EliteBook le 29/12, le canari n'a pris que la route de secours, 24 fois sur 24 (#779).
  constraint {
    attribute = "${attr.unique.hostname}"
    value     = "empire-ia-tour"
  }

  group "canari" {
    restart {
      attempts = 1
      delay    = "30s"
      mode     = "fail"
    }

    task "canari" {
      driver = "raw_exec"

      template {
        destination = "local/route-nomad"
        perms       = "0755"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-repartiteur" }}{{ .route }}{{ end }}
        EOT
      }

      config {
        command = "/bin/bash"
        args = ["-c", <<-EOT
          set -u
          f=/var/lib/prometheus/node-exporter/repartiteur_canari.prom
          jeton="canari-$(date +%s)"
          d=$(mktemp -d /tmp/canari-repartiteur.XXXX); chown godadmin:godadmin "$d"
          entree=$(printf '{"tool_name":"Bash","tool_input":{"command":"cd /home/godadmin && echo %s && exit 7","description":"canari"}}' "$jeton")
          reecrite=$(echo "$entree" | ROUTE_NOMAD_BIN=$NOMAD_TASK_DIR/route-nomad python3 -I $NOMAD_TASK_DIR/route-nomad hook \
            | python3 -c 'import json,sys;print(json.load(sys.stdin)["hookSpecificOutput"]["updatedInput"]["command"])')
          sortie=$(cd "$d" && setpriv --reuid=godadmin --regid=godadmin --init-groups env HOME=/home/godadmin \
            NOMAD_ADDR=http://${attr.unique.network.ip-address}:4646 bash -c "$reecrite; echo \"rc=\$? dossier=\$PWD\"" 2>&1)
          echo "$sortie"
          ok=0
          case "$sortie" in *"$jeton"*"rc=7 dossier=/home/godadmin"*) ok=1 ;; esac
          # La route de secours rend la même sortie, mais sur place : rien n'est passé par Nomad, le canari est rouge.
          case "$sortie" in *"route-nomad: Nomad injoignable"*) ok=0 ;; esac
          printf '# TYPE empire_repartiteur_canari_ok gauge\nempire_repartiteur_canari_ok %s\n# TYPE empire_repartiteur_canari_horodatage_secondes gauge\nempire_repartiteur_canari_horodatage_secondes %s\n' "$ok" "$(date +%s)" > "$f.tmp" && mv "$f.tmp" "$f"
          rm -rf "$d"
          [ "$ok" = 1 ]
        EOT
        ]
      }

      resources {
        cpu    = 100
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
