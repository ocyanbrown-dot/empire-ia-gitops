# Canari de check_restart (fiche 116 de docs/SLO_MODULES.json, charte niveau 5 condition d ; Ocyan 19/12 19:05Z, le socle
# fondateur d'abord). Une tâche témoin dont la sonde de vie échoue exprès : son service annonce le port « sonde », où rien
# n'écoute (node_exporter écoute sur le port « vrai »), donc la sonde TCP de Nomad échoue et check_restart doit relancer
# la tâche. Le bloc restart borne la boucle : 2 relances par 30 min (mode delay), puis attente de la fenêtre suivante. La
# preuve de travail lit une fenêtre de 1 h : à 6 h, elle était vide entre deux passages et son retour faisait descendre le
# module 116 de 5 à 4.5 sans panne (#820). Sans charge (cpu_hard_limit, 50 MHz : sous 50, quota CFS < 1 ms, voir erreurs connues).
#
# Rien à lui : image officielle prom/node-exporter déjà en cache (même empreinte que le job node-exporter). Sonde du
# fournisseur nomad (sans Consul) : check_restart y est pris en charge depuis Nomad 1.4. Mesure : chaque relance incrémente
# nomad.client.allocs.restart (client/allocrunner/taskrunner/task_runner.go v2.1.1, lu le 19/12), lu par le Prometheus de
# la tour (job nomad).
# Pannes connues : docs/erreurs_connues/nomad.md (#28813 : sonde HTTP du fournisseur nomad lancée trop souvent ; ici une
# sonde TCP vers un port fermé, refus immédiat, sans coût).

job "canari-relance" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 20

  group "canari" {
    count = 1

    # contrainte : plafond du VPS (55 %, [F-29]) : le témoin va sur la tour ou un portable, jamais sur la classe « leger »
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # contrainte : matériel : Docker installé et sain sur la machine (image officielle, cpu_hard_limit)
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    network {
      port "vrai" {}
      port "sonde" {}
    }

    service {
      name     = "canari-relance"
      provider = "nomad"
      port     = "sonde"

      check {
        type     = "tcp"
        interval = "30s"
        timeout  = "2s"

        check_restart {
          limit = 2
          grace = "30s"
        }
      }
    }

    restart {
      attempts = 2
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "temoin" {
      driver = "docker"

      config {
        cpu_hard_limit = true
        image          = "prom/node-exporter:v1.13.1@sha256:7296504d4ada44b7d7ab4431e27e9f9900d8488f8d55842f4b12ae2704e16dfe"
        ports          = ["vrai"]
        args           = ["--web.listen-address=:${NOMAD_PORT_vrai}", "--collector.disable-defaults"]
      }

      resources {
        cpu    = 50
        memory = 32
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
