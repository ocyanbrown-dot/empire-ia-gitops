# Module 286 RedisVL SemanticCache, sonde de travail canari. Toutes les 30 min (heure de Toronto), sur la tour, avec le
# Python du venv officiel redisvl (roles/outils_utilisateur : redisvl + redis/numpy/pydantic), prouve le VRAI métier du
# module : une question de même sens qu'une question déjà posée est servie depuis le cache (Redis à soi,
# nomad/jobs/redis-cache.nomad.hcl), SANS appel de modèle. Elle range une question connue, puis vérifie que la question
# exacte revient (store+index RediSearch sains), qu'une reformulation serrée est servie la MÊME réponse sous le seuil de
# distance (le cache PAR LE SENS = l'argent), et qu'un hors-sujet n'est PAS servi (pas de fausse réponse). Verdict ->
# battement Gatus canari-redisvl (tunnel gatus-vers-tour, 127.0.0.1:18090). Gatus (VPS) le lit, Prometheus le scrape ->
# SLO redisvl-travail (slo/redisvl.yaml). Fenêtre 2 h (fiche) : 2 h sans battement = rouge (dead-man).
#
# AUCUN appel de modèle, jamais la porte LLM (agentgateway/GLM) : seuls le vecteur de phrases (nomic-embed-text, porte
# d'embeddings 100.64.0.1:4001, module 195) et le Redis à soi (100.64.0.2:6399). Le seuil 0.25 est mesuré et honnête
# (redite serrée ~0.05, hors-sujet ~0.43).
#
# raw_exec user=godadmin : le venv appartient à godadmin. HOME=/tmp : dossier inscriptible pour les caches éventuels.
# Script et jeton Gatus passent par la variable Nomad nomad/jobs/canari-redisvl (taches/redisvl_canari_jeton.yml, play
# « Jobs Nomad ») : le gabarit d'un job ne lit aucun fichier de l'hôte (hashicorp/nomad #11902). Chemin du script en args
# RELATIF ("local/…") : un chemin absolu "/local/…" casse raw_exec.
job "canari-redisvl" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["13,43 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : la tour (venv redisvl, Redis à soi 100.64.0.2:6399, tunnel gatus-vers-tour 127.0.0.1:18090 y sont).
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
      driver = "raw_exec"
      user   = "godadmin"

      template {
        destination = "local/redisvl_canari.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-redisvl" }}{{ .script }}{{ end }}
        EOT
      }

      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-redisvl" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      env {
        REDIS_URL    = "redis://100.64.0.2:6399"
        EMBED_URL    = "http://100.64.0.1:4001/v1"
        EMBED_MODELE = "nomic-embed-text"
        SEUIL        = "0.25"
        GATUS_URL    = "http://127.0.0.1:18090"
        GATUS_CLE    = "modules_canari-redisvl"
        HOME         = "/tmp"
      }

      config {
        command = "/home/godadmin/.local/share/venvs/redisvl/bin/python"
        args    = ["-u", "local/redisvl_canari.py"]
      }

      resources {
        cpu    = 150
        memory = 512
      }

      logs {
        max_files     = 2
        max_file_size = 3
      }
    }
  }
}
