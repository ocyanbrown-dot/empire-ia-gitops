# 110 Backstage (backstage/backstage, officiel) avec 392 son PostgreSQL : DÉCIDÉ (Ocyan 17/12 14:20 et 18/12 18:13Z
# « Donc, j'ai dit oui à tout. » ; 19/12 02:32Z « c'est mieux d'être lancé avec Nomad. On veut pas loader encore une fois
# le VPS »). [R-18], [F-25] : un job Nomad, placé par Nomad ; le VPS est écarté par son plafond, raison écrite.
#
# Première étape (PR de ce fichier) : le catalogue sert la fiche de chaque module de docs/SLO_MODULES.json (raison
# d'être, mission, question live et les 13 champs de la charte en annotations empire-ia/*), sur l'adresse du maillage de
# la tour, http://100.64.0.2:7007 (tailscale serve, rôle maillage_serve). Tech Insights (227) et le plugin Prometheus de
# Roadie (393) demandent une image construite avec ces plugins : étape 2 (changements.d/backstage-etape2.md), application
# backstage/app construite par le job batch backstage-image et poussée au registre local (job registre-images). Ce job
# reste sur l'image officielle tant que l'image construite n'est pas prouvée ; il y passe, figée « commit@sha256 », dans
# un changement suivant (empreinte relue dans ~/empire-ia/etat/backstage_image.txt). Le catalogue porte déjà les 13
# champs (empire-ia/*, sans lecteur officiel dans Tech Insights : TROU, docs/PIECES_MAISON.md) et la série OUI/NON
# (prometheus.io/rule) que lit le plugin Prometheus.
#
# Image : ghcr.io/backstage/backstage, la seule image publiée par le projet Backstage lui-même. C'est exactement
# « npx @backstage/create-app » construit avec le Dockerfile officiel (workflow deploy_docker-image.yml du dépôt
# backstage/backstage) : catalogue, recherche (moteur pg), TechDocs, scaffolder, notifications, signals, kubernetes,
# permissions (allow-all), actions MCP, connexion invité. Limite écrite par le projet : aucun plugin ajouté possible.
#
# Groupe unique, deux tâches Docker en réseau de l'hôte : PostgreSQL (sidecar prestart, n'écoute que sur 127.0.0.1, port
# choisi par Nomad) et Backstage (127.0.0.1:7007). Le volume hôte dynamique backstage-postgres
# (nomad/volumes/backstage-postgres.volume.hcl) fixe la machine : Nomad pose le groupe là où vivent les données.
#
# Fiches : l'artefact lit docs/SLO_MODULES.json du dépôt public au commit qui l'a changé en dernier (NOMAD_VAR_fiches_commit,
# posé par le play « Jobs Nomad » de site.yml) ; une fiche changée change donc le job, et Nomad pose une nouvelle
# allocation au passage suivant. Le gabarit de Nomad (consul-template, parseJSON) en fait les entités du catalogue.
# Mot de passe de PostgreSQL : généré sur le contrôleur (fichier 0600), rangé une fois dans les variables de Nomad
# (nomad/jobs/backstage), lu ici par nomadVar ; jamais dans Git.
# Pannes connues : docs/erreurs_connues/backstage.md.

variable "app_commit" {
  type        = string
  default     = "main"
  description = "Commit du dépôt qui a changé backstage/app en dernier : étiquette de l'image construite (posé par site.yml)."
}

variable "image" {
  type        = string
  default     = ""
  description = "Image figée « 127.0.0.1:5000/empire-ia/backstage:<commit>@sha256:… », choisie par site.yml : la nouvelle si elle est au registre, sinon celle que le job sert déjà ; vide = étiquette du commit seule."
}

variable "fiches_commit" {
  type        = string
  default     = "main"
  description = "Commit du dépôt public qui a changé docs/SLO_MODULES.json en dernier (posé par site.yml)."
}

locals {
  # Image construite (backstage/app, Tech Insights 227 et plugin Prometheus 393), figée « commit@sha256 » : l'étiquette
  # est le commit de backstage/app, l'empreinte celle relue au registre local (job registre-images, 127.0.0.1:5000).
  # L'image officielle ghcr.io/backstage/backstage 1.55.2 ne démarrait plus avec ce job (panne connue 20 :
  # app-config.production.yaml de l'image écrit listen en chaîne, ce job en objet) et n'accepte aucun plugin.
  # Nouvelle image pas encore construite : site.yml redonne l'image que le job sert déjà (panne connue 39) ; aucune
  # image servie encore : l'étiquette seule, que Docker ne trouve pas, et le job attend.
  backstage_image = var.image != "" ? var.image : "127.0.0.1:5000/empire-ia/backstage:${var.app_commit}"
  # renovate: datasource=docker depName=postgres
  postgres_image = "18.7@sha256:ee424c089b6914364967a22e5a14775073126c4ac9e6b4b2e377d48dfea46f4f"
  # data_dir des clients (roles/nomad/templates/nomad.hcl.j2) : le gabarit des fiches lit l'artefact par son chemin sur
  # l'hôte, seul chemin que le bac à sable des gabarits accepte (un chemin relatif est refusé, essai Nomad 1.10.5).
  nomad_data_dir = "/opt/nomad/data"
  url_maillage   = "http://100.64.0.2:7007"
  depot_fiches   = "https://raw.githubusercontent.com/ocyanbrown-dot/empire-ia-gitops"
}

job "backstage" {
  datacenters = ["empire"]
  type        = "service"
  # 01/01 : évincé à 12:40Z et 12:41Z par session-commande-* (priorité 60), issue #838. Nomad n'évince que les jobs
  # d'une priorité inférieure d'au moins 10.
  priority    = 55

  group "backstage" {
    count = 1

    # contrainte : plafond du VPS (CPU sous 30 %, [F-18]) : Backstage et sa base n'y vont jamais.
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    volume "postgres" {
      type            = "host"
      source          = "backstage-postgres"
      access_mode     = "single-node-writer"
      attachment_mode = "file-system"
    }

    network {
      # Port officiel de Backstage, fixe : l'adresse du maillage (baseUrl) ne change pas d'une allocation à l'autre.
      port "http" {
        static = 7007
      }
      # PostgreSQL : port choisi par Nomad (Langfuse a déjà le 5432 de la tour).
      port "pg" {}
    }

    # Découverte de services intégrée à Nomad (provider nomad). Pas de check_restart : nomad #28832 (grace ignoré par le
    # provider nomad en 2.1.1) tuerait Backstage pendant ses migrations du premier démarrage (backstage #24284,
    # MigrationLocked). Un plantage du processus reste relancé par le bloc restart.
    service {
      name     = "backstage"
      provider = "nomad"
      port     = "http"
      address  = "127.0.0.1"

      check {
        type     = "http"
        path     = "/.backstage/health/v1/readiness"
        interval = "30s"
        timeout  = "5s"
      }
    }

    service {
      name     = "backstage-postgres"
      provider = "nomad"
      port     = "pg"
      address  = "127.0.0.1"

      check {
        type     = "tcp"
        interval = "30s"
        timeout  = "5s"
      }
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "30s"
      mode     = "delay"
    }

    task "postgres" {
      driver = "docker"

      lifecycle {
        hook    = "prestart"
        sidecar = true
      }

      # Image 18 : PGDATA vaut /var/lib/postgresql/18/docker ; le volume se monte sur /var/lib/postgresql (et non plus
      # /var/lib/postgresql/data), sinon les données seraient écrites hors du volume (docker-library/postgres #1370, #1400).
      volume_mount {
        volume      = "postgres"
        destination = "/var/lib/postgresql"
      }

      config {
        image        = "postgres:${local.postgres_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part
        # resources.cpu, même quand la machine a du CPU libre (quota CFS, option officielle du pilote docker).
        cpu_hard_limit = true
        network_mode = "host"
        args         = ["-c", "listen_addresses=127.0.0.1", "-c", "port=${NOMAD_PORT_pg}"]
      }

      template {
        destination = "secrets/postgres.env"
        env         = true
        change_mode = "restart"
        data        = <<EOT
POSTGRES_PASSWORD={{ with nomadVar "nomad/jobs/backstage" }}{{ .postgres_password }}{{ end }}
EOT
      }

      kill_timeout = "60s"

      resources {
        cpu        = 200
        memory     = 256
        memory_max = 1024
      }

      logs {
        max_files     = 3
        max_file_size = 10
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

    task "backstage" {
      driver = "docker"

      artifact {
        source      = "${local.depot_fiches}/${var.fiches_commit}/docs/SLO_MODULES.json"
        destination = "local/fiches/SLO_MODULES.json"
        mode        = "file"
      }

      template {
        destination = "secrets/backstage.env"
        env         = true
        change_mode = "restart"
        data        = <<EOT
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT={{ env "NOMAD_PORT_pg" }}
POSTGRES_USER=postgres
POSTGRES_PASSWORD={{ with nomadVar "nomad/jobs/backstage" }}{{ .postgres_password }}{{ end }}
EOT
      }

      # Réglages ajoutés aux deux fichiers de l'image (app-config.yaml, app-config.production.yaml) : la dernière
      # configuration gagne, une liste remplace la précédente (doc « Writing Backstage Configuration Files »).
      template {
        destination = "local/app-config.empire.yaml"
        change_mode = "restart"
        data        = <<EOT
app:
  title: Empire IA
  baseUrl: ${local.url_maillage}
organization:
  name: Empire IA
backend:
  baseUrl: ${local.url_maillage}
  listen:
    host: 127.0.0.1
    port: {{ env "NOMAD_PORT_http" }}
  cors:
    origin: ${local.url_maillage}
    methods: [GET, HEAD, PATCH, POST, PUT, DELETE]
    credentials: true
  auth:
    # Sondes Gatus du VPS (backstage-catalogue, backstage-canari, backstage-temoin) : lecture de l'API du catalogue et
    # de Tech Insights sans jeton. Même exposition que l'invité ci-dessous : un seul utilisateur, maillage privé
    # seulement (127.0.0.1 servi par tailscale serve). Réglage officiel de backend-defaults (doc « Service to service
    # auth », dangerouslyDisableDefaultAuthPolicy). Décidé par Ocyan 19/12 23:53Z : « je dis oui » (issue #624).
    dangerouslyDisableDefaultAuthPolicy: true
auth:
  providers:
    guest:
      # Un seul utilisateur (Ocyan), joignable seulement sur le maillage privé ; sans ce réglage, l'invité est refusé
      # hors développement (plugin auth-backend-module-guest-provider) et l'image officielle ne laisse entrer personne.
      dangerouslyAllowOutsideDevelopment: true
integrations:
  github:
    # Dépôt public : aucun jeton, lecture anonyme de GitHub.
    - host: github.com
techdocs:
  builder: local
  generator:
    # Pas de Docker dans le conteneur : mkdocs-techdocs-core est déjà installé par le Dockerfile officiel.
    runIn: local
  publisher:
    type: local
catalog:
  rules:
    - allow: [Component, System, API, Resource, Location, Group, User, Domain]
  locations:
    - type: file
      target: /local/catalogue/modules.yaml
# Panne connue 42 (issue #711) : le module catalog de Scorecard 0.4.0 exige options.filter (son README ne le montre que
# par métrique), et Backstage refuse "à définir" comme clé de configuration ; null efface ces clés de l'image. Le
# gabarit du catalogue rend "à définir" vide, donc "missed" par emptyString : même résultat voulu.
scorecard:
  metricProviders:
    catalog:
      requiredAttributes:
        options:
          filter:
            kind: Component
          metrics:
            fiche_raison_d_etre: { statusMapping: { values: null } }
            fiche_mission: { statusMapping: { values: null } }
            fiche_question_live: { statusMapping: { values: null } }
            fiche_type: { statusMapping: { values: null } }
            fiche_objectif: { statusMapping: { values: null } }
            fiche_sli_requete: { statusMapping: { values: null } }
            fiche_slo_seuil: { statusMapping: { values: null } }
            fiche_fenetre: { statusMapping: { values: null } }
            fiche_verificateur: { statusMapping: { values: null } }
            fiche_canari: { statusMapping: { values: null } }
            fiche_sens_attendu: { statusMapping: { values: null } }
            fiche_proprietaire: { statusMapping: { values: null } }
            fiche_depend_de: { statusMapping: { values: null } }
EOT
      }

      # Fiches du catalogue : une entité Component par module de docs/SLO_MODULES.json. Les 13 champs de la fiche de la
      # charte (docs/CHARTE_STATUTS.md) sont en annotations empire-ia/* ; aucun récupérateur de faits officiel de Tech
      # Insights ne les lit encore (TROU, docs/PIECES_MAISON.md) ; un champ absent reste vide, jamais inventé. Un module qui a sa sonde slo-<service> (sonde_slo) porte
      # aussi les annotations du plugin Prometheus de Roadie (393) : prometheus.io/rule = la série OUI/NON lue par cette
      # sonde Gatus (roles/verite/templates/57-verite.yaml.j2, même requête), prometheus.io/alert + labels = ses alertes
      # SloBudget* ; sans virgule ni barre verticale, que le plugin prend pour des séparateurs.
      template {
        destination = "local/catalogue/modules.yaml"
        change_mode = "noop"
        data        = <<EOT
{{- with file (printf "%s/alloc/%s/%s/local/fiches/SLO_MODULES.json" "${local.nomad_data_dir}" (env "NOMAD_ALLOC_ID") (env "NOMAD_TASK_NAME")) | parseJSON }}
---
apiVersion: backstage.io/v1alpha1
kind: Group
metadata:
  name: ocyan
  title: Ocyan
spec:
  type: proprietaire
  children: []
---
apiVersion: backstage.io/v1alpha1
kind: System
metadata:
  name: empire-ia
  title: Empire IA
  description: "Modules du registre (docs/SLO_MODULES.json du dépôt empire-ia-gitops)"
spec:
  owner: group:default/ocyan
---
# Canari de Backstage (module 110, garde) : une fiche volontairement incomplète, sans aucune annotation empire-ia/*
# et sans description, toujours au catalogue. Les 13 métriques de la fiche de la charte (plugin Scorecard, module
# catalog, backstage/app/app-config.yaml) doivent la marquer « missed » ; la sonde Gatus backstage-canari le vérifie
# toutes les 15 min, et backstage-temoin vérifie qu'aucune ne l'est sur la fiche complète de Backstage (module-110).
# spec.type canari : hors du compte des modules.
apiVersion: backstage.io/v1alpha1
kind: Component
metadata:
  name: fiche-canari
  title: "Fiche canari (incomplète exprès)"
spec:
  type: canari
  lifecycle: canari
  owner: group:default/ocyan
  system: empire-ia
{{- range .modules }}
---
apiVersion: backstage.io/v1alpha1
kind: Component
metadata:
  name: module-{{ .numero }}
  title: {{ printf "%v. %v" .numero .module | toJSON }}
  description: {{ printf "Raison d'être : %v\n\nMission : %v\n\nQuestion live : %v" .raison_d_etre .mission .question_live | toJSON }}
  annotations:
    empire-ia/numero: {{ printf "%v" .numero | toJSON }}
    empire-ia/depot: {{ with .depot }}{{ printf "%v" . | toJSON }}{{ else }}""{{ end }}
    empire-ia/decision: {{ with .decision }}{{ printf "%v" . | toJSON }}{{ else }}""{{ end }}
    empire-ia/cle-sonde: {{ with .cle_sonde }}{{ printf "%v" . | toJSON }}{{ else }}""{{ end }}
    empire-ia/raison-d-etre: {{ with .raison_d_etre }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/mission: {{ with .mission }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/question-live: {{ with .question_live }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/type: {{ with .type }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/objectif: {{ with .objectif }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/sli-requete: {{ with .sli_requete }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/slo-seuil: {{ with .slo_seuil }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/fenetre: {{ with .fenetre }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/verificateur: {{ with .verificateur }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/canari: {{ with .canari }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/sens-attendu: {{ with .sens_attendu }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/proprietaire: {{ with .proprietaire }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/depend-de: {{ with .depend_de }}{{ printf "%v" . | regexReplaceAll "^à définir$" "" | toJSON }}{{ else }}""{{ end }}
    empire-ia/sonde-slo: {{ with .sonde_slo }}{{ printf "%v" . | toJSON }}{{ else }}""{{ end }}
{{- with .sonde_slo }}{{ $s := regexReplaceAll "^slo-" "" (printf "%v" .) }}
    prometheus.io/rule: {{ printf "min(1 - (slo:sli_error:ratio_derniere_mesure{sloth_service=%q} > bool on(sloth_id) (1 - slo:objective:ratio{sloth_service=%q})))" $s $s | toJSON }}
    prometheus.io/alert: "all"
    prometheus.io/labels: {{ printf "sloth_service=%v" $s | toJSON }}
{{- end }}
spec:
  type: module
  lifecycle: {{ with .decision }}{{ printf "%v" . | toJSON }}{{ else }}"inconnu"{{ end }}
  owner: group:default/ocyan
  system: empire-ia
{{- end }}
{{- end }}
EOT
      }

      config {
        image        = local.backstage_image
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : le conteneur ne dépasse jamais sa part
        # resources.cpu, même quand la machine a du CPU libre (quota CFS, option officielle du pilote docker).
        cpu_hard_limit = true
        network_mode = "host"
        command      = "node"
        args = ["packages/backend",
                "--config", "app-config.yaml",
                "--config", "app-config.production.yaml",
                "--config", "/local/app-config.empire.yaml"]
      }

      env {
        NODE_OPTIONS = "--max-old-space-size=1536"
      }

      kill_timeout = "30s"

      # Aucun chiffre officiel de RAM pour l'image (PLAN_MISE_EN_SERVICE.md, points connus) : 1 Gio réservé, 2 Gio au
      # plus (memory_max, surallocation de Nomad) ; la RAM réelle se lit au premier démarrage (nomad alloc status).
      # CPU : 1000 MHz (issue #838). À 300 (#801, 24/12), cpu_hard_limit freinait 43 à 53 % des périodes et des lectures
      # de Gatus dépassaient 10 s ; à 1000, 15 à 18 % et aucune à 10 s du 22 au 24/12. L'usage moyen ne suffit pas à
      # régler cette part : ce sont les pointes de Node que le plafond dur coupe.
      resources {
        cpu        = 1000
        memory     = 1024
        memory_max = 2048
      }

      logs {
        max_files     = 3
        max_file_size = 10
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
