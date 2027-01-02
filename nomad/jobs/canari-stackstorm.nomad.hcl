# 31 StackStorm : canari de BOUT EN BOUT du moteur (pas un simple « st2web répond »). Chaque heure, le job POST le webhook
# empire.canari (règle empire.canari du pack empire, module #31) avec l'en-tête St2-Api-Key, puis VÉRIFIE qu'une NOUVELLE
# exécution de core.noop est passée en « succeeded » : c'est la preuve que StackStorm reçoit un webhook, que le moteur de
# règles déclenche, et que l'exécuteur d'action exécute — la vraie chaîne métier, pas un ping. core.noop est l'action vide
# intégrée de st2 : aucun effet de bord. Le compte d'exécutions est lu dans l'en-tête X-Total-Count de l'API st2 (avant
# vs après) pour éviter de confondre avec une ancienne exécution.
#
# Relevé dans le collecteur textfile de node_exporter de la tour (empire_canari_stackstorm_ok + _horodatage) : la fiche
# #31 lit l'endpoint Gatus canari-stackstorm (verite_canaris_gatus), vert seulement si OK ET frais (< 75 min). Aucun
# secret dans Git : la clé St2-Api-Key vient de la variable Nomad nomad/jobs/canari-stackstorm (posée hors Git).
#
# Sur la TOUR seulement : le job stackstorm y est épinglé (st2web 127.0.0.1/100.64.0.2:8686) et seul root écrit dans
# /var/lib/prometheus/node-exporter (raw_exec sans user = compte de l'agent Nomad = root), comme canari-osquery #112.

job "canari-stackstorm" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    # chaque heure, minute 37 (hors des :00 encombrés) ; la fiche exige « vu au moins une fois par heure ».
    cron             = "37 * * * *"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : StackStorm (st2web) et le node_exporter dont le relevé prend machine="tour" sont sur la tour.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "canari" {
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
      driver = "raw_exec"

      template {
        destination = "secrets/st2.key"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-stackstorm" }}{{ .st2_api_key }}{{ end }}
        EOT
      }

      template {
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        SORTIE=/var/lib/prometheus/node-exporter/empire_canari_stackstorm.prom
        ST2=http://100.64.0.2:8686
        KEY=$(tr -d ' \n\r\t' < secrets/st2.key 2>/dev/null)

        ecrire() {  # $1 = 0|1 ; écriture directe (dossier root:root, comme canari-osquery #112)
          ts=$(date +%s)
          {
            echo "# HELP empire_canari_stackstorm_ok Canari bout-en-bout StackStorm (1 = webhook empire.canari recu -> regle -> core.noop execute succeeded)."
            echo "# TYPE empire_canari_stackstorm_ok gauge"
            echo "empire_canari_stackstorm_ok $1"
            echo "# HELP empire_canari_stackstorm_horodatage Heure du dernier passage du canari StackStorm (secondes Unix)."
            echo "# TYPE empire_canari_stackstorm_horodatage gauge"
            echo "empire_canari_stackstorm_horodatage $ts"
          } > "$SORTIE"
        }

        compte() {  # nombre total d'executions core.noop (en-tete X-Total-Count de l'API st2)
          curl -s -D - -o /dev/null -H "St2-Api-Key: $KEY" \
            "$ST2/api/v1/executions?action=core.noop&limit=1" 2>/dev/null \
            | grep -i '^x-total-count:' | tr -dc '0-9'
        }

        [ -n "$KEY" ] || { echo "cle St2-Api-Key absente (nomadVar nomad/jobs/canari-stackstorm .st2_api_key)"; ecrire 0; exit 1; }

        # 1. Compte des core.noop AVANT le declenchement.
        avant=$(compte); avant=$${avant:-0}

        # 2. Declenche le webhook empire.canari (la regle empire.canari -> core.noop).
        code=$(curl -s -o /dev/null -w '%%{http_code}' -X POST \
          -H "St2-Api-Key: $KEY" -H 'content-type: application/json' \
          --data "{\"canari\":\"$(date +%s)-$$\"}" \
          "$ST2/api/v1/webhooks/empire.canari" 2>/dev/null)
        if [ "$code" != "202" ]; then echo "POST webhook empire.canari = HTTP $code (202 attendu)"; ecrire 0; exit 1; fi

        # 3. Attendre qu'une NOUVELLE core.noop soit executee et « succeeded » (moteur de regles + executeur).
        i=0; apres=0; statut=""
        while [ "$i" -lt 20 ]; do
          i=$((i + 1)); sleep 3
          curl -s -D /tmp/hdr -o /tmp/exec.json -H "St2-Api-Key: $KEY" \
            "$ST2/api/v1/executions?action=core.noop&limit=1&exclude_attributes=result,trigger_instance" 2>/dev/null
          apres=$(grep -i '^x-total-count:' /tmp/hdr 2>/dev/null | tr -dc '0-9'); apres=$${apres:-0}
          statut=$(sed -n 's/.*"status": *"\([a-z_]*\)".*/\1/p' /tmp/exec.json 2>/dev/null | head -1)
          if [ "$apres" -gt "$avant" ] && [ "$statut" = "succeeded" ]; then
            echo "CANARI_STACKSTORM_OK : webhook recu, core.noop (total $avant -> $apres) executee succeeded"
            ecrire 1; exit 0
          fi
        done
        echo "CANARI_STACKSTORM_ECHEC : avant=$avant apres=$apres statut=$statut"
        ecrire 0
        exit 1
        EOT
      }

      config {
        command = "/bin/sh"
        args    = ["local/canari.sh"]
      }

      resources {
        cpu    = 150
        memory = 96
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
