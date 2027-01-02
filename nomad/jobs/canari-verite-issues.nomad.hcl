# Module 591 canari-verite-issues (docs/SLO_MODULES.json) : canari DETERMINISTE du module 582 alertmanager-to-github.
# Calque du temoin maison de la fiche 55 (battements, job gatus-fonctions) : un module-temoin dont le NIVEAU calcule
# par Prometheus descend sous EN SERVICE (4) aux minutes 0-29 puis remonte a PROBATION EN SERVICE (4.5) aux minutes
# 30-59 de chaque heure. L'alerte ModuleSousEnService ouvre alors PUIS ferme son issue module-591 (Alertmanager,
# recepteur issues-github, alertmanager-to-github) -> au moins un appel issues-API 200 GARANTI par heure, ce qui rend
# le canari 5c de la fiche 582 (increase(github_api_requests_total{...status="200"}[1h]) > 0) lisible de facon
# deterministe. Le niveau n'est JAMAIS ecrit (charte regle 1) : la tache ne fait QUE publier sa phase d'horloge sur
# /metrics, Prometheus la lit et recalcule le niveau depuis la preuve de la fiche 591.
# Pilote docker, image officielle python:3.12-slim figee par empreinte (meme empreinte que gatus-fonctions). Reseau de
# l'hote : /metrics sur 127.0.0.1 (Prometheus est sur la tour), lu par nomad-services (etiquette prometheus) sous
# job="canari-verite-issues". Aucun jeton, aucun appel sortant. Pannes connues : docs/erreurs_connues/verite.md.

locals {
  python_image = "3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
}

job "canari-verite-issues" {
  datacenters = ["empire"]
  type        = "service"
  # Comme gatus-fonctions (#722) : au-dessus des session-commande (priorite 60 n'evince qu'au moins 10 en dessous) pour
  # que le battement du temoin ne soit pas repousse, sinon le canari du module 582 redeviendrait illisible.
  priority = 55

  group "canari" {
    count = 1

    # contrainte : /metrics lu sur 127.0.0.1 de la tour (Prometheus y est, comme gatus-fonctions) ; tient aussi le job hors du VPS ([F-18]).
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    network {
      port "metrics" {}
    }

    # Decouverte de services Nomad (provider nomad) ; l'etiquette « prometheus » fait lire /metrics par Prometheus de la
    # tour (nomad_sd_configs du role verite), sous job="canari-verite-issues".
    service {
      name     = "canari-verite-issues"
      provider = "nomad"
      port     = "metrics"
      address  = "127.0.0.1"
      tags     = ["prometheus", "verite"]
    }

    # Sante du deploiement par l'etat de la tache (aucun bloc check, hashicorp/nomad #28813).
    update {
      max_parallel      = 1
      health_check      = "task_states"
      min_healthy_time  = "20s"
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
    }

    restart {
      attempts = 10
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "canari" {
      driver = "docker"

      config {
        image = "python:${local.python_image}"
        # Plafond dur (Ocyan 19/12 03:26Z « respecter les limites ») : quota CFS, option officielle du pilote docker.
        cpu_hard_limit = true
        # Reseau de l'hote : /metrics sur 127.0.0.1 (Prometheus est sur la tour).
        network_mode = "host"
        args         = ["python3", "-u", "/local/canari_verite_issues.py"]
      }

      template {
        destination = "local/canari_verite_issues.py"
        perms       = "0755"
        change_mode = "restart"
        data        = <<EOT
#!/usr/bin/env python3
# Canari deterministe de verite-issues (module 591, docs/SLO_MODULES.json). Expose /metrics, lu par Prometheus de la
# tour (job nomad-services, etiquette prometheus) sous job="canari-verite-issues" :
#  - empire_canari_verite_issues_en_service : 1 aux minutes 30-59 UTC (le temoin se dit A EN SERVICE), 0 aux minutes
#    0-29 (sous EN SERVICE). Le 5c de la fiche 591 lit cette jauge ; le niveau calcule descend a 4 puis remonte a 4.5
#    chaque heure -> ModuleSousEnService ouvre puis ferme l'issue module-591 -> au moins un appel issues-API 200 par
#    heure -> le canari 5c du module 582 devient lisible de facon deterministe.
#  - empire_canari_verite_issues_batt_total : battement (le temoin est vivant).
# Aucun appel sortant, aucun jeton : le temoin ne declare que sa phase d'horloge. Bibliotheque standard seulement.
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BATT = 0

def boucle():
    global BATT
    while True:
        BATT += 1
        time.sleep(15)

def en_service():
    # minutes 30-59 : A EN SERVICE ; minutes 0-29 : sous EN SERVICE. Une demi-heure chacune, cadence 1 h = fenetre 1 h.
    return 1 if time.gmtime().tm_min >= 30 else 0

def page():
    return (
        "# HELP empire_canari_verite_issues_batt_total Battement du canari deterministe de verite-issues (module 591).\n"
        "# TYPE empire_canari_verite_issues_batt_total counter\n"
        "empire_canari_verite_issues_batt_total " + str(BATT) + "\n"
        "# HELP empire_canari_verite_issues_en_service 1 si le temoin se dit A EN SERVICE (minutes 30-59 UTC), 0 sinon.\n"
        "# TYPE empire_canari_verite_issues_en_service gauge\n"
        "empire_canari_verite_issues_en_service " + str(en_service()) + "\n"
    )

class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        corps = page().encode() if self.path.startswith("/metrics") else b"canari-verite-issues\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *a):
        return

def main():
    threading.Thread(target=boucle, daemon=True).start()
    hote = os.environ.get("ADRESSE", "127.0.0.1")
    port = int(os.environ["NOMAD_PORT_metrics"])
    ThreadingHTTPServer((hote, port), Page).serve_forever()

if __name__ == "__main__":
    main()
EOT
      }

      resources {
        cpu        = 50
        memory     = 64
        memory_max = 128
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
