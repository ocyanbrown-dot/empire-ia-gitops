# Registre LIVE des modules — généré par le système, écrit par personne (Ocyan 24/12 : « l'état live et réel, pas
# écrit par personne = vérité pure »). Ce job périodique relance outils/registre_live.py, qui interroge Prometheus
# (empire:module:niveau, calculé par le rôle verite) et rend une projection Markdown en lecture seule. Aucun humain
# ni agent n'écrit le fichier produit : seul le job le régénère, toutes les 15 minutes, à partir du live.
#
# Sur la tour : elle tient le checkout gitops (~/empire-ia-gitops, source du script) et Prometheus local (9095).
# raw_exec en tant que godadmin (propriétaire du checkout et du partage NFS ~/travail où le fichier est déposé).
# Écriture atomique (.tmp puis mv) pour qu'un lecteur ne voie jamais un fichier à moitié écrit.

job "registre-live" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    cron             = "*/15 * * * *"
    prohibit_overlap = true
  }

  # vps : non — le registre se génère sur la tour (checkout gitops local + Prometheus local), jamais sur le VPS.
  # contrainte : la tour tient le checkout gitops et Prometheus ; projection live écrite par aucun humain ni agent.
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "g" {
    count = 1

    task "generer" {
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

      config {
        command = "/bin/bash"
        args = [
          "-c",
          "python3 /home/godadmin/empire-ia-gitops/outils/registre_live.py > /home/godadmin/travail/relais/REGISTRE_LIVE.md.tmp && mv /home/godadmin/travail/relais/REGISTRE_LIVE.md.tmp /home/godadmin/travail/relais/REGISTRE_LIVE.md",
        ]
      }

      resources {
        cpu    = 100
        memory = 96
      }

      logs {
        max_files     = 3
        max_file_size = 5
      }
    }
  }
}
