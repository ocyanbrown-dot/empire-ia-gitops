# 327 Falco : canari de DÉTECTION (pas un simple « Falco répond »). Chaque heure, sur la tour ET le VPS, le job écrit un
# témoin sous /etc/empire-canari (temoin-<horodatage>-<pid>), attend quelques secondes, puis EXIGE dans le journal de
# Falco la ligne NOTICE « Ecriture canari de detection (Empire IA) » qui cite CE témoin — la preuve que Falco a VU
# l'écriture système à l'instant (< 1 min), pas seulement qu'il tourne —, puis retire le témoin (rien de définitif). Le
# relevé va dans le collecteur textfile de node_exporter de chaque machine (empire_falco_canari_ok +
# empire_falco_canari_horodatage ; le scrape pose machine="tour" ou machine="vps") : aucune dépendance Gatus, aucun
# secret dans le job. NON DESTRUCTEUR (patron Trivy #114 / #48 / osquery #112) : le job écrit toujours son verdict ; le
# collecteur garde le dernier relevé entre deux passages ; la fraîcheur (< 75 min) gère l'obsolescence côté SLO. La
# règle NOTICE est exclue de la règle WARNING du bilan (and not empire_canari_falco) : le témoin ne fait jamais virer
# falco-alerte au rouge.
#
# raw_exec en root : seul root écrit dans /var/lib/prometheus/node-exporter (root:root 755) et lit le journal de
# falco-modern-bpf, comme #48 / #112. Minuscule (une écriture, une lecture de journal, aucune sortie réseau).
# vps : ce canari tourne AUSSI sur le VPS (groupe « vps ») — l'objectif #327 exige la détection prouvée sur les DEUX
# machines ; la tour a été validée d'abord (service de sécurité, prudence), puis le VPS une fois la détection prouvée.

job "canari-falco" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    # chaque heure, minute 41 (hors des :00 encombrés et de la minute 17 du canari osquery) ; la fiche exige « vu au moins 1 fois par heure ».
    cron             = "41 * * * *"
    prohibit_overlap = true
  }

  group "tour" {
    count = 1

    # contrainte : Falco + le node_exporter dont le relevé prend machine="tour" sont sur la tour ; jamais une petite machine.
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
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        export PATH=/usr/sbin:/usr/bin:/sbin:/bin:$PATH
        SORTIE=/var/lib/prometheus/node-exporter/empire_falco_canari.prom
        UNIT=falco-modern-bpf.service
        REGLE="Ecriture canari de detection (Empire IA)"
        JC=/usr/bin/journalctl
        [ -x "$JC" ] || JC=journalctl

        ecrire() {  # $1 = 0|1 (verdict du canari) ; écriture directe (dossier root:root, comme #48/#112)
          ts=$(date +%s)
          {
            echo "# HELP empire_falco_canari_ok Canari de detection Falco (1 = ecriture temoin sous /etc/empire-canari VUE en NOTICE par Falco en moins de 1 min)."
            echo "# TYPE empire_falco_canari_ok gauge"
            echo "empire_falco_canari_ok $1"
            echo "# HELP empire_falco_canari_horodatage Heure du dernier passage du canari Falco (secondes Unix)."
            echo "# TYPE empire_falco_canari_horodatage gauge"
            echo "empire_falco_canari_horodatage $ts"
          } > "$SORTIE"
        }

        T0=$(date '+%Y-%m-%d %H:%M:%S')
        mkdir -p /etc/empire-canari 2>/dev/null
        chmod 700 /etc/empire-canari 2>/dev/null
        temoin="/etc/empire-canari/temoin-$(date +%s)-$$"
        if ! : > "$temoin" 2>/dev/null; then echo "temoin non pose"; ecrire 0; exit 1; fi
        base=$(basename "$temoin")
        sleep 10
        vu=$("$JC" -u "$UNIT" --since "$T0" -o cat 2>/dev/null | grep -F "$REGLE" | grep -cF "$base")
        rm -f "$temoin"
        if [ "$${vu:-0}" -ge 1 ] 2>/dev/null; then
          echo "CANARI_FALCO_OK : ecriture temoin $base vue par Falco en NOTICE (< 1 min)"
          ecrire 1
        else
          echo "CANARI_FALCO_ECHEC : aucune ligne NOTICE pour $base depuis $T0"
          ecrire 0
          exit 1
        fi
        EOT
      }

      config {
        command = "/bin/sh"
        args    = ["local/canari.sh"]
      }

      resources {
        cpu    = 100
        memory = 96
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }

  group "vps" {
    count = 1

    # contrainte : le canari tourne aussi sur le VPS (son node_exporter pose machine="vps") pour prouver la détection des deux côtés (#327).
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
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
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        export PATH=/usr/sbin:/usr/bin:/sbin:/bin:$PATH
        SORTIE=/var/lib/prometheus/node-exporter/empire_falco_canari.prom
        UNIT=falco-modern-bpf.service
        REGLE="Ecriture canari de detection (Empire IA)"
        JC=/usr/bin/journalctl
        [ -x "$JC" ] || JC=journalctl

        ecrire() {  # $1 = 0|1 (verdict du canari) ; écriture directe (dossier root:root, comme #48/#112)
          ts=$(date +%s)
          {
            echo "# HELP empire_falco_canari_ok Canari de detection Falco (1 = ecriture temoin sous /etc/empire-canari VUE en NOTICE par Falco en moins de 1 min)."
            echo "# TYPE empire_falco_canari_ok gauge"
            echo "empire_falco_canari_ok $1"
            echo "# HELP empire_falco_canari_horodatage Heure du dernier passage du canari Falco (secondes Unix)."
            echo "# TYPE empire_falco_canari_horodatage gauge"
            echo "empire_falco_canari_horodatage $ts"
          } > "$SORTIE"
        }

        T0=$(date '+%Y-%m-%d %H:%M:%S')
        mkdir -p /etc/empire-canari 2>/dev/null
        chmod 700 /etc/empire-canari 2>/dev/null
        temoin="/etc/empire-canari/temoin-$(date +%s)-$$"
        if ! : > "$temoin" 2>/dev/null; then echo "temoin non pose"; ecrire 0; exit 1; fi
        base=$(basename "$temoin")
        sleep 10
        vu=$("$JC" -u "$UNIT" --since "$T0" -o cat 2>/dev/null | grep -F "$REGLE" | grep -cF "$base")
        rm -f "$temoin"
        if [ "$${vu:-0}" -ge 1 ] 2>/dev/null; then
          echo "CANARI_FALCO_OK : ecriture temoin $base vue par Falco en NOTICE (< 1 min)"
          ecrire 1
        else
          echo "CANARI_FALCO_ECHEC : aucune ligne NOTICE pour $base depuis $T0"
          ecrire 0
          exit 1
        fi
        EOT
      }

      config {
        command = "/bin/sh"
        args    = ["local/canari.sh"]
      }

      resources {
        cpu    = 100
        memory = 96
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
