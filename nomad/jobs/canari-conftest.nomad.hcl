# 158 Conftest (open-policy-agent/conftest) : canari de bout en bout (charte, niveau 5 condition d).
# Toutes les 6 h (heure de Toronto), l'image officielle de Conftest rejoue deux témoins fautifs contre les règles de main
# (dépôt public, clone peu profond) :
#   1. une fiche de module décidée avec un statut écrit à la main et une mission « à définir » (policy/registre) ;
#   2. une option éteinte sans décision d'Ocyan (policy/options, Ocyan 19/12 19:28 heure de Toronto « tout est activé sauf
#      les fonctionnalités que j'ai vraiment dit qu'on gardait à off »).
# Battement Gatus modules_conftest-temoin poussé avec success=true seulement si Conftest refuse les deux avec le message
# attendu ; sinon success=false avec la raison. Le code de sortie seul ne suffit pas : Conftest rend 1 aussi quand une
# règle ne compile pas (open-policy-agent/conftest #387) ; on lit donc le texte du refus (docs/erreurs_connues/conftest.md).
# Le jeton Gatus vient de la variable Nomad « nomad/jobs/canari-conftest » (play « Jobs Nomad », jamais dans Git).

locals {
  # renovate: datasource=docker depName=openpolicyagent/conftest
  conftest_image = "v0.71.1@sha256:0e77cdf7c1fcde035f3c579e4aaa6664ee2a8be5777eaa9af9f520cdd02280c0"
}

job "canari-conftest" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["41 1/6 * * *"]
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

    task "temoins" {
      driver       = "docker"
      kill_timeout = "10s"

      config {
        image = "openpolicyagent/conftest:${local.conftest_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part.
        cpu_hard_limit = true
        # Réseau de l'hôte : Gatus par le tunnel en 127.0.0.1:18090.
        network_mode = "host"
        entrypoint   = ["/bin/sh"]
        args         = ["/local/canari.sh"]
      }

      template {
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        cle="modules_conftest-temoin"
        pousse() {
          wget -q -O /dev/null --post-data="" --header="Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:18090/api/v1/endpoints/$cle/external?$1" || echo "battement Gatus non envoyé"
        }
        if ! git clone -q --depth 1 https://github.com/ocyanbrown-dot/empire-ia-gitops.git /tmp/depot; then
          pousse "success=false&error=clone-du-depot"; exit 1
        fi
        cd /tmp/depot || exit 1
        printf '%s' '{"modules":[{"numero":9999,"module":"témoin","decision":"décidé","statut":"EN SERVICE","mission":"à définir"}]}' > /tmp/fiche.json
        printf '%s' '{"decide_off":{"278":"mode anti-robot éteint"},"dette":[],"options_off":[{"cle":"temoin:option-eteinte","ligne":"278","option":"option-eteinte","noms":["option-eteinte"],"source":"témoin"}]}' > /tmp/option.json
        f=$(conftest test --no-color --policy policy/registre /tmp/fiche.json 2>&1); rf=$?
        o=$(conftest test --no-color --policy policy/options /tmp/option.json 2>&1); ro=$?
        echo "$f"; echo "$o"
        if [ "$rf" -ne 1 ] || ! echo "$f" | grep -q "écrit à la main" || ! echo "$f" | grep -q "« mission » vide"; then
          pousse "success=false&error=fiche-fautive-acceptee"; exit 1
        fi
        if [ "$ro" -ne 1 ] || ! echo "$o" | grep -q "sans décision d'Ocyan"; then
          pousse "success=false&error=option-off-acceptee"; exit 1
        fi
        echo "CANARI_CONFTEST_OK : les deux témoins fautifs sont refusés"
        pousse "success=true"
        EOT
      }

      # GATUS_TOKEN passe par l'environnement, jamais par les arguments.
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-conftest" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      resources {
        cpu    = 200
        memory = 128
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »).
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
    }
  }
}
