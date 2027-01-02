# 272 Nomad : reprise ailleurs + photo de l'etat (resilience ZERO-PERTE). MOITIE REPRISE, la cible.
# Ce job service minuscule (un seul exemplaire) ne fait que dormir : il n'existe que pour etre deplace. La sonde
# nomad-reprise-sonde (job system sur la tour) arrete periodiquement SON allocation (nomad alloc stop, contenu : elle
# ne touche qu'a cette allocation-ci, rien d'autre) et mesure que Nomad en replace une neuve, en service, en moins de
# 5 min, de preference sur un AUTRE noeud. C'est la VRAIE reprise de Nomad (reschedule/placement), distincte de la
# reprise systemd en place du module 109 (canari-restart).
#
# restart attempts=0 : un arret n'est PAS relance en place sur le meme noeud ; il force une nouvelle ALLOCATION
# (reschedule), donc un vrai re-placement par le chef de Nomad. reschedule illimite, delai court : la cible doit
# toujours revenir. Empreinte negligeable (un sleep). raw_exec (sleep) : homogene, present partout, aucune image.
#
# vps : ce job PEUT tourner sur le VPS au sens materiel, mais on ecarte la classe « leger » pour respecter le plafond
# du VPS (55 %, [F-18]) et pour garder >= 2 noeuds eligibles (tour + portables) afin que « ailleurs » ait un sens.
job "canari-reprise" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 15

  group "canari" {
    count = 1

    # contrainte : Linux (sleep via raw_exec sur un hote Linux du maillage).
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }
    # Ecarter « leger » garde >= 2 noeuds eligibles (tour + portables) pour que « ailleurs » ait un sens, et respecte
    # le plafond du VPS (55 %, [F-18]).
    # contrainte : plafond du VPS (55 %, [F-18]) : la cible va sur la tour ou un portable, jamais sur la classe « leger ».
    constraint {
      attribute = "${node.class}"
      operator  = "!="
      value     = "leger"
    }

    # Un arret force une nouvelle allocation (reschedule), pas une relance en place.
    restart {
      attempts = 0
      mode     = "fail"
    }

    # La cible doit toujours revenir, indefiniment, vite.
    reschedule {
      delay          = "5s"
      delay_function  = "constant"
      unlimited      = true
    }

    task "dort" {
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

      config {
        command = "/bin/sleep"
        args    = ["infinity"]
      }

      resources {
        cpu    = 20
        memory = 16
      }

      logs {
        max_files     = 1
        max_file_size = 1
      }
    }
  }
}
