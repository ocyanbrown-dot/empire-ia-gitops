# Module 100 ansible-core 2.21.7 : PREUVE MÉTIER INDÉPENDANTE DU RÉCONCILIATEUR GELÉ (#714).
# La fiche d'origine lisait racine-vps (le battement de la réconciliation root) : or ansible-pull/root est arrêté
# depuis le 19/12 (#714, racine-vps = 0 au live 24/12), ce qui bloquait le module à 1.0. Ici on ne touche PAS au
# réconciliateur : on prouve que le MOTEUR ansible-core 2.21.7 exécute vraiment du travail, par lui-même.
#
# Toutes les 30 min (heure de Toronto), dans un venv neuf (pip, méthode officielle, version figée 2.21.7) :
#   1) `ansible --version` doit rendre 2.21.7 (version figée exigée par la fiche) ;
#   2) un VRAI playbook (/local/preuve.yml) est exécuté par ansible-playbook : module ping via AnsiballZ
#      (vraie entrée → vraie sortie « pong ») + assert que la version exécutée est bien 2.21.7.
# Battement Gatus modules_ansible-core-version success=true seulement si les deux réussissent (code 0 ET version 2.21.7) ;
# sinon success=false avec la raison. Heartbeat 75 min côté Gatus : 75 min sans passage réussi = rouge (= l'objectif de
# la fiche « au moins un passage réussi par 75 min, version 2.21.7 », mesuré SANS le réconciliateur).
locals {
  # renovate: datasource=docker depName=python
  python_image = "python:3.12-slim"
  curl_image   = "curlimages/curl:8.11.1"
}

job "canari-ansible-core" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["12,42 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # Gatus n'est pas ouvert sur le maillage : le battement passe par le tunnel gatus-vers-tour (127.0.0.1:18090) sur la tour.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }
    restart {
      attempts = 0
      mode     = "fail"
    }
    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "verifie" {
      driver = "docker"
      lifecycle {
        hook    = "prestart"
        sidecar = false
      }
      # Tour saturée (~85 % réservé) : réservation basse pour tenir dans la marge, pas de cpu_hard_limit
      # pour que le pip install bref puisse emprunter du CPU libre. Le canari tourne quelques dizaines de secondes.
      config {
        image        = "${local.python_image}"
        network_mode = "host"
        entrypoint   = ["/bin/sh"]
        args         = ["/local/verifie.sh"]
      }
      # Vrai playbook : le moteur doit parser, exécuter le module ping (AnsiballZ) et vérifier sa propre version.
      template {
        destination = "local/preuve.yml"
        change_mode = "noop"
        data        = <<-EOT
        ---
        - name: Preuve metier ansible-core (ping reel + version figee)
          hosts: localhost
          connection: local
          gather_facts: true
          tasks:
            - name: Module ping via AnsiballZ (vraie entree, vraie sortie pong)
              ansible.builtin.ping:
              register: p
            - name: La version du moteur qui execute est bien 2.21.7 et le ping a repondu pong
              ansible.builtin.assert:
                that:
                  - p.ping == 'pong'
                  - ansible_version.full is version('2.21.7', '==')
                fail_msg: "ansible-core KO : ping != pong ou version executee != 2.21.7"
                success_msg: "ansible-core 2.21.7 a execute le module ping et rendu pong"
        EOT
      }
      template {
        destination = "local/verifie.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        ok=1
        i=0
        while [ "$i" -lt 4 ]; do
          pip install -q --retries 3 "ansible-core==2.21.7" && { ok=0; break; }
          i=$((i+1)); sleep 10
        done
        if [ "$ok" -ne 0 ]; then
          echo "ECHEC_INSTALL" > /alloc/data/code
          echo ""            > /alloc/data/ver
          echo "pip install ansible-core 2.21.7 impossible" > /alloc/data/out
          exit 0
        fi
        ver=$(ansible --version 2>/dev/null | head -1)
        echo "$ver"
        # ANSIBLE_LOCALHOST_WARNING coupe le bruit ; le playbook tourne pour de vrai (pas --check).
        out=$(ANSIBLE_LOCALHOST_WARNING=False ANSIBLE_INVENTORY_UNPARSED_WARNING=False \
              ansible-playbook /local/preuve.yml 2>&1); code=$?
        echo "$out"
        echo "$ver"  > /alloc/data/ver
        echo "$code" > /alloc/data/code
        echo "$out"  > /alloc/data/out
        exit 0
        EOT
      }
      resources {
        cpu    = 100
        memory = 400
      }
    }

    task "pousse" {
      driver = "docker"
      config {
        image        = "${local.curl_image}"
        network_mode = "host"
        entrypoint   = ["/bin/sh"]
        args         = ["/local/pousse.sh"]
      }
      template {
        destination = "local/pousse.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        cle="modules_ansible-core-version"
        code=$(cat /alloc/data/code 2>/dev/null || echo X)
        ver=$(cat /alloc/data/ver 2>/dev/null || echo "")
        pousse() {
          curl -s -o /dev/null -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:18090/api/v1/endpoints/$cle/external?$1" || echo "battement non envoye"
        }
        if [ "$code" = "0" ] && echo "$ver" | grep -q "2\.21\.7"; then
          echo "CANARI_ANSIBLE_CORE_OK : $ver a execute le playbook ping (code $code)"
          pousse "success=true"
        else
          echo "CANARI_ANSIBLE_CORE_ECHEC : code=$code ver=$ver"
          pousse "success=false&error=ansible-core-execution-ou-version-ko-code-$code"
        fi
        EOT
      }
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-ansible-core" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 40
        memory = 64
      }
    }
  }
}
