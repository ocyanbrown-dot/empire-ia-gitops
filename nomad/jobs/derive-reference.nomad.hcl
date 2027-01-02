# 48 Registre des modules / catalogue de services : JUMEAU de registre-coherence.nomad.hcl, à la granularité RÉFÉRENCE.
# registre-coherence compare les NUMÉROS de module (oubliés + orphelins) registre<->live ; ce relevé compare les
# SÉLECTEURS cités dans les preuves. C'est le 3e pilier de l'auto-guérison (réconciliateur de dérive-de-référence) : la
# classe de panne SILENCIEUSE du découplage #1027/#348 (Prefect). Quand une adresse/série change et qu'une fiche garde
# l'ancienne dans le champ « source » d'un bloc de preuve, la preuve devient ILLISIBLE (règle 3 : série absente ne monte
# ni ne tombe), le module GARDE son niveau, ModuleDescend ne part PAS, aucune alerte ne réveille d'enquêteur. Personne ne
# le voit. Ce job le rend VISIBLE : empire_reference_morte{numero,niveau} (SIGNALE, ne force rien ; l'humain/agent tranche
# le sens, jamais « le plus récent gagne »).
#
# Détection : pour chaque fiche « décidé » non retirée, chaque bloc de preuve gaté (installe/démarre/répond/canari) qui
# cite une « source » (sonde de présence PromQL), on évalue la source SUR UNE FENÊTRE (count_over_time((SOURCE)[7h:1m]))
# et non à l'instant T. Une sonde instantanée confond « sélecteur mort » (vraie dérive, ex Prefect http://127.0.0.1:4200
# après #1027) et « série réelle momentanément périmée » (canari à faible cadence, gatus VPS stale) : mesuré en direct le
# 01/01, instantané = 313 fausses « mortes ». Une source est MORTE ssi elle ne matche AUCUNE série à
# AUCUN pas de la fenêtre. On ne SIGNALE que la classe silencieuse : source morte ET le module tient déjà le palier que
# ce bloc garde (installe≥2, démarre≥3, répond≥4, canari≥4.5). Sous ce palier, une source morte est normale (module
# DÉCIDÉ pas encore bâti) : 312 des 313 sources mortes du 01/01 étaient des modules non bâtis, jamais une dérive.
#
# La LOGIQUE vit une seule fois dans outils/derive_reference.py (du dépôt), jamais copiée ici : une copie serait
# elle-même une dérive de référence du détecteur sur lui-même. Ce job exécute ce fichier depuis le clone du
# réconciliateur (la vérité DÉPLOYÉE), exactement comme registre-coherence et derive-nomad lisent DÉJÀ leurs données de
# ce clone ; tests/test_derive_reference.py importe et teste le MÊME fichier. Aucun eval/exec (barrière Semgrep
# py-eval-exec-dynamique) : un simple import.
#
# Clone du réconciliateur (/home/godadmin/.cache/empire-ia-gitops-tour, branche valide = origin/main, la vérité
# DÉPLOYÉE), JAMAIS ~/empire-ia-gitops (checkout de dev, divergent) : même invariant verrouillé que registre-coherence
# (tests/test_registre_coherence_source.py) et derive-nomad. NON DESTRUCTEUR (patron Trivy #114) : si le registre ou
# Prometheus est illisible, la réponse vide, une évaluation échoue, ou le module est absent du clone (pull en cours), le
# script sort sans rien écrire — le dernier bon relevé est gardé, jamais écrasé par une panne (la fraîcheur < 75 min de
# l'objectif gère l'obsolescence). python3 de la machine (bibliothèque standard seulement), aucun téléchargement.
#
# Sur la TOUR seulement (jumeau de registre-coherence / registre-live) : elle tient le clone du réconciliateur, Prometheus
# local (9095) ET son node_exporter (dont le relevé reçoit machine="tour"). raw_exec en root (patron Trivy #114 : seul
# root écrit dans le dossier node-exporter root:root 755 ; le job crée et réécrit lui-même empire_reference.prom, et lit
# le clone de godadmin que root lit sans peine). Pas de contrainte par attribut RAM (#736) : épinglé à la tour par
# nécessité de données, jamais placé sur une petite machine, et reste petit (un JSON + des requêtes HTTP instantanées).

job "derive-reference" {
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
# Logique canonique UNIQUE du depot = outils/derive_reference.py, executee depuis le clone du reconciliateur (verite
# DEPLOYEE, tenue a jour par le reconciliateur). Jamais de copie embarquee : une copie serait une derive de reference
# du detecteur sur lui-meme. tests/test_derive_reference.py importe et teste ce meme fichier. Aucun eval/exec : un
# import. -I retire le dossier du script (local/) de sys.path, donc "import derive_reference" ne peut resoudre que le
# module du clone insere ici (aucune ambiguite avec ce lanceur).
sys.path.insert(0, "/home/godadmin/.cache/empire-ia-gitops-tour/outils")
try:
    import derive_reference
except Exception:
    sys.exit(0)  # clone en cours de pull / module absent : garder le dernier bon releve (non destructeur)
derive_reference.main(sys.argv[1])
PYEOF
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-I", "local/lancer.py",
                   "/var/lib/prometheus/node-exporter/empire_reference.prom"]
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
