# 112 osquery (osquery/osquery ★23 879) : canari de bout en bout (charte, niveau 5 condition d).
# Une fois par jour (heure de Toronto), ce job prouve qu'osquery NE FAIT PAS que répondre : il remonte un fait VIVANT
# fraîchement posé sur la machine. Il :
#   1. plante un fichier témoin /run/empire-canari-maison-osquery-<epoch>-<pid>, nommé comme une « pièce maison »
#      (exactement ce qu'osquery doit dénicher : une pièce absente du registre) ;
#   2. interroge osquery comme une base de données, requêtes RÉELLES, résultats qui doivent être NON VIDES :
#        - SELECT count(*) FROM processes  (> 0 : la table des processus répond) ;
#        - SELECT count(*) FROM deb_packages  (> 0 : l'inventaire des paquets répond) ;
#        - SELECT path FROM file WHERE path = '<témoin>'  (doit rendre EXACTEMENT le témoin planté : osquery lit l'état
#          vivant du disque, pas un cache ; la table « file » ne peut pas s'auto-trouver via la ligne de commande
#          d'osqueryi, contrairement à un LIKE sur « processes », donc aucun faux positif) ;
#   3. retire le témoin (rien n'est laissé, rien n'est supprimé de définitif : /run est un tmpfs) ;
#   4. pousse le battement Gatus modules_osquery-canari avec success=true SEULEMENT si les trois requêtes sont non vides
#      ET si le témoin a été retrouvé ; sinon success=false avec la raison. La preuve n'est jamais le code de sortie seul.
#
# raw_exec sur la tour : osqueryi est un binaire de l'hôte (rôle osquery, play « Découverte du système »), pas une image ;
# il doit lire les vrais processus, paquets et fichiers de la machine. L'agent Nomad de la tour tourne en root (paquet
# officiel HashiCorp), ce qui donne à osqueryi l'accès complet aux tables. Gatus n'est pas ouvert sur le maillage : le
# battement passe par le tunnel gatus-vers-tour (127.0.0.1:18090), présent sur la tour seulement.
# Le jeton Gatus vient de la variable Nomad « nomad/jobs/canari-osquery » (play « Jobs Nomad », jamais dans Git).
# Pannes connues : docs/erreurs_connues/nomad.md (raw_exec sans limite CPU dure).

job "canari-osquery" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["23 4 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : osqueryi posé par le rôle osquery (vps:tour) ET tunnel gatus-vers-tour (127.0.0.1:18090) : la tour.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    # La prochaine exécution périodique arrive dans 24 h : un échec reste un échec, visible dans le battement rouge.
    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "canari" {
      driver       = "raw_exec"
      kill_timeout = "10s"

      # Pas de « user » : la tâche tourne sous l'utilisateur de l'agent Nomad de la tour (root), nécessaire pour les
      # tables complètes d'osquery. Elle n'écrit qu'un fichier témoin dans /run qu'elle retire aussitôt.
      # raw_exec n'a AUCUN isolement de système de fichiers : le script est à ${NOMAD_TASK_DIR}/canari.sh
      # (p. ex. /opt/nomad/data/alloc/<id>/canari/local/canari.sh), PAS à /local. Un « /local/canari.sh »
      # absolu n'existe pas sur l'hôte → /bin/sh ne peut pas l'ouvrir → sortie 2 (dash). Chemin relatif au
      # répertoire de tâche, comme les autres jobs raw_exec.
      config {
        command = "/bin/sh"
        args    = ["local/canari.sh"]
      }

      template {
        destination = "local/canari.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        cle="modules_osquery-canari"
        gatus="http://127.0.0.1:18090/api/v1/endpoints/$cle/external"
        pousse() {
          curl -fsS --max-time 20 -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "$gatus?$1" >/dev/null 2>&1 || echo "battement Gatus non envoyé"
        }

        osq=/usr/bin/osqueryi
        [ -x "$osq" ] || osq=osqueryi

        # Entier d'un « select count(*) as n ... » (chaîne vide si la requête ne rend rien).
        compte() {
          "$osq" --json "$1" 2>/dev/null | grep -o '"n":"[0-9][0-9]*"' | grep -o '[0-9][0-9]*' | head -n1
        }

        # 1. Témoin « pièce maison » planté dans /run (tmpfs).
        temoin="/run/empire-canari-maison-osquery-$(date +%s)-$$"
        if ! : > "$temoin" 2>/dev/null; then
          pousse "success=false&error=temoin-non-plante"; exit 1
        fi

        # 2. Requêtes RÉELLES, résultats non vides.
        np=$(compte "SELECT count(*) AS n FROM processes;")
        dp=$(compte "SELECT count(*) AS n FROM deb_packages;")
        trouve=$("$osq" --json "SELECT path FROM file WHERE path = '$temoin';" 2>/dev/null)

        # 3. Retrait du témoin (rien de définitif).
        rm -f "$temoin"

        echo "processes=$np deb_packages=$dp"
        echo "file: $trouve"

        # 4. Verdict : les trois non vides ET le témoin retrouvé.
        if [ -z "$np" ] || [ "$np" -le 0 ] 2>/dev/null; then
          pousse "success=false&error=processes-vide"; exit 1
        fi
        if [ -z "$dp" ] || [ "$dp" -le 0 ] 2>/dev/null; then
          pousse "success=false&error=deb-packages-vide"; exit 1
        fi
        if ! echo "$trouve" | grep -qF "$temoin"; then
          pousse "success=false&error=temoin-non-retrouve"; exit 1
        fi
        echo "CANARI_OSQUERY_OK : $np processus, $dp paquets deb, témoin maison retrouvé par la table file"
        pousse "success=true"
        EOT
      }

      # GATUS_TOKEN passe par l'environnement, jamais par les arguments.
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-osquery" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }

      resources {
        cpu    = 100
        memory = 96
      }

      # Journaux sous le disque de 10 Mo du groupe : Nomad garde sinon 10 fichiers de 10 Mo et refuse le job
      # (« log storage (100 MB) must be less than requested disk capacity (10 MB) »).
      logs {
        max_files     = 1
        max_file_size = 1
      }
    }
  }
}
