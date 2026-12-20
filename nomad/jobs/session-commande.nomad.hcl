# Répartiteur Nomad des sessions (« scattered unity », route dorée) : une allocation par commande d'une session Claude Code.
# Ocyan 20/12 1:20 AM ET : « que toutes les tâches soient gérer par [Nomad] … et que tous les appareils soient utilisée au
# même niveau » ; 1:22 AM : « pas juste lourde. tout » ; 1:30 AM : « the golden road ».
#
# Qui le lance : le hook PreToolUse de Claude Code (roles/repartiteur/files/route_nomad.py, mode hook) réécrit chaque
# commande Bash en `route-nomad lance`, qui appelle POST /v1/job/session-commande/dispatch. Rien n'est refusé : si Nomad
# ne répond pas, la commande tourne sur place et le capteur « processus hors Nomad » la compte.
#
# Placement : algorithme spread de l'ordonnanceur (nomad operator scheduler, déjà « spread ») et réserve par machine
# (reserved = 100 - plafond, rôle nomad) : deux commandes de suite peuvent tomber sur deux machines. Seules les machines
# qui voient les fichiers de la machine d'origine sont éligibles : meta.fichiers_sessions liste ces origines (la machine
# elle-même, ou un montage NFS en /srv/route-nomad/<origine>, rôle repartiteur).
# Un job par machine d'origine (la contrainte d'un job n'interpole pas la meta d'un dispatch, mesuré le 20/12) :
# nomad job run -var origine=<hostname> session-commande.nomad.hcl donne session-commande-<hostname>.
variable "origine" {
  type        = string
  description = "hostname de la machine des sessions (celle dont les fichiers sont vus)"
  default     = "empire-ia-tour"
}

job "session-commande" {
  id   = "session-commande-${var.origine}"
  name = "session-commande-${var.origine}"
  datacenters = ["empire"]
  type        = "batch"
  priority    = 60

  parameterized {
    payload       = "required"
    meta_required = ["dossier"]
    meta_optional = ["session"]
  }

  # Le pilote est raw_exec : un chroot exec par commande coûte des secondes et 400 Mo (docs/erreurs_connues/nomad.md 27).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  constraint {
    attribute = "${meta.fichiers_sessions}"
    operator  = "set_contains"
    value     = var.origine
  }

  group "commande" {
    # Une commande n'est jamais relancée d'elle-même : elle peut avoir des effets (git push, écriture). Son échec est
    # rendu à la session, comme sur place. L'autonomie est au placement (ordonnanceur) et chez les hôtes.
    restart {
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 50
    }

    task "commande" {
      driver = "raw_exec"

      dispatch_payload {
        file = "commande.sh.gz"
      }

      # root le temps de poser les montages de la machine d'origine (espace de noms privé à la tâche), puis godadmin
      # par setpriv (initgroups, comme lancer.sh de claude-rc, erreur 28) : mêmes chemins que dans la session.
      config {
        command = "/bin/bash"
        args = ["-c", <<-EOT
          set -e
          cd "$NOMAD_TASK_DIR"
          gunzip -c commande.sh.gz > commande.sh
          o="${var.origine}"
          lancer='exec setpriv --reuid=godadmin --regid=godadmin --init-groups env HOME=/home/godadmin USER=godadmin LOGNAME=godadmin /bin/bash '"$NOMAD_TASK_DIR"'/commande.sh'
          if [ "$o" != "$(hostname)" ]; then
            m="/srv/route-nomad/$o"
            exec unshare -m --propagation private /bin/sh -c "mount --bind $m/maison /home/godadmin && { [ ! -d $m/claude-tmp ] || { mkdir -p /tmp/claude-1000 && mount --bind $m/claude-tmp /tmp/claude-1000; }; } && $lancer"
          fi
          eval "$lancer"
        EOT
        ]
      }

      logs {
        max_files     = 2
        max_file_size = 10
      }

      resources {
        cpu        = 200
        memory     = 512
        memory_max = 4096
      }
    }
  }
}
