# Registre 5 : Claude Code + Remote Control (claude remote-control, mode serveur) devient un job Nomad, sans machine
# imposée. Ocyan 19/12 (heure de Toronto) : 9:26 PM « il faudrait que le jeton des sessions soit sur Nomad » ; 9:29 PM
# « on ferme le remote control partout et on peut mettre un remote control sur Nomad » ; 9:35 PM « tu l'enlèves au vps
# aussi. uniquement nomad l'aura ». Seul autre hôte Remote Control permis : le PC Windows d'Ocyan (école, hors dépôt).
#
# Rien d'inventé : la commande officielle « claude remote-control » (code.claude.com/docs/en/remote-control), lancée
# par le pilote exec (chroot, cgroups) sous godadmin, avec le binaire officiel de la release (bucket de distribution d'Anthropic,
# somme SHA-256 du manifest.json de la version) apporté par le bloc artifact : aucun binaire de l'hôte n'est requis.
#
# Jeton : Remote Control n'accepte que la connexion claude.ai complète (fichier .credentials.json) ; ni
# CLAUDE_CODE_OAUTH_TOKEN (setup-token) ni ANTHROPIC_API_KEY (doc officielle, dépannage). Le fichier vit dans la
# variable Nomad nomad/jobs/claude-rc (clé credentials), rangée une fois par le play « Jobs Nomad » depuis la tour
# (seulement si elle manque), jamais dans Git. La tâche le pose en 0600 dans ~/.claude de la machine où Nomad la
# place ; la tâche « jeton » rend à la variable le fichier rafraîchi par Claude Code (API des tâches de Nomad, identité
# de charge), pour que l'allocation suivante, sur n'importe quelle machine, reparte du jeton du jour.
#
# Route naturelle (PR 642) : la tâche reçoit l'identité « passerelle » et les variables standard comme toutes les autres.
# Remote Control refuse ANTHROPIC_BASE_URL et ANTHROPIC_AUTH_TOKEN (« Remote Control is only available when using
# Claude via api.anthropic.com », « requires claude.ai subscription auth ») : seules ces deux variables sont ôtées du
# processus claude (env -u), docs/erreurs_connues/claude_rc.md ligne 3.
#
# Machine : toute machine Linux qui annonce meta.sessions_claude=oui (posée par le play « Jobs Nomad » depuis host_vars),
# c'est-à-dire qui a ce que la tour donne à une session : compte godadmin, git, ssh vers les machines, Ansible
# (/opt/empire-ansible). La tâche « outils » le vérifie avant le départ ; s'il manque un outil, l'allocation échoue et
# Nomad la replace ailleurs. Push et PR : par le VPS (gh y est connecté), comme depuis la tour.
#
# Pilote exec avec limites dures (Ocyan 19/12 10:16 PM ET, « je dis oui pour les deux ») : raw_exec tenait déjà la
# mémoire (memory.max) mais jamais le CPU (cpu.max max, docs/erreurs_connues/nomad.md ligne 22). exec n'a pas de
# cpu_hard_limit (doc officielle : parts CPU seulement) ; la seule limite CPU dure qu'il donne est resources.cores, des
# cœurs réservés à la tâche (cpuset) : mesuré le 19/12 sur la tour, cpuset.cpus.effective = 0 et nproc = 1 dans la tâche,
# cpu.max restant « max ». Mémoire : memory sans memory_max, donc memory.max = memory (dur, OOM au-delà). Disque :
# ephemeral_disk ne sert qu'au placement ; Nomad ne coupe jamais une tâche qui écrit plus (doc officielle « does not
# enforce this limit », mesuré le 19/12 : 401 Mo écrits dans un ephemeral_disk de 150 Mo, tâche jamais tuée).
# chroot : /home/godadmin et /opt viennent des volumes hôtes « godadmin » et « opt » du client (rôle nomad, posés là où
# sessions_claude=oui). pid_mode host pour claude-rc et etat : les sessions notent leur pid de l'hôte et etat le lit dans
# /proc (sessions occupées, que le canari respecte).
#
# Sonde au corps (fiche 5, Gatus 108) : la tâche « etat » écrit dans la variable Nomad nomad/jobs/claude-rc/etat
# connecte=true seulement si la dernière ligne d'état de Remote Control est « Connected ». Gatus lit [BODY].Items.connecte.
locals {
  # Version figée (2.1.353 le 20/12 : corrige le refus du mode auto après un hook qui réécrit l'appel, module 589) ; somme de manifest.json de la release, plateforme linux-x64.
  claude_version = "2.1.353"
  claude_sha256_version = "2.1.353"
  claude_sha256  = "6c8bbf41f69362e84ab62bfc261cd6d191de8c8c004fe4c4a93774e4c08df399"
  claude_dist    = "https://storage.googleapis.com/claude-code-dist-86c565f3-f756-42ad-8dfa-d59b1c096819/claude-code-releases"
}

job "claude-rc" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 70

  # contrainte : matériel : commande Linux (binaire linux-x64 de la release).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  # contrainte : plafond du VPS (55 %, [F-18]) : Hermes y garde sa place ; l'hôte et ses sessions vont ailleurs.
  constraint {
    attribute = "${node.class}"
    operator  = "!="
    value     = "leger"
  }

  # contrainte : outils : machine qui donne à une session ce que la tour donne (git, ssh, Ansible, dépôt GitOps, compte godadmin).
  constraint {
    attribute = "${meta.sessions_claude}"
    value     = "oui"
  }

  group "rc" {
    count = 1

    restart {
      attempts = 3
      interval = "10m"
      delay    = "20s"
      mode     = "fail"
    }

    reschedule {
      delay          = "30s"
      delay_function = "exponential"
      max_delay      = "10m"
      unlimited      = true
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "20s"
      healthy_deadline = "5m"
    }

    # Placement seulement (Nomad ne l'impose pas à l'exécution) : binaire de la release (environ 230 Mo), journaux des quatre
    # tâches (10 x 10 Mo chacune au plus) et marge.
    ephemeral_disk {
      size = 1024
    }

    volume "godadmin" {
      type      = "host"
      source    = "godadmin"
      read_only = false
    }

    volume "opt" {
      type      = "host"
      source    = "opt"
      read_only = false
    }

    # Avant le départ : la machine a-t-elle les outils d'une session ? Sinon échec, et Nomad replace ailleurs.
    task "outils" {
      driver = "exec"
      user   = "godadmin"

      lifecycle {
        hook    = "prestart"
        sidecar = false
      }

      volume_mount {
        volume      = "godadmin"
        destination = "/home/godadmin"
      }

      volume_mount {
        volume      = "opt"
        destination = "/opt"
      }

      env {
        HOME = "/home/godadmin"
        PATH = "/opt/empire-ansible/bin:/home/godadmin/.local/bin:/usr/local/bin:/usr/bin:/bin"
      }

      config {
        command = "/bin/bash"
        args    = ["-c", "for o in git ssh ansible-playbook python3 nomad; do command -v $o >/dev/null || { echo \"outil absent : $o\"; exit 1; }; done; test -r /home/godadmin/.ssh/config && test -d /home/godadmin/empire-ia-gitops/.git && echo outils-ok"]
      }

      resources {
        cpu    = 50
        memory = 50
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

    task "claude-rc" {
      driver       = "exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "30s"

      volume_mount {
        volume      = "godadmin"
        destination = "/home/godadmin"
      }

      volume_mount {
        volume      = "opt"
        destination = "/opt"
      }

      artifact {
        source      = "${local.claude_dist}/${local.claude_version}/linux-x64/claude"
        destination = "local/claude"
        mode        = "file"
        options {
          checksum = "sha256:${local.claude_sha256}"
        }
      }

      env {
        HOME = "/home/godadmin"
        PATH = "/opt/empire-ansible/bin:/home/godadmin/.local/bin:/usr/local/bin:/usr/bin:/bin"
        # Le binaire vient de l'artifact : jamais de mise à jour en place (erreur connue « The program file this Remote
        # Control started from is gone »). Une montée de version passe par ce fichier.
        DISABLE_AUTOUPDATER = "1"
        # Nom des sessions dans claude.ai : la machine où Nomad a placé l'hôte.
        CLAUDE_REMOTE_CONTROL_SESSION_NAME_PREFIX = "nomad-${node.unique.name}"
        ANSIBLE_COLLECTIONS_PATH                  = "/opt/empire-ansible/collections"
        # Dossier de connexion propre au job (Ocyan 20/12 12:17 AM ET, « Envoie-lui ») : le 19/12 à 11:41-11:43 PM, le
        # job et l'ancien hôte tmux partageaient ~/.claude/.credentials.json ; le rafraîchissement de l'un a déconnecté
        # l'autre puis le job. Ici seuls .credentials.json, .claude.json et sessions/ sont à lui ; le reste (projets,
        # mémoire, réglages, skills) pointe vers ~/.claude par lien, posé par lancer.sh.
        CLAUDE_CONFIG_DIR = "/home/godadmin/.claude-rc"
      }

      # Jeton des sessions (fichier .credentials.json de la connexion claude.ai), rendu 0600 à godadmin.
      # change_mode noop : la tâche « jeton » réécrit la variable avec le fichier rafraîchi ; jamais de redémarrage pour ça.
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/claude-rc" -}}{{- with nomadVar "nomad/jobs/claude-rc" -}}{{ .credentials.Value }}{{- end -}}{{- end -}}
        EOT
        destination = "secrets/credentials.json"
        perms       = "0600"
        uid         = 1000
        gid         = 1000
        change_mode = "noop"
      }

      # Consignes du dossier des sessions (pont avec Hermes) : l'ancien hôte du VPS lançait Claude Duet dans ~/duet ; ici,
      # chaque session sait où trouver ce rôle et les outils de la tour, quelle que soit la machine choisie par Nomad.
      template {
        destination = "local/CLAUDE.md"
        change_mode = "noop"
        data        = <<-EOT
        # Sessions de l'hôte Remote Control de Nomad (job claude-rc, nomad/jobs/claude-rc.nomad.hcl)

        Cet hôte est le seul Remote Control du système (Ocyan 19/12 9:35 PM ET « uniquement nomad l'aura »). Nomad l'a
        placé sur la machine {{ env "node.unique.name" }} ; il peut en changer.

        - Pont avec Hermes (rôle Claude Duet) : ses consignes sont dans ~/duet/CLAUDE.md du VPS. Sur le VPS
          (hostname srv1928513) : `cd ~/duet`. Ailleurs : `ssh vps`, puis `cd ~/duet`.
        - Dépôt GitOps : ~/empire-ia-gitops (travailler dans un git worktree à soi, créé dans ~/travail/wt-<module> :
          seul ~/travail est vu des autres machines, une commande lancée ailleurs reste sur la tour). Push, issues et PR :
          par le VPS, où gh est connecté (route-nomad garde ces commandes sur la tour).
        - Avant toute question à Ocyan : lire ses décisions déjà prises, `git -C ~/empire-ia-gitops fetch -q origin main`
          puis `git -C ~/empire-ia-gitops show origin/main:docs/DECISIONS.md`. Ce qui y est tranché ne se redemande pas ;
          un choix technique se décide sans question (limites : [D-37]).
        - Ansible : /opt/empire-ansible/bin, collections dans ANSIBLE_COLLECTIONS_PATH.
        - Notes entre sessions : ~/relais/. Heures données à Ocyan : heure de Toronto.
        EOT
      }

      template {
        destination = "local/lancer.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        # Lancement de l'hôte Remote Control (dossier de travail ~/sessions, confiance et confirmation déjà données).
        set -eu
        # exec lance la tâche en uid godadmin mais gid 0 (root), mesuré le 19/12 : « uid=1000(godadmin) gid=0(root)
        # groups=0(root) ». Les sessions repartent en godadmin:godadmin avec ses groupes (initgroups de sudo), sans root.
        if [ "$(id -g)" != "$(id -u)" ] || id -G | tr ' ' '\n' | grep -qx 0; then
          # L'environnement de la tâche (NOMAD_*, identité, PATH) passe en arguments de env : sudo le remettrait à zéro.
          mapfile -d '' VARS < <(env -0)
          exec sudo -n -H -u godadmin -g godadmin -- /usr/bin/env "$${VARS[@]}" "$0" "$@"
        fi
        test -s "$NOMAD_SECRETS_DIR/credentials.json" || { echo "jeton absent de la variable nomad/jobs/claude-rc"; exit 1; }
        # L'artifact appartient à l'agent (root) : copie exécutable de cette version dans le cache de godadmin.
        B="$HOME/.cache/claude-rc/claude-${local.claude_version}"
        install -d -m 0700 "$HOME/.cache/claude-rc"
        cmp -s "$NOMAD_TASK_DIR/claude" "$B" || install -m 0700 "$NOMAD_TASK_DIR/claude" "$B"
        # Dossier de connexion du job (CLAUDE_CONFIG_DIR) : jeton, .claude.json et sessions/ à lui seul ; chaque autre
        # entrée de ~/.claude y est un lien (même mémoire, mêmes projets, mêmes réglages qu'avant).
        C="$CLAUDE_CONFIG_DIR"
        install -d -m 0700 "$HOME/.claude" "$C"
        for e in "$HOME/.claude"/* "$HOME/.claude"/.[!.]*; do
          n=$(basename "$e")
          case "$n" in .credentials.json|.credentials.json.*|.claude.json|.claude.json.*|sessions|'*'|'.[!.]*') continue ;; esac
          [ -e "$C/$n" ] && [ ! -L "$C/$n" ] && continue
          ln -sfn "$e" "$C/$n"
        done
        install -m 0600 "$NOMAD_SECRETS_DIR/credentials.json" "$C/.credentials.json"
        [ -e "$C/.claude.json" ] || { [ -e "$HOME/.claude.json" ] && install -m 0600 "$HOME/.claude.json" "$C/.claude.json"; } || true
        # Chemin réel : Claude suit les liens, et la confiance enregistrée sous ~/sessions ne vaut pas pour la cible
        # (20/12 03:07, ~/sessions devenu lien vers ~/travail/sessions : « Workspace not trusted », job mort).
        D="$(readlink -f "$HOME/sessions")"
        install -d -m 0755 "$D"
        # Le dossier personnel ne garde jamais la confiance (« trust lasts for this run only »), et sans terminal la
        # question ne peut être posée (« Workspace not trusted ») : d'où ~/sessions, dont la confiance est enregistrée
        # dans ~/.claude.json, avec la confirmation unique de Remote Control (remoteDialogSeen).
        python3 - "$C/.claude.json" "$D" <<'PY'
        import json, os, sys
        f, d = sys.argv[1], sys.argv[2]
        c = json.load(open(f)) if os.path.exists(f) else {}
        p = c.setdefault("projects", {}).setdefault(d, {})
        if c.get("remoteDialogSeen") is not True or p.get("hasTrustDialogAccepted") is not True:
            c["remoteDialogSeen"] = True
            p["hasTrustDialogAccepted"] = True
            t = f + ".nomad"
            with open(t, "w") as o:
                json.dump(c, o, indent=2)
            os.chmod(t, 0o600)
            os.replace(t, f)
        PY
        # La mémoire des sessions reste celle du dossier personnel (même MEMORY.md qu'avant).
        install -d "$HOME/.claude/projects/-home-godadmin/memory" "$HOME/.claude/projects/-home-godadmin-sessions"
        [ -e "$HOME/.claude/projects/-home-godadmin-sessions/memory" ] || ln -s ../-home-godadmin/memory "$HOME/.claude/projects/-home-godadmin-sessions/memory"
        install -m 0644 "$NOMAD_TASK_DIR/CLAUDE.md" "$D/CLAUDE.md"
        # Répartiteur (#661) : le dossier temporaire des sessions vit dans ~/.cache/claude-tmp, vu aux mêmes chemins par
        # chaque commande que Nomad place sur une autre machine (lien vers ~/travail/claude-tmp, seul ~/travail est en NFSv4,
        # Ocyan 20/12 2:45 AM ET) ; /tmp/claude-<uid> du chroot y pointe.
        install -d -m 0700 "$HOME/.cache/claude-tmp"
        install -d -m 0700 "$HOME/travail/claude-tmp"  # temp NFS en vrai dossier : Claude 2.1.337 refuse un lien (26/12)
        cd "$D"
        exec env -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_TMPDIR="$HOME/travail/claude-tmp" "$B" remote-control \
          --permission-mode bypassPermissions --spawn same-dir --capacity 6
        EOT
      }

      config {
        command  = "local/lancer.sh"
        pid_mode = "host"
      }

      # Limite dure mémoire : 2 Gio (memory.max, sans memory_max). CPU : part réservée de 1800 MHz (cpu), plus de
      # cœur dédié — pic réel 3 j ~895 MHz, moyenne ~395 ; cores=1 réservait ~3600 MHz sur une tour saturée en
      # réservation (Ocyan 31/12 « trop de jus pour rien » ; la plus récente remplace le choix du 19/12, [D-37]).
      # exec n'a pas de cpu_hard_limit : claude-rc déborde quand le CPU est libre, mais ne réserve que sa part.
      # L'hôte prend environ 300 Mo et chaque session environ 270 Mo : --capacity 6 dans lancer.sh (32 x 270 Mo
      # dépassaient 2 Gio).
      resources {
        cpu    = 1800
        memory = 2048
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

    # Rend à la variable Nomad le jeton rafraîchi par Claude Code (toutes les 2 min, seulement s'il a changé), par
    # l'API des tâches de Nomad (socket de l'allocation, identité de charge par défaut) : la prochaine allocation, où
    # qu'elle soit, repart du jeton du jour.
    task "jeton" {
      driver = "exec"
      user   = "godadmin"

      lifecycle {
        hook    = "poststart"
        sidecar = true
      }

      volume_mount {
        volume      = "godadmin"
        destination = "/home/godadmin"
      }

      identity {
        env = true
      }

      env {
        HOME = "/home/godadmin"
        # Même dossier de connexion que la tâche claude-rc (jamais ~/.claude, partagé avec le reste de la machine).
        CLAUDE_CONFIG_DIR = "/home/godadmin/.claude-rc"
      }

      template {
        destination = "local/rendre.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        set -u
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        f="$CLAUDE_CONFIG_DIR/.credentials.json"
        while true; do
          if [ -s "$f" ] && python3 -c 'import json,sys; json.load(open(sys.argv[1]))["claudeAiOauth"]' "$f" 2>/dev/null; then
            actuel=$(nomad var get -item=credentials nomad/jobs/claude-rc 2>/dev/null || true)
            if [ "$actuel" != "$(cat "$f")" ]; then
              nomad var put -force nomad/jobs/claude-rc credentials=@"$f" >/dev/null && echo "$(date -Is) jeton rendu à la variable"
            fi
          fi
          sleep 120
        done
        EOT
      }

      config {
        command = "local/rendre.sh"
      }

      resources {
        cpu    = 20
        memory = 64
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

    # État vu de l'hôte, pour la sonde au corps (Gatus 108) : toutes les 2 min et à chaque changement, la dernière ligne
    # d'état de Remote Control dans le journal de la tâche claude-rc (« Connected », « Reconnecting »...) est écrite dans
    # la variable Nomad nomad/jobs/claude-rc/etat (API des tâches, identité de charge). Gatus la lit à adresse fixe
    # (API de Nomad) quelle que soit la machine : [BODY].Items.connecte == true. À l'arrêt, connecte=false.
    task "etat" {
      driver = "exec"
      user   = "godadmin"

      lifecycle {
        hook    = "poststart"
        sidecar = true
      }

      volume_mount {
        volume      = "godadmin"
        destination = "/home/godadmin"
      }

      identity {
        env = true
      }

      env {
        HOME    = "/home/godadmin"
        MACHINE = "${node.unique.name}"
        # Sessions de l'hôte lues dans son dossier de connexion (tâche claude-rc), pas dans ~/.claude.
        CLAUDE_CONFIG_DIR = "/home/godadmin/.claude-rc"
      }

      template {
        destination = "local/etat.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        set -u
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        poser() { nomad var put -force nomad/jobs/claude-rc/etat connecte="$1" etat="$2" environnement="$3" occupees="$${4:-0}" machine="$MACHINE" horodatage="$(date -Is)" >/dev/null; }
        # Sessions de cet hôte en plein travail (fichiers d'état de Claude Code, statut autre que idle, processus vivant) :
        # le canari ne relance l'hôte que si ce nombre vaut 0.
        occupees() { python3 -c 'import glob,json,os
        n=0
        for f in glob.glob(os.path.join(os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude")), "sessions", "*.json")):
            try: d=json.load(open(f))
            except Exception: continue
            if d.get("cwd")==os.path.expanduser("~/sessions") and d.get("bridgeSessionId") and d.get("status")!="idle" and os.path.exists("/proc/%s" % d.get("pid")): n+=1
        print(n)'; }
        trap 'poser false arret "" ; exit 0' TERM INT
        avant=""; n=0
        while true; do
          j=$(ls -t "$NOMAD_ALLOC_DIR"/logs/claude-rc.stdout.* 2>/dev/null | head -1)
          t=$( [ -n "$j" ] && tail -c 200000 "$j" || true)
          e=$(printf '%s' "$t" | grep -aoE 'Connected|Reconnecting|Disconnected|Connecting' | tail -1)
          v=$(printf '%s' "$t" | grep -aoE 'environment=env_[A-Za-z0-9]+' | tail -1 | cut -d= -f2)
          c=false; [ "$e" = Connected ] && c=true
          o=$(occupees 2>/dev/null || echo 1)
          if [ "$c$e$v$o" != "$avant" ] || [ $n -ge 4 ]; then poser "$c" "$${e:-aucun}" "$v" "$o" && avant="$c$e$v$o" && n=0; fi
          n=$((n+1)); sleep 30 & wait $!
        done
        EOT
      }

      config {
        command  = "local/etat.sh"
        pid_mode = "host"
      }

      # 23/12 : 20 MHz réservés, 15,7 utilisés en moyenne sur 6 h, pic d'un jour 71 (tache_nomad:cpu_mhz:pic_1j).
      resources {
        cpu    = 80
        memory = 64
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
