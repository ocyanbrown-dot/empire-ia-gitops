# Variante « origine seule » de session-commande.nomad.hcl (même tâche, une contrainte de plus) : route-nomad y envoie
# les commandes qui parlent au VPS et celles lancées hors du dossier partagé ~/travail. Les deux fichiers ne diffèrent
# que par l'id et cette contrainte (tests/test_repartiteur.py le vérifie).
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
# elle-même, ou un montage NFS de son ~/travail en /srv/route-nomad/<origine>/travail, rôle repartiteur).
# Un job par machine d'origine (la contrainte d'un job n'interpole pas la meta d'un dispatch, mesuré le 20/12) :
# nomad job run -var origine=<hostname> session-commande.nomad.hcl donne session-commande-<hostname>.
variable "origine" {
  type        = string
  description = "hostname de la machine des sessions (celle dont les fichiers sont vus)"
  default     = "empire-ia-tour"
}

job "session-commande" {
  id   = "session-commande-${var.origine}-origine"
  name = "session-commande-${var.origine}-origine"
  datacenters = ["empire"]
  type        = "batch"
  priority    = 60

  parameterized {
    payload       = "required"
    meta_required = ["dossier"]
    meta_optional = ["session"]
  }

  # Le dossier des sessions n'est jamais partagé avec le VPS (Ocyan 20/12 1:54 AM ET).
  # contrainte : plafond du VPS (55 %, [F-18]) : Hermes y garde sa place.
  constraint {
    attribute = "${node.class}"
    operator  = "!="
    value     = "leger"
  }

  # Pilote raw_exec : un chroot exec par commande coûte des secondes et 400 Mo (docs/erreurs_connues/nomad.md 27).
  # contrainte : matériel : bash, setpriv, unshare et mount de Linux.
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  # contrainte : fichiers : seule une machine qui voit les fichiers de l'origine (elle-même, ou son NFSv4, rôle repartiteur).
  constraint {
    attribute = "${meta.fichiers_sessions}"
    operator  = "set_contains"
    value     = var.origine
  }

  # contrainte : outils : git, ssh, python3, nomad et l'Ansible de la tour posés par le rôle repartiteur (méta outils_sessions).
  constraint {
    attribute = "${meta.outils_sessions}"
    value     = "oui"
  }

  # Ocyan 20/12 2:45 AM ET : les commandes qui parlent au VPS (ssh vps, gh, git push…) et celles lancées hors de
  # ~/travail (pas partagé) ne quittent pas la machine d'origine. route-nomad choisit ce job.
  # contrainte : origine seule : la machine d'origine, et elle seule.
  constraint {
    attribute = "${attr.unique.hostname}"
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
          # Ailleurs que sur l'origine : seulement le dossier de travail de l'origine (~/travail en NFSv4, rôle repartiteur ;
          # Ocyan 20/12 2:45 AM ET : ~/.ssh ne sort plus de la tour), posé sur le ~/travail local ; les liens du dossier local
          # (sessions, relais, .cache/claude-tmp, clone GitOps) y pointent. Partout : le dossier temporaire des sessions
          # (~/.cache/claude-tmp, où pointe /tmp/claude-1000 du chroot de claude-rc) aux mêmes chemins.
          lier=""
          [ "$o" = "$(hostname)" ] || lier="install -d -o godadmin -g godadmin /home/godadmin/travail && mount --bind /srv/route-nomad/$o/travail /home/godadmin/travail &&"
          exec unshare -m --propagation private /bin/sh -c "$lier mkdir -p /tmp/claude-1000 && { [ ! -d /home/godadmin/.cache/claude-tmp ] || mount --bind /home/godadmin/.cache/claude-tmp /tmp/claude-1000; } && $lancer"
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
