# Sonde de travail cadencée du module 337 (RSSHub). Toutes les 30 min (heure de Toronto), lit la route /hackernews de
# RSSHub PAR LE MAILLAGE (service Nomad « rsshub » résolu par nomadService : elle suit RSSHub où qu'il soit placé, plus
# aucune adresse 127.0.0.1 codée en dur) et pousse le battement Gatus modules_rsshub-flux (tunnel gatus-vers-tour,
# 127.0.0.1:18090) : success=true seulement si >=1 élément est daté de moins de 24 h ; sinon success=false + la raison.
# Gatus (VPS) le lit, Prometheus le scrape -> SLO rsshub-travail (slo/rsshub.yaml). 75 min sans battement = rouge.
# Script : roles/verite/files/rsshub_flux.py (tests/test_rsshub_flux.py), posé avec le jeton Gatus dans la variable
# Nomad nomad/jobs/rsshub-flux par taches/rsshub_flux_jeton.yml (play « Jobs Nomad »). Le gabarit d'un job ne lit aucun
# fichier de l'hôte (hashicorp/nomad #11902) : script et jeton passent par la variable, que seul ce job lit.
locals {
  # même empreinte que le job gatus-fonctions (image officielle python:3.12-slim figée)
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "rsshub-flux" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["13,43 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "flux" {
    # Épinglé tour NON pour RSSHub (découplé vers le maillage, lu par nomadService) mais pour le tunnel gatus-vers-tour
    # 127.0.0.1:18090, par lequel cette sonde pousse son battement, qui n'existe que sur la tour.
    # contrainte : tour seule (tunnel gatus-vers-tour 127.0.0.1:18090 pour pousser le battement, présent sur la tour seule)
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
        args           = ["python3", "-u", "/local/rsshub_flux.py"]
      }

      env {
        RSSHUB_ROUTE = "/hackernews"
        GATUS_URL    = "http://127.0.0.1:18090"
        GATUS_CLE    = "modules_rsshub-flux"
        FENETRE_H    = "24"
      }

      # Adresse de RSSHub par le maillage : le service Nomad « rsshub » (module 337) annonce ${meta.maillage_ip} ; la sonde
      # le résout par nomadService et le SUIT où qu'il soit placé — plus aucune adresse 127.0.0.1 codée en dur. Ligne vide
      # si RSSHub n'est pas découvrable (RSSHub vraiment éteint) : aucune RSSHUB_URL n'est posée, le script retombe sur son
      # défaut, la sonde passe rouge avec la raison — ce qui est correct (RSSHub éteint = rouge).
      template {
        destination = "secrets/rsshub.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        {{ range nomadService "rsshub" }}RSSHUB_URL=http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      template {
        destination = "local/rsshub_flux.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/rsshub-flux" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/rsshub-flux" }}{{ .GATUS_TOKEN }}{{ end }}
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
