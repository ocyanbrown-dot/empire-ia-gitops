# Satellites de Langfuse : preuve MÉTIER des modules 35 (Évaluateurs, 6 en ligne) et 259 (Juge LLM calibré), en job
# Nomad périodique (même esprit que graphiti-preuve : la vraie mise en service se prouve lancée par Nomad). Aucune preuve
# maquillée : le script roles/langfuse_satellites/files/preuve_satellites_langfuse.py pousse QUATRE battements à Gatus,
# chacun VRAI (vraie entrée -> vraie sortie) ou ROUGE honnête avec la raison :
#   - modules_juge-temoin-langfuse        (259 canari) : trace témoin MAUVAISE -> vrai juge GLM flash -> score 0 -> RELU
#                                           dans ClickHouse (vérité terrain, pas un simple 2xx). Vert iff À REFAIRE.
#   - modules_juge-accord-ocyan           (259 travail) : etat/juge_fiabilite.json, accord>=0.9 & n_verdicts>=10 & <26h.
#   - modules_langfuse-evaluateurs        (35 travail)  : évaluateurs natifs (source=EVAL) distincts sur 24 h >= 6.
#   - modules_langfuse-evaluateurs-temoin (35 canari)   : un évaluateur natif a noté la trace témoin en ÉCHEC dans l'heure.
#
# POURQUOI raw_exec sur la tour (et pas un conteneur) : l'API web de Langfuse n'est publiée que sur 127.0.0.1:3100
# (boucle locale de la tour) et, en v4 « events_only », le GET /api/public/scores est coupé : la seule vérité des scores
# est ClickHouse, lue par `docker exec`. raw_exec (agent Nomad = root sur la tour) joint 127.0.0.1:3100, la passerelle
# (100.64.0.1:5798), le tunnel Gatus (127.0.0.1:18090) et le docker de l'hôte. Contrainte : tour.
#
# APRÈS la bascule Langfuse->Nomad (nomad/jobs/langfuse.nomad.hcl) : le web reste à 127.0.0.1:3100, mais ClickHouse n'est
# plus le conteneur compose « langfuse-clickhouse-1 ». Mettre alors CLICKHOUSE_CONTENEUR (variable Nomad) au nom de
# l'alloc ClickHouse du job langfuse (runbook docs/plans/langfuse_satellites_bascule.md). Ordonné APRÈS langfuse-nomad.
#
# Secrets et réglages (jamais dans Git) : variable Nomad « nomad/jobs/canari-satellites-langfuse », posée par le rôle
# langfuse_satellites (clés du projet initial du .env de Langfuse, jeton Gatus). Tant qu'elle n'est pas posée, la tâche
# attend (bloc restart), comme graphiti-preuve.

job "canari-satellites-langfuse" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["11 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "preuve" {
    # Tour seulement : web Langfuse en boucle locale, ClickHouse du compose en docker local, tunnel Gatus 127.0.0.1:18090.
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

    task "preuve" {
      driver       = "raw_exec"
      kill_timeout = "30s"

      config {
        command = "/usr/bin/python3"
        args    = ["-I", "${NOMAD_TASK_DIR}/preuve_satellites_langfuse.py"]
      }

      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/canari-satellites-langfuse" }}{{ .preuve_satellites_langfuse }}{{ end }}
        EOT
        destination = "local/preuve_satellites_langfuse.py"
        perms       = "0755"
        change_mode = "noop"
      }

      # Réglages + secrets par l'environnement (jamais dans les arguments ni le journal).
      template {
        data        = <<-EOT
        {{- with nomadVar "nomad/jobs/canari-satellites-langfuse" }}
        GATUS_TOKEN={{ .GATUS_TOKEN }}
        LANGFUSE_PUBLIC_KEY={{ .LANGFUSE_PUBLIC_KEY }}
        LANGFUSE_SECRET_KEY={{ .LANGFUSE_SECRET_KEY }}
        {{- end }}
        LANGFUSE_WEB_URL=http://127.0.0.1:3100
        GATUS_URL=http://127.0.0.1:18090
        CLICKHOUSE_CONTENEUR=langfuse-clickhouse-1
        JUGE_FIAB_FICHIER=/home/godadmin/empire-ia/etat/juge_fiabilite.json
        JUGE_MODELE=glm-5-3-flash-uncensored
        # Depuis la TOUR la passerelle (agentgateway du VPS, 127.0.0.1:5798) est vue par le tunnel glm-vers-tour à
        # 127.0.0.1:25798 ; openai_base_url (100.64.0.1:5798) n'est PAS joignable de la tour. L'appelant « juge » doit
        # être dans ghost appelants_autorises (sinon 403 porte_appelant) : à ajouter côté live (runbook).
        JUGE_BASE_URL=http://127.0.0.1:25798/v1
        JUGE_APPELANT=juge
        EOT
        destination = "secrets/reglages.env"
        env         = true
        change_mode = "noop"
      }

      resources {
        cpu        = 100
        memory     = 128
        memory_max = 256
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }

      # Route naturelle : le juge tombe dans la passerelle sans le savoir (identité « passerelle », variables standard
      # des SDK officiels pointées sur la passerelle par la variable Nomad nomad/jobs).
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
