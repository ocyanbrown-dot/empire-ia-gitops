# Sonde de travail cadencée du module 338 (changedetection.io). Toutes les 6 h (heure de Toronto), pilote l'API v1 de
# changedetection.io sur la tour (127.0.0.1:5338) : s'assure que les 4 pages de nouveautés sans flux (Z.ai, OpenAI,
# Anthropic, NousResearch) sont suivies, force leur relecture, et pousse le battement Gatus modules_changedetection-releve
# (tunnel gatus-vers-tour, 127.0.0.1:18090) : success=true seulement si les 4 ont été relues depuis moins de 7 h et SANS
# erreur ; sinon success=false + la raison. Gatus (VPS) le lit, Prometheus le scrape -> SLO changedetection-travail
# (slo/changedetection.yaml). 7 h sans battement = rouge (dead-man).
#
# Le jeton d'API est AUTO-GÉNÉRÉ par changedetection.io dans son datastore : le conteneur monte ce datastore en lecture
# seule (/var/lib/changedetection-nomad:/datastore:ro) et le script y lit settings.application.api_access_token. Aucun
# secret externe.
#
# Script : roles/verite/files/changedetection_releve.py (tests/test_changedetection_releve.py), posé avec le jeton Gatus
# dans la variable Nomad nomad/jobs/changedetection-releve par taches/changedetection_releve_jeton.yml (play « Jobs
# Nomad »). Le gabarit d'un job ne lit aucun fichier de l'hôte (hashicorp/nomad #11902) : script et jeton passent par la
# variable, que seul ce job lit.
locals {
  # même empreinte que rsshub-flux / gatus-fonctions (image officielle python:3.12-slim figée) : déjà présente sur la tour.
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "changedetection-releve" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["23 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "releve" {
    # contrainte : tour seule (changedetection.io en 127.0.0.1:5338, datastore hôte et tunnel gatus-vers-tour 127.0.0.1:18090 y sont)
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

    task "sonde" {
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
        image          = "python:${local.python_image}"
        network_mode   = "host"
        cpu_hard_limit = true
        args           = ["python3", "-u", "/local/changedetection_releve.py"]
        volumes        = ["/var/lib/changedetection-nomad:/datastore:ro"]
      }

      env {
        CD_BASE      = "http://127.0.0.1:5338"
        CD_DATASTORE = "/datastore/changedetection.json"
        GATUS_URL    = "http://127.0.0.1:18090"
        GATUS_CLE    = "modules_changedetection-releve"
        CD_FENETRE_S = "25200"
      }

      template {
        destination = "local/changedetection_releve.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/changedetection-releve" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/changedetection-releve" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      resources {
        cpu        = 100
        memory     = 96
        memory_max = 128
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
