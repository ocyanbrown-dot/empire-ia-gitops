# 345 ansible-lint : canari de bout en bout (charte, condition canari). Toutes les 6 h (heure de Toronto), ansible-lint
# (profil production, mêmes versions figées que la barrière) relit un playbook témoin volontairement fautif (une tâche
# « shell » sans nom) : il DOIT le refuser (code de sortie non nul + règle command-instead-of-shell vue). Battement Gatus
# modules_ansible-lint-temoin success=true seulement alors ; sinon success=false avec la raison.
locals {
  # renovate: datasource=docker depName=python
  python_image = "python:3.12-slim"
  curl_image   = "curlimages/curl:8.11.1"
}

job "canari-ansible-lint" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["53 3/6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # Gatus n'est pas ouvert sur le maillage : le battement passe par le tunnel gatus-vers-tour.
    # contrainte : tunnel gatus-vers-tour (127.0.0.1:18090) sur la tour seulement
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
      lifecycle {
        hook    = "prestart"
        sidecar = false
      }
      config {
        image          = "${local.python_image}"
        cpu_hard_limit = true
        network_mode   = "host"
        entrypoint     = ["/bin/sh"]
        args           = ["/local/verifie.sh"]
      }
      template {
        destination = "local/temoin.yml"
        change_mode = "noop"
        data        = <<-EOT
        ---
        - name: Temoin fautif ansible-lint
          hosts: localhost
          gather_facts: false
          tasks:
            - shell: echo bonjour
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
          pip install -q --retries 3 "ansible-core==2.21.7" "ansible-lint==26.11.1" && { ok=0; break; }
          i=$((i+1)); sleep 10
        done
        if [ "$ok" -ne 0 ]; then
          echo "ECHEC_INSTALL" > /alloc/data/code; echo "pip install ansible-lint impossible" > /alloc/data/out; exit 0
        fi
        out=$(ansible-lint --profile production -f pep8 /local/temoin.yml 2>&1); code=$?
        echo "$out"
        echo "$code" > /alloc/data/code
        echo "$out"  > /alloc/data/out
        exit 0
        EOT
      }
      resources {
        cpu    = 150
        memory = 400
      }
    }

    task "pousse" {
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
        cle="modules_ansible-lint-temoin"
        code=$(cat /alloc/data/code 2>/dev/null || echo X)
        out=$(cat /alloc/data/out 2>/dev/null || echo "")
        pousse() {
          curl -s -o /dev/null -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:18090/api/v1/endpoints/$cle/external?$1" || echo "battement non envoye"
        }
        if [ "$code" != "0" ] && [ "$code" != "ECHEC_INSTALL" ] && echo "$out" | grep -q "command-instead-of-shell"; then
          echo "CANARI_ANSIBLE_LINT_OK : ansible-lint a refuse le playbook fautif (code $code)"
          pousse "success=true"
        else
          echo "CANARI_ANSIBLE_LINT_ECHEC : code=$code"
          pousse "success=false&error=playbook-fautif-non-detecte-code-$code"
        fi
        EOT
      }
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-ansible-lint" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 60
        memory = 64
      }
    }
  }
}
