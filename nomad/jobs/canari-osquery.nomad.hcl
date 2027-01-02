# 112 osquery : canari de DÉTECTION (pas un simple « osquery répond »). Chaque heure, le job plante une fausse pièce
# maison dans /run (empire-canari-maison-osquery-<horodatage>-<pid>), lance de VRAIES requêtes osquery (count(*) des
# tables processes et deb_packages) ET surtout RETROUVE la pièce plantée via la table file d'osquery
# (SELECT path FROM file WHERE path = <témoin>), puis la RETIRE (rien de définitif). Verdict vert seulement si les
# requêtes rendent du non-vide ET si osquery a bien retrouvé la pièce plantée : c'est la preuve qu'osquery DÉTECTE un
# fichier nouvellement apparu, pas seulement qu'il tourne. Le relevé va dans le collecteur textfile de node_exporter de
# la tour (empire_osquery_canari_ok + empire_osquery_canari_horodatage) : aucune dépendance Gatus, aucun secret dans le
# job. NON DESTRUCTEUR (patron Trivy #114 / #48) : le job écrit toujours son verdict de fin, mais le collecteur garde le
# dernier relevé entre deux exécutions ; la fraîcheur (< 75 min) gère l'obsolescence côté SLO.
#
# Sur la TOUR seulement (osquery y est installé, node_exporter de la tour reçoit machine="tour" ; le VPS a ses propres
# battements preuve-osquery-vps). raw_exec en root : seul root écrit dans /var/lib/prometheus/node-exporter (root:root
# 755), comme #48 et le relevé Trivy. Minuscule (quelques requêtes osqueryi locales, aucune sortie réseau).
# vps : osquery sur le VPS est prouvé par les battements preuve-osquery-vps ; ce canari de détection reste sur la tour.

job "canari-osquery" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    # chaque heure, minute 17 (hors des :00 encombrés) ; la fiche exige « retrouvé au moins 1 fois par heure ».
    cron             = "17 * * * *"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : osquery + le node_exporter dont le relevé prend machine="tour" sont sur la tour ; jamais une petite machine.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "canari" {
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
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        SORTIE=/var/lib/prometheus/node-exporter/empire_osquery_canari.prom
        osq=/usr/bin/osqueryi
        [ -x "$osq" ] || osq=osqueryi

        ecrire() {  # $1 = 0|1 (verdict du canari) ; écriture directe (dossier root:root, comme #48)
          ts=$(date +%s)
          {
            echo "# HELP empire_osquery_canari_ok Canari de detection osquery (1 = piece maison plantee RETROUVEE par la table file ET requetes non vides)."
            echo "# TYPE empire_osquery_canari_ok gauge"
            echo "empire_osquery_canari_ok $1"
            echo "# HELP empire_osquery_canari_horodatage Heure du dernier passage du canari osquery (secondes Unix)."
            echo "# TYPE empire_osquery_canari_horodatage gauge"
            echo "empire_osquery_canari_horodatage $ts"
          } > "$SORTIE"
        }

        compte() { "$osq" --json "$1" 2>/dev/null | grep -o '"n":"[0-9][0-9]*"' | grep -o '[0-9][0-9]*' | head -n1; }

        # 1. Planter la fausse piece maison dans /run (tmpfs).
        temoin="/run/empire-canari-maison-osquery-$(date +%s)-$$"
        if ! : > "$temoin" 2>/dev/null; then echo "temoin non plante"; ecrire 0; exit 1; fi

        # 2. Requetes REELLES + recherche de la piece plantee par la table file d'osquery.
        np=$(compte "SELECT count(*) AS n FROM processes;")
        dp=$(compte "SELECT count(*) AS n FROM deb_packages;")
        trouve=$("$osq" --json "SELECT path FROM file WHERE path = '$temoin';" 2>/dev/null)

        # 3. Retrait de la piece (rien de definitif).
        rm -f "$temoin"
        echo "processes=$np deb_packages=$dp"

        # 4. Verdict : requetes non vides ET piece plantee retrouvee par osquery.
        if [ -n "$np" ] && [ "$np" -gt 0 ] 2>/dev/null \
           && [ -n "$dp" ] && [ "$dp" -gt 0 ] 2>/dev/null \
           && echo "$trouve" | grep -qF "$temoin"; then
          echo "CANARI_OSQUERY_OK : $np processus, $dp paquets deb, piece maison RETROUVEE par la table file"
          ecrire 1
        else
          echo "CANARI_OSQUERY_ECHEC : np=$np dp=$dp trouve=$trouve"
          ecrire 0
          exit 1
        fi
        EOT
      }

      config {
        command = "/bin/sh"
        args    = ["local/canari.sh"]
      }

      resources {
        cpu    = 100
        memory = 96
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
