# 31 StackStorm (StackStorm/st2, Apache-2.0) en job Nomad (Ocyan 19/12 ~19:23 « Convertis… stackstorm… en job
# nomade » ; [D-28], [R-23], [F-27] ; issue #652). Remplace le compose st2-docker de la tour (/mnt/hdd/stackstorm/
# st2-docker) par UN job Nomad, images officielles figées par empreinte, exactement les mêmes services qu'avant.
#
# Un seul groupe en réseau « bridge » : toutes les tâches partagent un même namespace réseau (comme le réseau privé
# du compose), donc se parlent sur 127.0.0.1 (mongo 27017, rabbitmq 5672, redis 6379, st2api 9101, st2auth 9100,
# st2stream 9102). Isolé de l'hôte : aucun conflit avec honcho-redis (127.0.0.1:6379) ni les autres services de la
# tour. Seul st2web est publié vers l'hôte (port 8686 : 0.0.0.0:8080 est déjà pris par un socket systemd sur
# 192.168.0.130, et aucun host_network n'est déclaré sur le client pour y lier le 8080 du maillage).
#
# contrainte tour : les données vivent sur la tour et n'y bougent pas —
#   - mongo/rabbitmq/redis : binds /mnt/hdd/stackstorm/data/{mongo,rabbitmq,redis} (override du compose) ;
#   - état st2 partagé : volumes Docker nommés du compose st2-docker_stackstorm-{keys,packs,packs-configs,virtualenvs,ssh} ;
#   - config/secret montés depuis /mnt/hdd/stackstorm/st2-docker/files (htpasswd, rbac, st2.docker.conf, scripts).
# Seuls tour/vps/portable_linux ont Docker ; les portables 1-4 n'en ont pas. La tour est le foyer fiable et toujours
# allumé où les données sont déjà : pas de copie, retour en arrière = relancer le compose.
#
# Bascule (faite à la main par la session) : arrêter le compose (docker compose stop, conteneurs et données gardés),
# puis `nomad job run`. Les deux ne tournent JAMAIS ensemble (mêmes données mongo/rabbitmq). Preuve : st2 répond + une
# exécution core.noop finit en succeeded. Retour : `nomad job stop stackstorm` puis `docker compose start` dans
# /mnt/hdd/stackstorm/st2-docker. Étapes : changements.d/stackstorm-nomad.md.

locals {
  # renovate: datasource=docker depName=mongo
  img_mongo = "mongo:4.4@sha256:4be76f674fc4b27859816811b8baa3c51830eb1dbf4ca81a51e26b79edd662ef"
  # renovate: datasource=docker depName=rabbitmq
  img_rabbitmq = "rabbitmq:3.12@sha256:4dc5d5a5076f7c458b7f3468e2282f329a8911cc3c31c4ed4aefcedb27917da2"
  # renovate: datasource=docker depName=redis
  img_redis = "redis:7.2@sha256:8ee762cfc4d740ebe5f1371b108487a129cf5fd68b40156d183fc17f0ae512dc"
  # renovate: datasource=docker depName=stackstorm/st2api
  img_st2api = "stackstorm/st2api:latest@sha256:67bae49d085da17b4761496b70376182d88e79f1efca65d9ff79821ca406f14e"
  # renovate: datasource=docker depName=stackstorm/st2auth
  img_st2auth = "stackstorm/st2auth:latest@sha256:4d78bb10f707fcbc189012538c4932bea3be548cbbe60b0c2af2178f79d595e7"
  # renovate: datasource=docker depName=stackstorm/st2stream
  img_st2stream = "stackstorm/st2stream:latest@sha256:a2bc50d7f5f4909a655272b1080cc50a9feee318074d61422b877a104a7447ba"
  # renovate: datasource=docker depName=stackstorm/st2scheduler
  img_st2scheduler = "stackstorm/st2scheduler:latest@sha256:890e96c2c4d9a301b40ccb239e4f53a49526deb3aced9974215fd3c39fc5fc42"
  # renovate: datasource=docker depName=stackstorm/st2workflowengine
  img_st2workflowengine = "stackstorm/st2workflowengine:latest@sha256:0fc50f762060579070cf8f6ed33a84a6f387db674584f448b86a81fe948a1756"
  # renovate: datasource=docker depName=stackstorm/st2actionrunner
  img_st2actionrunner = "stackstorm/st2actionrunner:latest@sha256:4bfd77236d8dd1e76f51f2a06a12dd5839f8311fa1fb6c5a70fb8d9bf8aa3102"
  # renovate: datasource=docker depName=stackstorm/st2rulesengine
  img_st2rulesengine = "stackstorm/st2rulesengine:latest@sha256:16c010caa06fbb7f82e2c2a1708ec1b2278c4598a9c379bb1f45bac1627aaf02"
  # renovate: datasource=docker depName=stackstorm/st2sensorcontainer
  img_st2sensorcontainer = "stackstorm/st2sensorcontainer:latest@sha256:f4e761b3792a23030eb27363c46949e7b9de9eb0dc1487e4f983decefa3f4891"
  # renovate: datasource=docker depName=stackstorm/st2notifier
  img_st2notifier = "stackstorm/st2notifier:latest@sha256:7f5b7dcc23b9e4e0ce322db2a4a2d9b177aaf8e9e4f1913791ee1e62134a0e00"
  # renovate: datasource=docker depName=stackstorm/st2timersengine
  img_st2timersengine = "stackstorm/st2timersengine:latest@sha256:7bb9c5773b704a743da2db879fe346117baa1d1d439d542e29fd20bbce5f3cc9"
  # renovate: datasource=docker depName=stackstorm/st2garbagecollector
  img_st2garbagecollector = "stackstorm/st2garbagecollector:latest@sha256:3a7e0d4b3af4311797472ac93a7401a94e77aebcd95dccfbab0e55b7cc667bad"
  # renovate: datasource=docker depName=stackstorm/st2web
  img_st2web = "stackstorm/st2web:latest@sha256:859ce1d54fc5ae17a6bae2d0afcd13eaca67684a9d80c41fbd369a4cc59893ea"

  st2_files     = "/mnt/hdd/stackstorm/st2-docker/files"
  st2_scripts   = "/mnt/hdd/stackstorm/st2-docker/scripts"
  st2_packs_dev = "/mnt/hdd/stackstorm/st2-docker/packs.dev"

  # st2.user.conf : seul écart au compose. Les tâches se parlent sur 127.0.0.1 (netns partagé du groupe bridge) au lieu
  # des noms de service du réseau Docker. Fusion st2.conf < st2.docker.conf < st2.user.conf.
  st2_user_conf = <<-EOT
    [database]
    host = 127.0.0.1

    [messaging]
    url = amqp://guest:guest@127.0.0.1:5672

    [coordination]
    url = redis://127.0.0.1:6379

    [auth]
    api_url = http://127.0.0.1:9101/
  EOT
}

job "stackstorm" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 60

  group "st2" {
    count          = 1
    shutdown_delay = "5s"

    # Données (binds /mnt/hdd/stackstorm/data), volumes Docker st2 (st2-docker_stackstorm-*) et fichiers de config/secret
    # (/mnt/hdd/stackstorm/st2-docker/files) y sont déjà ; Docker n'existe que sur tour/vps/portable_linux ; retirer la
    # contrainte obligerait à copier les données d'abord.
    # contrainte : tour seulement — [F-25.2] placement sur une machine nommée, avec sa raison écrite ci-dessus.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    network {
      mode = "bridge"
      port "web" {
        static = 8686
        to     = 80
      }
    }

    service {
      name     = "stackstorm-web"
      provider = "nomad"
      port     = "web"

      check {
        type     = "tcp"
        interval = "30s"
        timeout  = "5s"
        check_restart {
          limit = 5
          grace = "180s"
        }
      }
    }

    update {
      max_parallel      = 1
      health_check      = "checks"
      min_healthy_time  = "30s"
      healthy_deadline  = "10m"
      progress_deadline = "15m"
      auto_revert       = true
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "20s"
      mode     = "delay"
    }

    # ---------- services externes (backing) ----------
    task "mongo" {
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
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image          = local.img_mongo
        cpu_hard_limit = true
        mount {
          type   = "bind"
          source = "/mnt/hdd/stackstorm/data/mongo"
          target = "/data/db"
        }
      }
      resources {
        cpu        = 120
        memory     = 64
        memory_max = 640
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "rabbitmq" {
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
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image          = local.img_rabbitmq
        cpu_hard_limit = true
        mount {
          type   = "bind"
          source = "/mnt/hdd/stackstorm/data/rabbitmq"
          target = "/var/lib/rabbitmq"
        }
      }
      resources {
        cpu        = 120
        memory     = 48
        memory_max = 512
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "redis" {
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
      driver       = "docker"
      kill_timeout = "30s"
      config {
        image          = local.img_redis
        cpu_hard_limit = true
        mount {
          type   = "bind"
          source = "/mnt/hdd/stackstorm/data/redis"
          target = "/data"
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 192
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    # ---------- init : clé de chiffrement du datastore (idempotent, déjà présente) ----------
    task "st2makesecrets" {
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
        image   = local.img_st2actionrunner
        command = "/makesecrets.sh"
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/scripts/makesecrets.sh"
          target   = "/makesecrets.sh"
          readonly = true
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-keys"
          target = "/etc/st2/keys"
        }
      }
      resources {
        cpu    = 60
        memory = 48
      }
      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    # ---------- services st2 ----------
    task "st2api" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2api
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
        mount {
          type   = "bind"
          source = "/mnt/hdd/stackstorm/st2-docker/files/rbac"
          target = "/opt/stackstorm/rbac"
        }
        mount {
          type   = "bind"
          source = "/mnt/hdd/stackstorm/st2-docker/packs.dev"
          target = "/opt/stackstorm/packs.dev"
        }
        mount {
          type     = "volume"
          source   = "st2-docker_stackstorm-keys"
          target   = "/etc/st2/keys"
          readonly = true
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-packs-configs"
          target = "/opt/stackstorm/configs"
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-packs"
          target = "/opt/stackstorm/packs"
        }
      }
      resources {
        cpu        = 90
        memory     = 40
        memory_max = 448
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2auth" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2auth
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/htpasswd"
          target   = "/etc/st2/htpasswd"
          readonly = true
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 256
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2stream" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2stream
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 256
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2scheduler" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2scheduler
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
      }
      resources {
        cpu        = 90
        memory     = 40
        memory_max = 288
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2workflowengine" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2workflowengine
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
        mount {
          type     = "volume"
          source   = "st2-docker_stackstorm-keys"
          target   = "/etc/st2/keys"
          readonly = true
        }
      }
      resources {
        cpu        = 120
        memory     = 48
        memory_max = 352
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2actionrunner" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2actionrunner
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
        mount {
          type   = "bind"
          source = "/mnt/hdd/stackstorm/st2-docker/packs.dev"
          target = "/opt/stackstorm/packs.dev"
        }
        mount {
          type     = "volume"
          source   = "st2-docker_stackstorm-keys"
          target   = "/etc/st2/keys"
          readonly = true
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-packs-configs"
          target = "/opt/stackstorm/configs"
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-packs"
          target = "/opt/stackstorm/packs"
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-virtualenvs"
          target = "/opt/stackstorm/virtualenvs"
        }
        mount {
          type   = "volume"
          source = "st2-docker_stackstorm-ssh"
          target = "/home/stanley/.ssh"
        }
      }
      resources {
        cpu        = 300
        memory     = 48
        memory_max = 512
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2rulesengine" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2rulesengine
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 288
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2sensorcontainer" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2sensorcontainer
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/packs.dev"
          target   = "/opt/stackstorm/packs.dev"
          readonly = true
        }
        mount {
          type     = "volume"
          source   = "st2-docker_stackstorm-virtualenvs"
          target   = "/opt/stackstorm/virtualenvs"
          readonly = true
        }
        mount {
          type     = "volume"
          source   = "st2-docker_stackstorm-packs"
          target   = "/opt/stackstorm/packs"
          readonly = true
        }
        mount {
          type     = "volume"
          source   = "st2-docker_stackstorm-packs-configs"
          target   = "/opt/stackstorm/configs"
          readonly = true
        }
      }
      resources {
        cpu        = 72
        memory     = 40
        memory_max = 320
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2notifier" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2notifier
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 256
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2timersengine" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2timersengine
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 256
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2garbagecollector" {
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
      driver       = "docker"
      kill_timeout = "30s"
      template {
        data        = local.st2_user_conf
        destination = "local/st2.user.conf"
        change_mode = "restart"
      }
      config {
        image          = local.img_st2garbagecollector
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/files/st2.docker.conf"
          target   = "/etc/st2/st2.docker.conf"
          readonly = true
        }
        mount {
          type     = "bind"
          source   = "local/st2.user.conf"
          target   = "/etc/st2/st2.user.conf"
          readonly = true
        }
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 256
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }

    task "st2web" {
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
      driver       = "docker"
      kill_timeout = "20s"
      config {
        image          = local.img_st2web
        cpu_hard_limit = true
        mount {
          type     = "bind"
          source   = "/mnt/hdd/stackstorm/st2-docker/scripts/st2web-healthcheck.sh"
          target   = "/st2web-healthcheck.sh"
          readonly = true
        }
      }
      env {
        ST2_AUTH_URL   = "http://127.0.0.1:9100/"
        ST2_API_URL    = "http://127.0.0.1:9101/"
        ST2_STREAM_URL = "http://127.0.0.1:9102/"
        ST2WEB_HTTPS   = "0"
      }
      resources {
        cpu        = 60
        memory     = 40
        memory_max = 192
      }
      logs {
        max_files     = 3
        max_file_size = 10
      }
    }
  }
}
