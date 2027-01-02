# 346 healthchecks (healthchecks/healthchecks, BSD-3-Clause, décidé par Ocyan 16/12 21:03Z) : veilleur dead-man's-switch
# AUTO-HÉBERGÉ. Rôle métier : crier par un AUTRE chemin si Gatus, le relais d'alertes ou ntfy se taisent. Chaque service
# surveillé pingue un check à cadence fixe ; un battement manquant fait passer le check à « down » et déclenche une alerte
# (< 3 min). L'export Prometheus de healthchecks publie hc_check_up{...} par check (lu par le Prometheus de la tour).
# Le veilleur EXTERNE, hors cluster, est le module #350 (healthchecks.io) : séparé exprès (si la tour tombe, #350 crie).
#
# tour : placé sur la tour (hub toujours allumé, disque pour la base SQLite). Indépendance voulue : ntfy et Gatus vivent
#        sur le VPS, donc une panne VPS (qui tuerait ntfy+Gatus) est vue depuis la tour. Volume nommé empire_healthchecks_donnees
#        (base SQLite des checks et des intégrations) : jamais recréé vide.
#
# Réseau (vérifié en direct 29/12) : l'image lie gunicorn sur 0.0.0.0:8000 FIXE (la variable PORT est ignorée par run.sh).
#        Le port 8000 de l'hôte-tour est déjà pris par honcho, donc PAS de network_mode=host : bridge CNI (patron honcho /
#        stackstorm), Nomad mappe l'hôte 8114 -> conteneur 8000. Sonde de santé officielle : /health rend 200 (vu dans les
#        logs de l'image). CONFIRMÉ en direct 29/12 : un port bridge-mappé de la tour est joignable depuis le VPS au
#        maillage 100.64.0.2 (le DNAT bridge publie sur toutes les interfaces). SITE_ROOT = http://100.64.0.2:8114.
#
# Secret hors-Git (dépôt PUBLIC) : SECRET_KEY (clé Django de session) est lu dans la variable Nomad « nomad/jobs/healthchecks »
#        (API /v1/var, posée une fois au bootstrap depuis ~/.config/empire/healthchecks.env de la tour, 0600, jamais Git).
#        Tant que la variable n'existe pas, le gabarit reste vide : SECRET_KEY absent => healthchecks refuse de démarrer et
#        Nomad relance (bloc restart). Rien ne tourne tant que le secret n'est pas posé, et rien de secret n'est dans Git.
#
# Image figée par empreinte (contrat + démarrage vérifiés en direct 29/12 : migrations OK, base SQLite /data/hc.sqlite créée).
# Étapes et retour arrière : changements.d/healthchecks-nomad.md. Pannes connues : docs/erreurs_connues/healthchecks.md.

locals {
  # renovate: datasource=docker depName=healthchecks/healthchecks
  healthchecks_image = "latest@sha256:b9bbb91f605a57715808cb0c356e7e426727cd0223cc4138d1d2ef07b073f09b"
  # Adresse de maillage visée (les services surveillés du VPS, Gatus canari-healthchecks et le scrape la lisent).
  healthchecks_adresse = "100.64.0.2"
  healthchecks_port    = 8114
}

job "healthchecks" {
  datacenters = ["empire"]
  type        = "service"
  # Veilleur : ne doit pas être évincé à la légère sur la tour saturée, sans écraser ntfy (75) ni porte-litellm (80).
  priority = 70

  group "healthchecks" {
    count          = 1
    shutdown_delay = "5s"

    # contrainte : base SQLite et adresse sur la tour seulement (volume nommé empire_healthchecks_donnees)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Bridge CNI (patron honcho/stackstorm) : hôte 8114 -> conteneur 8000 (port fixe de l'image). 8000 hôte = pris par honcho.
    network {
      mode = "bridge"
      port "http" {
        static = 8114
        to     = 8000
      }
    }

    service {
      name     = "healthchecks"
      provider = "nomad"
      port     = "http"
      # Adresse annoncée au maillage (bridge joignable au maillage depuis le VPS, CONFIRMÉ en direct 29/12).
      address = local.healthchecks_adresse

      # Santé lue par Nomad : /health rend 200 (vérifié dans les logs de l'image). La preuve de bout en bout
      # (silence -> alerte) reste le canari canari-healthchecks, lancé de la tour.
      check {
        type     = "http"
        path     = "/health"
        interval = "30s"
        timeout  = "5s"

        # Tour chargée, 02/01 : toujours pas démarré 135 s après son départ, puis remplacé (#402). À 90 s, Nomad peut
        # tuer le veilleur en plein démarrage. Même délai que graphiti-mcp (#1151).
        check_restart {
          limit = 3
          grace = "5m"
        }
      }
    }

    # Une seule copie sur le volume : l'ancienne allocation s'arrête avant la nouvelle ; une version qui ne devient pas
    # saine est remplacée par la précédente.
    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "20s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    # Battement Nomad raté par la tour (CPU saturé) : sans ce bloc, l'allocation est déclarée perdue et remplacée. Le
    # 01/01 vers 22:20Z, le veilleur a été remplacé au milieu du cycle du canari (silence de 160 s), cycle raté (#654).
    # Nomad attend 10 min et garde l'allocation ; replace = false : jamais deux copies sur la même base SQLite.
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    task "healthchecks" {
      driver       = "docker"
      kill_timeout = "30s"

      config {
        image = "healthchecks/healthchecks:${local.healthchecks_image}"

        # Base SQLite sur un volume Docker nommé : jamais recréée vide. « volume » (pas bind relatif) sinon base vide
        # (leçon graphiti : bug HCL bind relatif). DB_NAME pointe dans ce montage (sans quoi « unable to open database
        # file », vérifié en direct au test de démarrage du 29/12).
        mount {
          type   = "volume"
          source = "empire_healthchecks_donnees"
          target = "/data"
        }

        # L'image a un HEALTHCHECK Docker interne (/health) ; la santé autoritaire est celle du bloc service (même /health).
        healthchecks {
          disable = true
        }
      }

      env {
        TZ                = "America/Toronto"
        DB                = "sqlite"
        DB_NAME           = "/data/hc.sqlite"
        SITE_ROOT         = "http://100.64.0.2:8114"
        SITE_NAME         = "Empire healthchecks"
        ALLOWED_HOSTS     = "100.64.0.2,localhost,tour"
        REGISTRATION_OPEN = "False"
        DEBUG             = "False"
      }

      # SECRET_KEY (clé Django) : variable Nomad posée au bootstrap depuis le fichier 0600 de la tour, jamais Git. Tant
      # qu'elle est absente, le gabarit est vide => healthchecks ne démarre pas (et rien de secret n'est dans le dépôt).
      template {
        data        = <<-EOT
        {{ with nomadVar "nomad/jobs/healthchecks" }}SECRET_KEY={{ .SECRET_KEY }}{{ end }}
        EOT
        destination = "secrets/healthchecks.env"
        env         = true
        change_mode = "restart"
      }

      # Ressources de départ (prudentes) : Django + gunicorn + SQLite. À right-size en direct après mesure (discipline
      # saturation-tour) sur tache_nomad:cpu_mhz:pic_1j. memory_max généreux pour la migration au premier démarrage.
      resources {
        cpu        = 100
        memory     = 128
        memory_max = 512
      }

      logs {
        max_files     = 3
        max_file_size = 10
      }

      # Route naturelle (FOCUS point 3, issue #635) : jeton signé par Nomad et variables standard des SDK, comme chaque
      # tâche (healthchecks n'appelle aucun modèle ; le bloc est le même partout).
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
