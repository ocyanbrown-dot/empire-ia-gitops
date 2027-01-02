# 347 lychee : canari de bout en bout (charte, condition canari). Toutes les 6 h (heure de Toronto), lychee rejoue le
# lien mort témoin ci/echantillons/lien_mort.txt (http://127.0.0.1:9/... refusé) : il DOIT le voir (code de sortie 2).
# Battement Gatus modules_lychee-temoin success=true seulement si lychee rend 2 ; sinon success=false avec la raison.
locals {
  lychee_image = "lycheeverse/lychee:0.24.2"
  curl_image   = "curlimages/curl:8.11.1"
}

job "canari-lychee" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["47 2/6 * * *"]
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
        image          = "${local.lychee_image}"
        cpu_hard_limit = true
        network_mode   = "host"
        entrypoint     = ["/bin/sh"]
        args           = ["/local/verifie.sh"]
      }
      template {
        destination = "local/lien_mort.txt"
        change_mode = "noop"
        data        = "http://127.0.0.1:9/lien-mort-temoin\n"
      }
      template {
        destination = "local/verifie.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        out=$(lychee --no-progress --max-retries 0 --timeout 5 /local/lien_mort.txt 2>&1); code=$?
        echo "$out"
        echo "$code" > /alloc/data/code
        echo "$out"  > /alloc/data/out
        exit 0
        EOT
      }
      resources {
        cpu    = 200
        memory = 128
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
        cle="modules_lychee-temoin"
        code=$(cat /alloc/data/code 2>/dev/null || echo X)
        out=$(cat /alloc/data/out 2>/dev/null || echo "")
        pousse() {
          curl -s -o /dev/null -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:18090/api/v1/endpoints/$cle/external?$1" || echo "battement non envoye"
        }
        if [ "$code" = "2" ] && echo "$out" | grep -q "lien-mort-temoin"; then
          echo "CANARI_LYCHEE_OK : lychee a vu le lien mort (code 2)"
          pousse "success=true"
        else
          echo "CANARI_LYCHEE_ECHEC : code=$code"
          pousse "success=false&error=lien-mort-non-detecte-code-$code"
        fi
        EOT
      }
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-lychee" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 100
        memory = 64
      }
    }
  }
}
