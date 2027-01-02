# Canari du veilleur healthchecks (#346) : preuve de bout en bout du dead-man's-switch, chaque heure, depuis la tour.
#
# Rôle métier prouvé : « un battement manquant doit faire passer le check à DOWN et déclencher une alerte en < 3 min ».
# Le canari l'exerce pour de vrai : (a) il rafraîchit le check canari-silence (ping) ; (b) il se tait ~2,5 min ; comme
# ce check a timeout 1 min + grace 1 min, healthchecks doit le passer à DOWN vers 2 min ; (c) le passage à DOWN déclenche
# le canal webhook du check, dont url_down est l'URL de ping PUBLIQUE du check canari-alerte -> canari-alerte reçoit donc
# un ping SI ET SEULEMENT SI l'alerte est bien partie ; (d) le canari relit l'API /api/v3/checks/ et vérifie les DEUX :
# canari-silence.status == down ET canari-alerte.last_ping a avancé. Succès = les deux. Puis il ranime canari-silence.
#
# Rien de câblé : si healthchecks ne détecte pas le silence, ou si l'alerte ne part pas, canari-silence reste up ou
# canari-alerte n'est pas pingué -> ok=0 -> le SLO healthchecks-silences-alertees brûle. La preuve suit le vrai mécanisme.
#
# Sortie pour Prometheus (node_exporter textfile de la tour, patron canari-repartiteur, vérifié scrapé) :
#   empire_healthchecks_canari_ok                    1/0 : dernier cycle réussi
#   empire_healthchecks_canari_horodatage_secondes   date du dernier cycle
#   empire_healthchecks_canari_cycles_total          compteur monotone (lu et incrémenté depuis le fichier)
#   empire_healthchecks_canari_echecs_total          compteur monotone des cycles ratés
# La fiche #346 (docs/SLO_MODULES.json) lit empire_healthchecks_canari_ok (niveaux 2/3/4 et canari 5c) ; le SLO Sloth
# slo/healthchecks.yaml lit les deux compteurs (travail 5t/4.5t). Bootstrap du projet, de la clé, des checks et du canal
# webhook : hors-Git, une fois, voir docs/erreurs_connues/healthchecks.md.
#
# Secret : la clé API healthchecks (hcw_, 32 c) est lue dans la variable Nomad « nomad/jobs/canari-healthchecks »
# (clé api_key), posée au bootstrap depuis le fichier 0600 de la tour, jamais dans ce dépôt PUBLIC.

job "canari-healthchecks" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["19 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  # contrainte : la tour seulement — le textfile doit atterrir là où node_exporter(tour) le scrape (le veilleur y vit aussi).
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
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

      # Clé API (hcw_, 32 c) depuis la variable Nomad ; tr -d dans le script enlève le saut de ligne du gabarit.
      template {
        destination = "secrets/hc.key"
        change_mode = "restart"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-healthchecks" }}{{ .api_key }}{{ end }}
        EOT
      }

      config {
        command = "/bin/bash"
        args = ["-c", <<-EOT
          set -u
          SITE=http://100.64.0.2:8114
          f=/var/lib/prometheus/node-exporter/healthchecks_canari.prom
          KEY=$(tr -d '[:space:]' < "$NOMAD_SECRETS_DIR/hc.key")

          # Compteurs monotones : repris du fichier précédent (le disque survit aux redémarrages ; increase() gère un reset).
          prev_c=$(awk '$1=="empire_healthchecks_canari_cycles_total"{print int($2)}' "$f" 2>/dev/null)
          case "$prev_c" in ""|*[!0-9]*) prev_c=0 ;; esac
          prev_e=$(awk '$1=="empire_healthchecks_canari_echecs_total"{print int($2)}' "$f" 2>/dev/null)
          case "$prev_e" in ""|*[!0-9]*) prev_e=0 ;; esac

          ok=0
          # Première lecture, avant le silence : 5 essais bornés (55 s au plus). Le 02/01, trois cycles ont échoué ici, en
          # moins d'une minute, sans tester le silence (#402). L'erreur de curl reste sur stderr. Un échec persistant
          # reste un échec ; la mesure du silence et de l'alerte (160 s, relecture) ne change pas.
          j1=""
          for essai in 1 2 3 4 5; do
            j1=$(curl -fsS -m 8 -H "X-Api-Key: $KEY" "$SITE/api/v3/checks/") && break
            echo "canari-healthchecks : lecture $essai de l'API ratée" >&2
            sleep 3
          done
          lu=$(printf '%s' "$j1" | python3 -c '
import json,sys
try: d=json.load(sys.stdin)
except Exception: print(" none"); sys.exit(0)
sp=""; aa=""
for c in d.get("checks",[]):
    if c.get("name")=="canari-silence": sp=c.get("ping_url","") or ""
    if c.get("name")=="canari-alerte": aa=str(c.get("last_ping") or "")
print((sp if sp else "none"), (aa if aa else "none"))
' 2>/dev/null)
          silence_ping=$(printf '%s' "$lu" | awk '{print $1}')
          alerte_avant=$(printf '%s' "$lu" | awk '{print $2}')

          if [ -n "$silence_ping" ] && [ "$silence_ping" != "none" ]; then
            curl -fsS "$silence_ping" >/dev/null 2>&1   # rafraîchit canari-silence (up)
            sleep 160                                    # > timeout 60 + grace 60, + une passe de sendalerts
            j2=$(curl -fsS -H "X-Api-Key: $KEY" "$SITE/api/v3/checks/" 2>/dev/null)
            ok=$(printf '%s' "$j2" | python3 -c '
import json,sys
avant=sys.argv[1]
try: d=json.load(sys.stdin)
except Exception: print("0"); sys.exit(0)
st=""; ap=""
for c in d.get("checks",[]):
    if c.get("name")=="canari-silence": st=c.get("status","")
    if c.get("name")=="canari-alerte": ap=str(c.get("last_ping") or "")
down=(st=="down")
fired=(ap!="" and ap!="None" and ap!=avant)
print("1" if (down and fired) else "0")
' "$alerte_avant" 2>/dev/null)
            [ "$ok" = "1" ] || ok=0
            curl -fsS "$silence_ping" >/dev/null 2>&1   # ranime canari-silence pour le cycle suivant
          fi

          new_c=$((prev_c + 1))
          new_e=$((prev_e + (1 - ok)))
          {
            printf '# TYPE empire_healthchecks_canari_ok gauge\nempire_healthchecks_canari_ok %s\n' "$ok"
            printf '# TYPE empire_healthchecks_canari_horodatage_secondes gauge\nempire_healthchecks_canari_horodatage_secondes %s\n' "$(date +%s)"
            printf '# TYPE empire_healthchecks_canari_cycles_total counter\nempire_healthchecks_canari_cycles_total %s\n' "$new_c"
            printf '# TYPE empire_healthchecks_canari_echecs_total counter\nempire_healthchecks_canari_echecs_total %s\n' "$new_e"
          } > "$f.tmp" && mv "$f.tmp" "$f"
          [ "$ok" = "1" ]
        EOT
        ]
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }

      # Route naturelle (issue #635) : jeton signé par Nomad et variables standard, comme chaque tâche (uniforme).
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
