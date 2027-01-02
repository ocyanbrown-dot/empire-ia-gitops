# 54 Registre CAPA + dérive : JUMEAU de derive-reference.nomad.hcl, à la granularité COUVERTURE CAPA.
# derive-reference compare les SÉLECTEURS des preuves ↔ les séries live (dérive de référence) ; ce relevé compare les
# SONDES GATUS rouges ↔ les lignes de docs/CAPA.md (couverture CAPA de la dérive opérationnelle). Une sonde restée rouge
# plus de 24 h sans ligne CAPA correspondante est une dérive NON DOCUMENTÉE : elle existe, personne ne l'a reliée à une
# classe d'erreur corrigée. Ce job la rend VISIBLE (empire_capa_non_couvertes + empire_capa_non_couverte{sonde,groupe} ;
# SIGNALE, ne force rien ; l'humain/agent documente).
#
# Sémantique EN SERVICE (décision issue #1067) : le MÉCANISME qui MESURE la couverture existe et ÉMET, PAS « couverture
# == 0 ». Le backlog (non_couvertes) est VISIBLE, jamais un gate du niveau, jamais fabriqué : aucune ligne CAPA ni liste
# d'exception n'est écrite pour forcer le vert. La VIE du mécanisme (il tourne, émet, frais, classe juste) est prouvée
# par empire_capa_rc, la fraîcheur, et le canari synthétique empire_capa_canari (rouge sans CAPA -> non couverte), puis
# par le SLO slo/capa.yaml.
#
# Détection : catalogue live des sondes lu de l'API Gatus du VPS (/api/v1/endpoints/statuses, 100.64.0.1:8090) ; fenêtre
# « rouge depuis 24 h » lue de Prometheus (max_over_time(gatus_results_endpoint_success[24h]) == 0), seule source avec
# 24 h d'historique (l'API Gatus ne garde qu'un court relevé). Les rouges par design (canaris/témoins) ou par décision
# (Hermès dormant, TABOU [D-43]) sont ENUMÉRÉS, exclus du décompte et émis à part (empire_capa_attendu_rouge), jamais une
# liste fourre-tout.
#
# La LOGIQUE vit une seule fois dans outils/derive_capa.py (du dépôt), jamais copiée ici : une copie serait une dérive du
# détecteur sur lui-même. Ce job exécute ce fichier depuis le clone du réconciliateur (la vérité DÉPLOYÉE), exactement
# comme derive-reference / derive-nomad / registre-coherence lisent DÉJÀ leurs données de ce clone ;
# tests/test_derive_capa.py importe et teste le MÊME fichier. Aucun eval/exec (barrière Semgrep py-eval-exec-dynamique) :
# un simple import.
#
# Clone du réconciliateur (/home/godadmin/.cache/empire-ia-gitops-tour, branche valide = origin/main, la vérité
# DÉPLOYÉE), JAMAIS ~/empire-ia-gitops (checkout de dev, divergent) : même invariant verrouillé que derive-reference.
# NON DESTRUCTEUR (patron Trivy #114) : si CAPA, l'API Gatus ou Prometheus est illisible, ou la réponse vide (scrape en
# retard / clone en cours de pull), le script sort sans rien écrire — le dernier bon relevé est gardé, jamais écrasé par
# une panne (la fraîcheur < 75 min de l'objectif gère l'obsolescence). python3 de la machine (bibliothèque standard
# seulement), aucun téléchargement.
#
# Sur la TOUR seulement (jumeau de derive-reference) : elle tient le clone du réconciliateur, Prometheus local (9095) ET
# son node_exporter (dont le relevé reçoit machine="tour"). raw_exec en root (patron Trivy #114 : seul root écrit dans le
# dossier node-exporter root:root 755 ; le job crée et réécrit lui-même empire_capa.prom, et lit le clone de godadmin que
# root lit sans peine). Pas de contrainte par attribut RAM : épinglé à la tour par nécessité de données, et reste petit
# (un fichier texte + des requêtes HTTP instantanées).

job "capa-couverture" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["*/15 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "g" {
    count = 1

    # contrainte : la tour tient le clone du réconciliateur + Prometheus + le node_exporter dont le relevé prend machine="tour".
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 1
      interval = "1h"
      delay    = "5m"
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 20
    }

    task "releve" {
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

      template {
        destination = "local/lancer.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<PYEOF
import sys
# Logique canonique UNIQUE du depot = outils/derive_capa.py, executee depuis le clone du reconciliateur (verite DEPLOYEE,
# tenue a jour par le reconciliateur). Jamais de copie embarquee : une copie serait une derive du detecteur sur lui-meme.
# tests/test_derive_capa.py importe et teste ce meme fichier. Aucun eval/exec : un import. -I retire le dossier du script
# (local/) de sys.path, donc "import derive_capa" ne peut resoudre que le module du clone insere ici (aucune ambiguite).
sys.path.insert(0, "/home/godadmin/.cache/empire-ia-gitops-tour/outils")
try:
    import derive_capa
except Exception:
    sys.exit(0)  # clone en cours de pull / module absent : garder le dernier bon releve (non destructeur)
derive_capa.main(sys.argv[1])
PYEOF
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-I", "local/lancer.py",
                   "/var/lib/prometheus/node-exporter/empire_capa.prom"]
      }

      env {
        HOME = "/home/godadmin"
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
