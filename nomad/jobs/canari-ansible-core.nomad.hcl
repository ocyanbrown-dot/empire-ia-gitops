# 100 ansible-core : canari de TRAVAIL (pas « racine-vps a poussé un battement »). Le battement racine-vps dépend
# d'ansible-pull, arrêté EXPRÈS depuis le 19/12 (#714, NE PAS réactiver) : la fiche ne doit donc plus en dépendre.
# Chaque heure, sur la tour, le job prouve le VRAI métier du module : (1) le venv officiel /opt/empire-ansible donne
# bien la version figée 2.21.7 (`ansible --version`), ET (2) ansible-core EXÉCUTE réellement un module
# (`ansible -m ping localhost -c local` = « pong »). Verdict → relevé textfile node_exporter de la tour
# (empire_ansible_core_ok + empire_ansible_core_horodatage ; le scrape pose machine="tour"). Aucune dépendance Gatus,
# aucun secret. NON DESTRUCTEUR (patron #48 / #112 / osquery) : le job écrit toujours son verdict ; le collecteur garde
# le dernier relevé entre deux passages ; la fraîcheur (< 75 min) gère l'obsolescence côté SLO.
#
# raw_exec en root : seul root écrit dans /var/lib/prometheus/node-exporter (root:root 755), comme #48 / #112 ; ansible
# et son ping localhost tournent en local, aucune sortie réseau.
# vps : le venv ansible officiel (gitops_controleur) est sur la TOUR ; ce canari y reste. Le VPS n'est pas visé.

job "canari-ansible-core" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    # chaque heure, minute 29 (hors des :00 encombrés et des minutes 17/41 des autres canaris).
    cron             = "29 * * * *"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : le venv ansible officiel (/opt/empire-ansible) et le node_exporter machine="tour" sont sur la tour.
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
        export HOME=/tmp
        export ANSIBLE_LOCALHOST_WARNING=False
        export ANSIBLE_INVENTORY_UNPARSED_WARNING=False
        export ANSIBLE_LOCAL_TEMP=/tmp/.ansible-canari-tmp
        SORTIE=/var/lib/prometheus/node-exporter/empire_ansible_core.prom
        V=/opt/empire-ansible/bin
        ATTENDU=2.21.7

        ecrire() {  # $1 = 0|1 (verdict) ; écriture directe (dossier root:root, comme #48/#112)
          ts=$(date +%s)
          {
            echo "# HELP empire_ansible_core_ok Canari ansible-core (1 = version figee ET ansible -m ping localhost = pong)."
            echo "# TYPE empire_ansible_core_ok gauge"
            echo "empire_ansible_core_ok $1"
            echo "# HELP empire_ansible_core_horodatage Heure du dernier passage du canari ansible-core (secondes Unix)."
            echo "# TYPE empire_ansible_core_horodatage gauge"
            echo "empire_ansible_core_horodatage $ts"
          } > "$SORTIE"
        }

        ver=$("$V/ansible" --version 2>/dev/null | head -1 | sed -n 's/.*core \([0-9][0-9.]*\)\].*/\1/p')
        if "$V/ansible" localhost -m ping -c local 2>/dev/null | grep -q '"ping": "pong"'; then pong=1; else pong=0; fi
        echo "version=$ver pong=$pong attendu=$ATTENDU"

        if [ "$ver" = "$ATTENDU" ] && [ "$pong" = "1" ]; then
          echo "CANARI_ANSIBLE_CORE_OK : version $ver, ansible -m ping = pong"
          ecrire 1
        else
          echo "CANARI_ANSIBLE_CORE_ECHEC : version=$ver (attendu $ATTENDU) pong=$pong"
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
        cpu    = 150
        memory = 160
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
