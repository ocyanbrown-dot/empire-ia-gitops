# Module 22 uv : sonde de travail cadencée. Toutes les 30 min (heure de Toronto), on lit `uv tool list` sur l'hôte tour et on
# vérifie que uv tient Prefect à la version FIGÉE du dépôt (roles/prefect_worker/defaults/main.yml -> prefect_version: "3.9.8").
# Battement Gatus modules_uv-prefect-tour success=true seulement si `uv tool list` donne « prefect v3.9.8 » ; sinon success=false
# avec la raison. Gatus (VPS) le lit, Prometheus le scrape -> SLO uv-travail (slo/uv.yaml). 75 min sans battement = rouge.
# Si la version figée change dans le rôle, mettre PIN à jour ici (le canari doit toujours viser la version du dépôt).
locals {
  curl_image = "curlimages/curl:8.11.1"
}

job "canari-uv-prefect" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["7,37 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # Gatus n'est pas ouvert sur le maillage : le battement passe par le tunnel gatus-vers-tour (127.0.0.1:18090), sur la tour.
    # uv est un binaire de l'hôte tour (~/.local/bin/uv) -> la lecture se fait en raw_exec sur la tour.
    # contrainte : tour seule (tunnel gatus-vers-tour 127.0.0.1:18090 et binaire uv de l'hote tour)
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
      driver = "raw_exec"
      user   = "godadmin"
      lifecycle {
        hook    = "prestart"
        sidecar = false
      }
      config {
        command = "/bin/bash"
        args    = ["${NOMAD_TASK_DIR}/verifie.sh"]
      }
      env {
        HOME = "/home/godadmin"
      }
      template {
        destination = "local/verifie.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        set -u
        UV=/home/godadmin/.local/bin/uv
        out=$("$UV" tool list 2>&1); code=$?
        echo "$out"
        if [ "$code" -eq 0 ] && printf '%s\n' "$out" | grep -Eq 'prefect v3\.9\.8($|[^0-9])'; then
          echo "OK" > "$NOMAD_ALLOC_DIR/data/code"
        else
          echo "KO-code-$code" > "$NOMAD_ALLOC_DIR/data/code"
        fi
        printf '%s' "$out" > "$NOMAD_ALLOC_DIR/data/out"
        exit 0
        EOT
      }
      resources {
        cpu    = 100
        memory = 64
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
        cle="modules_uv-prefect-tour"
        code=$(cat /alloc/data/code 2>/dev/null || echo X)
        out=$(cat /alloc/data/out 2>/dev/null || echo "")
        pousse() {
          curl -s -o /dev/null -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:18090/api/v1/endpoints/$cle/external?$1" || echo "battement non envoye"
        }
        if [ "$code" = "OK" ]; then
          echo "CANARI_UV_OK : uv tool list donne la version figee de Prefect (v3.9.8)"
          pousse "success=true"
        else
          echo "CANARI_UV_ECHEC : $code ; sortie=$out"
          pousse "success=false&error=prefect-version-non-figee-$code"
        fi
        EOT
      }
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-uv-prefect" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 100
        memory = 64
      }
    }
  }
}
