# Relevé du passage root de la tour (19/12, incident docs/erreurs_connues/gitops_racine.md ligne 7). Le passage root
# automatique de la tour (empire-gitops-racine.service, root, environ une fois par heure) échoue à son essai à blanc à
# chaque fois (Gatus gitops_racine-tour rouge « essai ») : il n'applique rien, pas même le changement qui publierait son
# résumé dans /var/lib/empire-ia (PR 528). Son résumé et ses journaux sont dans /var/log/empire-gitops-racine (0750,
# root:root), illisibles par godadmin : personne ne voit quelle tâche échoue, et toute réparation du script root attend
# justement un passage root réussi (la poule et l'œuf).
#
# Ce job lit ces fichiers sans attendre le passage root : lecture seule, rien n'est modifié sur la machine. Il n'écrit
# que des extraits dans le dossier partagé de l'allocation (alloc/data/racine.txt) :
#   - dernier.txt en entier (le script root n'y met déjà que les bilans et les lignes fatales coupées à 300 caractères) ;
#   - de essai.log et de application.log : au plus 5 échecs, chacun avec la dernière ligne « TASK [...] » au-dessus,
#     coupés à 300 caractères, et la ligne de bilan « tour : ok=... ».
# Jamais la sortie --diff ni les journaux entiers : ils peuvent contenir de la configuration rendue. Seules les lignes
# qui COMMENCENT par « fatal: [ », « failed: [ », « ERROR! » ou « [ERROR] » sont prises : une ligne de différence
# commence par +, - ou une espace, aucune ne passe.
# Le premier play de site.yml lit ce fichier par l'API officielle de Nomad (/v1/client/fs/cat), comme pour Trivy, et en
# fait etat/racine_releve_tour.txt sur le VPS.
#
# Pas un module du registre : un relevé de diagnostic, sans logiciel à lui (sh, awk, head et cut d'Ubuntu, déjà sur la
# tour), qui disparaît quand le passage root redevient lisible par son propre résumé public. La comparaison au marché
# de [R-25] vise les modules ; il n'y a ici rien à comparer (aucun binaire, aucune image, aucun téléchargement).
#
# Type « batch » périodique toutes les 15 min (heure de Toronto), jamais deux à la fois (prohibit_overlap), priorité
# basse (20) : tout autre travail passe avant. Quelques millisecondes de processeur par exécution.
# Pannes connues : docs/erreurs_connues/nomad.md (ligne 22, raw_exec sans limite CPU dure) et
# docs/erreurs_connues/gitops_racine.md (ligne 7).

job "racine-releve" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["*/15 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "releve" {
    # contrainte : lit le journal root du passage de la tour sur son disque local (/var/log/empire-gitops-racine)
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    # La prochaine exécution périodique arrive dans 15 min : pas de reprise ailleurs (aucune autre machine n'a ce journal).
    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "releve" {
      driver = "raw_exec"
      # Pas de « user » : la tâche tourne sous l'utilisateur de l'agent Nomad, root (paquet officiel de HashiCorp). Il
      # faut root pour lire /var/log/empire-gitops-racine (0750, root:root). La commande ne fait que lire ces fichiers
      # et écrire dans le dossier de son allocation et dans /var/lib/empire-ia/racine_releve_tour.txt (0644).
      config {
        command = "/bin/sh"
        args = ["-c", <<-EOF
          set -u
          J=/var/log/empire-gitops-racine
          S="$NOMAD_ALLOC_DIR/data/racine.txt"
          extrait() {
            if [ ! -r "$1" ]; then echo "absent : $1"; return 0; fi
            echo "modifié $(date -u -r "$1" +%FT%TZ)"
            awk -v h=tour '
              /^TASK \[/ { t = $0; sub(/ \**$/, "", t); next }
              /^\.\.\.ignoring/ { if (vu) print "...ignoring"; vu = 0; next }
              { vu = 0 }
              /^(fatal|failed): \[/ || /^ERROR!/ || /^\[ERROR\]/ {
                if (n < 5) { if (t != "") print substr(t, 1, 300); print substr($0, 1, 300); vu = 1 }
                n++
              }
              $0 ~ ("^" h " +:") { bilan = $0 }
              END {
                if (n == 0) print "aucune ligne fatal, failed ou ERROR"
                if (n > 5) print "(" n - 5 " autres échecs non recopiés)"
                if (bilan != "") print substr(bilan, 1, 300); else print "pas de ligne de bilan « " h " : »"
              }' "$1"
          }
          {
            echo "== résumé du passage root (dernier.txt)"
            if [ -r "$J/dernier.txt" ]; then
              echo "modifié $(date -u -r "$J/dernier.txt" +%FT%TZ)"
              head -n 80 "$J/dernier.txt" | cut -c1-300
            else
              echo "absent : $J/dernier.txt"
            fi
            echo "== essai à blanc"
            extrait "$J/essai.log"
            echo "== application"
            extrait "$J/application.log"
            # 19/12 13:52Z : l'essai à blanc s'arrête vers 90 s sans fatal ni bilan, et dernier.txt n'a pas de fin. Sont
            # relevés aussi : les fins des passages précédents (historique.log, mêmes lignes que dernier.txt), la dernière
            # tâche lancée et les dernières lignes d'état de l'essai (jamais de lignes de différence : « TASK », « ok: »,
            # « changed: », « skipping: », « fatal: » seulement), l'état de l'unité, et les arrêts par le noyau ou
            # systemd-oomd (manque de mémoire).
            echo "== fins des passages précédents (historique.log, 40 dernières lignes)"
            if [ -r "$J/historique.log" ]; then tail -n 40 "$J/historique.log" | cut -c1-300; else echo "absent : $J/historique.log"; fi
            echo "== dernières lignes d'état de l'essai à blanc"
            if [ -r "$J/essai.log" ]; then
              grep -E '^(TASK \[|PLAY \[|ok: \[|changed: \[|skipping: \[|fatal: \[|failed: \[)' "$J/essai.log" | tail -n 15 | cut -c1-200
              echo "taille $(wc -c < "$J/essai.log") octets"
            fi
            echo "== unité empire-gitops-racine.service"
            systemctl show empire-gitops-racine.service -p Result -p ExecMainStatus -p ExecMainCode \
              -p ExecMainStartTimestamp -p ExecMainExitTimestamp -p MemoryPeak -p CPUUsageNSec --no-pager 2>&1 | cut -c1-200
            echo "== arrêts pour manque de mémoire (noyau et systemd-oomd, 6 dernières heures)"
            journalctl -k --since -6h --no-pager 2>/dev/null | grep -iE 'out of memory|oom-kill|killed process' | tail -n 10 | cut -c1-250
            journalctl -u systemd-oomd --since -6h --no-pager 2>/dev/null | grep -iE 'kill' | tail -n 10 | cut -c1-250
            journalctl -u empire-gitops-racine.service --since -6h --no-pager 2>/dev/null \
              | grep -iE 'killed|timeout|timed out|failed|oom|deactivated|finished' | tail -n 10 | cut -c1-250
          } > "$S.tmp" && mv "$S.tmp" "$S"
          # Copie hors de l'allocation, lisible par godadmin (lue par le premier play de site.yml) : le client Nomad de la
          # tour efface les allocations finies dès que son disque dépasse 80 % (gc_disk_usage_threshold, 19/12 12:00Z).
          P=/var/lib/empire-ia
          mkdir -p "$P" && chmod 0755 "$P" && install -m 0644 "$S" "$P/racine_releve_tour.txt.neuf" \
            && mv "$P/racine_releve_tour.txt.neuf" "$P/racine_releve_tour.txt"
          EOF
        ]
      }

      resources {
        cpu        = 50
        memory     = 32
        memory_max = 64
      }

      logs {
        max_files     = 1
        max_file_size = 1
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
