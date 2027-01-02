# vps : le canari joue Semgrep (image docker) sur un échantillon fautif puis pousse son battement à Gatus en local
#        (127.0.0.1:8090), comme les autres canaris de barrière. Il tourne sur le VPS.
#
# Module 53, sonde de travail (canari) cadencée. Toutes les 6 h (heure de Toronto) :
#   1. Semgrep (motif subprocess shell=True, celui de la barrière ci/semgrep) est joué sur un échantillon FAUTIF : il
#      DOIT le refuser (au moins un résultat ; code non nul avec --error) ;
#   2. Semgrep est joué sur un échantillon BON : il DOIT le laisser passer (aucun résultat ; code 0).
# success=true seulement si (1) ET (2) tiennent : la barrière refuse vraiment un défaut connu et n'invente pas de faux
# positif. Preuve de bout en bout de l'outil, pas un « semgrep --version ». Sinon rouge tout de suite avec la raison.
locals {
  semgrep_image = "semgrep/semgrep:1.190.0"
  curl_image    = "curlimages/curl:8.11.1"
}

job "canari-semgrep" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["23 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : VPS seul (battement poussé à Gatus en local 127.0.0.1:8090, comme les autres canaris de barrière).
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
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
        image      = "${local.semgrep_image}"
        entrypoint = ["/bin/sh"]
        args       = ["/local/verifie.sh"]
      }
      template {
        destination = "local/verifie.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        mkdir -p "$NOMAD_ALLOC_DIR/data"
        cd /local || exit 0
        printf 'rules:\n  - id: canari-shell-true\n    languages: [python]\n    severity: ERROR\n    message: "shell=True"\n    pattern: subprocess.$F(..., shell=True, ...)\n' > regle.yml
        printf 'import subprocess\ndef lance(c):\n    return subprocess.call(c, shell=True)\n' > fautif.py
        printf 'import subprocess\ndef lance(a):\n    return subprocess.run(a, check=True)\n' > bon.py
        SG="semgrep scan --config regle.yml --error --metrics=off --disable-version-check --quiet"
        fail=""
        if $SG fautif.py > f.out 2>&1; then
          fail="$fail fautif-non-signale"
        fi
        if ! $SG bon.py > b.out 2>&1; then
          fail="$fail bon-signale-a-tort"
        fi
        if [ -z "$fail" ]; then
          echo "OK" > "$NOMAD_ALLOC_DIR/data/code"
          echo "CANARI_SEMGREP_OK : Semgrep refuse l'echantillon fautif (shell=True) et accepte l'echantillon bon" > "$NOMAD_ALLOC_DIR/data/out"
        else
          echo "KO:$fail" > "$NOMAD_ALLOC_DIR/data/code"
          echo "CANARI_SEMGREP_ECHEC :$fail" > "$NOMAD_ALLOC_DIR/data/out"
        fi
        exit 0
        EOT
      }
      resources {
        cpu    = 50
        memory = 512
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
        cle="modules_semgrep-temoin"
        code=$(cat /alloc/data/code 2>/dev/null || echo X)
        out=$(cat /alloc/data/out 2>/dev/null || echo "")
        pousse() {
          curl -fsS -o /dev/null -w 'gatus http=%%{http_code}\n' -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:8090/api/v1/endpoints/$cle/external?$1" || echo "battement non envoye (HTTP non-2xx ou connexion)"
        }
        echo "$out"
        if [ "$code" = "OK" ]; then
          pousse "success=true"
        else
          raison=$(printf '%s' "$code" | sed 's/^KO://; s/[^A-Za-z0-9._-]/-/g')
          pousse "success=false&error=$raison"
        fi
        EOT
      }
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-semgrep" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 12
        memory = 64
      }
    }
  }
}
