# vps : le canari installe DeepEval (image python officielle) puis joue sa barrière d'équivalence sur une paire gardée,
#        et pousse son battement à Gatus en local (127.0.0.1:8090), comme les autres canaris de barrière. Il tourne sur le VPS.
#
# Module 531, sonde de travail (canari) cadencée. Toutes les 6 h (heure de Toronto ; dépasse le « chaque semaine » de la
# fiche = signal plus réactif, jamais plus faible) :
#   1. un remplacement par du code qui REPRODUIT la sortie gardée (entree.upper() == « BONJOUR LE MONDE ») DOIT être
#      ACCEPTÉ par DeepEval (ExactMatchMetric, sans modèle ni clé) ;
#   2. un remplacement qui rend une sortie DIFFÉRENTE (entree.title() == « Bonjour Le Monde ») DOIT être REFUSÉ.
# success=true seulement si (1) ET (2) tiennent : la barrière accepte vraiment un code équivalent et refuse un code non
# équivalent. Preuve de bout en bout de l'outil, pas un « deepeval --version ». Sinon rouge tout de suite avec la raison.
locals {
  # renovate: datasource=docker depName=python
  python_image = "python:3.12-slim"
  curl_image   = "curlimages/curl:8.11.1"
}

job "canari-deepeval" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["41 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : VPS seul (battement poussé à Gatus en local 127.0.0.1:8090, comme les autres canaris de barrière ; réseau hôte pour joindre PyPI).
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
        image        = "${local.python_image}"
        network_mode = "host"
        entrypoint   = ["/bin/sh"]
        args         = ["/local/verifie.sh"]
      }
      env {
        DEEPEVAL_TELEMETRY_OPT_OUT   = "1"
        DEEPEVAL_DISABLE_PROGRESS_BAR = "1"
        PIP_DISABLE_PIP_VERSION_CHECK = "1"
      }
      template {
        destination = "local/verifie.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        mkdir -p "$NOMAD_ALLOC_DIR/data"
        if ! pip install --root-user-action=ignore -q "deepeval==4.3.7" > /tmp/pip.log 2>&1; then
          printf 'KO:pip\n' > "$NOMAD_ALLOC_DIR/data/code"
          printf '%s\n' "CANARI_DEEPEVAL_ECHEC : installation de deepeval impossible" > "$NOMAD_ALLOC_DIR/data/out"
          tail -3 /tmp/pip.log
          exit 0
        fi
        printf '%s\n' \
          'from deepeval.metrics import ExactMatchMetric' \
          'from deepeval.test_case import LLMTestCase' \
          'attendu = "BONJOUR LE MONDE"; entree = "bonjour le monde"' \
          'm = ExactMatchMetric()' \
          'm.measure(LLMTestCase(input=entree, actual_output=entree.upper(), expected_output=attendu)); ok_bon = m.is_successful()' \
          'm.measure(LLMTestCase(input=entree, actual_output=entree.title(), expected_output=attendu)); ok_fautif = m.is_successful()' \
          'print("OK" if (ok_bon and not ok_fautif) else "KO:bon=%s-fautif=%s" % (ok_bon, ok_fautif))' > /tmp/temoin.py
        r=$(python /tmp/temoin.py 2>/tmp/py.log)
        if [ "$r" = "OK" ]; then
          printf 'OK\n' > "$NOMAD_ALLOC_DIR/data/code"
          printf '%s\n' "CANARI_DEEPEVAL_OK : DeepEval accepte le remplacement equivalent et refuse le non equivalent" > "$NOMAD_ALLOC_DIR/data/out"
        else
          printf '%s\n' "$r" > "$NOMAD_ALLOC_DIR/data/code"
          printf '%s\n' "CANARI_DEEPEVAL_ECHEC : $r" > "$NOMAD_ALLOC_DIR/data/out"
          cat /tmp/py.log
        fi
        exit 0
        EOT
      }
      # Canari périodique léger (6 h) : installe deepeval puis joue un test d'une seconde. Réservation taillée au plus
      # juste pour tenir sur le VPS (seul nœud visé), qui est réservé à ~96 %. L'install pip profite des cycles libres.
      resources {
        cpu    = 60
        memory = 768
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
        cle="modules_deepeval-temoin"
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
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-deepeval" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 12
        memory = 64
      }
    }
  }
}
