# 582 alertmanager-to-github (pfnet-research/alertmanager-to-github, Apache-2.0) : règle 11 de la charte des statuts.
# Ocyan 19/12 06:14Z : « tous les modules qui ne sont pas en service, faut même pas se poser la question [...] Il faut
# que ça se fasse automatiquement » ; « en service, c'est le seul moment où est-ce qu'on arrête de pousser un module ».
# Reçoit de l'Alertmanager de la tour l'alerte ModuleSousEnService (un groupe par numéro de module) et tient une issue
# par module dans le dépôt : ouverte quand le module est sous EN SERVICE depuis 10 min, fermée seule quand il atteint
# EN SERVICE (alerte résolue, --auto-close-resolved-issues), rouverte s'il redescend. Lancé par Nomad ([R-21], [F-27]).
#
# Pilote docker, image officielle ghcr.io/pfnet-research/alertmanager-to-github épinglée « étiquette@sha256 » (index
# multi-architecture lu sur ghcr.io le 19/12) : le projet ne publie aucun binaire, seulement l'image (Dockerfile :
# ENTRYPOINT /alertmanager-to-github, CMD start, distroless nonroot).
# Jeton GitHub : variable Nomad nomad/jobs/verite-issues (github_token), posée par le rôle coordination_github depuis le
# fichier 0600 d'Ocyan (~/.config/empire/github_token) ; jamais dans Git, jamais dans un argument (le projet le
# déconseille), seulement dans l'environnement ATG_GITHUB_TOKEN.
# Gabarits du titre et du corps écrits ici : le gabarit par défaut du corps publie le contenu entier de l'alerte
# (adresses internes de Prometheus, generatorURL) dans un dépôt public ; le nôtre n'en met aucune.
# Identifiant stable de l'issue : « module-<numéro> » (--alert-id-template), pas la clé de groupe d'Alertmanager, qui
# change avec la route : une route modifiée ne doublerait pas les issues.
# Aucun bloc check : hashicorp/nomad #28813 (Nomad 2.1.1). Pannes connues : docs/erreurs_connues/verite.md.

locals {
  # renovate: datasource=docker depName=ghcr.io/pfnet-research/alertmanager-to-github
  atg_image = "v0.3.2@sha256:f509dde2b1ec5d1cdddc9a73a426a0cb35a3384bf9e7ec98777a19c1e2874c3c"
}

job "verite-issues" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 50

  group "issues" {
    count = 1

    # L'adresse d'un récepteur webhook d'Alertmanager est fixe (webhook_configs.url), elle ne suit pas la découverte
    # de Nomad.
    # contrainte : l'Alertmanager de la tour l'appelle sur 127.0.0.1:9096 (adresse fixe, détail ci-dessus)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe réservé dans Nomad, écoute sur 127.0.0.1 seulement (jamais le maillage ni le réseau local).
    network {
      port "http" {
        static = 9096
      }
    }

    # Mesures /metrics (appels à l'API de GitHub par statut, reste du quota) lues par Prometheus (job nomad-services).
    service {
      name     = "verite-issues"
      provider = "nomad"
      port     = "http"
      address  = "127.0.0.1"
      tags     = ["verite", "prometheus"]
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "10s"
      healthy_deadline = "3m"
      auto_revert      = true
    }

    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
    }

    task "alertmanager-to-github" {
      driver = "docker"

      config {
        image        = "ghcr.io/pfnet-research/alertmanager-to-github:${local.atg_image}"
        network_mode = "host"
        # Plafond dur du pilote docker (tests/test_nomad_plafonds.py, test_conteneurs_tenus_a_leur_part) : la tâche ne
        # dépasse jamais sa part resources.cpu.
        cpu_hard_limit = true
        args = ["start",
          "--listen=127.0.0.1:${NOMAD_PORT_http}",
          "--title-template-file=/local/titre.tmpl",
          "--body-template-file=/local/corps.tmpl",
          "--alert-id-template=module-{{ .Payload.GroupLabels.numero }}",
          "--labels=pousse-en-service",
        "--labels={{ with .Payload.CommonLabels.session }}session:{{ . }}{{ end }}"]
      }

      # Le jeton seulement si la variable existe : sans elle, le service démarre, chaque appel à GitHub échoue et
      # Alertmanager garde l'alerte pour la reprise (aucune issue perdue).
      template {
        destination = "secrets/github.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/verite-issues" -}}{{- with nomadVar "nomad/jobs/verite-issues" -}}
        ATG_GITHUB_TOKEN={{ .github_token }}
        {{- end -}}{{- end }}
        EOT
      }

      # Gabarits Go d'alertmanager-to-github : délimiteurs de Nomad changés pour laisser passer les {{ }}.
      template {
        destination     = "local/titre.tmpl"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = "Module {{ .Payload.CommonLabels.numero }} : {{ .Payload.CommonLabels.module }} (pousser jusqu'à EN SERVICE)"
      }

      template {
        destination     = "local/corps.tmpl"
        left_delimiter  = "[["
        right_delimiter = "]]"
        data            = <<-EOT
        Règle 11 de la charte des statuts (docs/CHARTE_STATUTS.md) : EN SERVICE est le seul point d'arrêt.

        {{ range .Payload.Alerts }}{{ if eq .Status "firing" }}{{ .Annotations.summary }}{{ else }}EN SERVICE atteint : cette issue se ferme seule.{{ end }}{{ end }}

        Cette issue s'ouvre, se ferme et se rouvre seule depuis le niveau calculé par Prometheus (alerte
        ModuleSousEnService, Alertmanager, alertmanager-to-github). La session de la couche (étiquette session:) la
        prend et amène le module à l'étape suivante. Un module sans preuve nommée commence par sa preuve, dans sa fiche
        (docs/SLO_MODULES.json).

        Mise à jour : {{ timeNow }}
        EOT
      }

      resources {
        cpu        = 50
        memory     = 32
        memory_max = 128
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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
