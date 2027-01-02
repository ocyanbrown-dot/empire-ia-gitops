# 344 Molecule : canari de bout en bout (charte niveau 5 cond. d), jumeau de canari-conftest/ansible-lint/lychee.
# Toutes les 6 h, dans un conteneur jetable, Molecule rejoue un role temoin NON idempotent ; l'etape d'idempotence
# doit echouer (role refuse). Rien n'est applique a la tour (connexion locale dans le conteneur jetable).
# Battement Gatus modules_molecule-temoin success=true seulement si rc!=0 ET 'Idempotence test failed' dans le journal.
# Jeton Gatus : variable Nomad nomad/jobs/canari-molecule (jamais dans Git). Scenario Molecule en base64 (anti-piege
# d'indentation here-doc) = equivalent minimal de molecule/default (connexion locale) + converge.yml non idempotent.
locals {
  # renovate: datasource=docker depName=python  (a epingler par sha256 comme les autres canaris, cf canari-conftest)
  python_image = "3.12-slim"
}

job "canari-molecule" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["47 2/6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : Gatus par le tunnel gatus-vers-tour (127.0.0.1:18090) ; le canari molecule tourne sur la tour seulement.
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

    task "temoin" {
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
      driver       = "docker"
      kill_timeout = "20s"

      config {
        image          = "python:${local.python_image}"
        network_mode   = "host"
        entrypoint     = ["/bin/sh"]
        args           = ["/local/canari.sh"]
      }

      template {
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        cle="modules_molecule-temoin"
        # Python et non wget : l'image slim n'a ni wget ni curl (#935). Un battement non envoye fait echouer le passage.
        pousse() {
          python3 -c 'import os, sys, urllib.request as r; r.urlopen(r.Request(sys.argv[1], data=b"", headers={"Authorization": "Bearer " + os.environ["GATUS_TOKEN"]}), timeout=20)' \
            "http://127.0.0.1:18090/api/v1/endpoints/$cle/external?$1" || { echo "battement Gatus non envoye"; exit 1; }
        }
        export HOME=/local
        export PIP_ROOT_USER_ACTION=ignore PIP_DISABLE_PIP_VERSION_CHECK=1
        if ! pip install --quiet "ansible-core==2.21.7" "molecule==26.12.0"; then
          pousse "success=false&error=install-molecule"; exit 1
        fi
        d=/local/essai
        mkdir -p "$d/molecule/default"
        printf '%s' 'LS0tCmRyaXZlcjoKICBuYW1lOiBkZWZhdWx0CiAgb3B0aW9uczoKICAgIG1hbmFnZWQ6IGZhbHNlCnBsYXRmb3JtczoKICAtIG5hbWU6IGluc3RhbmNlCnByb3Zpc2lvbmVyOgogIG5hbWU6IGFuc2libGUKICBpbnZlbnRvcnk6CiAgICBob3N0czoKICAgICAgYWxsOgogICAgICAgIGhvc3RzOgogICAgICAgICAgaW5zdGFuY2U6CiAgICAgICAgICAgIGFuc2libGVfY29ubmVjdGlvbjogbG9jYWwKc2NlbmFyaW86CiAgdGVzdF9zZXF1ZW5jZToKICAgIC0gY29udmVyZ2UKICAgIC0gaWRlbXBvdGVuY2UK' | base64 -d > "$d/molecule/default/molecule.yml"
        printf '%s' 'LS0tCi0gbmFtZTogQ29udmVyZ2VuY2UgZHUgdGVtb2luIG5vbiBpZGVtcG90ZW50CiAgaG9zdHM6IGFsbAogIGdhdGhlcl9mYWN0czogZmFsc2UKICB0YXNrczoKICAgIC0gbmFtZTogVGFjaGUgcXVpIGNoYW5nZSBhIGNoYXF1ZSBwYXNzYWdlIChub24gaWRlbXBvdGVudGUpCiAgICAgIGFuc2libGUuYnVpbHRpbi5jb21tYW5kOiAvYmluL3RydWUKICAgICAgY2hhbmdlZF93aGVuOiB0cnVlCg==' | base64 -d > "$d/molecule/default/converge.yml"
        cd "$d" || { pousse "success=false&error=scenario"; exit 1; }
        log=$(molecule test 2>&1); rc=$?
        echo "$log" | tail -40
        if [ "$rc" -eq 0 ]; then
          pousse "success=false&error=temoin-non-idempotent-accepte"; exit 1
        fi
        if ! echo "$log" | grep -qi "Idempotence test failed"; then
          pousse "success=false&error=echec-hors-idempotence"; exit 1
        fi
        echo "CANARI_MOLECULE_OK : Molecule a refuse le role temoin non idempotent (idempotence en echec)"
        pousse "success=true"
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-molecule" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      resources {
        cpu    = 50
        memory = 640
      }
    }
  }
}
