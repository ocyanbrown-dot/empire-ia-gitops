# Module 178 Instaloader (instaloader/instaloader, MIT), sonde de travail canari. Une fois par jour (heure de Toronto),
# sur la tour, elle prouve le VRAI métier du module : un post Instagram PUBLIC donne sur le disque sa VIDÉO (.mp4 de plus
# de 100 ko) et sa LÉGENDE (.txt) — la matière première de la chasse aux virales (étape source du flux Prefect reel,
# flux_reel.py). Verdict -> battement Gatus modules_canari-instaloader (tunnel gatus-vers-tour, 127.0.0.1:18090). Gatus
# (VPS) le lit, Prometheus le scrape -> SLO instaloader-travail (slo/instaloader.yaml). Fenêtre 26 h (fiche) : 26 h sans
# battement = rouge (dead-man).
#
# Identifiants (OpenBao, runtime SEULEMENT) : identité de charge Nomad (JWT, aud « openbao ») -> auth/jwt-nomad/login
# role instaloader (policy lecture sur secret/data/fournisseurs/instaloader), MÊME patron que coffre-web. La sonde lit
# ig_user / ig_pass et, s'ils sont là, ouvre une session authentifiée (sources login-gated) ; sinon ANONYME (post
# public). AUCUN secret dans l'image ni dans le job ; le mot de passe n'est jamais journalisé (noms + longueurs seulement).
# DÉPENDANCE (à appliquer une fois sur le vault vivant, job openbao-administration, docs/COFFRE_META_OAUTH.md) :
#   policy « lire-instaloader » : path "secret/data/fournisseurs/instaloader" { capabilities = ["read"] }
#   role   « instaloader »      : bound_claims { nomad_job_id = "canari-instaloader" }, token_policies
#                                 ["nomad-taches", "lire-instaloader"], bound_audiences ["openbao"]
# Tant que le rôle n'existe pas et qu'Ocyan n'a pas déposé ig_user/ig_pass, la sonde tourne en ANONYME (plafond honnête
# 4.x : elle prouve le public, pas le login-gated). Rien ne casse, rien n'est perdu.
#
# Script et jeton Gatus dans la variable Nomad « nomad/jobs/canari-instaloader » (taches/instaloader_canari_jeton.yml,
# play « Jobs Nomad ») : le gabarit d'un job ne lit aucun fichier de l'hôte (hashicorp/nomad #11902), et le jeton Gatus
# ne transite jamais par Git. Le paquet Instaloader est installé (pip, version figée annotée Renovate) au démarrage du
# conteneur python:3.12-slim déjà présent sur la tour (coffre-web, rsshub-flux).
locals {
  # renovate: datasource=docker depName=python
  # même empreinte que coffre-web / rsshub-flux (image officielle python:3.12-slim figée) : déjà présente sur la tour.
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"

  # renovate: datasource=pypi depName=instaloader
  instaloader_version = "4.14.1"
}

job "canari-instaloader" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["41 5 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : OpenBao (100.64.0.2:8200) et le tunnel gatus-vers-tour (127.0.0.1:18090) sont sur la tour.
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

    task "canari" {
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

      # Identité de charge Nomad présentée à OpenBao (aud « openbao », même patron que coffre-web/depot-cles) :
      # /secrets/nomad_openbao.jwt est lu par la sonde pour auth/jwt-nomad/login (role instaloader, lecture seule).
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      # La sonde (script figé du dépôt, roles/verite/files/instaloader_canari.py), posée dans la variable Nomad par
      # taches/instaloader_canari_jeton.yml. Emis verbatim (valeur de .script).
      template {
        destination = "local/instaloader_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-instaloader" }}{{ .script }}{{ end }}
        EOT
      }

      # Jeton Gatus du battement (jamais dans Git) : lu dans la même variable Nomad.
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-instaloader" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      # Adresse d'OpenBao par le maillage (service discovery, liaison any-to-any #1027) plutôt qu'en dur.
      template {
        destination = "local/addr"
        change_mode = "noop"
        data        = <<-EOT
        {{ range nomadService "openbao" }}http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      env {
        INSTA_PROFIL          = "nasa"
        INSTA_COUNT           = "1"
        INSTA_BIN             = "instaloader"
        GATUS_URL             = "http://127.0.0.1:18090"
        GATUS_CLE             = "modules_canari-instaloader"
        OPENBAO_ROLE          = "instaloader"
        OPENBAO_JWT           = "/secrets/nomad_openbao.jwt"
        OPENBAO_ADDR_FICHIER  = "/local/addr"
        OPENBAO_MOUNT         = "secret"
        OPENBAO_CHEMIN        = "fournisseurs/instaloader"
        HOME                  = "/tmp"
        PIP_CACHE_DIR         = "/local/pipcache"
        PIP_DISABLE_PIP_VERSION_CHECK = "1"
        PYTHONUNBUFFERED      = "1"
      }

      config {
        image        = "python:${local.python_image}"
        network_mode = "host"
        command      = "/bin/sh"
        # pip figé au démarrage ; puis la sonde tourne DANS TOUS LES CAS (« ; » pas « && ») : si le paquet manque (réseau
        # coupé), la sonde pousse un battement ROUGE avec la raison au lieu d'un dead-man muet.
        args = ["-c", "pip install --no-input --quiet --disable-pip-version-check instaloader==${local.instaloader_version} ; exec python3 -u /local/instaloader_canari.py"]
      }

      resources {
        cpu        = 300
        memory     = 512
        memory_max = 768
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
